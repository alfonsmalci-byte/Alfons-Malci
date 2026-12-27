import ctypes,ctypes.util,errno,os
l=ctypes.CDLL(ctypes.util.find_library('seccomp'),use_errno=True)
l.seccomp_init.argtypes=[ctypes.c_uint32];l.seccomp_init.restype=ctypes.c_void_p
l.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];l.seccomp_syscall_resolve_name.restype=ctypes.c_int
l.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];l.seccomp_rule_add.restype=ctypes.c_int
l.seccomp_export_bpf.argtypes=[ctypes.c_void_p,ctypes.c_int];l.seccomp_export_bpf.restype=ctypes.c_int
l.seccomp_release.argtypes=[ctypes.c_void_p]
ctx=l.seccomp_init(0x7fff0000);assert ctx
names='socket socketpair connect bind listen accept accept4 sendto recvfrom sendmsg recvmsg sendmmsg recvmmsg getsockname getpeername setsockopt getsockopt shutdown socketcall io_uring_setup io_uring_enter io_uring_register ptrace process_vm_readv process_vm_writev pidfd_getfd bpf keyctl perf_event_open mount umount2 setns unshare open_by_handle_at name_to_handle_at userfaultfd'.split()
added=[]
for n in names:
 v=l.seccomp_syscall_resolve_name(n.encode())
 if v>=0:
  assert l.seccomp_rule_add(ctx,0x00050000|errno.EPERM,v,0)==0,n;added.append(n)
with open('offline.bpf','wb') as f:assert l.seccomp_export_bpf(ctx,f.fileno())==0
l.seccomp_release(ctx);print('deny',','.join(added))
