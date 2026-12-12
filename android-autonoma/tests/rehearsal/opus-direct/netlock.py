"""Refuse sockets in this Linux-only synthetic inference harness."""
import ctypes as c
import errno, socket
def apply():
 lib=c.CDLL('libseccomp.so.2')
 lib.seccomp_init.argtypes=[c.c_uint32];lib.seccomp_init.restype=c.c_void_p
 lib.seccomp_syscall_resolve_name.argtypes=[c.c_char_p];lib.seccomp_syscall_resolve_name.restype=c.c_int
 lib.seccomp_rule_add.argtypes=[c.c_void_p,c.c_uint32,c.c_int,c.c_uint];lib.seccomp_rule_add.restype=c.c_int
 lib.seccomp_load.argtypes=[c.c_void_p];lib.seccomp_load.restype=c.c_int
 ctx=lib.seccomp_init(0x7fff0000)
 if not ctx: raise RuntimeError('seccomp init failed')
 for name in (b'socket',b'connect',b'sendto',b'sendmsg',b'sendmmsg'):
  call=lib.seccomp_syscall_resolve_name(name)
  if call<0 or lib.seccomp_rule_add(ctx,0x00050000 | errno.EPERM,call,0)!=0: raise RuntimeError('seccomp rule failed')
 if lib.seccomp_load(ctx)!=0: raise RuntimeError('seccomp load failed')
 try:
  with socket.socket(): pass
 except PermissionError as err:
  if err.errno==errno.EPERM: return
  raise
 raise RuntimeError('Network sandbox not enabled')
