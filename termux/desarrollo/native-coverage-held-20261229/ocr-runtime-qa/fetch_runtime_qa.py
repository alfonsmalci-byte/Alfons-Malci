"""Fetch only official public packages validated by pinned Termux signer.
No device access, credentials or account state."""
from pathlib import Path
import tempfile,sys,hashlib,subprocess,re,gzip,json,concurrent.futures,urllib.parse
BASE="https://packages.termux.dev/apt/termux-main/"
KEY_URL="https://raw.githubusercontent.com/termux/termux-packages/d58fb19f20aacc0df715a4f00ad8ad2d2ae137ca/packages/termux-keyring/termux-autobuilds.gpg"
KEY_SHA="21c385d5a30107453bd60582d64e2f6e5f5ce11e340ac05e57f943f9c0235420"
FPR="CC72CF8BA7DBFA0182877D045A897D96E57CF20C"
APK_URL="https://github.com/termux/termux-app/releases/download/v0.118.3/termux-app_v0.118.3%2Bgithub-debug_x86_64.apk"
APK_SHA="3550e61f4d9eb49b712fd1bd9519dc37085a4d8eb597c57a340f0a64859b7144"
def download(url,dest,limit,sha=None,size=None):
    subprocess.run(["curl","-q","--proto","=https","--proto-redir","=https","-fLsS","--retry","2","--max-time","120","--max-filesize",str(limit),url,"-o",str(dest)],check=True)
    b=dest.read_bytes()
    if len(b)>limit or (size is not None and len(b)!=size) or (sha is not None and hashlib.sha256(b).hexdigest()!=sha):
        raise ValueError("pinned public file mismatch: "+dest.name)
    return b
def parse(s):
    out={}
    for st in s.split("\n\n"):
        p={}
        for l in st.splitlines():
            if l.startswith(" ") or ": " not in l:continue
            k,v=l.split(": ",1);p[k]=v
        if "Package" in p:out.setdefault(p["Package"],[]).append(p)
    return out
def main():
    root=Path(sys.argv[1]).resolve();root.mkdir(mode=0o700)
    pins=json.loads(Path(sys.argv[2]).read_text())
    key=root/"key.gpg";download(KEY_URL,key,100000,KEY_SHA)
    release=root/"InRelease";download(BASE+"dists/stable/InRelease",release,200000)
    verified=root/"Release"
    sig=subprocess.run(["gpgv","--keyring",str(key),"--status-fd","1","--output",str(verified),str(release)],capture_output=True,text=True,check=True)
    assert any(line.startswith("[GNUPG:] VALIDSIG "+FPR+" ") and line.split()[-1]==FPR for line in sig.stdout.splitlines()),"signer mismatch"
    text=verified.read_text()
    assert "Suite: stable\n" in text
    hashes=text.split("\nSHA256:\n",1)[1].split("\nSHA512:",1)[0]
    bypath={p:(h,int(n)) for h,n,p in [x.split() for x in hashes.splitlines() if x.strip()]}
    fields=("Package","Version","Architecture","Filename","Size","SHA256")
    for arch in ("x86_64","aarch64"):
        p="main/binary-"+arch+"/Packages.gz";sha,size=bypath[p]
        data=download(BASE+"dists/stable/"+p,root/(arch+".gz"),3_000_000,sha,size)
        actual=parse(gzip.decompress(data).decode())
        for pin in (pins["x86_64"].values() if arch=="x86_64" else [pins["aarch64_python"]]):
            assert sum({f:row[f] for f in fields}==pin for row in actual[pin["Package"]])==1, "current signed package changed: "+pin["Package"]
    print("TERMUX_REPOSITORY_CURRENT_SIGNATURE_AND_ALL_PACKAGE_PINS_PASS",flush=True)
    debs=root/"debs";debs.mkdir(mode=0o700)
    def pkg(pin,target):
        p=pin["Filename"]
        assert re.fullmatch(r"pool/main/[a-z0-9+.-]+/[a-z0-9+.-]+/[A-Za-z0-9._:+~-]+\.deb",p)
        n=int(pin["Size"]);sha=pin["SHA256"]
        assert n<30_000_000 and re.fullmatch(r"[a-f0-9]{64}",sha)
        download(BASE+urllib.parse.quote(p,safe="/:+~"),target,n,sha,n)
        actual=subprocess.check_output(["dpkg-deb","-f",str(target),"Package","Version","Architecture"],text=True)
        for k in ("Package","Version","Architecture"):assert k+": "+pin[k] in actual
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(pkg,p,debs/(p["Package"]+".deb")) for p in pins["x86_64"].values()]
        futures.append(pool.submit(pkg,pins["aarch64_python"],root/"arm64-python.deb"))
        futures.append(pool.submit(download,APK_URL,root/"termux.apk",35189933,APK_SHA,35189933))
        for f in futures:f.result()
    print(f"TERMUX_PUBLIC_APK_AND_{len(pins['x86_64'])}_X86_PACKAGE_BYTES_VERIFIED",flush=True)
    arm=root/"aarch64-check";subprocess.run(["dpkg-deb","-x",str(root/"arm64-python.deb"),str(arm)],check=True)
    elf=arm/"data/data/com.termux/files/usr/bin/python3.14"
    header=subprocess.check_output(["readelf","-h",str(elf)],text=True)
    assert re.search(r"Machine:\s+AArch64",header),"not ARM64 ELF"
    print("TERMUX_ARM64_PYTHON_3_14_11_ELF_ONLY_NOT_EXECUTED",flush=True)
if __name__=="__main__":main()
