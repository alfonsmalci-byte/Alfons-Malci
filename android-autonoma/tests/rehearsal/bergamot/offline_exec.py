"""Fresh exec under Linux seccomp; cannot create or connect sockets during inference."""
import ctypes as c
import errno, os, shutil, socket, sys
lib = c.CDLL("libseccomp.so.2")
lib.seccomp_init.argtypes = [c.c_uint32]
lib.seccomp_init.restype = c.c_void_p
lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
lib.seccomp_syscall_resolve_name.restype = c.c_int
lib.seccomp_rule_add.argtypes = [c.c_void_p,c.c_uint32,c.c_int,c.c_uint]
lib.seccomp_rule_add.restype = c.c_int
lib.seccomp_load.argtypes = [c.c_void_p]
lib.seccomp_load.restype = c.c_int
ctx=lib.seccomp_init(0x7fff0000)
assert ctx
for name in (b'socket',b'connect',b'sendto',b'sendmsg',b'sendmmsg'):
    call=lib.seccomp_syscall_resolve_name(name)
    assert call>=0 and lib.seccomp_rule_add(ctx,0x00050000 | errno.EPERM,call,0)==0
assert lib.seccomp_load(ctx)==0
try:
    s=socket.socket()
except PermissionError as err:
    assert err.errno==errno.EPERM
else:
    s.close()
    raise RuntimeError("Network sandbox not enabled")
node=shutil.which("node")
os.closerange(3,1024)
os.execv(node,[node,'--permission','--allow-fs-read='+os.getcwd(),'bench.cjs',*sys.argv[1:]])
