import argparse
import json
import time
from collections import defaultdict
from datetime import datetime

import cv2
from ultralytics import YOLO

parser = argparse.ArgumentParser(description="Captura detecciones YOLO y guarda metadata")
parser.add_argument("--model",     default="yolo26s.engine", help="Modelo YOLO a usar")
parser.add_argument("--source",    default="1",              help="Fuente de video: índice de cámara o ruta de archivo")
parser.add_argument("--camera-id", default="cam_01",         help="Identificador de la cámara")
parser.add_argument("--location",  default="unknown",        help="Ubicación física de la cámara")
parser.add_argument("--output",    default="metadata.jsonl", help="Archivo de salida JSONL")
parser.add_argument("--conf",      default=0.5, type=float,  help="Confianza mínima de detección")
args = parser.parse_args()

source = int(args.source) if args.source.isdigit() else args.source

print("Cargando modelo...")
model = YOLO(args.model)

cap = cv2.VideoCapture(source)
if not cap.isOpened():
    print("ERROR: no se pudo abrir la camara")
    exit(1)

print(f"Capturando desde '{args.source}' | camera_id={args.camera_id} | location={args.location}")
print(f"Metadata -> {args.output}")
print("Presiona Ctrl+C para detener\n")

frame_id = 0
class_summary = defaultdict(int)
fps_timer = time.time()
fps_counter = 0
fps = 0.0

try:
    with open(args.output, "a") as f:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("No se pudo leer el frame")
                break

            frame_id += 1
            fps_counter += 1

            elapsed = time.time() - fps_timer
            if elapsed >= 1.0:
                fps = fps_counter / elapsed
                fps_counter = 0
                fps_timer = time.time()

            results = model(frame, conf=args.conf, verbose=False)

            for result in results:
                for box in result.boxes:
                    clase = model.names[int(box.cls)]
                    class_summary[clase] += 1

                    metadata = {
                        "timestamp":   datetime.now().isoformat(),
                        "frame_id":    frame_id,
                        "camera_id":   args.camera_id,
                        "location":    args.location,
                        "clase":       clase,
                        "confianza":   round(float(box.conf), 3),
                        "bbox_xywh":   [round(v, 1) for v in box.xywh[0].tolist()],
                        "fps":         round(fps, 2),
                        "class_summary": dict(class_summary),
                    }
                    f.write(json.dumps(metadata) + "\n")
                    f.flush()
                    print(f"[FPS {fps:.1f}] {metadata}")

except KeyboardInterrupt:
    print("\nDetenido por el usuario")

finally:
    cap.release()
    print(f"\nResumen final de clases detectadas:")
    for cls, count in sorted(class_summary.items(), key=lambda x: -x[1]):
        print(f"  {cls}: {count}")
    print(f"\nMetadata guardada en {args.output}")
