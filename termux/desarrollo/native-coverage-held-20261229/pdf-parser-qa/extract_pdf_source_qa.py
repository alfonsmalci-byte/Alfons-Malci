"""Extract exact public upstream source for HELD parser QA; no install or build hooks."""
import hashlib,json,tarfile,sys
from pathlib import Path,PurePosixPath
src,dest=map(Path,sys.argv[1:]);prefix='pypdf-6493d403ae9dd12acd2b45b794346c5f29123aa0';h=lambda b:hashlib.sha256(b).hexdigest()
assert src.stat().st_size==10451084 and h(src.read_bytes())=='3c70a72a3c7c932671ad1fbdc702b100cf08394e403ae48bbf5dfa10577faba1'
dest.mkdir(mode=0o700,exist_ok=False);m={};seen=set()
with tarfile.open(src) as z:
 for x in z:
  assert x.name.split('/')[0]==prefix
  if not (x.name.startswith(prefix+'/pypdf/') or x.name==prefix+'/LICENSE'):continue
  rel=x.name[len(prefix)+1:];parts=PurePosixPath(rel).parts
  assert rel and len(rel)<=255 and all(a not in ('','.','..') for a in parts) and x.size<=600000 and rel not in seen;seen.add(rel)
  if x.isdir():continue
  assert x.isfile() and rel not in m and (rel=='LICENSE' or rel.endswith(('.py','.typed')))
  b=z.extractfile(x).read();assert len(b)==x.size;target=dest/rel;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with target.open('xb') as f:f.write(b)
  target.chmod(0o600);m[rel]=h(b)
assert len(m)==62
raw=json.dumps(m,sort_keys=True,separators=(',',':')).encode();assert h(raw)=='9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1';(dest/'manifest.json').write_bytes(raw);(dest/'manifest.json').chmod(0o600)
print('PUBLIC_PATCHED_PDF_SOURCE_EXACT_62_FILES_HELD',flush=True)
