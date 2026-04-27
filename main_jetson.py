import os
os.environ["LD_LIBRARY_PATH"] = "/usr/lib/aarch64-linux-gnu/nvidia:" + os.environ.get("LD_LIBRARY_PATH", "")
os.environ["PYTHONPATH"] = "/usr/lib/python3.10/dist-packages:" + os.environ.get("PYTHONPATH", "")

import cv2
import numpy as np
import threading
import time
import json
import wave
import subprocess
import shutil
import datetime
import csv
import sounddevice as sd
try:
    try:
        import ai_edge_litert.interpreter as tflite
    except ImportError:
        import tflite_runtime.interpreter as tflite
    YAMNET_AVAILABLE = True
except ImportError:
    YAMNET_AVAILABLE = False
    print("YAMNet no disponible (tflite no instalado)")
from ultralytics import YOLO
import sys
sys.path.insert(0, "/app")
from face_reid import FaceReID
import dashboard

# ── Configuración ──────────────────────────────────────────────────────────────
MODEL_PATH   = '/yolo/yolo26s.engine'
YAMNET_MODEL  = '/app/yamnet.tflite'
YAMNET_LABELS = '/app/yamnet_labels.txt'
METADATA_OUT  = '/app/unified_metadata.jsonl'
AUDIO_DIR     = '/app/audio_clips'
AUDIO_MAX_B   = 100 * 1024**3
USB_IDX       = 1
AUDIO_DEVICE  = 0  # fallback
try:
    import sounddevice as _sd
    for _i, _d in enumerate(_sd.query_devices()):
        if _d['max_input_channels'] >= 1 and 'Webcam' in _d['name']:
            AUDIO_DEVICE = _i
            break
    else:
        # Si no hay webcam, usar cualquier dispositivo con entrada mono
        for _i, _d in enumerate(_sd.query_devices()):
            if _d['max_input_channels'] == 1:
                AUDIO_DEVICE = _i
                break
except Exception:
    pass
RATE          = 16000
CHUNK         = 15600
THRESH        = 0.4
META_FLUSH    = 20
REID_EVERY    = 60
JPEG_QUALITY  = 70

SPEECH_CLASSES = ['Speech', 'Conversation', 'Narration', 'Child speech']
ALERT_CLASSES  = ['Smoke detector', 'Fire alarm', 'Alarm', 'Smoke', 'Fire',
                  'Screaming', 'Explosion', 'Glass']
BBOX_COLORS = [(164,120,87),(68,148,228),(93,97,209),(178,182,133),(88,159,106),
               (96,202,231),(159,124,168),(169,162,241),(98,118,150),(172,176,184)]

CSI_PIPELINE = (
    "nvarguscamerasrc ! "
    "video/x-raw(memory:NVMM),width=1280,height=720,framerate=30/1 ! "
    "nvvidconv flip-method=2 ! video/x-raw,format=BGRx ! "
    "videoconvert ! video/x-raw,format=BGR ! appsink drop=1"
)

os.makedirs(AUDIO_DIR, exist_ok=True)

# ── Modelos ────────────────────────────────────────────────────────────────────
print("Cargando YOLO...")
model = YOLO(MODEL_PATH, task="detect")
labels = model.names

print("Cargando FaceReID...")
reid = FaceReID()

if YAMNET_AVAILABLE:
    print("Cargando YAMNet...")
    interp = tflite.Interpreter(model_path=YAMNET_MODEL)
    interp.allocate_tensors()
    yamnet_inp = interp.get_input_details()[0]
    yamnet_out = interp.get_output_details()[0]
    yamnet_labels = []
    with open(YAMNET_LABELS) as f:
        for row in csv.DictReader(f):
            yamnet_labels.append(row['display_name'])
else:
    interp = yamnet_inp = yamnet_out = yamnet_labels = None

# ── Estado compartido ──────────────────────────────────────────────────────────
frames       = {'csi': None, 'usb': None}
results_out  = {'csi': (None, 0), 'usb': (None, 0)}
audio_state  = {'label': '', 'conf': 0.0, 'alert': False, 'speech': False}
person_count = {'csi': 0, 'usb': 0}
lock         = threading.Lock()
results_lock = threading.Lock()
running      = True

# ── Metadata batch ─────────────────────────────────────────────────────────────
meta_buf  = []
meta_lock = threading.Lock()

def write_meta(record):
    with meta_lock:
        meta_buf.append(record)
        if len(meta_buf) >= META_FLUSH:
            _flush_meta()

def _flush_meta():
    if not meta_buf:
        return
    with open(METADATA_OUT, 'a') as f:
        for r in meta_buf:
            f.write(json.dumps(r) + '\n')
    meta_buf.clear()

def flush_meta_force():
    with meta_lock:
        _flush_meta()

# ── Captura CSI ────────────────────────────────────────────────────────────────
def capture_csi():
    fail_count = 0
    while running:
        print("CSI: abriendo pipeline...")
        cap = cv2.VideoCapture(CSI_PIPELINE, cv2.CAP_GSTREAMER)
        if not cap.isOpened():
            print("CSI: ERROR pipeline no abre, reintentando en 5s")
            time.sleep(5)
            continue
        print("CSI: OK")
        fail_count = 0
        while running:
            ret, frame = cap.read()
            if ret:
                fail_count = 0
                with lock:
                    frames['csi'] = frame
            else:
                fail_count += 1
                if fail_count > 30:
                    print("CSI: perdida de frames, reconectando...")
                    break
        cap.release()
        frames['csi'] = None
        time.sleep(2)

# ── Captura USB ────────────────────────────────────────────────────────────────
def capture_usb():
    cap = cv2.VideoCapture(USB_IDX, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print("USB: OK")
    while running:
        ret, frame = cap.read()
        if ret:
            with lock:
                frames['usb'] = frame
    cap.release()

# ── Audio YAMNet ───────────────────────────────────────────────────────────────
recording_buffer = []
recording_active = False

def audio_loop():
    if not YAMNET_AVAILABLE:
        print("Audio loop deshabilitado (sin tflite)")
        return
    global recording_active, recording_buffer
    while running:
        try:
            audio = sd.rec(CHUNK, samplerate=RATE, channels=1,
                           dtype='float32', device=AUDIO_DEVICE)
            sd.wait()
            audio = audio.flatten()
            interp.set_tensor(yamnet_inp['index'], audio.reshape(yamnet_inp['shape']))
            interp.invoke()
            scores = interp.get_tensor(yamnet_out['index'])[0]
            top5   = np.argsort(scores)[-5:][::-1]
            label  = yamnet_labels[top5[0]]
            conf   = float(scores[top5[0]])
            is_alert  = any(a.lower() in label.lower() for a in ALERT_CLASSES)
            is_speech = any(s.lower() in label.lower() for s in SPEECH_CLASSES)
            with lock:
                audio_state.update(label=label, conf=conf,
                                   alert=is_alert, speech=is_speech)
            if is_speech:
                recording_buffer.append(audio)
                recording_active = True
            else:
                if recording_active and len(recording_buffer) > 2:
                    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                    path_wav = f"{AUDIO_DIR}/conv_{ts}.wav"
                    path     = f"{AUDIO_DIR}/conv_{ts}.opus"
                    data = np.concatenate(recording_buffer)
                    with wave.open(path_wav, 'w') as wf:
                        wf.setnchannels(1); wf.setsampwidth(2)
                        wf.setframerate(RATE)
                        wf.writeframes((data * 32767).astype(np.int16).tobytes())
                    subprocess.run(["ffmpeg","-y","-i",path_wav,
                                    "-c:a","libopus","-b:a","24k",path],
                                   capture_output=True)
                    os.remove(path_wav)
                    total = sum(os.path.getsize(os.path.join(AUDIO_DIR,f))
                                for f in os.listdir(AUDIO_DIR))
                    if total > AUDIO_MAX_B:
                        oldest = sorted(os.listdir(AUDIO_DIR))[0]
                        os.remove(os.path.join(AUDIO_DIR, oldest))
                    write_meta({"timestamp": datetime.datetime.now().isoformat(),
                                "type": "audio_clip", "file": path,
                                "format": "opus", "duration_s": len(data)/RATE})
                recording_buffer = []
                recording_active = False
            write_meta({"timestamp": datetime.datetime.now().isoformat(),
                        "type": "audio", "label": label,
                        "confidence": round(conf, 3),
                        "alert": is_alert, "speech": is_speech})
        except Exception as e:
            print(f"Audio error: {e}")
            time.sleep(1)

# ── Inferencia YOLO en thread por cámara ───────────────────────────────────────
frame_cnt = {'csi': 0, 'usb': 0}
infer_lock = threading.Lock()

fps_timer = {}
def infer_loop(cam_id):
    fps_t = {"t": time.time(), "cnt": 0}
    enc_params = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
    while running:
        with lock:
            frame = frames[cam_id]
        if frame is None:
            time.sleep(0.01)
            continue

        frame = cv2.resize(frame, (640, 360))
        persons = 0
        ts = datetime.datetime.now().isoformat()
        batch = []

        with infer_lock:
            results = model.track(frame, verbose=False, persist=True, device=0,
                                  tracker="bytetrack.yaml")

        for box in results[0].boxes:
            conf = box.conf.item()
            if conf < THRESH:
                continue
            xyxy = box.xyxy.cpu().numpy().squeeze().astype(int)
            xmin, ymin, xmax, ymax = xyxy
            cls      = int(box.cls.item())
            name     = labels[cls]
            color    = BBOX_COLORS[cls % 10]
            track_id = int(box.id.item()) if box.id is not None else -1
            if name == 'person':
                persons += 1
            cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), color, 2)
            id_str = f"#{track_id} " if track_id >= 0 else ""
            lbl = f'{id_str}{name}: {int(conf*100)}%'
            lsz, base = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            ly = max(ymin, lsz[1] + 10)
            cv2.rectangle(frame, (xmin, ly-lsz[1]-10),
                          (xmin+lsz[0], ly+base-10), color, cv2.FILLED)
            cv2.putText(frame, lbl, (xmin, ly-7),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
            batch.append({"timestamp": ts, "type": "detection", "cam": cam_id,
                          "class": name, "confidence": round(conf, 3),
                          "track_id": track_id,
                          "bbox": [int(xmin), int(ymin), int(xmax), int(ymax)]})

        frame_cnt[cam_id] += 1
        fps_t["cnt"] += 1
        elapsed = time.time() - fps_t["t"]
        if elapsed >= 5.0:
            print(f"[FPS] {cam_id}: {fps_t['cnt']/elapsed:.1f} fps", flush=True)
            fps_t["t"] = time.time(); fps_t["cnt"] = 0
        if frame_cnt[cam_id] % REID_EVERY == 0:
            try:
                faces = reid.identify(frame)
                for face in faces:
                    x1, y1, x2, y2 = face["bbox"]
                    pid   = face["person_uuid"]
                    color = (0, 255, 0) if not face["new"] else (0, 165, 255)
                    cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
                    cv2.putText(frame, f'ID:{pid[:8]}', (x1, y1-8),
                                cv2.FONT_HERSHEY_SIMPLEX, .45, color, 1)
                    batch.append({"timestamp": ts, "type": "face_reid",
                                  "cam": cam_id, "person_uuid": pid,
                                  "new": face["new"],
                                  "similarity": face["similarity"],
                                  "bbox": face["bbox"]})
            except Exception:
                pass

        cam_label = 'CSI IMX219' if cam_id == 'csi' else 'USB Webcam'
        cv2.putText(frame, cam_label, (10,22),
                    cv2.FONT_HERSHEY_SIMPLEX, .65, (0,255,255), 2)
        cv2.putText(frame, f'Personas: {persons}', (10,48),
                    cv2.FONT_HERSHEY_SIMPLEX, .6, (0,255,0), 2)
        bar_w = int((min(persons, 10)/10) * 620)
        cv2.rectangle(frame, (10,55), (630,70), (50,50,50), cv2.FILLED)
        cv2.rectangle(frame, (10,55), (10+bar_w,70), (0,200,0), cv2.FILLED)

        with results_lock:
            results_out[cam_id] = (frame, persons)
        person_count[cam_id] = persons

        # Push frame individual al dashboard
        _, jpeg = cv2.imencode('.jpg', frame, enc_params)
        dashboard.update_frame(cam_id, jpeg.tobytes())

        with meta_lock:
            meta_buf.extend(batch)
            if len(meta_buf) >= META_FLUSH:
                _flush_meta()

# ── HUD audio ─────────────────────────────────────────────────────────────────
def draw_audio_hud(frame):
    with lock:
        lbl   = audio_state['label']
        conf  = audio_state['conf']
        alert = audio_state['alert']
        speech= audio_state['speech']
    color = (0,0,255) if alert else (0,255,255) if speech else (180,180,180)
    flag  = ' ALERTA' if alert else ' VOZ' if speech else ''
    txt   = f'Audio: {lbl} ({conf:.0%}){flag}'
    cv2.putText(frame, txt, (10, frame.shape[0]-10),
                cv2.FONT_HERSHEY_SIMPLEX, .55, color, 2)
    return frame

# ── Thread de composición combined ────────────────────────────────────────────
def compose_loop():
    enc_params = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
    while running:
        with results_lock:
            f_csi, p_csi = results_out['csi']
            f_usb, p_usb = results_out['usb']
            f_csi = f_csi.copy() if f_csi is not None else None
            f_usb = f_usb.copy() if f_usb is not None else None

        panels = []
        total_persons = 0
        if f_csi is not None:
            panels.append(f_csi)
            total_persons += p_csi
        if f_usb is not None:
            panels.append(f_usb)
            total_persons += p_usb

        if not panels:
            time.sleep(0.02)
            continue

        combined = np.hstack(panels) if len(panels) == 2 else panels[0]
        combined = draw_audio_hud(combined)
        cv2.putText(combined, f'Total personas: {total_persons}',
                    (combined.shape[1]//2 - 100, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, .7, (255,255,0), 2)

        _, jpeg = cv2.imencode('.jpg', combined, enc_params)
        dashboard.update_frame('combined', jpeg.tobytes())
        time.sleep(0.04)  # ~25 fps combined

# ── Lanzar threads ─────────────────────────────────────────────────────────────
threading.Thread(target=capture_csi,  daemon=True).start()
threading.Thread(target=capture_usb,  daemon=True).start()
threading.Thread(target=audio_loop,   daemon=True).start()
threading.Thread(target=infer_loop,   args=('csi',), daemon=True).start()
threading.Thread(target=infer_loop,   args=('usb',), daemon=True).start()
threading.Thread(target=compose_loop, daemon=True).start()

# ── Iniciar dashboard en thread ────────────────────────────────────────────────
import uvicorn
dash_thread = threading.Thread(
    target=uvicorn.run,
    kwargs={"app": dashboard.app, "host": "0.0.0.0", "port": 8080, "log_level": "warning"},
    daemon=True
)
dash_thread.start()
print("Dashboard iniciado en http://0.0.0.0:8080")

print("Pipeline headless corriendo. Ctrl+C para salir.")
time.sleep(3)

# ── Loop principal headless ────────────────────────────────────────────────────
try:
    while True:
        time.sleep(10)
        p_csi = person_count.get('csi', 0)
        p_usb = person_count.get('usb', 0)
        with lock:
            a_lbl = audio_state['label']
        print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] "
              f"Personas CSI={p_csi} USB={p_usb} | Audio: {a_lbl}")
except KeyboardInterrupt:
    pass

running = False
flush_meta_force()
print("Listo. Metadata en:", METADATA_OUT)
