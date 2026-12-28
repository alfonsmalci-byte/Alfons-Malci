import ctypes,errno,os,socket,sys,unittest
lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];lib.seccomp_rule_add.restype=ctypes.c_int
lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_load.restype=ctypes.c_int
lib.seccomp_release.argtypes=[ctypes.c_void_p]
ctx=lib.seccomp_init(0x7fff0000);assert ctx
act=0x00050000|errno.EPERM
for name in ('socket','socketpair','connect','bind','listen','accept','accept4','sendto','recvfrom','sendmsg','recvmsg','sendmmsg','recvmmsg','socketcall'):
 no=lib.seccomp_syscall_resolve_name(name.encode())
 if no>=0:assert lib.seccomp_rule_add(ctx,act,no,0)==0
assert lib.seccomp_load(ctx)==0
lib.seccomp_release(ctx)
for domain in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
 try:s=socket.socket(domain)
 except OSError as e:assert e.errno==errno.EPERM
 else:s.close();raise AssertionError('socket permitido')
print('ACTUAL_SECCOMP_SOCKET_DENY_PASS',flush=True)

from pathlib import Path
import tempfile,json
sys.path.insert(0,"/harness")
import test_adaptive_actual_descriptor_qa as t
import adaptive_eval_contract_qa as e
import adaptive_actual_descriptor_qa as d
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
src=Path("/inputs")
old,new,raw,extras,nested,previous=t.mk_inputs(src)
work=Path(tempfile.mkdtemp(prefix="exact-envelope-contract-"))
r=t.seed(work,"fixture",raw,extras,nested,previous)
out=work/"stage";out.mkdir(mode=0o700)
t.put(r/tx.LAB_MARK,tx.LAB_MARK_RAW)
maps=(src/"maps.json").read_bytes();delta=(src/"delta.literal").read_bytes()
model=Path("/usr/share/tesseract-ocr/5/tessdata/eng.traineddata");binary=Path("/usr/bin/tesseract")
before=t.snapshot(r)
with g.fixture_locks(r) as token:
 rec=d.evaluate(r,out,maps,delta,model,binary,"HOST_QA",token)
 assert e.contract(rec)
 try:e.prepare_fixture(r,out,maps,delta,model,binary,rec,token,"NO")
 except e.EvalHeld as x:assert str(x)=="HELD_FIXTURE_CONFIRMATION"
 else:raise AssertionError("unconfirmed transaction")
 assert t.snapshot(r)==before and not (r/g.JOURNAL).exists()
 print("ENVELOPE_NO_MUTATION_BEFORE_FIXTURE_CONFIRMATION",flush=True)
 folder,receipt,ns,backup,candidate=e.prepare_fixture(r,out,maps,delta,model,binary,rec,token,"SYNTHETIC:"+rec.pin)
 assert (r/g.JOURNAL).is_file() and g.top_hashes(r)=={**rec.transaction_input["managed_actual_old"],**rec.transaction_input["preserved_top"]}
 assert receipt["old_seals"]==rec.old_seals
 assert tx.read_plan(folder)["policy_pin"]
 try:e.release_new_fixture(r,rec,token,None,0)
 except e.EvalHeld as x:assert str(x)=="HELD_ACTUAL_WORKER_LAUNCHER_MISSING"
 else:raise AssertionError("actual worker release authorized")
 assert (r/g.JOURNAL).is_file() and g.top_hashes(r)=={**rec.transaction_input["managed_actual_old"],**rec.transaction_input["preserved_top"]}
 print("ENVELOPE_EXACT_DESCRIPTOR_TX_SCHEMA_AND_POLICY_PREPARE_PASS_NO_CODE_MUTATION",flush=True)
 print("ENVELOPE_RELEASE_HELD_CANONICAL_WORKER_LAUNCHER_NOT_YET_PROVEN",flush=True)
print("ENVELOPE_CONTRACT_HOST_QA_PASS_NO_INSTALLER",flush=True)
