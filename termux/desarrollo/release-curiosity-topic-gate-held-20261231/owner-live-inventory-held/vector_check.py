"""Actual local fixture reproduces the owner's previously reported LF labels.
No Redmi access or user source; caller supplies exact public catalogs/archives.
Args: helper directory, owner custody helper directory, public old43 dir,
three public extra files dir, public old42 archive.
"""
import json,sys,hashlib,tempfile,os,tarfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
helpers,custody,oldpath,extraspath,old42=map(lambda s:Path(s).resolve(),sys.argv[1:]);sys.path[:0]=[str(Path(__file__).parent.resolve()),str(custody),str(helpers)]
import owner_live_inventory_held as i
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_stage_qa as a
import adaptive_actual_descriptor_qa as d
old,new,_,_=a.maps_and_delta((helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes())
vector={'gestor_keys_luna.py':1,'inventario_luna.py':1,'luna_master_system.py':2,'nube_luna.py':1,'viajes_luna.py':1}
expected={'gestor_keys_luna.py':'e38096c38341926faedca80009be78510453153018a495eeade253d3f1d4939c','inventario_luna.py':'db2b1fccfc07f21d45c11efd296da36a3103044520036350a0fec02315371456','luna_master_system.py':'a5fc8646b4282f98301396a3cf8d6309c0bcced18ae597350fd70d8dc13f785a','nube_luna.py':'8363407191a8cf8d6633894a03924266829f3e51daf31221eba6e03b0a14de4f','viajes_luna.py':'8945d440f6c6414cd10cba84383aebaafa67ab9748e4728c272c33124303c22a'}
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-owner-vector-held-') as name:
 root=Path(name);active=root/g.SEALS[0];prev=root/g.SEALS[1];known={};opq={};nested={}
 for n,h in old.items():
  b=(oldpath/n).read_bytes();assert sha(b)==h
  if n in vector:b=b.rstrip(b'\n')+b'\n'*vector[n];assert sha(b)==expected[n] and sha(b) in d.VARIANTS[n]
  put(root/n,b);put(active/n,b);known[n]=sha(b)
 for n in ('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh'):
  b=(extraspath/n).read_bytes();assert sha(b) in d.EXTRAS[n] and len(b)-len(b.rstrip(b'\n'))==1
  put(root/n,b);put(active/n,b);known[n]=sha(b)
 for n in [f'opaque_extra_{j}.py' for j in range(7)]+['opaque_legacy.sh']:
  b=b'SYNTHETIC UNKNOWN NOT OPENED';put(root/n,b);put(active/n,b);opq[n]=sha(b)
 for j in range(73):
  n=f'legacy_archive/part_{j%4}/opaque_nested_{j}.txt';b=b'SYNTHETIC NESTED NOT OPENED';put(active/n,b);nested[n]=sha(b)
 def seal(path,version,files):
  put(path/'manifest.json',g.json_bytes({'version':version,'creado':'synthetic owner vector','files':files}))
 claims={**known,**opq,**nested};assert len(claims)==196 and len(known)==115
 seal(active,'8.0.43',claims)
 assert sha(old42.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124';prior={}
 with tarfile.open(old42) as ar:
  for e in ar.getmembers():
   assert e.isfile() and '/' not in e.name;b=ar.extractfile(e).read();put(prev/e.name,b);prior[e.name]=sha(b)
 assert len(prior)==109
 for j in range(9):
  n=f'legacy_archive/opaque_previous_{j}.md';b=b'SYNTHETIC PREV NOT OPENED';put(prev/n,b);prior[n]=sha(b)
 seal(prev,'8.0.42',prior)
 # Private data are never opened by classifier either.
 put(root/'.env',b'SYNTHETIC_PRIVATE_KEY');put(root/'memoria_telegram.json',b'SYNTHETIC_PRIVATE_HISTORY')
 state={'trap':True,'deny':set()}
 def audit(event,args):
  if state['trap'] and event=='open' and isinstance(args[0],(str,bytes)):
   n=os.path.basename(os.fsdecode(args[0]))
   assert not (n.startswith('opaque_') or n in ('.env','memoria_telegram.json') or n in state['deny']),'opaque/private source open'
 sys.addaudithook(audit)
 report=i.capture(root,old,new,lambda:True);counts=i.counts(report,old)
 assert counts=={'managed_known':112,'public_extras_known':3,'top_opaque_metadata_only':8,'active_manifest_entries':196,'active_opaque_metadata_only':81,'previous_manifest_entries':118,'opaque_bytes_verified':False,'installation_authorized':False}
 assert all(report['known_live'][n]==h for n,h in expected.items())
 print('OWNER_REPORTED_FIVE_EXACT_PUBLIC_LF_VECTOR_112_3_8_196_NO_OPAQUE_OPEN_PASS')
 # Unknown changed claimed hash of managed path refused before any bytes.
 state['trap']=False;bad=dict(claims);bad['luna_master_system.py']='0'*64;seal(active,'8.0.43',bad);state['trap']=True;state['deny']={'luna_master_system.py'}
 try:i.capture(root,old,new,lambda:True)
 except (ValueError,RuntimeError):pass
 else:raise AssertionError('unsupported claimed source admitted')
 state['trap']=False;state['deny']=set();seal(active,'8.0.43',claims)
 p=root/'inventario_luna.py';raw=p.read_bytes();p.write_bytes(bytes([raw[0]^1])+raw[1:]);state['trap']=True
 try:i.capture(root,old,new,lambda:True)
 except (ValueError,RuntimeError):pass
 else:raise AssertionError('wrong known bytes admitted')
 state['trap']=False;p.write_bytes(raw)
 coll=next(iter(sorted(set(new)-set(old))));put(root/coll,b'SYNTHETIC UNKNOWN COLLISION');state['trap']=True;state['deny']={coll}
 try:i.capture(root,old,new,lambda:True)
 except (ValueError,RuntimeError):pass
 else:raise AssertionError('new managed collision admitted')
 state['trap']=False;(root/coll).unlink();state['deny']=set()
 assert i.counts(i.capture(root,old,new,lambda:True),old)==counts
 print('OWNER_INVENTORY_UNSUPPORTED_MANIFEST_KNOWN_TAMPER_AND_COLLISION_HELD_PASS')
