# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ── Página: tamaño carta ────────────────────────────────────────────────────
section = doc.sections[0]
section.page_width  = Inches(8.5)
section.page_height = Inches(11)
section.left_margin = section.right_margin = Inches(1)
section.top_margin  = section.bottom_margin = Inches(1)

# ── Helpers ─────────────────────────────────────────────────────────────────
AZUL      = RGBColor(0x1a, 0x56, 0xdb)
AZUL_OSC  = RGBColor(0x0e, 0x1c, 0x32)
GRIS      = RGBColor(0x44, 0x44, 0x44)
VERDE     = RGBColor(0x05, 0x96, 0x69)
ROJO      = RGBColor(0xb9, 0x1c, 0x1c)
NEGRO     = RGBColor(0x11, 0x11, 0x11)

def set_cell_bg(cell, hex_color):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  hex_color)
    tcPr.append(shd)

def add_heading(text, level=1, color=None):
    p = doc.add_heading(text, level=level)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in p.runs:
        run.font.color.rgb = color or (AZUL if level == 1 else AZUL_OSC)
        run.font.name = 'Calibri'
    return p

def add_para(text='', bold=False, color=None, size=11, italic=False, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        run = p.add_run(text)
        run.font.size  = Pt(size)
        run.font.bold  = bold
        run.font.italic = italic
        run.font.color.rgb = color or GRIS
        run.font.name  = 'Calibri'
    return p

def add_bullet(text, color=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.font.size  = Pt(10.5)
    run.font.color.rgb = color or GRIS
    run.font.name  = 'Calibri'
    return p

def add_code(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after  = Pt(2)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.left_indent  = Inches(0.3)
    run = p.add_run(text)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1e, 0x40, 0xaf)
    return p

def table_2col(rows_data, col_widths=(3.0, 5.5), header=None):
    cols = len(rows_data[0]) if rows_data else 2
    t = doc.add_table(rows=0, cols=cols)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    if header:
        hrow = t.add_row()
        for i, h in enumerate(header):
            cell = hrow.cells[i]
            set_cell_bg(cell, '1a56db')
            p = cell.paragraphs[0]
            run = p.add_run(h)
            run.font.bold  = True
            run.font.size  = Pt(10)
            run.font.color.rgb = RGBColor(0xff, 0xff, 0xff)
            run.font.name  = 'Calibri'
    for row_data in rows_data:
        row = t.add_row()
        for i, val in enumerate(row_data):
            cell = row.cells[i]
            if i == 0:
                set_cell_bg(cell, 'f0f4ff')
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.size  = Pt(10)
            run.font.color.rgb = NEGRO
            run.font.name  = 'Calibri'
    # anchos
    for row in t.rows:
        for i, cell in enumerate(row.cells):
            cell.width = Inches(col_widths[i] if i < len(col_widths) else 2.0)
    return t

def hr():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'),   'single')
    bottom.set(qn('w:sz'),    '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '1a56db')
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p

# ════════════════════════════════════════════════════════════════════════════
# PORTADA
# ════════════════════════════════════════════════════════════════════════════
doc.add_paragraph()
doc.add_paragraph()
doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('OXM VISION')
run.font.size  = Pt(36)
run.font.bold  = True
run.font.color.rgb = AZUL
run.font.name  = 'Calibri'

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Sistema de Vigilancia Inteligente')
run.font.size  = Pt(18)
run.font.color.rgb = AZUL_OSC
run.font.name  = 'Calibri'

doc.add_paragraph()
hr()
doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Documentación Técnica Completa')
run.font.size  = Pt(14)
run.font.bold  = True
run.font.color.rgb = GRIS
run.font.name  = 'Calibri'

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for label, val in [('Empresa:', 'OXMtech'), ('Responsable:', 'Brayan Lopez'), ('Email:', 'brayan.lopez@oxmtech.com'), ('Fecha:', 'Abril 2026'), ('Plataforma:', 'NVIDIA Jetson Orin Nano')]:
    run = p.add_run(f'{label}  ')
    run.font.bold  = True
    run.font.size  = Pt(11)
    run.font.color.rgb = AZUL_OSC
    run.font.name  = 'Calibri'
    run = p.add_run(f'{val}\n')
    run.font.size  = Pt(11)
    run.font.color.rgb = GRIS
    run.font.name  = 'Calibri'

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 1. RESUMEN EJECUTIVO
# ════════════════════════════════════════════════════════════════════════════
add_heading('1. Resumen Ejecutivo', 1)
hr()
add_para(
    'OXM Vision es un sistema de vigilancia inteligente desarrollado como POC (Proof of Concept) '
    'para OXMtech, corriendo sobre una NVIDIA Jetson Orin Nano. El sistema integra detección de '
    'objetos en tiempo real con YOLO TRT, re-identificación facial con InsightFace, clasificación '
    'y transcripción de audio, y un dashboard web moderno accesible desde cualquier navegador en '
    'la red local.',
    space_after=8
)
add_para(
    'El sistema corre completamente en el edge — sin dependencia de cloud para la inferencia — '
    'y genera alertas a Telegram, reportes diarios automáticos y exportación a PDF.',
    space_after=8
)

add_heading('Capacidades principales', 2)
bullets_eje = [
    'Detección de objetos YOLO TRT FP16 a ~20-21 FPS en dos cámaras simultáneas',
    'Re-identificación facial con InsightFace GPU — identifica personas únicas entre sesiones',
    'Clasificación de audio con YAMNet — detecta voz, alarmas, vidrio, explosiones',
    'Transcripción automática con Whisper base — genera texto de conversaciones',
    'Dashboard web en tiempo real con MJPEG streaming a 960×540',
    'Alertas a Telegram con foto cuando se detectan sonidos de emergencia',
    'Reporte diario generado por Claude AI y enviado a Telegram',
    'Exportación de reporte a PDF con estadísticas y gráficas',
    'Chat inteligente en el dashboard para consultar datos del sistema',
    'Telemetría de hardware en tiempo real: GPU%, temperatura, RAM, NVMe',
]
for b in bullets_eje:
    add_bullet(b)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 2. HARDWARE
# ════════════════════════════════════════════════════════════════════════════
add_heading('2. Hardware — Jetson Orin Nano', 1)
hr()

table_2col([
    ('Modelo',        'NVIDIA Jetson Orin Nano'),
    ('IP en red',     '192.168.10.36'),
    ('Usuario',       'oxmorion'),
    ('JetPack',       'R36.4.7'),
    ('CUDA',          '12.8'),
    ('GPU RAM',       '7.6 GB (Unified Memory)'),
    ('Cámara CSI',    'IMX219 → /dev/video0 (GStreamer nvarguscamerasrc)'),
    ('Cámara USB',    'Webcam → /dev/video1 (V4L2, MJPEG 1280×720)'),
    ('Audio',         'Webcam USB Audio, sounddevice, 1 canal, 16 kHz'),
    ('Almacenamiento','NVMe → /mnt/nvme/oxm-vision/ (datos runtime)'),
], col_widths=(2.5, 6.0), header=['Campo', 'Valor'])

doc.add_paragraph()

add_heading('Conexión desde Windows', 2)
add_para('Se utiliza PuTTY (plink/pscp) para SSH y transferencia de archivos:', space_after=4)
add_code('# Ejecutar comando SSH')
add_code('echo y | "/c/Program Files/PuTTY/plink.exe" -ssh -pw admin oxmorion@192.168.10.36 \'COMANDO\'')
add_code('')
add_code('# Subir archivo')
add_code('echo y | "/c/Program Files/PuTTY/pscp.exe" -pw admin "C:/ruta/local" oxmorion@192.168.10.36:/ruta/remota')
add_code('')
add_code('# Descargar archivo')
add_code('echo y | "/c/Program Files/PuTTY/pscp.exe" -pw admin oxmorion@192.168.10.36:/ruta/remota "C:/ruta/local"')

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 3. ARQUITECTURA DEL SISTEMA
# ════════════════════════════════════════════════════════════════════════════
add_heading('3. Arquitectura del Sistema', 1)
hr()

add_heading('3.1 Estructura de archivos', 2)
table_2col([
    ('/home/oxmorion/oxm-vision/',            'Código fuente: main.py, dashboard.py, face_reid.py, Dockerfile, docker-compose.yml'),
    ('/home/oxmorion/yolo/',                   'Modelos YOLO: yolo26s.pt, yolo26s.onnx, yolo26s.engine (TRT FP16)'),
    ('/mnt/nvme/oxm-vision/',                  'Datos runtime: unified_metadata.jsonl, audio_clips/, face_db.pkl'),
    ('/home/oxmorion/shared/insightface_models/', 'Modelos InsightFace buffalo_l (montados como /root/.insightface)'),
    ('/mnt/nvme/whisper_cache/',               'Cache de modelos Whisper (Hugging Face)'),
], col_widths=(3.2, 5.3), header=['Ruta en Jetson', 'Contenido'])

doc.add_paragraph()
add_heading('3.2 Arquitectura de threads (main.py)', 2)
add_para('El sistema corre completamente en threads paralelos, sin GIL blocking en inferencia:', space_after=6)

threads = [
    ('capture_csi',   'Lee frames de cámara CSI (GStreamer nvarguscamerasrc) → frames[\'csi\']'),
    ('capture_usb',   'Lee frames de cámara USB (V4L2 MJPEG) → frames[\'usb\']'),
    ('infer_loop(csi)', 'YOLO TRT sobre frames CSI → bboxes → encode JPEG → dashboard'),
    ('infer_loop(usb)', 'YOLO TRT sobre frames USB → bboxes → encode JPEG → dashboard'),
    ('reid_worker(csi)', 'InsightFace GPU sobre frames CSI cada 60 frames (REID_EVERY)'),
    ('reid_worker(usb)', 'InsightFace GPU sobre frames USB cada 60 frames'),
    ('audio_loop',    'YAMNet clasificación + grabación continua → clips Opus cada ~2 min'),
    ('compose_loop',  'Combina frames CSI+USB en vista unificada para dashboard'),
    ('report_loop',   'Reporte diario a Telegram a las 8:00 AM CST'),
    ('uvicorn',       'Servidor FastAPI en puerto 8080 (dashboard + APIs)'),
]
table_2col(threads, col_widths=(2.5, 6.0), header=['Thread', 'Función'])

doc.add_paragraph()
add_heading('3.3 Flujo de datos', 2)
add_code('capture_csi  ──→ frames[\'csi\']  ──→ infer_loop(\'csi\') ──→ reid_queues[\'csi\'] ──→ reid_worker(\'csi\')')
add_code('capture_usb  ──→ frames[\'usb\']  ──→ infer_loop(\'usb\') ──→ reid_queues[\'usb\'] ──→ reid_worker(\'usb\')')
add_code('audio_loop   ──→ audio_state (speech/label/conf)  ←── reid_worker (correlación voz+cara)')
add_code('compose_loop ──→ frame combined → dashboard /stream/combined')
add_code('infer_loop   ──→ unified_metadata.jsonl (detecciones)')
add_code('reid_worker  ──→ unified_metadata.jsonl (face_reid, speech_face_event)')
add_code('audio_loop   ──→ unified_metadata.jsonl (audio, audio_clip, audio_transcript)')

doc.add_paragraph()
add_para(
    'El infer_loop NUNCA bloquea esperando al REID worker — usa put_nowait() con cola de maxsize=2. '
    'Si REID está ocupado, el frame se descarta y el pipeline de detección continúa sin interrupciones.',
    italic=True, color=AZUL_OSC
)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 4. MODELOS DE IA
# ════════════════════════════════════════════════════════════════════════════
add_heading('4. Modelos de Inteligencia Artificial', 1)
hr()

add_heading('4.1 YOLO — Detección de Objetos', 2)
table_2col([
    ('Modelo base',  'YOLOv8s (Small)'),
    ('Archivo',      'yolo26s.engine — TensorRT FP16 compilado en Jetson'),
    ('Clases',       '80 clases COCO (persona, auto, moto, celular, etc.)'),
    ('FPS',          '~20-21 fps por cámara con TRT FP16'),
    ('Resolución inferencia', '640×360 px (resize interno antes de YOLO)'),
    ('Resolución stream', '960×540 px (bboxes escaladas ×1.5 al frame de mayor resolución)'),
    ('Tracking',     'ByteTrack (bytetrack.yaml) — IDs persistentes entre frames'),
    ('Nota crítica', 'model.to(\'cuda\') NO funciona con .engine — usar device=0 en track()'),
], col_widths=(2.5, 6.0), header=['Parámetro', 'Valor'])

doc.add_paragraph()
add_heading('4.2 InsightFace — Re-identificación Facial', 2)
table_2col([
    ('Modelo',       'buffalo_l (5 modelos ONNX: det_10g, 1k3d68, 2d106det, genderage, w600k_r50)'),
    ('Runtime',      'onnxruntime-gpu 1.23.0 (compilado desde fuente para aarch64/Python3.12/CUDA12.8)'),
    ('Provider',     'CUDAExecutionProvider con arena_extend_strategy=kSameAsRequested'),
    ('GPU RAM límite','512 MB (gpu_mem_limit en CUDAExecutionProvider options)'),
    ('det_size',     '320×320 px'),
    ('REID_EVERY',   'Cada 60 frames (~3 segundos a 20fps)'),
    ('EMA update',   'embedding = 0.85*stored + 0.15*new (adaptación gradual a ángulo/luz)'),
    ('Threshold',    '0.35 similaridad coseno mínima para reconocer persona conocida'),
    ('DB',           'face_db.pkl en NVMe — persiste entre reinicios del container'),
    ('Búsqueda',     'FAISS IndexFlatIP(512) para búsqueda O(log n)'),
], col_widths=(2.5, 6.0), header=['Parámetro', 'Valor'])

doc.add_paragraph()
add_para(
    'Fix crítico para GPU en PID1: el nvidia-container-runtime setea NVIDIA_VISIBLE_DEVICES=void '
    'en el proceso principal. Solución en main.py: (1) override del env var a "0", y (2) warmup '
    'explícito del contexto CUDA con torch.zeros(1).cuda() antes de inicializar InsightFace.',
    italic=True, color=RGBColor(0xb4, 0x53, 0x09)
)

doc.add_paragraph()
add_heading('4.3 YAMNet — Clasificación de Audio', 2)
table_2col([
    ('Runtime',      'ai-edge-litert 2.1.4 (TFLite) — CPU'),
    ('Modelo',       'yamnet.tflite + yamnet_labels.txt (521 clases de audio)'),
    ('Chunk',        '15,600 samples (~0.975s a 16kHz)'),
    ('Clases alerta', 'Smoke detector, Fire alarm, Alarm, Screaming, Explosion, Glass, Fire, Smoke'),
    ('Clases voz',   'Speech, Conversation, Narration, Child speech'),
    ('Cooldown alerta', '60s entre alertas de audio, 20s entre alertas de keywords'),
], col_widths=(2.5, 6.0), header=['Parámetro', 'Valor'])

doc.add_paragraph()
add_heading('4.4 Whisper — Transcripción de Audio', 2)
table_2col([
    ('Modelo',       'Whisper base (faster-whisper)'),
    ('Dispositivo',  'CPU int8 — deliberadamente en CPU para no competir con YOLO/InsightFace en GPU'),
    ('Idioma',       'Español (language="es", beam_size=1)'),
    ('Frecuencia',   'Cada ~2 minutos de audio continuo (cuando se cierra un clip)'),
    ('Diarización',  'Estimación de hablantes por clustering espectral en numpy (sin modelo externo)'),
], col_widths=(2.5, 6.0), header=['Parámetro', 'Valor'])

doc.add_paragraph()
add_heading('4.5 Claude AI — Análisis e Informes', 2)
table_2col([
    ('Modelo',       'claude-haiku-4-5-20251001'),
    ('Chat dashboard', '/api/chat — consulta en lenguaje natural sobre datos del sistema'),
    ('Reporte diario', 'Generado a las 8:00 AM CST, enviado a Telegram con estadísticas 24h'),
    ('Contexto',     'Detecciones, transcripciones, alertas, estado de cámaras y audio'),
], col_widths=(2.5, 6.0), header=['Uso', 'Detalle'])

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 5. DOCKER / INFRAESTRUCTURA
# ════════════════════════════════════════════════════════════════════════════
add_heading('5. Infraestructura Docker', 1)
hr()

add_heading('5.1 Imagen base y dependencias', 2)
add_para('Base image:', bold=True, space_after=2)
add_code('FROM dustynv/opencv:4.11.0-r36.4.0-cu128-24.04 AS opencv-src')
add_code('FROM dustynv/pytorch:2.7-r36.4.0-cu128-24.04')

add_para('Dependencias Python instaladas (en orden crítico):', bold=True, space_after=2)
add_code('pip3 install "ultralytics>=8.3" lapx "numpy<2.0"')
add_code('pip3 install insightface onnx')
add_code('pip3 install sounddevice fastapi "uvicorn[standard]" anthropic')
add_code('pip3 install faiss-cpu faster-whisper fpdf2')
add_code('pip3 install ai-edge-litert')
add_code('# CRÍTICO: onnxruntime-gpu va AL FINAL para no ser sobreescrito')
add_code('pip3 uninstall -y onnxruntime')
add_code('pip3 install onnxruntime_gpu-1.23.0-cp312-cp312-linux_aarch64.whl')
add_code('pip3 install "numpy<2.0"  # forzar downgrade post-install')

add_para(
    'IMPORTANTE: onnxruntime-gpu debe instalarse AL FINAL. insightface instala onnxruntime-cpu '
    'como dependencia. Si onnxruntime-gpu se instala antes, la versión CPU lo sobreescribe. '
    'También numpy debe forzarse a <2.0 después de cada instalación que pueda actualizarlo.',
    italic=True, color=RGBColor(0xb9, 0x1c, 0x1c), space_after=8
)

add_heading('5.2 Volúmenes montados', 2)
table_2col([
    ('/home/oxmorion/yolo:/yolo:ro',                     'Modelos YOLO (solo lectura)'),
    ('/mnt/nvme/oxm-vision/audio_clips:/app/audio_clips', 'Clips de audio en NVMe (persistente)'),
    ('/mnt/nvme/oxm-vision/unified_metadata.jsonl',       'Log de eventos en NVMe (persistente)'),
    ('/mnt/nvme/oxm-vision/face_db.pkl',                  'Base de datos de caras en NVMe'),
    ('/home/oxmorion/oxm-vision/main.py:/app/main.py',    'Código fuente (hot-reload sin rebuild)'),
    ('/home/oxmorion/oxm-vision/dashboard.py',            'Dashboard (hot-reload sin rebuild)'),
    ('/home/oxmorion/oxm-vision/face_reid.py',            'FaceReID (hot-reload sin rebuild)'),
    ('/home/oxmorion/shared/insightface_models:/root/.insightface', 'Modelos InsightFace'),
    ('/mnt/nvme/whisper_cache:/root/.cache/huggingface',  'Cache Whisper'),
], col_widths=(3.8, 4.7), header=['Volumen', 'Propósito'])

doc.add_paragraph()
add_heading('5.3 Arranque correcto', 2)
add_para('SIEMPRE reiniciar nvargus-daemon antes que el container. Sin esto la cámara CSI falla:', space_after=4)
add_code('sudo systemctl restart nvargus-daemon && sleep 3')
add_code('sudo docker restart oxm-vision-oxm-vision-1')
add_para('Para recrear completamente:', space_after=4)
add_code('sudo systemctl restart nvargus-daemon && sleep 3')
add_code('cd /home/oxmorion/oxm-vision && sudo docker compose down && sudo docker compose up -d')
add_para('NUNCA usar docker compose restart solo — no reinicia nvargus-daemon.', bold=True, color=ROJO, space_after=8)
add_para('El container tiene restart: unless-stopped — arranca automáticamente al encender la Jetson.', italic=True, color=VERDE)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 6. DASHBOARD WEB
# ════════════════════════════════════════════════════════════════════════════
add_heading('6. Dashboard Web', 1)
hr()

add_para('URL de acceso: http://192.168.10.36:8080', bold=True, size=12, color=AZUL)
doc.add_paragraph()

add_heading('6.1 Diseño y tecnología', 2)
add_bullet('FastAPI como servidor web (puerto 8080)')
add_bullet('HTML/CSS/JS puro — sin frameworks de frontend')
add_bullet('Tema oscuro con glassmorphism, fuente Inter, logo OXMtech centrado en header')
add_bullet('MJPEG streaming con threading.Condition (sin busy-loop)')
add_bullet('Chart.js para gráfica de actividad por minuto')

doc.add_paragraph()
add_heading('6.2 Secciones del dashboard (orden actual)', 2)
secciones = [
    ('1', 'Health chips', 'Estado en tiempo real: CSI fps, USB fps, Audio, YOLO, FaceReID'),
    ('2', 'Streams de cámaras', 'MJPEG 960×540 px de CSI (IMX219) y USB (Webcam)'),
    ('3', 'Tarjetas de estadísticas', 'Personas totales, CSI, USB, caras conocidas, caras nuevas, voz, alertas'),
    ('4', 'Consulta inteligente', 'Chat con Claude AI + botones Reporte→Telegram y Descargar PDF'),
    ('5', 'Telemetría GPU', 'GPU%, GPU temp, CPU temp, RAM usada/total, NVMe usado/total'),
    ('6', 'Objetos + Clips audio', 'Top objetos detectados con barras | Clips opus con transcripción y reproductor'),
    ('7', 'Actividad por minuto', 'Gráfica línea: personas y voz en los últimos 60 minutos'),
]
table_2col(secciones, col_widths=(0.4, 2.2, 5.9), header=['#', 'Sección', 'Contenido'])

doc.add_paragraph()
add_heading('6.3 APIs disponibles', 2)
apis = [
    ('GET /',                  'Dashboard HTML completo'),
    ('GET /stream/csi',        'MJPEG stream cámara CSI'),
    ('GET /stream/usb',        'MJPEG stream cámara USB'),
    ('GET /api/health',        'Estado de cámaras, audio, YOLO, FaceReID y FPS'),
    ('GET /api/stats',         'Estadísticas: detecciones, personas, audio, timeline 60 min'),
    ('GET /api/tegra',         'Telemetría GPU: load%, temp, RAM, NVMe, frecuencia'),
    ('GET /api/audio/list',    'Lista de clips de audio con transcripciones y labels YAMNet'),
    ('POST /api/chat',         'Chat con Claude AI sobre datos del sistema'),
    ('POST /api/report/now',   'Dispara reporte inmediato a Telegram'),
    ('GET /api/report/pdf',    'Descarga reporte PDF generado con fpdf2'),
    ('GET /logo',              'Logo OXMtech (PNG)'),
    ('GET /audio/{filename}',  'Servir clip de audio Opus'),
]
table_2col(apis, col_widths=(2.8, 5.7), header=['Endpoint', 'Descripción'])

doc.add_paragraph()
add_heading('6.4 Bug MJPEG watchdog — corregido', 2)
add_para(
    'Bug original: el watchdog JS verificaba img.onload para detectar frames nuevos. En MJPEG, '
    'onload dispara UNA sola vez al conectar (no por cada frame). Después de 6 segundos el timer '
    'siempre veía el timestamp viejo → forzaba reconexión → onload → 6s → reconexión (bucle infinito).',
    italic=True, color=ROJO, space_after=6
)
add_para(
    'Solución: el badge LIVE/SIN SEÑAL ahora lo controla updateHealth() que consulta /api/health '
    'cada 4 segundos con el estado real del servidor. Se eliminó el setInterval de reconexión.',
    italic=True, color=VERDE, space_after=6
)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 7. SISTEMA DE EVENTOS
# ════════════════════════════════════════════════════════════════════════════
add_heading('7. Sistema de Eventos (unified_metadata.jsonl)', 1)
hr()

add_para(
    'Todos los eventos del sistema se escriben en /app/unified_metadata.jsonl (mapeado a NVMe). '
    'El archivo tiene actualmente ~1.1 GB. Se lee con tail de las últimas 5000 líneas para '
    'no cargar todo en memoria.',
    space_after=8
)

eventos = [
    ('detection',          'cam, class, confidence, track_id, bbox',                    'Objeto detectado por YOLO (cada frame)'),
    ('audio',              'label, confidence, alert, speech',                          'Clasificación YAMNet (~1/s)'),
    ('audio_clip',         'file, duration_s',                                          'Clip Opus guardado (~cada 2 min)'),
    ('audio_transcript',   'file, text, language',                                      'Transcripción Whisper del clip'),
    ('speaker_count',      'file, n_speakers',                                          'Estimación de hablantes por clip'),
    ('keyword_alert',      'keyword, file, text',                                       'Palabra de alerta detectada en transcripción'),
    ('face_reid',          'cam, person_uuid, new, similarity, bbox',                   'Cara detectada e identificada'),
    ('speech_face_event',  'cam, person_uuid, audio_label, audio_conf, new_face',       'Correlación voz activa + cara visible'),
    ('daily_report',       'date, sent',                                                'Registro de reporte diario enviado'),
]
table_2col(eventos, col_widths=(1.9, 2.9, 3.7), header=['Tipo', 'Campos', 'Descripción'])

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 8. OPTIMIZACIONES Y PROBLEMAS RESUELTOS
# ════════════════════════════════════════════════════════════════════════════
add_heading('8. Optimizaciones y Problemas Resueltos', 1)
hr()

problemas = [
    (
        '8.1 InsightFace GPU — NVIDIA_VISIBLE_DEVICES=void en PID1',
        'El nvidia-container-runtime setea NVIDIA_VISIBLE_DEVICES=void en PID1 para indicar que '
        'ya procesó los dispositivos. onnxruntime-gpu verifica esta variable y cae a CPU silenciosamente.',
        'Dos fixes combinados: (1) override en main.py: os.environ["NVIDIA_VISIBLE_DEVICES"]="0" '
        'al inicio, y (2) warmup explícito del contexto CUDA con torch.zeros(1, device="cuda") '
        'antes de inicializar InsightFace. Sin el warmup, el contexto CUDA está "frío" en PID1 '
        'y onnxruntime falla al crear las sesiones CUDA aunque el provider esté disponible.'
    ),
    (
        '8.2 onnxruntime-cpu sobreescribiendo onnxruntime-gpu',
        'insightface instala onnxruntime-cpu como dependencia. Si onnxruntime-gpu se instala '
        'antes, la versión CPU lo sobreescribe en un pip install posterior.',
        'onnxruntime-gpu debe instalarse AL FINAL del Dockerfile, después de todas las demás '
        'dependencias. Además pip3 install "numpy<2.0" debe ejecutarse después del whl '
        'porque faster-whisper puede actualizar numpy a 2.x+'
    ),
    (
        '8.3 Cámara USB — select() timeout con CAP_PROP_BUFFERSIZE=1',
        'Al agregar cap.set(CAP_PROP_BUFFERSIZE, 1) para reducir latencia, el driver V4L2 '
        'del webcam entró en timeout — la cámara abría pero no entregaba frames.',
        'Eliminar CAP_PROP_BUFFERSIZE y agregar en su lugar: '
        'cap.set(CAP_PROP_FOURCC, MJPEG) para reducir ancho de banda USB. '
        'A 1280×720 YUYV raw necesita ~55 MB/s (al límite de USB 2.0); '
        'con MJPEG la cámara comprime internamente y el bus no se satura.'
    ),
    (
        '8.4 Resolución del stream vs resolución de inferencia',
        'La inferencia YOLO en 640×360 hacía que el dashboard mostrara video de baja calidad. '
        'Subir la resolución de inferencia directamente aumentaría el tiempo de YOLO.',
        'Separar los dos frames: infer_frame (640×360) para YOLO, stream_frame (960×540) para '
        'el dashboard. Las bboxes de YOLO se escalan ×1.5 al dibujarse sobre stream_frame. '
        'JPEG quality subido de 70 a 80. Resultado: 2.25× más píxeles en el stream sin '
        'impacto en FPS de inferencia.'
    ),
    (
        '8.5 Whisper compitiendo con YOLO/InsightFace en GPU',
        'Whisper cargado con device="cuda" competía por GPU durante las transcripciones '
        '(cada ~2 min), causando spikes de FPS y latencia en YOLO.',
        'Whisper movido a CPU int8. La transcripción tarda más (~30-40s vs ~10s en GPU) '
        'pero corre en un thread daemon y no afecta el pipeline de video.'
    ),
    (
        '8.6 Bug MJPEG watchdog — reconexión en bucle',
        'El watchdog JS usaba img.onload para detectar frames nuevos. En MJPEG, onload '
        'dispara una sola vez al conectar. Después de 6s el timer siempre reconectaba, '
        'causando el ciclo: LIVE → RECONECTANDO → LIVE → RECONECTANDO.',
        'Eliminar el setInterval de reconexión. El badge LIVE/SIN SEÑAL ahora lo controla '
        'updateHealth() que consulta /api/health cada 4s. El onerror del <img> sigue '
        'activo para reconexiones reales cuando el stream falla.'
    ),
    (
        '8.7 face_db.pkl vacío en NVMe vs 357KB en /shared/',
        'El docker-compose monta /mnt/nvme/oxm-vision/face_db.pkl pero la base de datos '
        'con caras previas estaba en /home/oxmorion/shared/face_db.pkl (5 bytes en NVMe).',
        'Las caras aprendidas en sesiones nuevas se guardan en NVMe correctamente. '
        'Las caras del shared/ son de versiones anteriores del sistema y no se migran.'
    ),
]

for titulo, problema, solucion in problemas:
    add_heading(titulo, 2)
    add_para('Problema:', bold=True, size=10.5, color=ROJO, space_after=2)
    add_para(problema, size=10.5, color=GRIS, space_after=6)
    add_para('Solución:', bold=True, size=10.5, color=VERDE, space_after=2)
    add_para(solucion, size=10.5, color=GRIS, space_after=10)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 9. ESTADO ACTUAL DE OPTIMIZACIONES
# ════════════════════════════════════════════════════════════════════════════
add_heading('9. Estado Actual de Optimizaciones', 1)
hr()

opts = [
    ('✅ YOLO TRT FP16',              'yolo26s.engine — ~20-21 FPS por cámara'),
    ('✅ InsightFace GPU',             'onnxruntime-gpu 1.23.0, CUDAExecutionProvider, 5 modelos'),
    ('✅ YAMNet ai-edge-litert',       'Versión 2.1.4, CPU, 521 clases de audio'),
    ('✅ Whisper CPU int8',            'Liberado GPU para YOLO e InsightFace'),
    ('✅ Audio device auto-detect',    'Webcam USB Audio, 1 canal, 16 kHz'),
    ('✅ CSI camera reconnect',        'Loop en capture_csi() con manejo de fallos'),
    ('✅ USB camera MJPEG',           'V4L2 con FOURCC MJPEG, 1280×720, 30fps'),
    ('✅ Stream 960×540',             'Calidad mejorada sin impacto en FPS de inferencia'),
    ('✅ JPEG quality 80',            'Subido de 70, mejor calidad visual'),
    ('✅ REID paralelo',               'Thread independiente por cámara, no bloquea infer_loop'),
    ('✅ FAISS búsqueda embeddings',   'IndexFlatIP(512) — búsqueda O(log n) de caras'),
    ('✅ Correlación voz+cara',        'Evento speech_face_event cuando reid detecta cara con audio'),
    ('✅ Dashboard dark theme',        'Glassmorphism, Inter font, logo OXMtech, responsive'),
    ('✅ Telemetría hardware',         '/api/tegra con GPU%, temp GPU/CPU, RAM, NVMe'),
    ('✅ Reporte PDF',                 '/api/report/pdf con fpdf2 — stats, bar charts, transcripciones'),
    ('✅ Reporte Telegram diario',     '8:00 AM CST con análisis Claude AI de últimas 24h'),
    ('✅ Chat IA en dashboard',        '/api/chat con claude-haiku-4-5 + contexto completo del sistema'),
    ('✅ MJPEG watchdog fix',          'Badge controlado por /api/health — sin bucle de reconexión'),
    ('✅ Persistencia en NVMe',        'audio_clips, metadata y face_db en /mnt/nvme/oxm-vision/'),
    ('✅ restart: unless-stopped',     'Container arranca automáticamente al encender Jetson'),
]
table_2col(opts, col_widths=(3.5, 5.0), header=['Optimización', 'Detalle'])

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 10. GPU — COMPORTAMIENTO Y TELEMETRÍA
# ════════════════════════════════════════════════════════════════════════════
add_heading('10. GPU — Comportamiento y Telemetría', 1)
hr()

add_heading('10.1 Uso de GPU', 2)
table_2col([
    ('Baseline (~39-40%)',  'YOLO TRT corriendo en dos cámaras en paralelo con locks independientes'),
    ('Spike a ~85% cada ~3s', 'InsightFace (5 modelos ONNX) activado por REID_EVERY=60 frames — dura ~150-200ms'),
    ('Comportamiento',       'Normal y seguro — el Orin Nano está diseñado para carga sostenida al 100%'),
    ('Temperatura normal',   '60-70°C en operación continua'),
    ('Umbral de alerta',     '>75°C sostenido → considerar subir REID_EVERY a 120 frames'),
], col_widths=(2.5, 6.0), header=['Condición', 'Descripción'])

doc.add_paragraph()
add_heading('10.2 Rutas sysfs de telemetría en Orin Nano', 2)
add_code('GPU load (0-1000 → %):  /sys/devices/platform/bus@0/17000000.gpu/load')
add_code('GPU freq actual:        /sys/class/devfreq/17000000.gpu/cur_freq')
add_code('GPU freq máxima:        /sys/class/devfreq/17000000.gpu/max_freq')
add_code('Temperaturas:           /sys/class/thermal/thermal_zone*/type + temp')
add_code('RAM:                    /proc/meminfo (MemTotal, MemAvailable)')
add_code('NVMe:                   shutil.disk_usage("/app/audio_clips")')

doc.add_paragraph()
add_para(
    'NOTA: La ruta /sys/devices/gpu.0/load NO existe en el Orin Nano. '
    'La ruta correcta es /sys/devices/platform/bus@0/17000000.gpu/load',
    bold=True, color=ROJO
)

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 11. PENDIENTES Y MEJORAS FUTURAS
# ════════════════════════════════════════════════════════════════════════════
add_heading('11. Pendientes y Mejoras Futuras', 1)
hr()

pendientes = [
    ('Media',  'Pose estimation / detección de caídas', 'YOLOv8-pose o MoveNet — detectar caídas por ángulo + velocidad. ~4-6h'),
    ('Media',  'Zona de intrusión configurable',         'Polígono dibujable en el dashboard — alerta si persona entra al área'),
    ('Media',  'Retención automática',                   'Borrar metadata y clips con más de 30 días automáticamente'),
    ('Media',  'Threshold adaptativo por clase',         'Ajustar confidence mínima por clase de objeto (persona vs bolsa)'),
    ('Baja',   'SQLite en vez de JSONL',                 'Queries eficientes, índices por timestamp/cam/class'),
    ('Baja',   'Galería de rostros conocidos',           'Sección en dashboard mostrando UUIDs con foto de referencia'),
    ('Baja',   'Edad/género en overlay',                 'Mostrar estimación de InsightFace genderage sobre la bbox'),
    ('Baja',   'Deduplicación CSI+USB',                  'Detectar misma persona en ambas cámaras y no contarla doble'),
    ('Baja',   'RTSP server',                            'Exponer streams para NVR/VLC (mediamtx o GStreamer RTSP)'),
    ('Baja',   'Google Docs — bitácora automática',      'Transcribir y analizar con Claude AI cada hora y escribir en un doc'),
]
table_2col(pendientes, col_widths=(1.2, 2.8, 4.5), header=['Prioridad', 'Mejora', 'Descripción'])

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 12. COMANDOS DE REFERENCIA RÁPIDA
# ════════════════════════════════════════════════════════════════════════════
add_heading('12. Referencia Rápida de Comandos', 1)
hr()

add_heading('Desde Windows (Git Bash / PuTTY)', 2)
cmds = [
    ('Ver estado del container',  'echo y | "/c/Program Files/PuTTY/plink.exe" -ssh -pw admin oxmorion@192.168.10.36 \'sudo docker ps --filter name=oxm\''),
    ('Ver logs en tiempo real',   'echo y | "/c/Program Files/PuTTY/plink.exe" -ssh -pw admin oxmorion@192.168.10.36 \'sudo docker logs oxm-vision-oxm-vision-1 --tail 30\''),
    ('Subir archivo',             'echo y | "/c/Program Files/PuTTY/pscp.exe" -pw admin "C:/ruta/archivo" oxmorion@192.168.10.36:/home/oxmorion/oxm-vision/'),
    ('Reiniciar container',       'echo y | "/c/Program Files/PuTTY/plink.exe" -ssh -pw admin oxmorion@192.168.10.36 \'sudo systemctl restart nvargus-daemon && sleep 3 && sudo docker restart oxm-vision-oxm-vision-1\''),
]
for accion, cmd in cmds:
    add_para(accion + ':', bold=True, size=10, space_after=2)
    add_code(cmd)
    doc.add_paragraph()

add_heading('Desde la Jetson (SSH)', 2)
cmds2 = [
    ('Ver FPS actual',            'sudo docker logs oxm-vision-oxm-vision-1 2>&1 | grep FPS | tail -5'),
    ('Verificar InsightFace GPU', 'sudo docker logs oxm-vision-oxm-vision-1 2>&1 | grep -i "FaceReID"'),
    ('Verificar providers CUDA',  'sudo docker exec oxm-vision-oxm-vision-1 python3 -c "import onnxruntime; print(onnxruntime.get_available_providers())"'),
    ('Ver cámaras disponibles',   'ls -la /dev/video*'),
    ('Ver uso de disco NVMe',     'df -h /mnt/nvme/'),
]
for accion, cmd in cmds2:
    add_para(accion + ':', bold=True, size=10, space_after=2)
    add_code(cmd)
    doc.add_paragraph()

# ════════════════════════════════════════════════════════════════════════════
# GUARDAR
# ════════════════════════════════════════════════════════════════════════════
out = r'C:\Users\braya\orinano\OXM_Vision_Documentacion_Tecnica.docx'
doc.save(out)
print(f'Documento guardado: {out}')
