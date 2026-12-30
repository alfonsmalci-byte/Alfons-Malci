#!/usr/bin/env python3
"""HELD QA only: isolated adaptive code/recursive-seal transaction prototype.
No production CLI, actual Luna services, model/provider, real phone or release.
Callers must supply exact verified synthetic stage receipt and hold both
standalone fixture locks. Never nest original motor's maintenance flock.
"""
from __future__ import annotations
import ctypes, hashlib, json, os, stat
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m

TXN=".luna_adaptive_code_HELD_QA"
PLAN="plan.json"
POLICY="managed-policy-pending.json"
LAB_MARK=".luna_synthetic_fixture_ONLY"
LAB_MARK_RAW=b"LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n"
PACKAGE_PIN="e5240e053a5016de155d266d3e65d00db8c11f41cdbde22f5f4c39e43b36366e"
class Held(RuntimeError):pass

def gate(root,token):
    g.require_locks(root,token)
    b,m,_=g.read_at(token["fd"],LAB_MARK,64)
    if m!=0o600 or b!=LAB_MARK_RAW:raise Held("fixture only")

def identity(stage_receipt):
    if isinstance(stage_receipt,dict):
        old=stage_receipt["managed_actual_old"];new=stage_receipt["managed_new"];extra=stage_receipt["preserved_top"]
    else:
        old=dict(stage_receipt.managed_old);new=dict(stage_receipt.managed_new);extra=dict(stage_receipt.preserved_top)
    return g.check_policy(old,new,extra)

def exact_dir(path):
    if path.is_symlink() or stat.S_IMODE(path.lstat().st_mode)!=0o700:raise Held("transaction private")
    with g.directory(path) as fd:os.fsync(fd)

def mkdir_private(parent,name):
    with g.directory(parent) as fd:
        os.mkdir(name,0o700,dir_fd=fd);os.fsync(fd)
    p=Path(parent)/name;exact_dir(p);return p

def read_code(parent,n,entry):
    with g.directory(parent) as fd:
        b,m,_=g.read_at(fd,n,g.MAX_FILE)
    if g.entry(b,m)!=entry:raise Held("code identity")
    return b

def slot_entry(parent,n):
    if not os.path.lexists(Path(parent)/n):return None
    with g.directory(parent) as fd:
        b,m,_=g.read_at(fd,n,g.MAX_FILE)
    return g.entry(b,m)

def write_code(parent,n,b,entry):
    if g.entry(b,entry["mode"])!=entry:raise Held("source pin")
    with g.directory(parent) as fd:g.write_private_new(fd,n,b,entry["mode"])

def exchange(src_fd,src,dst_fd,dst):
    fn=getattr(ctypes.CDLL(None,use_errno=True),"renameat2",None)
    if fn is None:raise Held("atomic exchange unavailable")
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    fn.restype=ctypes.c_int
    if fn(src_fd,os.fsencode(src),dst_fd,os.fsencode(dst),2)!=0:raise OSError(ctypes.get_errno(),"renameat2 exchange")
    os.fsync(src_fd)
    if src_fd!=dst_fd:os.fsync(dst_fd)

def exact_new_entry(receipt,candidate,n):
    x=slot_entry(candidate,n)
    if x is None or x["sha256"]!=receipt["managed_new"][n]:raise Held("candidate code pin")
    expected_mode=receipt["old_top"][n]["mode"] if n in receipt["old_top"] else 0o600
    if x["mode"]!=expected_mode:raise Held("candidate mode")
    return x

def verify_slots(tx,receipt,candidate):
    """No unknown displaced code may be rolled back across. Private slots
    can be either prepared or exchanged, matching only exact old/new receipts.
    """
    for role in ("work-code","rollback-code","failed-code"):
        d=tx/role;exact_dir(d)
        for n in os.listdir(d):
            if n not in receipt["managed_new"] or n in receipt["preserved_top"]:raise Held("unexpected code slot")
            x=slot_entry(d,n);old=receipt["old_top"].get(n);new=exact_new_entry(receipt,candidate,n)
            if role=="failed-code":
                if old is not None or x!=new:raise Held("unknown failed code")
            elif x not in (old,new):raise Held("unknown displaced code")

def verify_archived(tx,receipt):
    backup=tx/"backup";g.verify_backup(backup,receipt)
    archived=tx/"old-active-archive"
    if os.path.lexists(archived):g.same_tree(archived,receipt["old_seals"][g.SEALS[0]])
    return backup

def create_backup(root,tx,receipt):
    backup=mkdir_private(tx,"backup")
    for n,x in receipt["old_top"].items():write_code(backup,n,read_code(root,n,x),x)
    for n,x in receipt["old_seals"].items():
        if x is not None:g.stage_tree(Path(root)/n,backup/n,x,stage_parent=tx)
    g.verify_backup(backup,receipt)
    return backup

def create_candidate(stage,tx,receipt):
    candidate=mkdir_private(tx,"candidate")
    for n,digest in receipt["managed_new"].items():
        x=slot_entry(stage,n)
        if x is None or x["sha256"]!=digest:raise Held("stage pin")
        mode=receipt["old_top"][n]["mode"] if n in receipt["old_top"] else 0o600
        raw=read_code(stage,n,x);write_code(candidate,n,raw,g.entry(raw,mode))
    if g.top_hashes(candidate,allowed=receipt["managed_new"])!=receipt["managed_new"]:raise Held("candidate map")
    seal=mkdir_private(tx,"new-active-seal")
    for n in sorted(receipt["managed_new"]):
        x=exact_new_entry(receipt,candidate,n)
        write_code(seal,n,read_code(candidate,n,x),x)
    with g.directory(seal) as fd:
        g.write_private_new(fd,"manifest.json",g.json_bytes({"version":"8.0.44","creado":"QA_SYNTHETIC_20261228","files":receipt["managed_new"]}))
    new_seals={g.SEALS[0]:g.tree_snapshot(seal,want_version="8.0.44"),g.SEALS[1]:receipt["old_seals"][g.SEALS[1]]}
    g.validate_new_seals(receipt,new_seals)
    return candidate,new_seals

def expected_policy(receipt,new_seals,candidate):
    modes={n:x["mode"] for n,x in receipt["old_top"].items() if n in receipt["preserved_top"]}
    modes.update({n:exact_new_entry(receipt,candidate,n)["mode"] for n in receipt["managed_new"]})
    return m.make_policy(receipt["managed_new"],receipt["preserved_top"],receipt["package"],new_seals[g.SEALS[1]],modes)

def check_policy_receipt(root,tx,receipt,new_seals,candidate,pin):
    expected=expected_policy(receipt,new_seals,candidate)
    if m.policy_pin(expected)!=pin:raise Held("bound policy pin")
    policy=m.ManagedPolicy.load(root,tx/POLICY,pin,receipt["package"])
    if (policy.managed,policy.preserved,policy.previous,policy.modes)!=(expected["managed_new"],expected["preserved_top"],expected["previous"],expected["modes"]):raise Held("policy identity")
    return policy

def check_transitional_policy(root,tx,receipt,new_seals,candidate,pin,token):
    # Structural validation only during authenticated pending transition.
    # No generic pending bypass, no imports, no cycle or service action.
    g.verify_phase(root,receipt,new_seals,"new",token)
    policy=check_policy_receipt(root,tx,receipt,new_seals,candidate,pin)
    policy.shadow_guard()
    actual=g.top_snapshot(root,allowed=set(policy.managed)|set(policy.preserved))
    if {n:x["sha256"] for n,x in actual.items()}!={**policy.managed,**policy.preserved} or {n:x["mode"] for n,x in actual.items()}!=policy.modes or policy.previous!=new_seals[g.SEALS[1]] or policy.seal()!=new_seals[g.SEALS[0]]:
        raise Held("transition policy differs")
    try:policy.ready()
    except m.PolicyHeld as exc:
        if str(exc)!="pending transition":raise
    else:raise Held("pending policy mistakenly executable")
    return True

def read_plan(tx):
    with g.directory(tx) as fd:raw,mode,_=g.read_at(fd,PLAN,g.MAX_MANIFEST)
    if mode!=0o600:raise Held("plan mode")
    plan=json.loads(raw,object_pairs_hook=g.unique_pairs)
    if g.json_bytes(plan)!=raw or set(plan)!={"schema","package","receipt_sha256","new_seals","policy_pin"} or plan["schema"]!=2 or plan["package"]!=PACKAGE_PIN:raise Held("plan schema")
    return plan

def prepare(root,stage,stage_receipt,token,checkpoint=lambda _:None,*,expected_seals=None):
    """Caller already performed isolated actual QA, runtime preflight, and
    authorization. No code change or service stop before durable journal.
    """
    root,stage=Path(root),Path(stage);gate(root,token)
    old,new,extra=identity(stage_receipt)
    if os.path.lexists(root/g.JOURNAL) or os.path.lexists(root/TXN):raise Held("pending or archived transaction")
    receipt=g.capture(root,old,new,extra,PACKAGE_PIN,token,expected_seals=expected_seals)
    g.assert_stage(stage,receipt);g.assert_old(root,receipt,token)
    tx=mkdir_private(root,TXN)
    for n in ("work-code","rollback-code","failed-code"):mkdir_private(tx,n)
    backup=create_backup(root,tx,receipt)
    mkdir_private(backup,"failed-seals")
    candidate,new_seals=create_candidate(stage,tx,receipt)
    g.assert_old(root,receipt,token);g.assert_stage(stage,receipt)
    g.verify_backup(backup,receipt);g.validate_new_seals(receipt,new_seals)
    policy_pin=m.save_policy(tx/POLICY,expected_policy(receipt,new_seals,candidate))
    check_policy_receipt(root,tx,receipt,new_seals,candidate,policy_pin)
    plan={"schema":2,"package":PACKAGE_PIN,"receipt_sha256":g.sha(g.json_bytes(receipt)),"new_seals":new_seals,"policy_pin":policy_pin}
    raw=g.json_bytes(plan)
    if len(raw)>g.MAX_MANIFEST:raise Held("plan bound")
    with g.directory(tx) as fd:g.write_private_new(fd,PLAN,raw)
    # journal is authoritative persistent hold; no additional release flag.
    if g.journal_write(root,receipt,token)!=plan["receipt_sha256"]:raise Held("journal pin")
    checkpoint("journal_durable")
    return load(root,stage_receipt,token)

def load(root,stage_receipt,token):
    root=Path(root);gate(root,token);tx=root/TXN;exact_dir(tx)
    plan=read_plan(tx)
    receipt=g.journal_read(root,plan["receipt_sha256"],PACKAGE_PIN,token)
    old,new,extra=identity(stage_receipt)
    if (receipt["managed_old"],receipt["managed_new"],receipt["preserved_top"])!=(old,new,extra):raise Held("trusted descriptor mismatch")
    new_seals=plan["new_seals"];g.validate_new_seals(receipt,new_seals)
    backup=verify_archived(tx,receipt)
    candidate=tx/"candidate";exact_dir(candidate)
    if g.top_hashes(candidate,allowed=new)!=new:raise Held("private candidate map")
    for n in new:exact_new_entry(receipt,candidate,n)
    check_policy_receipt(root,tx,receipt,new_seals,candidate,plan["policy_pin"])
    g.same_tree(tx/"new-active-seal",new_seals[g.SEALS[0]])
    verify_slots(tx,receipt,candidate)
    g.verify_mixed_top(root,receipt);g.check_mixed_seals(root,receipt["old_seals"],new_seals)
    return tx,receipt,new_seals,backup,candidate

def replace_existing(root,n,before,after,source,slot,token,checkpoint):
    gate(root,token)
    if slot_entry(root,n)!=before:raise Held("existing path changed")
    x=slot_entry(slot,n)
    if x is None:write_code(slot,n,read_code(source,n,after),after)
    elif x!=after:raise Held("existing slot state")
    if slot_entry(root,n)!=before:raise Held("existing path changed")
    with g.directory(slot) as sfd:exchange(sfd,n,token["fd"],n)
    checkpoint("exchange:"+n)
    if slot_entry(slot,n)!=before or slot_entry(root,n)!=after:raise Held("unknown exchange displaced")
    gate(root,token)

def publish_new(root,n,entry,candidate,slot,token,checkpoint):
    gate(root,token)
    if os.path.lexists(root/n):raise Held("new path collision")
    x=slot_entry(slot,n)
    if x is None:write_code(slot,n,read_code(candidate,n,entry),entry)
    elif x!=entry:raise Held("new slot state")
    with g.directory(slot) as fd:g.move_noreplace(fd,n,token["fd"],n)
    checkpoint("publish:"+n)
    if slot_entry(root,n)!=entry:raise Held("new path changed")

def apply_code(root,stage_receipt,token,stop,checkpoint=lambda _:None):
    root=Path(root);tx,r,ns,bak,cand=load(root,stage_receipt,token)
    g.assert_old(root,r,token)
    if stop() is not True:raise Held("services not stopped")
    checkpoint("services_stopped")
    g.assert_old(root,r,token);verify_slots(tx,r,cand)
    slot=tx/"work-code"
    for n in sorted(r["managed_new"]):
        after=exact_new_entry(r,cand,n);before=r["old_top"].get(n)
        if before==after:continue
        if before is None:publish_new(root,n,after,cand,slot,token,checkpoint)
        else:replace_existing(root,n,before,after,cand,slot,token,checkpoint)
    if {n:x["sha256"] for n,x in g.verify_mixed_top(root,r).items()}!=g.expected_new_top(r):raise Held("new code map")
    verify_slots(tx,r,cand);g.check_mixed_seals(root,r["old_seals"],ns)
    g.same_tree(root/g.SEALS[0],r["old_seals"][g.SEALS[0]])
    with g.directory(tx) as fd:g.move_noreplace(token["fd"],g.SEALS[0],fd,"old-active-archive")
    checkpoint("old_active_archived")
    g.stage_tree(tx/"new-active-seal",root/g.SEALS[0],ns[g.SEALS[0]],checkpoint,stage_parent=tx)
    g.verify_phase(root,r,ns,"new",token);verify_archived(tx,r)
    check_transitional_policy(root,tx,r,ns,cand,read_plan(tx)["policy_pin"],token)
    checkpoint("new_phase_exact")
    return tx,r,ns

def rollback(root,stage_receipt,token,stop,checkpoint=lambda _:None):
    root=Path(root);tx,r,ns,bak,cand=load(root,stage_receipt,token)
    if stop() is not True:raise Held("rollback services not stopped")
    checkpoint("rollback_services_stopped")
    tx,r,ns,bak,cand=load(root,stage_receipt,token)
    got=g.verify_mixed_top(root,r);slot=tx/"rollback-code"
    for n,x in sorted(got.items()):
        if n in r["preserved_top"]:continue
        old=r["old_top"].get(n)
        if old is None:
            if x!=exact_new_entry(r,cand,n) or slot_entry(root,n)!=x:raise Held("rollback new changed")
            with g.directory(tx/"failed-code") as fd:g.move_noreplace(token["fd"],n,fd,n)
            checkpoint("rollback_new_archived:"+n)
        elif old!=x:replace_existing(root,n,x,old,bak,slot,token,checkpoint)
    verify_slots(tx,r,cand)
    g.restore_seals(root,bak,r,ns,bak/"failed-seals",token,checkpoint)
    g.verify_phase(root,r,ns,"old",token);verify_archived(tx,r)
    checkpoint("old_phase_exact")
    return tx,r,ns

def release(root,stage_receipt,token,phase,policy_check,idle_ready,checkpoint=lambda _:None):
    """Fixture callbacks are mandatory: verify policy and trusted idle service
    handshake without executing live code. Only release after exact phase.
    No fallback to previous legacy seal as a trusted new policy.
    """
    root=Path(root);tx,r,ns,bak,cand=load(root,stage_receipt,token)
    g.verify_phase(root,r,ns,phase,token);verify_archived(tx,r)
    if phase=="new":
        g.same_tree(tx/"old-active-archive",r["old_seals"][g.SEALS[0]])
        check_transitional_policy(root,tx,r,ns,cand,read_plan(tx)["policy_pin"],token)
    if policy_check(phase,tx,r,ns) is not True:raise Held("policy not verified")
    if idle_ready(phase) is not True:raise Held("idle handshake not verified")
    g.verify_phase(root,r,ns,phase,token)
    if policy_check(phase,tx,r,ns) is not True:raise Held("policy changed")
    if idle_ready(phase) is not True:raise Held("idle handshake lost")
    checkpoint("before_release")
    # Revalidate after the final checkpoint too; a noncooperating change
    # must not turn a verified stale phase into a release.
    tx,r,ns,bak,cand=load(root,stage_receipt,token)
    g.verify_phase(root,r,ns,phase,token);verify_archived(tx,r)
    if phase=="new":
        g.same_tree(tx/"old-active-archive",r["old_seals"][g.SEALS[0]])
        check_transitional_policy(root,tx,r,ns,cand,read_plan(tx)["policy_pin"],token)
    if policy_check(phase,tx,r,ns) is not True or idle_ready(phase) is not True:raise Held("final policy or idle mismatch")
    gate(root,token)
    if g.journal_read(root,g.sha(g.json_bytes(r)),PACKAGE_PIN,token)!=r:raise Held("journal changed")
    # Journal unlink is sole release boundary. Success retained transaction
    # archive; no post-release auto-rollback (live data may have changed).
    os.unlink(g.JOURNAL,dir_fd=token["fd"]);os.fsync(token["fd"])
    return True
