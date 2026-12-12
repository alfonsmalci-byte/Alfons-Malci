"""Public Mozilla artifacts only; copy into an empty working directory."""
import gzip, hashlib, io, json, pathlib, re, urllib.request
ROOT=pathlib.Path('.')
def check_download(url, limit, exact=None):
    if not url.startswith(('https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/models/',
                           'https://firefox-settings-attachments.cdn.mozilla.net/main-workspace/translations-wasm/',
                           'https://raw.githubusercontent.com/mozilla-firefox/firefox/2c8de06acae0a9edcbd1e0e49f951a0cbfe427a2/')):
        raise RuntimeError('Unexpected public artifact host/path')
    with urllib.request.urlopen(url,timeout=60) as response:
        if response.geturl()!=url: raise RuntimeError('Unexpected redirect')
        data=response.read(limit+1)
    if len(data)>limit or (exact is not None and len(data)!=exact): raise RuntimeError('Download size mismatch')
    return data
def write_verified(path,data,expected):
    if hashlib.sha256(data).hexdigest()!=expected: raise RuntimeError(f"Digest mismatch: {path}")
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data)
for name,url,size,sha in [
    ('engine.wasm',
     'https://firefox-settings-attachments.cdn.mozilla.net/main-workspace/translations-wasm/05082c31-aee8-4249-9e01-c1865afd7520.wasm',
     4960506,'a3a89d9ad0a4ed8f27bf3e403701b23f5709816f6376438503f2fa5b0182c2dc'),
    ('glue3.js',
     'https://raw.githubusercontent.com/mozilla-firefox/firefox/2c8de06acae0a9edcbd1e0e49f951a0cbfe427a2/toolkit/components/translations/bergamot-translator/bergamot-translator.js',
     120000,'972fa0450146fe06f4006a2ba56e8c4834403e27873cfe47fb3ba85aa7b9b082')]:
    write_verified(ROOT/name,check_download(url,size),sha)
lock=json.loads((ROOT/'assets-lock.json').read_text())
for pair,kind,wire,size,sha,url in lock['files']:
    if pair not in {'es-en','en-es','sq-en','en-sq'} or kind not in {'model','vocab','lexicalShortlist'}:
        raise RuntimeError('Invalid pair/asset type')
    if not re.fullmatch('[a-f0-9]{64}',sha) or not 1<=size<=38_000_000 or not 1<=wire<=38_000_000:
        raise RuntimeError('Invalid digest or size')
    raw=check_download(url,wire,exact=wire)
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        data=stream.read(size+1)
    if len(data)!=size: raise RuntimeError('Uncompressed size mismatch')
    write_verified(ROOT/pair/kind,data,sha)
print('Verified Mozilla WASM, JS bindings and all 12 local model assets.')
