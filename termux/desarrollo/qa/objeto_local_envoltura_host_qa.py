from pathlib import Path
import ctypes, errno, socket, hashlib, io, json, os, time
from PIL import Image
from unittest.mock import patch
import objeto_local_qa as o
def block_network():
    lib=ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_load.argtypes=[ctypes.c_void_p]
    lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000)
    assert ctx
    for name in (b"socket",b"socketpair",b"connect",b"sendto",b"sendmsg",b"sendmmsg"):
        number=lib.seccomp_syscall_resolve_name(name)
        assert number>=0 and lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,number,0)==0
    assert lib.seccomp_load(ctx)==0
    lib.seccomp_release(ctx)
    try: socket.socket()
    except PermissionError: print("NETWORK_SOCKET_DENIED",flush=True)
    else: raise RuntimeError("no filter")
block_network()
root=Path(__file__).parent
assets=o.Assets(root/"wrapped-assets","9cb4f3d14fe97dad9d484cd3e9ee0143e94da200d13028dffba1bbe2b16e50ff","6c1585d1bbf45b0712ea4a21b705c5fcb4ba04ff2e30f1fbf81a49faf658638f","libonnxruntime.so.1")
expected={"coffee":("taza",),"chelsea":("gato",),"clock_motion":(),"astronaut":("persona",),"camera":("persona",),"brick":()}
for name,want in expected.items():
    data=(root/"images"/(name+".png")).read_bytes()
    start=time.monotonic()
    r=o.detectar(data,assets)
    assert r.labels==want and r.state==("detected" if want else "none"),(name,r)
    print("WRAPPED_NATIVE",name,r.state,r.labels,"ms",round((time.monotonic()-start)*1000),flush=True)
for color in (0,128):
    buf=io.BytesIO();Image.new("RGB",(300,300),(color,)*3).save(buf,"PNG")
    r=o.detectar(buf.getvalue(),assets); print("BLANK",color,r,flush=True); assert r.state=="none"
print("WRAPPED_NATIVE_8_CASES")
data=(root/"images/coffee.png").read_bytes()
assert o.detectar(b"not an image",assets).state=="invalid"
assert o.detectar(b"x"*(o.MAX_IMAGE_BYTES+1),assets).state=="invalid"
assert o.detectar(data,o.Assets(assets.directory,"0"*64,assets.runtime_sha,assets.runtime_name)).state=="unavailable"
assert o.detectar(data,o.Assets(assets.directory,assets.worker_sha,"0"*64,assets.runtime_name)).state=="unavailable"
assert o.detectar(data,o.Assets(assets.directory,assets.worker_sha,assets.runtime_sha,"../../lib.so")).state=="unavailable"
with patch.object(o,"_available",return_value=0):
    assert o.detectar(data,assets).state=="unavailable"
o._lock.acquire()
try:assert o.detectar(data,assets).state=="busy"
finally:o._lock.release()
for raw in [b"{}",b'{"possible_objects":[{"class_id":47,"score":0.84}]}',b'{"possible_objects":[{"class_id":47,"score":NaN}]}',b'{"possible_objects":[{"class_id":false,"score":0.99}]}',b'{"possible_objects":[{"class_id":47,"score":0.99},{"class_id":47,"score":0.98}]}']:
    assert o._parse(raw).state=="unavailable"
# Monitor fails closed before labeling if the resource bound is exceeded.
with patch.object(o,"MAX_CHILD_RSS_KIB",1):
    assert o.detectar(data,assets).state=="unavailable"
with patch.object(o,"TIMEOUT_SECONDS",.001):
    assert o.detectar(data,assets).state=="unavailable"
print("WRAPPED_REJECTIONS_14_OK")
