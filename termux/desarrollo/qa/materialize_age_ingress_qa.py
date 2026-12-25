"""Reconstruct pinned public Luna source for isolated Android/Termux QA only."""
from pathlib import Path
import ast,base64,concurrent.futures,hashlib,json,re,shutil,subprocess,sys,tarfile

BASE="https://raw.githubusercontent.com/alfonsmalci-byte/Alfons-Malci"
WF="d7deb2a8f89147ca911262f79ff52de2fda4afec/.github/workflows/luna-manual-integrated-1032-runit-qa.yml"
WF_SHA="667fd90add1160688b4a6b8eb93b2c96581453e732abb841451d6b12a63074b8"
MAP_PATH="f543488f1af3af8df52153815730d2339eb316ee/termux/desarrollo/qa/manual_1046_code_maps.json"
MAP_SHA="28f28b3797c8ee0b8cbf211fa12af82ee94437c5cb3f06179a33daf893bc13bf"
PATCHES=(792,798,805,808,824,829,837,842,846,849,852,856,861,880,903,916,941,965,985,1005,1020,1032,1046)
FIXED={
 "1005.patch":"d00e48f6eec1b1db32f1b2448f36f635d0420054/termux/desarrollo/qa/correccion-campo-posterior-985-1005-QA.patch",
 "1020.patch":"1e14319428166abcb2d159868f940540be8fbbb3/termux/desarrollo/qa/estado-historico-posterior-1005-1020-QA.patch",
 "1032.patch":"6eab092ea4a9faff8f68c237a7fc1a5b4bd54a10/termux/desarrollo/qa/privacidad-legacy-posterior-1020-1032-QA.patch",
 "1046.patch":"a0a14e894ffde68e0add48274aa2cdacbf697bbe/termux/desarrollo/qa/ingreso-privado-age-posterior-1032-1046-QA.patch",
}
def sha(b):return hashlib.sha256(b).hexdigest()
def get(path,dest,expected=None):
    subprocess.run(["curl","-q","--proto","=https","--proto-redir","=https","-fsSL","--retry","3","--max-time","60","--max-filesize","3000000",BASE+"/"+path,"-o",str(dest)],check=True)
    b=dest.read_bytes()
    if len(b)>3000000 or expected is not None and sha(b)!=expected:raise ValueError("source pin mismatch "+dest.name)
    return b
def assign(s,n):
    return next(ast.literal_eval(x.value) for x in ast.parse(s).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n)
def mapfiles(d):return {p.name:sha(p.read_bytes()) for p in sorted(d.glob("*.py"))}
def main():
    lab=Path(sys.argv[1]).resolve();d=lab/"qa-materialize";d.mkdir(mode=0o700)
    wf=get(WF,d/"pinned.yml",WF_SHA).decode()
    targets={}
    for l in wf.splitlines():
        m=re.search(r'"\$base/([^"]+)" > "\$lab/([^"]+)"',l)
        if m and re.fullmatch(r'42.b64|43.py|788.txt|\d+.patch',m[2]):targets[m[2]]=m[1]
    targets.update(FIXED)
    assert set(targets)=={"42.b64","43.py","788.txt"}|{str(n)+".patch" for n in PATCHES}
    hashes={m[2]:m[1] for m in re.finditer(r'echo "([0-9a-f]{64})  \$lab/([^"]+)" \| sha256sum',wf)}
    hashes["1046.patch"]="8be17289c15b8b10a8214d82527f11dd7d3cf60af0890b758fc34cdc361acb7a"
    def fetch(item):
        n,p=item;get(p,d/n,None if n=="42.b64" else hashes[n])
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(fetch,targets.items()))
    tgz=base64.b64decode((d/"42.b64").read_bytes());assert sha(tgz)=="b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124"
    (d/"42.tgz").write_bytes(tgz);src=d/"exact42";src.mkdir()
    with tarfile.open(d/"42.tgz","r:gz") as t:
        members=t.getmembers();assert len(members)==109
        for m in members:
            assert m.isfile() and re.fullmatch(r"[A-Za-z0-9_]+\.py",m.name)
            with (src/m.name).open("xb") as f:f.write(t.extractfile(m).read())
    sys.path.insert(0,str(src))
    import luna_actualizador_motor as motor
    def prep(old,dest,p):
        shutil.copytree(old,dest);motor.BASES=assign(p,"BASES")
        for n,v in motor.preparar(dest).items():(dest/n).write_text(v,encoding="utf-8")
    package=assign((d/"43.py").read_text(),"PACKAGE")
    assert sha(package.encode())=="16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20"
    old=d/"exact43";new=d/"candidate"
    prep(src,old,package);prep(old,new,(d/"788.txt").read_text())
    for n in PATCHES:
        with (d/(str(n)+".patch")).open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True,stdout=subprocess.DEVNULL)
    maps=json.loads(get(MAP_PATH,d/"maps.json",MAP_SHA))
    assert mapfiles(old)==maps["old"] and mapfiles(new)==maps["new"]
    q=lab/"qa-src";q.mkdir(mode=0o700)
    for p in new.glob("*.py"):
        if not p.name.startswith("test_") or p.name=="test_luna_ingreso_privado_qa.py":shutil.copy2(p,q/p.name)
    l=lab/"exact43";l.mkdir(mode=0o700)
    for n in ("memoria_avanzada_luna.py","luna_herramientas_v10.py"):shutil.copy2(old/n,l/n)
    print("AGE_INGRESS_1046_EXACT_SOURCE_MAPS_PASS",len(maps["old"]),len(maps["new"]),flush=True)
if __name__=="__main__":main()
