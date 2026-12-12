"""Stage pinned public artifacts only; not an app installer."""
from pathlib import Path
import hashlib, shutil, urllib.request, zipfile
expected='4ed7d70ed8eefb24bb16c462acf553af25bd80f897fe93cb8e8dc3ff8504cc69'
archive=Path('opus.zip')
source='https://object.pouta.csc.fi/OPUS-MT-models/sq-es/opus-2020-01-16.zip'
if not archive.exists():
 with urllib.request.urlopen(source,timeout=60) as response,archive.open('xb') as f:
  if response.geturl()!=source: raise RuntimeError('Unexpected URL')
  remaining=360_000_000
  while data:=response.read(1_048_576):
   remaining-=len(data)
   if remaining<0: raise RuntimeError('Archive exceeds budget')
   f.write(data)
with archive.open('rb') as f:
 if hashlib.file_digest(f,'sha256').hexdigest()!=expected: raise RuntimeError('Archive SHA mismatch')
directory=Path('native')
directory.mkdir()
assets={
 'opus.spm32k-spm32k.transformer-align.model1.npz.best-perplexity.npz':299963305,
 'opus.spm32k-spm32k.vocab.yml':1051918,'source.spm':825402,'target.spm':830044,
 'LICENSE':18652,'decoder.yml':265,'README.md':606,
}
with zipfile.ZipFile(archive) as z:
 for name,size in assets.items():
  f=z.getinfo(name)
  if f.file_size!=size: raise RuntimeError('Asset size mismatch')
  with z.open(f) as stream,(directory/name).open('xb') as out: shutil.copyfileobj(stream,out)
