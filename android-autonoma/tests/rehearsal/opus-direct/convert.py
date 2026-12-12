from pathlib import Path
import hashlib
from netlock import apply
def digest(path):
 with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
archive=Path('opus.zip')
if digest(archive)!='4ed7d70ed8eefb24bb16c462acf553af25bd80f897fe93cb8e8dc3ff8504cc69': raise RuntimeError('archive hash mismatch')
model=Path('native/opus.spm32k-spm32k.transformer-align.model1.npz.best-perplexity.npz')
vocab=Path('native/opus.spm32k-spm32k.vocab.yml')
if digest(model)!='5de74b014e6bd74ebda903d12dedfb80851f7cdf431b53be7b372ff4253e6a16' or digest(vocab)!='ad6b40dbfacba8bc57fb8d5076ef840e9e58c47e7e282d6115142a95c8e3e94f': raise RuntimeError('unexpected model or vocabulary')
apply()
from ctranslate2.converters import MarianConverter
for typ in ['float32','int8']:
 # Separate converter instances to avoid mutating a reused converted model.
 print('CONVERSION',typ,flush=True)
 MarianConverter(str(model),[str(vocab),str(vocab)]).convert('ct2-'+typ,quantization=typ)
 print('CONVERTED',typ,Path('ct2-'+typ+'/model.bin').stat().st_size,digest(Path('ct2-'+typ+'/model.bin')),flush=True)
