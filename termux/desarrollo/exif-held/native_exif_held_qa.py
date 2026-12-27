"""Native Termux x86_64 isolated OCR EXIF gate; no product install or real Telegram."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from unittest.mock import patch
stage=Path(sys.argv[1]);root=stage/"source";fixtures=stage/"fixtures"
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((stage/"held-map.json").read_bytes());expected={**m["new"]["product"],**m["new"]["test_fixture"]}
actual=lambda:{p.name:h(p) for p in root.glob("*.py")}
assert len(expected)==205 and actual()==expected and os.getuid()>=10000
assert h(root/"ocr-data"/"eng.traineddata")=="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
fi=json.loads((fixtures/"fixture.json").read_bytes())
original={k:h(fixtures/k) for k in fi["sha256"]};assert original==fi["sha256"]
sys.path.insert(0,str(root))
os.environ["TESSDATA_PREFIX"]=str(root/"ocr-data")
import luna_ocr as o
import luna_ocr_exif as e
binary=o.shutil.which("tesseract");assert binary
lib=e._library(binary);assert lib is not None
p=Path(os.environ["PREFIX"]).resolve();assert lib.parent==p/"lib" and Path(binary).resolve().parent==p/"bin"
print("EXIF_NATIVE_ACTUAL_UID_AND_PRIVATE_DECODER_PASS",os.getuid(),sys.version_info[:3],lib.name,flush=True)
results=[]
with patch.dict(sys.modules,{"PIL":None}):
 for i in range(1,9):
  data=(fixtures/(str(i)+".jpg")).read_bytes()
  # Distinguish resource/decoder child failure from OCR misrecognition.
  try:
   raster=e.normalizar(data,binary,comprobar_recursos=lambda:o.exigir_ram(512,"OCR"))
  except ValueError:
   print("EXIF_NATIVE_NORMALIZER_FAILED_GENERIC",i,flush=True);raise
  assert raster is data if i==1 else raster.startswith(b"\x89PNG\r\n\x1a\n")
  out=o.ocr_imagen(data,modo="auto",idioma="eng")
  header="[Texto OCR; puede contener errores de reconocimiento]"
  assert out.startswith(header)
  answer=" ".join(out.removeprefix(header).split())
  assert answer==fi["target"],answer
  results.append(i)
  print("EXIF_NATIVE_ACTUAL_OCR_ROW_PASS",i,flush=True)
assert results==list(range(1,9)) and original=={k:h(fixtures/k) for k in fi["sha256"]} and actual()==expected
print("EXIF_NATIVE_TERMUX_8_OF_8_ORIGINALS_AND_205_SOURCES_UNCHANGED",flush=True)
