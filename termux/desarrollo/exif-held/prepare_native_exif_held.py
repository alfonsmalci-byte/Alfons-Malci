"""Stage exact host-verified OCR-only source and synthetic fixtures, no manual."""
import hashlib,io,json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root,base,held,helper,fixtures=map(Path,sys.argv[1:6])
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
actual=lambda:{p.name:h(p) for p in root.glob("*.py")}
b=json.loads(base.read_bytes());m=json.loads(held.read_bytes())
expected={**b["new"]["product"],**b["new"]["test_fixture"]}
target={**m["new"]["product"],**m["new"]["test_fixture"]}
assert len(expected)==204 and actual()==expected and len(target)==205
assert b["old"]==m["old"] and b["public_assets"]==m["public_assets"]
assert set(target)-set(expected)=={"luna_ocr_exif.py"} and {k for k in expected if target[k]!=expected[k]}=={"luna_ocr.py"}
assert h(helper)==target["luna_ocr_exif.py"]
(root/"luna_ocr_exif.py").write_bytes(helper.read_bytes())
p=root/"luna_ocr.py";s=p.read_text();old="  p=Path(t)/'imagen';p.write_bytes(data)"
assert s.count(old)==1
s=s.replace(old,"  from luna_ocr_exif import normalizar\n  raster=normalizar(data,binary,comprobar_recursos=lambda:exigir_ram(512,'OCR'))\n  p=Path(t)/'imagen';p.write_bytes(raster)",1)
compile(s,str(p),"exec");p.write_text(s)
assert actual()==target
assert h(root/"ocr-data"/"eng.traineddata")=="7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
print("EXIF_NATIVE_STAGE_EXACT_HOST205_PASS_NO_MANUAL",flush=True)
baseim=Image.new("RGB",(640,210),"white")
d=ImageDraw.Draw(baseim);font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",32)
lines=("LUNA 87","The total is 87 euros.","Keep this receipt safe.")
for i,line in enumerate(lines):d.text((24,16+63*i),line,fill="black",font=font)
trans={2:Image.Transpose.FLIP_LEFT_RIGHT,3:Image.Transpose.ROTATE_180,4:Image.Transpose.FLIP_TOP_BOTTOM,5:Image.Transpose.TRANSPOSE,6:Image.Transpose.ROTATE_90,7:Image.Transpose.TRANSVERSE,8:Image.Transpose.ROTATE_270}
fixtures.mkdir(mode=0o700)
pins={}
for i in range(1,9):
 tags=Image.Exif();tags[274]=i
 im=baseim if i==1 else baseim.transpose(trans[i]);p=fixtures/(str(i)+".jpg");im.save(p,format="JPEG",exif=tags,quality=95)
 pins[p.name]=h(p)
(fixtures/"fixture.json").write_text(json.dumps({"sha256":pins,"target":" ".join(lines)},sort_keys=True))
