"""Synthetic bounded raster gate, host oracle generation and Android UID execution only."""
import hashlib, json, os, struct, subprocess, sys, time
from pathlib import Path
def sha(data): return hashlib.sha256(data).hexdigest()
def head(w,h,o): return struct.pack(">IIB",w,h,o)
def pixels(w,h): return bytes((i*37+i//w*17)%256 for i in range(w*h))
def cases():
    for w,h in ((3,5),(1,7),(7,1),(1024,1024)):
        for orient in range(1,9):
            yield f"{w}x{h}-o{orient}",w,h,orient
def negatives():
    return [("empty",b"",11),("zero-w",head(0,1,1),12),
      ("zero-h",head(1,0,1),12),("overflow",head(0xffffffff,0xffffffff,1),12),
      ("excess",head(1025,1024,1),12),("orient0",head(1,1,0),12),
      ("orient9",head(1,1,9),12),("short",head(3,5,1)+b"x",13),
      ("extra",head(1,1,1)+b"xy",14)]
def host(out):
    from PIL import Image
    T=Image.Transpose
    transform={2:T.FLIP_LEFT_RIGHT,3:T.ROTATE_180,4:T.FLIP_TOP_BOTTOM,5:T.TRANSPOSE,
               6:T.ROTATE_270,7:T.TRANSVERSE,8:T.ROTATE_90}
    expected={}
    for name,w,h,o in cases():
        im=Image.frombytes("L",(w,h),pixels(w,h))
        if o!=1: im=im.transpose(transform[o])
        result=struct.pack(">II",*im.size)+im.tobytes()
        expected[name]={"length":len(result),"sha256":sha(result)}
    out.write_text(json.dumps(expected,sort_keys=True)+"\n")
    print("BIONIC_RASTER_ORACLE_32_PIN",sha(out.read_bytes()),flush=True)
def guest(root):
    assert os.getuid()>=10000
    assert sys.version_info[:3]==(3,14,11)
    assert os.environ["LUNA_QA_APP_PREFIX"]=="/data/data/com.termux/files/usr"
    expected=json.loads((root/"expected.json").read_text())
    sha_worker=sha((root/"raster_probe").read_bytes())
    assert sha_worker==(root/"worker.sha").read_text().strip()
    print("BIONIC_RASTER_UID",os.getuid(),"WORKER_SHA",sha_worker,flush=True)
    env={"PATH":"/system/bin","LANG":"C","LC_ALL":"C"}
    def run(data):
        t=time.monotonic()
        result=subprocess.run([str(root/"raster_probe")],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=4,env=env,check=False)
        return result,time.monotonic()-t
    for name,data,rc in negatives():
        r,t=run(data)
        print("BIONIC_RASTER_NEG",name,"rc",r.returncode,"stdout",len(r.stdout),"stderr",len(r.stderr),"ms",round(t*1000),flush=True)
        assert r.returncode==rc and not r.stdout and not r.stderr,name
    for name,w,h,o in cases():
        r,t=run(head(w,h,o)+pixels(w,h))
        digest=sha(r.stdout)
        print("BIONIC_RASTER_POS",name,"rc",r.returncode,"bytes",len(r.stdout),"sha",digest,"ms",round(t*1000),flush=True)
        assert r.returncode==0 and not r.stderr and expected[name]=={"length":len(r.stdout),"sha256":digest},name
    print("BIONIC_RASTER_NATIVE_PASS 32 positive 9 negative; no JPEG no product delta",flush=True)
if __name__=="__main__":
    assert len(sys.argv)==3
    (host if sys.argv[1]=="host" else guest)(Path(sys.argv[2]).resolve())
