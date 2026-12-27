"""Verify frozen official public metadata and 22 architecture-specific pins.
No network, package extraction, installation, or runtime execution."""
import gzip, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
src=Path(sys.argv[1]).resolve()
def sha(b):return hashlib.sha256(b).hexdigest()
met=json.loads((src/'snapshot-HELD.json').read_text())
assert met['source_map_commit']=='09673dde5410120ece767b14f7a3f8f4716c0b7e'
assert met['gpg_validsig']=='CC72CF8BA7DBFA0182877D045A897D96E57CF20C'
key=(src/'key.gpg').read_bytes()
inrelease=(src/'InRelease').read_bytes()
assert sha(key)=='21c385d5a30107453bd60582d64e2f6e5f5ce11e340ac05e57f943f9c0235420'==met['key_sha256']
assert sha(inrelease)=='f711228f86d5c842097b9b0ae0a8b5253140ed902125a03a3fb03c7104a30251'==met['inrelease_sha256']
parts=met['index_parts']; assert len(parts)==9
b=b''
for i,part in enumerate(parts):
 assert part['name']==f'Packages.gz.part-{i:02d}'
 x=(src/part['name']).read_bytes()
 assert len(x)==part['bytes'] and sha(x)==part['sha256']
 b+=x
assert len(b)==743785==met['index_bytes']
assert sha(b)=='df6bbc67b337e7269a1841b55e36afe51b262b8cff683a4799e79dcf7dbaddc7'==met['index_sha256']
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td); kr=tmp/'key.gpg'; kr.write_bytes(key); rel=tmp/'InRelease'; rel.write_bytes(inrelease)
 proc=subprocess.run(['gpg','--batch','--homedir',td,'--no-default-keyring','--keyring',str(kr),'--status-fd','2','--decrypt',str(rel)],capture_output=True,check=True)
 assert sha(proc.stdout)==met['release_sha256']
 fpr=met['gpg_validsig']; lines=proc.stderr.decode().splitlines(); assert sum(l.startswith('[GNUPG:] VALIDSIG '+fpr+' ') and l.split()[-1]==fpr for l in lines)==1
 rt=proc.stdout.decode();assert 'Suite: stable\n' in rt
 hashes=rt.split('\nSHA256:\n',1)[1].split('\nSHA512:',1)[0]
 assert any(x.split()==[met['index_sha256'],str(len(b)),'main/binary-aarch64/Packages.gz'] for x in hashes.splitlines())
data=gzip.decompress(b); assert len(data)<30_000_000
rows={}
for st in data.decode().split('\n\n'):
 f={}
 for line in st.splitlines():
  if line.startswith(' ') or ': ' not in line:continue
  k,v=line.split(': ',1);assert k not in f;f[k]=v
 if 'Package' in f:rows.setdefault(f['Package'],[]).append(f)
pbytes=(src/'arm-pins.json').read_bytes()
assert sha(pbytes)==met['files']['arm-pins.json']
pins=json.loads(pbytes)
assert len(pins)==22 and sum(int(v['Size']) for v in pins.values())==14756904
for name,pin in pins.items():
 assert name==pin['Package']
 assert set(pin)=={'Package','Version','Architecture','Filename','Size','SHA256'}
 assert pin['Architecture'] in ('aarch64','all')
 assert sum(all(x.get(k)==v for k,v in pin.items()) for x in rows.get(name,[]))==1
print('FROZEN_ARM64_OFFICIAL_SIGNED_METADATA_PINS_22_PASS')
