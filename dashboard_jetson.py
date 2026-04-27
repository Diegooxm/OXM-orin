import json, os, time
from datetime import datetime
from collections import Counter
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import uvicorn

METADATA = '/app/unified_metadata.jsonl'
AUDIO_DIR = '/app/audio_clips'

app = FastAPI()

# ── Frame buffer compartido ───────────────────────────────────────────────────
_frames = {'csi': None, 'usb': None, 'combined': None}

def update_frame(cam_id, jpeg_bytes):
    _frames[cam_id] = jpeg_bytes

def update_combined(jpeg_bytes):
    _frames['combined'] = jpeg_bytes

def mjpeg_gen(cam):
    while True:
        frame = _frames.get(cam)
        if frame:
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        time.sleep(0.05)

@app.get('/stream/{cam}')
def stream(cam: str):
    return StreamingResponse(mjpeg_gen(cam),
        media_type='multipart/x-mixed-replace; boundary=frame')

TAIL_LINES = 5000  # solo las últimas N líneas para stats en tiempo real

def _tail_file(path, n):
    """Lee las últimas n líneas de un archivo sin cargarlo completo."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            size = f.tell()
            block = min(n * 120, size)  # estimado ~120 bytes/línea
            f.seek(max(0, size - block))
            return f.read().decode('utf-8', errors='ignore').splitlines()[-n:]
    except Exception:
        return []

# ── Stats API ─────────────────────────────────────────────────────────────────
def load_data():
    detections, audio_events, face_events = [], [], []
    for line in _tail_file(METADATA, TAIL_LINES):
        try:
            r = json.loads(line)
            t = r.get('type')
            if t == 'detection':   detections.append(r)
            elif t == 'audio':     audio_events.append(r)
            elif t == 'face_reid': face_events.append(r)
        except: pass
    return detections, audio_events, face_events

@app.get('/api/stats')
def stats():
    det, aud, faces = load_data()
    persons   = [d for d in det if d['class'] == 'person']
    speech    = [a for a in aud if a.get('speech')]
    alerts    = [a for a in aud if a.get('alert')]
    obj_count = Counter(d['class'] for d in det)
    known     = [f for f in faces if not f.get('new')]
    new_faces = [f for f in faces if f.get('new')]

    person_by_min = Counter()
    for d in persons:
        person_by_min[d['timestamp'][:16]] += 1

    speech_by_min = Counter()
    for a in speech:
        speech_by_min[a['timestamp'][:16]] += 1

    speech_ts = set(a['timestamp'][:19] for a in speech)
    person_ts  = set(d['timestamp'][:19] for d in persons)
    overlap    = len(speech_ts & person_ts)

    clips = sorted(os.listdir(AUDIO_DIR))[-10:] if os.path.exists(AUDIO_DIR) else []
    minutes = sorted(set(list(person_by_min.keys()) + list(speech_by_min.keys())))

    return JSONResponse({
        "total_detections":   len(det),
        "total_audio":        len(aud),
        "persons_csi":        sum(1 for d in persons if d['cam']=='csi'),
        "persons_usb":        sum(1 for d in persons if d['cam']=='usb'),
        "speech_seconds":     len(speech),
        "alerts":             len(alerts),
        "speech_with_person": overlap,
        "speech_ratio":       round(overlap/max(len(speech_ts),1)*100),
        "top_objects":        obj_count.most_common(10),
        "timeline_labels":    minutes[-60:],
        "timeline_persons":   [person_by_min.get(m,0) for m in minutes[-60:]],
        "timeline_speech":    [speech_by_min.get(m,0) for m in minutes[-60:]],
        "audio_clips":        clips,
        "known_faces":        len(set(f['person_uuid'] for f in known)),
        "new_faces":          len(set(f['person_uuid'] for f in new_faces)),
        "last_update":        datetime.now().isoformat()
    })

@app.get('/', response_class=HTMLResponse)
def dashboard():
    return '''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OXM Vision Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:#0d1117;color:#e6edf3;font-family:system-ui,sans-serif;padding:16px}
  h1{color:#58a6ff;margin-bottom:16px;font-size:1.4em}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-bottom:20px}
  .card{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:14px;text-align:center}
  .card .val{font-size:2em;font-weight:700;color:#58a6ff}
  .card .lbl{font-size:.75em;color:#8b949e;margin-top:4px}
  .alert-val{color:#f85149!important}
  .speech-val{color:#3fb950!important}
  .face-val{color:#d2a8ff!important}
  .chart-box{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:16px;margin-bottom:16px}
  .chart-box h2{font-size:.9em;color:#8b949e;margin-bottom:12px}
  .streams{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
  .streams img{width:100%;border-radius:8px;border:1px solid #30363d;background:#000}
  .stream-label{font-size:.75em;color:#8b949e;text-align:center;margin-top:4px}
  .objects{display:grid;grid-template-columns:1fr 1fr;gap:6px}
  .obj-row{display:flex;justify-content:space-between;font-size:.8em;padding:4px 8px;background:#0d1117;border-radius:4px}
  .obj-bar{height:4px;background:#58a6ff;border-radius:2px;margin-top:2px}
  .clips{list-style:none}
  .clips li{font-size:.75em;padding:4px 8px;background:#0d1117;border-radius:4px;margin-bottom:4px;color:#3fb950}
  .refresh{font-size:.7em;color:#8b949e;margin-top:8px;text-align:right}
  .row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
  @media(max-width:600px){.row2{grid-template-columns:1fr}.streams{grid-template-columns:1fr}}
</style>
</head>
<body>
<h1>OXM Vision POC — Dashboard</h1>

<div class="streams">
  <div>
    <img src="/stream/csi" alt="CSI IMX219">
    <div class="stream-label">CSI IMX219</div>
  </div>
  <div>
    <img src="/stream/usb" alt="USB Webcam">
    <div class="stream-label">USB Webcam</div>
  </div>
</div>

<div class="grid" id="cards"></div>
<div class="chart-box">
  <h2>Timeline — Personas y voz por minuto</h2>
  <canvas id="timeline" height="80"></canvas>
</div>
<div class="row2">
  <div class="chart-box">
    <h2>Top objetos detectados</h2>
    <div class="objects" id="objects"></div>
  </div>
  <div class="chart-box">
    <h2>Ultimos clips de audio (.opus)</h2>
    <ul class="clips" id="clips"></ul>
  </div>
</div>
<div class="refresh" id="refresh"></div>

<script>
let chart;
async function update(){
  const d = await fetch('/api/stats').then(r=>r.json());
  document.getElementById('cards').innerHTML = `
    <div class="card"><div class="val">${d.persons_csi+d.persons_usb}</div><div class="lbl">Detecciones personas</div></div>
    <div class="card"><div class="val">${d.persons_csi}</div><div class="lbl">Personas CSI</div></div>
    <div class="card"><div class="val">${d.persons_usb}</div><div class="lbl">Personas USB</div></div>
    <div class="card"><div class="val face-val">${d.known_faces}</div><div class="lbl">Personas conocidas</div></div>
    <div class="card"><div class="val face-val">${d.new_faces}</div><div class="lbl">Personas nuevas</div></div>
    <div class="card"><div class="val speech-val">${d.speech_seconds}s</div><div class="lbl">Voz detectada</div></div>
    <div class="card"><div class="val speech-val">${d.speech_ratio}%</div><div class="lbl">Voz con persona</div></div>
    <div class="card"><div class="val alert-val">${d.alerts}</div><div class="lbl">Alertas</div></div>
  `;
  const max_obj = d.top_objects[0]?.[1]||1;
  document.getElementById('objects').innerHTML = d.top_objects.map(([cls,cnt])=>`
    <div><div class="obj-row"><span>${cls}</span><span>${cnt.toLocaleString()}</span></div>
    <div class="obj-bar" style="width:${Math.round(cnt/max_obj*100)}%"></div></div>
  `).join('');
  document.getElementById('clips').innerHTML = d.audio_clips.map(c=>`<li>🔊 ${c}</li>`).join('');
  document.getElementById('refresh').textContent = 'Ultima actualizacion: ' + new Date(d.last_update).toLocaleTimeString();
  if(chart){
    chart.data.labels = d.timeline_labels.map(l=>l.slice(11));
    chart.data.datasets[0].data = d.timeline_persons;
    chart.data.datasets[1].data = d.timeline_speech;
    chart.update();
  } else {
    chart = new Chart(document.getElementById('timeline'),{
      type:'line',
      data:{labels:d.timeline_labels.map(l=>l.slice(11)),datasets:[
        {label:'Personas',data:d.timeline_persons,borderColor:'#58a6ff',backgroundColor:'rgba(88,166,255,.1)',tension:.3,fill:true},
        {label:'Voz (seg)',data:d.timeline_speech,borderColor:'#3fb950',backgroundColor:'rgba(63,185,80,.1)',tension:.3,fill:true}
      ]},
      options:{plugins:{legend:{labels:{color:'#8b949e'}}},scales:{x:{ticks:{color:'#8b949e',maxTicksLimit:12}},y:{ticks:{color:'#8b949e'}}}}
    });
  }
}
update(); setInterval(update,5000);
</script>
</body></html>'''

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8080)
