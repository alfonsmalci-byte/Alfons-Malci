"""QA only: reconstruct exact durable source first; do not generate a manual installer."""
import ast,hashlib,io,json,os,struct,sys,subprocess
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw,ImageFont

root,mf,helper=map(Path,sys.argv[1:4])
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert h(root/"luna_ocr.py")=="7c63f7e2af6a23a0012bc972200180181ce83d32e2bfa0553d98bab99dfa541a"
base=json.loads(mf.read_bytes());expected={**base["new"]["product"],**base["new"]["test_fixture"]}
actual=lambda:{p.name:h(p) for p in root.glob("*.py")}
assert len(expected)==204 and actual()==expected
assert expected["telegram_luna.py"]=="7ac37f4f895f8292afdd6d1fee00f105be47794be545d20325ca6b064caed5ca"
print("EXIF_DURABLE204_EXACT_INPUT_PASS",flush=True)
# Trace direct call sites on actual source; no private messages or transport.
tree=ast.parse((root/"telegram_luna.py").read_text())
for node in ast.walk(tree):
 if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
  hits=[]
  for c in ast.walk(node):
   if isinstance(c,ast.Call):
    name=c.func.id if isinstance(c.func,ast.Name) else c.func.attr if isinstance(c.func,ast.Attribute) else ""
    if name=="ocr_imagen" or "ocr" in name.lower():hits.append((c.lineno,name))
  if hits: print("EXIF_OCR_ROUTE_STATIC",node.name,sorted(set(hits)),flush=True)
source_lines=(root/"telegram_luna.py").read_text().splitlines()
for i in range(3189,3211):print("EXIF_ROUTE_SOURCE",i+1,source_lines[i])
assert h(root/"ocr-data"/"eng.traineddata")=="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
sys.path.insert(0,str(root))
import luna_ocr as o
binary=o.shutil.which("tesseract")
assert binary
# Distinct synthetic fixture with readable receipt text, no private bytes.
baseim=Image.new("RGB",(640,210),"white")
d=ImageDraw.Draw(baseim);font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",32)
lines=("LUNA 87","The total is 87 euros.","Keep this receipt safe.")
for i,line in enumerate(lines):d.text((24,16+63*i),line,fill="black",font=font)
norm=lambda s:" ".join(s.split())
target=norm(" ".join(lines))
def jpg(img,tag=None):
 b=io.BytesIO()
 if tag is None:img.save(b,format="JPEG",quality=95)
 else:
  tags=Image.Exif();tags[274]=tag;img.save(b,format="JPEG",exif=tags,quality=95)
 return b.getvalue()
trans={2:Image.Transpose.FLIP_LEFT_RIGHT,3:Image.Transpose.ROTATE_180,4:Image.Transpose.FLIP_TOP_BOTTOM,5:Image.Transpose.TRANSPOSE,6:Image.Transpose.ROTATE_90,7:Image.Transpose.TRANSVERSE,8:Image.Transpose.ROTATE_270}
fixtures=[jpg(baseim if i==1 else baseim.transpose(trans[i]),i) for i in range(1,9)]
original=[hashlib.sha256(x).hexdigest() for x in fixtures]
def result(data):
 try:
  out=o.ocr_imagen(data,modo="auto",idioma="eng")
  header="[Texto OCR; puede contener errores de reconocimiento]"
  assert out.startswith(header),repr(out)
  return norm(out.removeprefix(header))
 except (ValueError,RuntimeError,subprocess.SubprocessError):return None
with patch.dict(sys.modules,{"PIL":None}):
 before=[result(x) for x in fixtures]
accepted=sum(x==target for x in before)
assert accepted<8, "No reproduced gap on this exact host; do not apply."
print("EXIF_ACTUAL_ENTRY_BASELINE",accepted,8,flush=True)
# Add one helper and one narrow existing call-site. No product file outside
# this lab tree modified, no manual candidate construction.
dest=root/"luna_ocr_exif.py";assert not dest.exists()
dest.write_bytes(helper.read_bytes())
p=root/"luna_ocr.py";s=p.read_text();old="  p=Path(t)/'imagen';p.write_bytes(data)"
assert s.count(old)==1
s=s.replace(old,"  from luna_ocr_exif import normalizar\n  raster=normalizar(data,binary,comprobar_recursos=lambda:exigir_ram(512,'OCR'))\n  p=Path(t)/'imagen';p.write_bytes(raster)",1)
compile(s,str(p),"exec");p.write_text(s)
delta=actual()
assert set(delta)-set(expected)=={"luna_ocr_exif.py"}
assert set(expected)-set(delta)==set()
assert {k for k in expected if delta[k]!=expected[k]}=={"luna_ocr.py"}
print("EXIF_HELD_SOURCE_DELTA",json.dumps({k:delta[k] for k in ("luna_ocr.py","luna_ocr_exif.py")},sort_keys=True),flush=True)
# Reload actual integration after source change.
import importlib
o=importlib.reload(o)
import luna_ocr_exif as e
assert e._library(binary) is not None
print("EXIF_EXISTING_COLOCATED_DECODER_PASS",e._library(binary).name,flush=True)
with patch.dict(sys.modules,{"PIL":None}):
 after=[result(x) for x in fixtures]
assert after==[target]*8, after
assert original==[hashlib.sha256(x).hexdigest() for x in fixtures]
assert e.normalizar(fixtures[0],binary) is fixtures[0]
plain=jpg(baseim);assert e.normalizar(plain,binary) is plain
png=e.normalizar(fixtures[6],binary);assert e.normalizar(png,binary) is png
print("EXIF_ACTUAL_OCR_ENTRY_8_OF_8_WITHOUT_PIL_ORIGINALS_UNCHANGED",flush=True)

# TIFF IFD0 direct bounded orientation parser, both byte orders.
def tiff(orientation,order="<",kind=3,count=1,off=8,duplicate=False):
 tag=struct.pack(order+"HHI",274,kind,count)+struct.pack(order+"H",orientation)+b"\x00\x00"
 n=2 if duplicate else 1
 return (b"II" if order=="<" else b"MM")+struct.pack(order+"HIH",42,off,n)+tag*n+b"\x00"*4
def app(raw):
 x=b"Exif\x00\x00"+raw
 return b"\xff\xe1"+struct.pack(">H",len(x)+2)+x
def inject(*items):return plain[:2]+b"".join(items)+plain[2:]
for order in ("<",">"):
 for i in range(1,9): assert e._tiff_orientation(tiff(i,order))==i
# No orientation inference for PNG/non-JPEG or exact orientation 1.
assert e._plan(plain) is None and e._plan(fixtures[0]) is None
print("EXIF_TIFF_16_BOTH_ENDIAN_AND_NO_TAG_CONTROL_PASS",flush=True)
negatives=[
 inject(app(tiff(0))),inject(app(tiff(9))),inject(app(tiff(2,duplicate=True))),
 inject(app(tiff(2,kind=4))),inject(app(tiff(2,count=2))),inject(app(tiff(2,off=0xffffff))),
 inject(app(tiff(2)[:-1])),inject(app(tiff(2)),app(tiff(3))),
 plain[:2]+b"\xff\xe1\x00\x01"+plain[2:],fixtures[1][:-1],
 fixtures[1]+b"more bytes",inject(*([b"\xff\xe2\xff\xff"+b"a"*65533]*5),app(tiff(2))),
 jpg(Image.new("L",(1025,1025),"white"),2),
]
for x in negatives:
 with patch.object(e.subprocess,"run",side_effect=AssertionError("premature child start")) as called:
  try:e.normalizar(x,binary)
  except ValueError as ex:assert str(ex)==e.ERR
  else:raise AssertionError("invalid JPEG with untrusted EXIF accepted")
  assert called.call_count==0
print("EXIF_13_MALFORMED_LIMIT_CASES_ZERO_CHILD_PASS",flush=True)
for mod in ("missing","timeout","bad_png"):
 if mod=="missing":
  context=patch.object(e,"_library",return_value=None)
 elif mod=="timeout":
  context=patch.object(e.subprocess,"run",side_effect=subprocess.TimeoutExpired("qa",4))
 else:
  context=patch.object(e.subprocess,"run",return_value=subprocess.CompletedProcess([],0,b"not png"))
 with context:
  try:e.normalizar(fixtures[1],binary)
  except ValueError as ex:assert str(ex)==e.ERR
  else:raise AssertionError("invalid normalizer result")
print("EXIF_CHILD_FAILURES_GENERIC_NO_FALLBACK_MISREAD_PASS",flush=True)
assert actual()==delta
print("EXIF_HELD_SOURCE_ONLY_NO_MANUAL_NO_RELEASE_NO_REAL_TELEGRAM",flush=True)
