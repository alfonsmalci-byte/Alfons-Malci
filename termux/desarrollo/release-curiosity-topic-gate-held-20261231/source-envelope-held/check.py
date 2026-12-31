"""Actual offline archive and negative-control acceptance, no installed writes."""
from pathlib import Path
import os,sys,stat,zipfile,tempfile,hashlib,warnings,struct
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from verify_envelope import *
assert len(sys.argv)==4,'Usage: check.py HELD_ZIP EXACT_COMPOSITION_DIR CANONICAL_112_DIR'
archive=Path(sys.argv[1]).absolute();cur=Path(sys.argv[2]).resolve(strict=True);orig=Path(sys.argv[3]).resolve(strict=True)
pin='2d358d45c660be23da80c9eecf9c8d547c012d0bc88b572ad434fe28d695e383'
receipt=verify(archive,pin);sources=verify(archive,pin,return_sources=True)
assert receipt==parsed((archive.parent/'envelope-receipt.json').read_bytes()) and len(sources)==206
with zipfile.ZipFile(archive) as z:base={n:z.read(n) for n in z.namelist()}
# Independently reconstruct from the actual canonical 112 files and exact
# authenticated data-only stage algorithm, never import executed product.
adapter=cur/'retarget/adaptive_managed_stage_qa.py'
expected='bd7813433edffae6152599bdd82cd53f23346117455f3dd37640e24f3dce4808'
assert sha(adapter.read_bytes())==expected
sys.path.insert(0,str(adapter.parent))
import adaptive_managed_stage_qa as a
old,new,identity,delta=a.maps_and_delta(base['metadata/package-map.json'],base['metadata/delta.literal'])
raw={p.name:p.read_bytes() for p in orig.glob('*.py')}
assert len(raw)==112 and a.apply_delta_canonical(raw,old,new,identity,delta)==sources
print('EXACT_SOURCE_ENVELOPE_REASSEMBLY_FROM_112_CANONICAL_PASS',len(sources),flush=True)
cases={}
def make(path,items,mode_override=None,extra_override=None):
 with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
  for n,b in sorted(items,key=lambda q:q[0]):
   i=zipfile.ZipInfo(n,DATE);i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16;i.compress_type=zipfile.ZIP_DEFLATED
   if mode_override is not None and n==mode_override[0]:i.external_attr=mode_override[1]<<16
   if extra_override==n:i.extra=struct.pack('<HH',0xcafe,0)
   with warnings.catch_warnings():
    warnings.simplefilter('ignore',UserWarning);z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 path.chmod(0o600)
def changed(n,b):
 out=dict(base);out[n]=b;return list(out.items())
runtime='runtime/luna_curiosidad.py';ver='verification/test_luna_curiosidad_820.py'
mani=parsed(base[META]);altered=dict(mani,held=False,signed=True,installable=True)
cases['payload_byte']=lambda p:make(p,changed(runtime,base[runtime]+b' '))
cases['ledger_byte']=lambda p:make(p,changed('metadata/role-ledger.json',base['metadata/role-ledger.json']+b' '))
cases['manifest_release_bypass']=lambda p:make(p,changed(META,canon(altered)))
cases['manifest_qa_bypass']=lambda p:make(p,changed(META,canon(dict(mani,qa={'run':1}))))
cases['role_swap']=lambda p:make(p,[(('verification/'+n.split('/',1)[1]) if n==runtime else ('runtime/'+n.split('/',1)[1]) if n==ver else n,b) for n,b in base.items()])
cases['unexpected_member']=lambda p:make(p,list(base.items())+[('runtime/not_approved.py',b'pass\n')])
cases['missing_member']=lambda p:make(p,[(n,b) for n,b in base.items() if n!=runtime])
cases['traversal']=lambda p:make(p,[('../outside.py' if n==runtime else n,b) for n,b in base.items()])
cases['duplicate_filename']=lambda p:make(p,[(runtime if n==ver else n,b) for n,b in base.items()])
cases['member_symlink']=lambda p:make(p,list(base.items()),mode_override=(runtime,stat.S_IFLNK|0o777))
cases['member_executable']=lambda p:make(p,list(base.items()),mode_override=(runtime,stat.S_IFREG|0o700))
cases['local_extra']=lambda p:make(p,list(base.items()),extra_override=runtime)
def write(p,b):p.write_bytes(b);p.chmod(0o600)
raw_archive=archive.read_bytes()
cases['trailing_bytes']=lambda p:write(p,raw_archive+b'EXTRA')
cases['prepended_bytes']=lambda p:write(p,b'EXTRA'+raw_archive)
cases['broken_local_header']=lambda p:write(p,b'BAD!'+raw_archive[4:])
cases['archive_symlink']=lambda p:p.symlink_to(archive)
def hardlink_copy(p):
 original=p.with_name('synthetic-hardlink-source.zip');write(original,raw_archive);os.link(original,p)
cases['archive_hardlink']=hardlink_copy
with tempfile.TemporaryDirectory(prefix='luna-source-envelope-check-',dir=archive.parent) as d:
 d=Path(d)
 for label,create in cases.items():
  p=d/(label+'.zip');create(p)
  try:verify(p)
  except (Held,OSError) as exc:print('NEGATIVE_HELD',label,type(exc).__name__,str(exc)[:70],flush=True)
  else:raise AssertionError(label+' accepted')
 try:verify(archive,'0'*64)
 except Held:print('NEGATIVE_HELD', 'wrong independent SHA',flush=True)
 else:raise AssertionError('wrong SHA accepted')
 # Ensure original unchanged after synthetic copies/negative controls.
 assert verify(archive,pin)==receipt
print('SOURCE_ONLY_ENVELOPE_PASS',len(cases)+1,'NEGATIVES',flush=True)
