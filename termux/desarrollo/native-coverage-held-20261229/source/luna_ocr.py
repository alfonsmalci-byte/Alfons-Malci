"""OCR local con límites; no envía documentos a terceros."""
import hashlib,io,os,re,shutil,stat,subprocess,tempfile,time
from luna_recursos import exigir_ram
_CACHE_IDIOMAS={}
def _entorno_ocr():return dict(os.environ,OMP_THREAD_LIMIT="1",OMP_NUM_THREADS="1")
from pathlib import Path
MAX_BYTES=12*1024*1024

IDIOMAS=('spa','sqi','ita','eng')

# Optional official tessdata_fast 4.1.0 asset, provisioned separately by the
# verified updater. Never download or modify system models in an OCR request.
_FAST_ENG_SIZE=4113088
_FAST_ENG_SHA256='7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'
_FAST_ENG_PATH=Path(__file__).resolve().parent/'ocr-data'/'eng.traineddata'

def _fast_eng_args(tempdir):
 # Use a private verified snapshot, not an unverified mutable model path.
 # Missing, damaged or unsupported data keeps the original OCR route.
 src=_FAST_ENG_PATH
 try:
  if src.parent.is_symlink():return []
  fd=os.open(src,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   info=os.fstat(f.fileno())
   if not stat.S_ISREG(info.st_mode) or info.st_size!=_FAST_ENG_SIZE:return []
   model=f.read(_FAST_ENG_SIZE+1)
  if len(model)!=_FAST_ENG_SIZE or hashlib.sha256(model).hexdigest()!=_FAST_ENG_SHA256:return []
  dst=Path(tempdir)/'tessdata-fast'
  dst.mkdir(mode=0o700)
  (dst/'eng.traineddata').write_bytes(model)
 except (OSError,AttributeError):return []
 return ['--tessdata-dir',str(dst),'--oem','1']

def _imagen_uniforme(data):
 """Establish only exact uniform raster; unknown formats stay on OCR route.
 The bounded binary PNM path needs no dependency. Pillow is already
 optional for local vision and is never installed or required here.
 No resize, OCR text heuristic, or inference about nonuniform images.
 """
 max_pixels=1024*1024
 if type(data) is not bytes:return False
 # Only unambiguous 8-bit P5/P6, one separator and exact decoded length.
 # Unsupported headers/comments/bit depths fall through to the decoder.
 h=re.match(rb"P([56])[ \t\r\n]+([1-9][0-9]{0,6})[ \t\r\n]+([1-9][0-9]{0,6})[ \t\r\n]+255(?:\r\n|[ \t\r\n])",data[:256])
 if h:
  n=int(h.group(2))*int(h.group(3))
  channels=1 if h.group(1)==b"5" else 3
  if 0<n<=max_pixels and len(data)-h.end()==n*channels:
   pixels=data[h.end():]
   return pixels==pixels[:channels]*n
 try:
  from PIL import Image
 except ImportError:return False
 try:
  with Image.open(io.BytesIO(data),formats=["JPEG","PNG","WEBP","PPM"]) as img:
   if getattr(img,"n_frames",1)!=1 or not 0<img.width*img.height<=max_pixels or img.mode not in ("1","L","P","RGB","RGBA","LA","CMYK"):
    return False
   extrema=img.getextrema()
   if not extrema:return False
   return all(lo==hi for lo,hi in extrema) if isinstance(extrema[0],tuple) else extrema[0]==extrema[1]
 except (OSError,ValueError,SyntaxError,Image.DecompressionBombError):
  return False

def ocr_imagen(data, *, modo='auto', idioma=None):
 modos={'auto':('3','11'),'linea':('7',),'bloque':('6',)}
 if modo not in modos:raise ValueError('Modo OCR inválido.')
 if idioma is not None and idioma not in IDIOMAS:raise ValueError('Idioma OCR inválido.')
 if len(data)>MAX_BYTES:raise ValueError('Imagen demasiado grande para OCR (máximo 12 MB).')
 binary=shutil.which('tesseract')
 if not binary:raise ValueError('Falta tesseract para OCR. Ejecuta el instalador actualizado.')
 exigir_ram(512,'OCR')
 cache=_CACHE_IDIOMAS.get(binary)
 if cache and time.monotonic()-cache[0]<600:disponibles=cache[1]
 else:
  langs=subprocess.run([binary,'--list-langs'],capture_output=True,text=True,timeout=10,env=_entorno_ocr())
  if langs.returncode:raise ValueError('No se pudo consultar los idiomas de Tesseract.')
  available={x.strip() for x in langs.stdout.splitlines()};disponibles=tuple(x for x in IDIOMAS if x in available)
  if disponibles:_CACHE_IDIOMAS[binary]=(time.monotonic(),disponibles)
 if idioma is not None and idioma not in disponibles:raise ValueError('Idioma OCR no instalado: '+idioma)
 chosen=idioma or '+'.join(disponibles)
 if not chosen:raise ValueError('No hay idiomas OCR compatibles instalados.')
 if _imagen_uniforme(data):raise ValueError('OCR no encontró texto legible en una imagen uniforme.')
 with tempfile.TemporaryDirectory(prefix='luna-ocr-') as t:
  p=Path(t)/'imagen';p.write_bytes(data)
  extra=_fast_eng_args(t) if chosen=='eng' else []
  limite=time.monotonic()+40
  for psm in modos[modo]:
   exigir_ram(512,'OCR')
   restante=limite-time.monotonic()
   if restante<=0:break
   r=subprocess.run([binary,str(p),'stdout','-l',chosen,'--psm',psm]+extra,capture_output=True,text=True,timeout=restante,env=_entorno_ocr())
   if r.returncode:raise ValueError('Tesseract no pudo leer la imagen; formato o imagen no válidos.')
   text=r.stdout.strip()
   if text:
    return '[Texto OCR; puede contener errores de reconocimiento]\n'+text[:24000]
  raise ValueError('OCR no encontró texto legible. Prueba una imagen más nítida.')

def ocr_pdf_pagina(data,numero):
 if len(data)>MAX_BYTES:raise ValueError('PDF demasiado grande para OCR.')
 binary=shutil.which('pdftoppm')
 if not binary:raise ValueError('Falta poppler (pdftoppm) para OCR de PDF.')
 exigir_ram(768,'OCR de PDF')
 with tempfile.TemporaryDirectory(prefix='luna-pdf-ocr-') as t:
  pdf=Path(t)/'documento.pdf';pdf.write_bytes(data);out=Path(t)/'pagina'
  r=subprocess.run([binary,'-f',str(numero),'-l',str(numero),'-singlefile','-scale-to','2200','-png',str(pdf),str(out)],capture_output=True,timeout=30)
  image=out.with_suffix('.png')
  if r.returncode or not image.is_file():raise ValueError('No pude convertir la página del PDF para OCR.')
  return ocr_imagen(image.read_bytes())
