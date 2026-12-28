#!/usr/bin/env python3
"""Actual host synthetic conditional descriptor regression, public catalog
only. No invented public allowlist. No owner data/Termux installer/production.
"""
from __future__ import annotations
import hashlib,json,os,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adaptive_actual_descriptor_qa as d
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
import adaptive_managed_stage_qa as a

def h(b):return hashlib.sha256(b).hexdigest()
def put(p,b,mode=0o600):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode)

def snapshot(root):
    return {str(p.relative_to(root)):(p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_mtime_ns,h(p.read_bytes()) if p.is_file() and not p.is_symlink() else None) for p in root.rglob("*")}

def mk_inputs(src):
    old,new,_,_=a.maps_and_delta((src/"maps.json").read_bytes(),(src/"delta.literal").read_bytes())
    raw={n:(src/"old"/n).read_bytes() for n in old}
    assert {n:h(b) for n,b in raw.items()}==old
    for n in d.VARIANTS:raw[n]=raw[n].rstrip(b"\n")+(b"\n\n" if n=="luna_master_system.py" else b"\n")
    for n in d.VARIANTS:assert h(raw[n]) in d.VARIANTS[n] and h(raw[n])!=old[n]
    extras={p.name:p.read_bytes() for p in (src/"extras").iterdir()}
    assert len(extras)==10 and sum(n.endswith(".py") for n in extras)==8 and sum(n.endswith(".sh") for n in extras)==2
    assert all(n in d.EXTRAS and h(b) in d.EXTRAS[n] for n,b in extras.items())
    assert "test_fixture_side_effect.py" not in extras and "fixture_only.sh" not in extras
    docs={p.name:p.read_bytes() for p in (src/"docs").iterdir()}
    assert len(docs)==6 and all(h(b) in d.PUBLIC_DOCS[n] for n,b in docs.items())
    # 196 legacy manifest entries, with actual public bytes for all nested
    # fixture paths too. No synthetic docs as public exceptions.
    nested={}
    for i,n in enumerate(sorted(raw)[:49]):nested[f"legacy/code{i:02d}/{n}"]=raw[n]
    shells=sorted(n for n in extras if n.endswith(".sh"))
    for i in range(19):
        n=shells[i%2];nested[f"legacy/shell{i:02d}/{n}"]=extras[n]
    nested.update({f"legacy/docs/{n}":b for n,b in docs.items()})
    assert len(raw)+len(extras)+len(nested)==196
    previous={p.name:p.read_bytes() for p in (src/"previous").iterdir()}
    assert len(previous)==109
    return old,new,raw,extras,nested,previous

def seed(parent,label,raw,extras,nested,previous):
    root=parent/label;root.mkdir(mode=0o700)
    live={**raw,**extras,**nested}
    for n,b in live.items():put(root/n,b);put(root/g.SEALS[0]/n,b)
    put(root/g.SEALS[0]/"manifest.json",g.json_bytes({"version":"8.0.43","creado":"QA_PUBLIC_FIXTURE","files":{n:h(b) for n,b in live.items()}}))
    if previous is not None:
        for n,b in previous.items():put(root/g.SEALS[1]/n,b)
        put(root/g.SEALS[1]/"manifest.json",g.json_bytes({"version":"8.0.42","creado":"QA_PUBLIC_FIXTURE","files":{n:h(b) for n,b in previous.items()}}))
    for n in g.LOCKS:put(root/n,b"")
    put(root/".env",b"SYNTHETIC_PROTECTED");put(root/"memory.sqlite",b"SYNTHETIC_DB")
    return root

def mutate_manifest(root,seal,n,b,*,create=True):
    p=root/seal/"manifest.json";m=json.loads(p.read_bytes());m["files"][n]=h(b);put(p,g.json_bytes(m))
    if create:put(root/seal/n,b)

def main(src):
    old,new,raw,extras,nested,previous=mk_inputs(src)
    maps=(src/"maps.json").read_bytes();delta=(src/"delta.literal").read_bytes()
    model=Path("/usr/share/tesseract-ocr/5/tessdata/eng.traineddata");binary=Path("/usr/bin/tesseract")
    work=Path(tempfile.mkdtemp(prefix="conditional-public-QA-"))
    passed=0
    def make(label,prev=previous):
        r=seed(work,label,raw,extras,nested,prev);st=work/(label+"-stage");st.mkdir(mode=0o700);return r,st
    def evaluate(r,st,t,**kw):
        return d.evaluate(r,st,maps,delta,model,kw.pop("binary",binary),"HOST_QA",t,**kw)
    def revalidate(r,st,t,receipt):
        return d.revalidate(r,st,maps,delta,model,binary,"HOST_QA",t,receipt)
    # Strict conditional positive, exact reviewed public extra names (not the
    # actual owner shape, which has one more reported .sh).
    r,st=make("positive");before=snapshot(r)
    with g.fixture_locks(r) as t:
        rec=evaluate(r,st,t)
        assert before==snapshot(r) and rec.public_category()=="EVAL_PREPARADO_NO_INSTALADO"
        assert len(rec.transaction_input["managed_actual_old"])==112 and len(rec.transaction_input["managed_new"])==204 and len(rec.transaction_input["preserved_top"])==10
        assert rec.stage.staged_digest=="1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06"
        assert len(rec.old_seals[g.SEALS[0]]["files"])==197
        assert len(rec.old_seals[g.SEALS[1]]["files"])==110
        # Same exact compatible receipt shape for separate transaction adapter.
        old_a,new_a,extras_a=tx.identity(rec.transaction_input)
        cr=g.capture(r,old_a,new_a,extras_a,a.DELTA_PIN,t)
        assert cr["old_seals"]==rec.old_seals and cr["preserved_top"]==dict(rec.base.preserved_top)
        g.assert_stage(st,cr)
        assert rec.runtime["ocr"]["ENG_PIN"]=="PASS" and rec.runtime["machine"]==62
    with g.fixture_locks(r) as t:assert revalidate(r,st,t,rec)
    assert before==snapshot(r)
    passed+=1;print("CONDITIONAL_PUBLIC_ONLY_112_204_10_EXTRAS_196_SEAL_OCR_REVALIDATE_PASS",flush=True)
    # Previous absence is an exact distinct fact, not an unreadable seal.
    r,st=make("previous-absent",None);before=snapshot(r)
    with g.fixture_locks(r) as t:
        rec2=evaluate(r,st,t)
        assert rec2.old_seals[g.SEALS[1]] is None
        assert g.capture(r,*tx.identity(rec2.transaction_input),a.DELTA_PIN,t)["old_seals"][g.SEALS[1]] is None
        assert revalidate(r,st,t,rec2)
    assert snapshot(r)==before
    passed+=1;print("CONDITIONAL_PREVIOUS_ABSENCE_PINNED_PASS",flush=True)
    # Instrumented read wrappers establish no unsupported path opened.
    def negative(label,mutate,categories,*,forbidden_read=(),checkpoint=None,bad_binary=None):
        nonlocal passed
        r,st=make(label);mutate(r);before=snapshot(r)
        reads=[];ar=a.read;gr=g.read_at
        def aw(fd,n,budget):
            reads.append(n);assert n not in forbidden_read,"unexpected unsupported source read"
            return ar(fd,n,budget)
        def gw(fd,n,limit):
            reads.append(n);assert n not in forbidden_read,"unexpected unsupported seal read"
            return gr(fd,n,limit)
        a.read=aw;g.read_at=gw
        try:
            with g.fixture_locks(r) as t:
                try:evaluate(r,st,t,checkpoint=(lambda point:checkpoint(r,point)) if checkpoint else None,**({"binary":bad_binary} if bad_binary else {}))
                except d.Hold as e:assert str(e) in categories,(label,str(e),categories)
                else:raise AssertionError(label+" did not hold")
        finally:a.read=ar;g.read_at=gr
        if checkpoint is None:assert snapshot(r)==before,label
        assert not (r/g.JOURNAL).exists() and not (r/tx.TXN).exists(),label
        passed+=1;print("CONDITIONAL_HELD",label,flush=True)
    extra=next(n for n in extras if n.endswith(".py"));added=next(iter(set(new)-set(old)))
    negative("unknown-third-shell",lambda r:put(r/"owner-local.sh",b"exit 0\n"),{"HELD_UNKNOWN_EXTRA"},forbidden_read=("owner-local.sh",))
    negative("catalog-name-wrong-bytes",lambda r:put(r/extra,b"pass\n"),{"HELD_EXTRA_PUBLIC_HASH"})
    negative("base-semantic",lambda r:put(r/"gestor_keys_luna.py",b"pass\n"),{"HELD_BASE_PUBLIC_HASH","HELD_BASE_SEMANTIC"})
    negative("uncatalogued-LF4",lambda r:put(r/"gestor_keys_luna.py",raw["gestor_keys_luna.py"].rstrip(b"\n")+b"\n"*4),{"HELD_BASE_PUBLIC_HASH"})
    negative("identical-target-collision",lambda r:put(r/added,(src/"new"/added).read_bytes()),{"HELD_DESTINATION_COLLISION"},forbidden_read=(added,))
    negative("directory-target-collision",lambda r:(r/added).mkdir(),{"HELD_DESTINATION_COLLISION"},forbidden_read=(added,))
    negative("symlink-target-collision",lambda r:(r/added).symlink_to(r/".env"),{"HELD_DESTINATION_COLLISION"},forbidden_read=(added,))
    negative("source-permission",lambda r:(r/"gestor_keys_luna.py").chmod(0o666),{"HELD_SOURCE_PERMISSION","HELD_SOURCE_MAP"})
    negative("active-absent",lambda r:shutil.rmtree(r/g.SEALS[0]),{"HELD_ACTIVE_SEAL_MISSING"})
    negative("previous-invalid-not-absent",lambda r:put(r/g.SEALS[1]/"manifest.json",b"{}"),{"HELD_LOCAL_VERIFICATION"})
    negative("legacy-private-member",lambda r:mutate_manifest(r,g.SEALS[0],"legacy/secret_config.py",b"SYNTHETIC_PRIVATE"),{"HELD_LEGACY_UNSUPPORTED_PATH"},forbidden_read=("secret_config.py",))
    negative("legacy-unknown-doc",lambda r:mutate_manifest(r,g.SEALS[0],"legacy/owner_notes.md",b"SYNTHETIC_PRIVATE"),{"HELD_LEGACY_UNSUPPORTED_PATH"},forbidden_read=("owner_notes.md",))
    # Nested unlisted file beneath already expected directory.
    first=next(iter(nested));parent=Path(first).parent
    negative("legacy-unlisted-nested",lambda r:put(r/g.SEALS[0]/parent/"unlisted.py",b"pass\n"),{"HELD_LEGACY_UNLISTED"},forbidden_read=("unlisted.py",))
    negative("previous-private-member",lambda r:mutate_manifest(r,g.SEALS[1],"legacy/token.py",b"SYNTHETIC_PRIVATE"),{"HELD_LEGACY_UNSUPPORTED_PATH"},forbidden_read=("token.py",))
    negative("live-nested-mismatch",lambda r:put(r/first,b"pass\n"),{"HELD_LIVE_SEAL_MISMATCH"})
    negative("requests-dir-shadow",lambda r:put(r/"requests"/"__init__.py",b"pass\n"),{"HELD_IMPORT_SHADOW"},forbidden_read=("__init__.py",))
    negative("json-dir-shadow",lambda r:put(r/"json"/"__init__.py",b"pass\n"),{"HELD_IMPORT_SHADOW"},forbidden_read=("__init__.py",))
    negative("compiled-shadow",lambda r:put(r/"requests.so",b"FOREIGN"),{"HELD_IMPORT_SHADOW"},forbidden_read=("requests.so",))
    negative("foreign-package-shadow",lambda r:put(r/"foreignmod"/"__init__.py",b"pass\n"),{"HELD_IMPORT_SHADOW"},forbidden_read=("__init__.py",))
    negative("old-journal",lambda r:put(r/".luna_transaccion_actualizacion.json",b"{}"),{"HELD_PENDING_TRANSACTION"})
    negative("after-capture-race",lambda r:None,{"HELD_RECEIPT_CHANGED","HELD_SOURCE_MAP"},checkpoint=lambda r,point:put(r/"inventario_luna.py",b"pass\n") if point=="base_captured" else None)
    negative("after-ocr-seal-race",lambda r:None,{"HELD_LEGACY_DIGEST","HELD_RECEIPT_CHANGED","HELD_LOCAL_VERIFICATION"},checkpoint=lambda r,point:put(r/g.SEALS[0]/first,b"pass\n") if point=="ocr_checked" else None)
    negative("wrong-runtime-binary",lambda r:None,{"HELD_RUNTIME_BINARY","HELD_RUNTIME_ELF","HELD_OCR_RUNTIME"},bad_binary=Path("/bin/false"))
    # Revalidate after an explicit stage permission drift, no live changes.
    r,st=make("stage-mode");before=snapshot(r)
    with g.fixture_locks(r) as t:rec3=evaluate(r,st,t)
    (st/"luna.py").chmod(0o644)
    with g.fixture_locks(r) as t:
        try:revalidate(r,st,t,rec3)
        except d.Hold as e:assert str(e)=="HELD_STAGE_CHANGED"
        else:raise AssertionError("stage mode drift")
    assert snapshot(r)==before
    passed+=1;print("CONDITIONAL_HELD_STAGE_MODE_REVALIDATION",flush=True)
    # Tampered private in-memory descriptor cannot change accepted policy.
    r,st=make("receipt-tamper");before=snapshot(r)
    with g.fixture_locks(r) as t:rec4=evaluate(r,st,t)
    rec4.old_seals[g.SEALS[1]]=None
    with g.fixture_locks(r) as t:
        try:revalidate(r,st,t,rec4)
        except d.Hold as e:assert str(e)=="HELD_RECEIPT"
        else:raise AssertionError("receipt tamper")
    assert snapshot(r)==before
    passed+=1;print("CONDITIONAL_HELD_RECEIPT_TAMPER",flush=True)
    assert passed==27,passed
    print("CONDITIONAL_DESCRIPTOR_PUBLIC_ONLY_HOST_QA_PASS",passed,flush=True)

if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit(2)
    main(Path(sys.argv[1]))
