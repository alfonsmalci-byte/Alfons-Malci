"""Build only data, no production or QA executable entrypoint. Private held ZIP."""
import os,stat,sys,zipfile,hashlib,json
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from verify_envelope import *
assert len(sys.argv)==3,'Usage: build.py EXACT_COMPOSITION_DIR NEW_PRIVATE_OUTPUT_DIR'
cur=Path(sys.argv[1]).resolve(strict=True);out=Path(sys.argv[2]).resolve(strict=True)
assert out.is_dir() and out.stat().st_uid==os.getuid() and stat.S_IMODE(out.stat().st_mode)==0o700
names={'metadata/source-map.json':'source-map.json','metadata/package-map.json':'map.json','metadata/delta.literal':'delta.literal','metadata/role-ledger.json':'role-ledger.json','metadata/composition-receipt.json':'composition-receipt.json'}
items={n:(cur/f).read_bytes() for n,f in names.items()}
assert {n:sha(b) for n,b in items.items()}==PINS
source=parsed(items['metadata/source-map.json']);role=parsed(items['metadata/role-ledger.json'])['roles']
stage=cur/'fixture-stage';assert {q.name for q in stage.iterdir()}==set(source)
for n in sorted(source):
 q=stage/n
 assert q.is_file() and not q.is_symlink() and q.stat().st_nlink==1
 b=q.read_bytes();assert sha(b)==source[n]==role[n]['sha256']
 key={'operational-or-support':'runtime','verification-only':'verification'}[role[n]['role']]+'/'+n
 items[key]=b
manifest={'schema':'luna-source-envelope-HELD-v1','held':True,'signed':False,'installable':False,'source_map':SOURCE,'package_map':PACKAGE,'delta':DELTA,'role_ledger':LEDGER,'composition':COMPOSITION,'qa':{'commit':'3afe8f50078380f71132c78f5e224a6547ca415e','run':53043681695,'jobs':[164249005815,164249006166]},'pending':GATES,'members':{n:{'size':len(b),'sha256':sha(b)} for n,b in items.items()}}
items[META]=canon(manifest)
def create(p):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 with os.fdopen(fd,'wb') as f:
  with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
   for n,b in sorted(items.items()):
    i=zipfile.ZipInfo(n,DATE);i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16;i.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
  f.flush();os.fsync(f.fileno())
a=out/'Luna-f334-Fuentes-HELD-NO-INSTALAR.zip';b=out/'repro-source.zip'
create(a);create(b)
assert a.read_bytes()==b.read_bytes()
result=verify(a);assert verify(b,result['archive_sha256'])==result
print(json.dumps(result,sort_keys=True),flush=True)
(out/'envelope-receipt.json').write_bytes(canon(result))
