#!/usr/bin/env bash
# HELD QA only; input is peer replay's synthetic positive-stage, positive-root,
# and exact immutable descriptor. Never run this on a phone/real ~/luna.
set -euo pipefail
test "$#" = 3
stage="$(realpath -e "$1")"
old="$(realpath -e "$2")"
descriptor="$(realpath -e "$3")"
[[ "$stage" == /tmp/*/positive-stage && "$old" == /tmp/*/positive-root ]]
qa="$(cd -- "$(dirname -- "$0")" && pwd -P)"
runtime=/opt/codex/runtimes/codex-primary-runtime/dependencies/python
test "$("$runtime/bin/python3" --version)" = 'Python 3.12.16'
echo "70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2  $qa/adaptive_lifecycle_seal_qa.py" | sha256sum -c -
echo "d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129  $qa/adaptive_managed_maintenance_qa.py" | sha256sum -c -
echo "6e605ed4e85f1c0d68ed8b3dccdc63d3303c741c0e3f654b485811e6d2bbe529  $qa/test_adaptive_managed_maintenance_qa.py" | sha256sum -c -
echo "91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0  $descriptor" | sha256sum -c -
bootstrap="$(cat <<'PY'
import ctypes,errno,runpy,socket,sys
lib=ctypes.CDLL("libseccomp.so.2",use_errno=True)
lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
lib.seccomp_rule_add.restype=ctypes.c_int
lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_load.restype=ctypes.c_int
lib.seccomp_release.argtypes=[ctypes.c_void_p]
ctx=lib.seccomp_init(0x7fff0000);assert ctx
for n in ("socket","socketpair","connect","bind","listen","accept","accept4","sendto","recvfrom","sendmsg","recvmsg","sendmmsg","recvmmsg","socketcall"):
 nr=lib.seccomp_syscall_resolve_name(n.encode())
 if nr>=0:assert lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)==0,n
assert lib.seccomp_load(ctx)==0
lib.seccomp_release(ctx)
for domain in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
 try:socket.socket(domain)
 except OSError as exc:assert exc.errno==errno.EPERM
 else:raise AssertionError("socket unexpectedly permitted")
print("LUNA_MANAGED_POLICY_SOCKET_DENIED_ACTUAL",flush=True)
sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")
PY
)"
exec bwrap --die-with-parent --unshare-pid --ro-bind /usr /usr --ro-bind /lib /lib --ro-bind /lib64 /lib64 --ro-bind /bin /bin \
  --ro-bind "$runtime" "$runtime" --proc /proc --dev /dev --tmpfs /tmp --dir /home --dir /home/qa \
  --dir /qa --ro-bind "$qa/adaptive_lifecycle_seal_qa.py" /qa/adaptive_lifecycle_seal_qa.py \
  --ro-bind "$qa/adaptive_managed_maintenance_qa.py" /qa/adaptive_managed_maintenance_qa.py \
  --ro-bind "$qa/test_adaptive_managed_maintenance_qa.py" /qa/test_adaptive_managed_maintenance_qa.py \
  --ro-bind "$descriptor" /qa/descriptor.json --ro-bind "$stage" /stage --ro-bind "$old" /old \
  --chdir /qa --clearenv --setenv HOME /home/qa --setenv TMPDIR /tmp --setenv PATH /usr/bin:/bin --setenv LANG C.UTF-8 \
  "$runtime/bin/python3" -I -B -c "$bootstrap" /qa/test_adaptive_managed_maintenance_qa.py /stage /old /qa/descriptor.json d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129
