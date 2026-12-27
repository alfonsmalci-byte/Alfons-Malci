"""Extend already authenticated Termux runtime with signed OCR dependencies.
Only disposable x86_64 QA, never run package scripts or install on user.
"""
import concurrent.futures,gzip,hashlib,json,re,runpy,subprocess,sys,urllib.parse
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==3
root=Path(sys.argv[1]).resolve();fetch=Path(sys.argv[2]).resolve()
assert hashlib.sha256(fetch.read_bytes()).hexdigest()=="903700c38194d2b9d8b3b7781f06214878631dd385d7b0de0a3292ecd6df1b94"
scope=runpy.run_path(str(fetch));download=scope["download"];parse=scope["parse"];base=scope["BASE"]
# Recheck release signature and signed Packages.gz SHA/size, independent
# of the preceding runtime downloader; no unauthenticated package index.
verify=root/"OCR-Release"
sig=subprocess.run(["gpgv","--keyring",str(root/"key.gpg"),"--status-fd","1","--output",str(verify),str(root/"InRelease")],capture_output=True,text=True,check=True)
fpr=scope["FPR"];assert hashlib.sha256((root/"key.gpg").read_bytes()).hexdigest()==scope["KEY_SHA"]
assert any(line.startswith("[GNUPG:] VALIDSIG "+fpr+" ") and line.split()[-1]==fpr for line in sig.stdout.splitlines())
h=verify.read_text().split("\nSHA256:\n",1)[1].split("\nSHA512:",1)[0]
by={p:(sha,int(n)) for sha,n,p in [x.split() for x in h.splitlines() if x.strip()]}
raw=(root/"x86_64.gz").read_bytes();sha,size=by["main/binary-x86_64/Packages.gz"]
assert len(raw)==size and hashlib.sha256(raw).hexdigest()==sha
actual=parse(gzip.decompress(raw).decode())
todo=["tesseract"];included={};pending=set()
def choose(spec):
    choices=[]
    for opt in spec.split("|"):
        m=re.fullmatch(r"\s*([a-z0-9+.-]+)(?:\s*\((<<|<=|=|>=|>>)\s*([^()\s]+)\))?\s*",opt)
        if not m:raise ValueError("unsupported dependency syntax "+spec)
        n,op,v=m.groups()
        if n not in actual:continue
        pin=actual[n]
        if pin["Architecture"] not in ("all","x86_64"):continue
        if op and subprocess.run(["dpkg","--compare-versions",pin["Version"],op,v]).returncode!=0:continue
        choices.append(n)
    if not choices:raise ValueError("unresolved signed dependency "+spec)
    return next((n for n in choices if (root/"debs"/(n+".deb")).is_file()),choices[0])
while todo:
    n=todo.pop()
    if n in included:continue
    a=actual[n];assert a["Architecture"] in ("x86_64","all") and re.fullmatch(r"[a-z0-9+.-]+",n)
    included[n]=a
    if len(included)>85:raise ValueError("unexpected dependency breadth")
    for field in ("Pre-Depends","Depends"):
        for spec in a.get(field,"").split(","):
            if spec.strip():todo.append(choose(spec))
fields=("Package","Version","Architecture","Filename","Size","SHA256")
pins={n:{k:a[k] for k in fields} for n,a in included.items()}
assert sum(int(p["Size"]) for p in pins.values())<=120_000_000
def obtain(item):
    n,pin=item;dest=root/"debs"/(n+".deb");p=pin["Filename"]
    assert re.fullmatch(r"pool/main/[a-z0-9+.-]+/[a-z0-9+.-]+/[A-Za-z0-9._:+~-]+\.deb",p)
    size=int(pin["Size"]);sha=pin["SHA256"]
    assert 0<size<=40_000_000 and re.fullmatch(r"[a-f0-9]{64}",sha)
    if dest.exists():
        b=dest.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==sha
    else:download(base+urllib.parse.quote(p,safe="/:+~"),dest,size,sha,size)
    a=subprocess.check_output(["dpkg-deb","-f",str(dest),"Package","Version","Architecture"],text=True)
    for k in ("Package","Version","Architecture"):assert k+": "+pin[k] in a
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(obtain,sorted(pins.items())))
(root/"ocr-runtime-pins.json").write_text(json.dumps(pins,sort_keys=True,indent=2)+"\n")
print("NATIVE_OCR_SIGNED_PACKAGES_PASS",len(pins),pins["tesseract"],flush=True)
