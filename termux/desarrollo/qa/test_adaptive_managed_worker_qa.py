#!/usr/bin/env python3
"""Actual worker-boundary host QA with exact public-only synthetic fixture.
Fresh process for each worker. No actual Telegram/credentials/provider.
"""
import fcntl,json,os,stat,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adaptive_actual_descriptor_qa as descriptor
import adaptive_managed_stage_qa as stage
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_managed_worker_qa as w
import adaptive_code_transaction_qa as tx
import test_adaptive_actual_descriptor_qa as f

def put(p,b):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)

def seal(root,name,files,version):
    d=root/name;d.mkdir(mode=0o700);manifest={}
    for n,b in files.items():put(d/n,b);manifest[n]=g.sha(b)
    put(d/"manifest.json",g.json_bytes({"version":version,"creado":"QA_PUBLIC_WORKER_FIXTURE","files":manifest}))

def fixture(work,label,source,target,expected):
    base=work/label;base.mkdir(mode=0o700);root=base/"luna";root.mkdir(mode=0o700)
    managed={p.name:p.read_bytes() for p in target.iterdir()}
    assert {n:g.sha(b) for n,b in managed.items()}==expected
    extras={p.name:p.read_bytes() for p in (source/"extras").iterdir()}
    assert len(extras)==10 and all(g.sha(b) in descriptor.EXTRAS[n] for n,b in extras.items())
    previous={p.name:p.read_bytes() for p in (source/"previous").iterdir()}
    for n,b in {**managed,**extras}.items():put(root/n,b)
    seal(root,g.SEALS[0],managed,"8.0.44");seal(root,g.SEALS[1],previous,"8.0.42")
    prev=g.tree_snapshot(root/g.SEALS[1])
    for n in g.LOCKS:put(root/n,b"")
    put(root/tx.LAB_MARK,tx.LAB_MARK_RAW);put(root/".env",w.FIXTURE_ENV);put(root/".telegram_owner",str(w.OWNER).encode())
    put(root/".luna_pausar_actualizaciones",b"QA existing pause")
    put(root/"memoria_privada.json",b'{"qa":"keep-exact"}\n');put(root/"memoria_telegram_offset.json",b"499")
    put(root/"model.gguf",b"GGUF_SYNTHETIC_PROTECTED")
    prefix=base/"prefix";prefix.mkdir(mode=0o700)
    modes={n:x["mode"] for n,x in g.top_snapshot(root).items()}
    value=m.make_policy(expected,{n:g.sha(b) for n,b in extras.items()},stage.DELTA_PIN,prev,modes)
    path=base/"policy.json";pin=m.save_policy(path,value)
    return root,prefix,path,pin,prev

def protected(root,prev):
    return {"top":g.top_snapshot(root),"private":{n:(root/n).read_bytes() for n in (".env",".telegram_owner",".luna_pausar_actualizaciones","memoria_privada.json","model.gguf")},"previous":prev}

def assert_protected(root,x):
    assert g.top_snapshot(root)==x["top"] and {n:(root/n).read_bytes() for n in x["private"]}==x["private"]
    g.same_tree(root/g.SEALS[1],x["previous"])

def child(mode,root,prefix,path,pin):
    policy=m.ManagedPolicy.load(root,path,pin,stage.DELTA_PIN)
    if mode=="pending":
        try:w.run_telegram_fixture(policy)
        except (w.WorkerHeld,m.PolicyHeld,g.Held):
            assert "telegram_luna" not in sys.modules
            print("ACTUAL_MANAGED_WORKER_PENDING_NO_IMPORT",flush=True);return
        raise AssertionError("pending worker allowed")
    if mode=="duplicate":
        # Actual independent file description takes the original consumer
        # lock. Real TelegramBot initialization must not occur/consume.
        pathlock=root/".luna_telegram.lock";put(pathlock,b"")
        fd=os.open(pathlock,os.O_RDWR|os.O_NOFOLLOW)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:w.run_telegram_fixture(policy)
            except RuntimeError as e:
                if type(e).__name__!="LunaError":raise
                if "otra copia" not in str(e):raise
                print("ACTUAL_MANAGED_WORKER_DUPLICATE_CONSUMER_HELD",flush=True);return
            raise AssertionError("duplicate consumer allowed")
        finally:os.close(fd)
    if mode=="auto":result=w.run_automejora_fixture(policy,prefix)
    elif mode=="telegram":result=w.run_telegram_fixture(policy)
    else:raise AssertionError(mode)
    print("ACTUAL_MANAGED_WORKER_"+mode.upper(),json.dumps(result,sort_keys=True,ensure_ascii=False),flush=True)

def main(source,target):
    # Reconstruct the exact stage map from old/new public sources and
    # trailing-LF-preserved raw facts, never baseline against current target.
    old,new,raw,extras,nested,previous=f.mk_inputs(source)
    expected=dict(new)
    for n in ("inventario_luna.py","nube_luna.py"):expected[n]=g.sha(raw[n])
    assert stage.digest(expected)=="1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06"
    work=Path(tempfile.mkdtemp(prefix="actual-managed-worker-qa-"))
    for mode in ("pending","duplicate","auto","telegram"):
        root,prefix,path,pin,prev=fixture(work,mode,source,target,expected)
        x=protected(root,prev)
        if mode=="pending":put(root/g.JOURNAL,b"SYNTHETIC_PENDING")
        result=subprocess.run([sys.executable,"-I","-B",__file__,"--child",mode,str(root),str(prefix),str(path),pin],capture_output=True,text=True,timeout=240)
        print(result.stdout.strip(),flush=True)
        if result.returncode:
            print(result.stderr[-5000:],flush=True);raise AssertionError((mode,result.returncode))
        assert_protected(root,x)
        if mode=="auto":
            assert (root/"estado_automejora.json").is_file() and (root/"memoria_telegram_offset.json").read_bytes()==b"499"
            assert "actual_suite" in result.stdout and "periodic_held" in result.stdout
        elif mode=="telegram":
            assert (root/"memoria_telegram_offset.json").read_bytes()==b"501" and "durable_cursor" in result.stdout
        else:
            assert (root/"memoria_telegram_offset.json").read_bytes()==b"499" and not (root/"estado_entrega_telegram.json").exists()
    print("ACTUAL_MANAGED_WORKER_ENTRY_HOST_QA_PASS_NO_REAL_SERVICE",flush=True)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--child":child(sys.argv[2],*map(Path,sys.argv[3:6]),sys.argv[6])
    elif len(sys.argv)==3:main(Path(sys.argv[1]),Path(sys.argv[2]))
    else:raise SystemExit(2)
