"""Private synthetic end-to-end controller death and separate recovery.
Not an installer, does not read the owner's phone or signing key.
"""
import os,sys,stat,subprocess,tempfile,time,hashlib,hmac,json,fcntl
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
private=Path(__file__).parent
sys.path.insert(0,str(private))
import fixture_helpers as q
import crash_transition_admission_qa as ta
import supervisor_survival_qa as sup
from adaptive_managed_maintenance_qa import ManagedPolicy
g=q.g; m=q.m; code=q.code
descriptor={'managed_actual_old':q.o,'managed_new':q.n,'preserved_top':{}}
stages=("before_code_release","after_code_release")
def environment(root):
    if hasattr(q,"lab_child_env"):return q.lab_child_env(root)
    return {'HOME':str(root),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','TMPDIR':str(root)}
def shell(env):
    return Path(env['PREFIX'])/'bin/sh' if 'LUNA_QA_APP_PREFIX' in env else Path('/bin/sh')
def private_read(path,limit):
    with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,limit)
    if mode!=0o600:raise ta.Held("private receipt mode")
    return raw
def store(path,value,key):
    raw=g.json_bytes(value);ta.write_new(path,raw,0o600)
    ta.write_new(path.with_suffix(".tag"),hmac.digest(key,raw,"sha256"),0o600)
def load(path,key):
    raw=private_read(path,262144);tag=private_read(path.with_suffix(".tag"),32)
    if len(tag)!=32 or not hmac.compare_digest(tag,hmac.digest(key,raw,"sha256")):raise ta.Held("checkpoint authentication")
    value=json.loads(raw,object_pairs_hook=g.unique_pairs)
    if g.json_bytes(value)!=raw:raise ta.Held("checkpoint canonical")
    return value
def key_read(bundle,key_pin):
    if not bundle.name.startswith("luna-recovery-qa.") or bundle.resolve()!=bundle or stat.S_IMODE(bundle.stat().st_mode)!=0o700:raise ta.Held("fixture custody")
    # Separate synthetic owner-controlled identity and pinned ciphertext;
    # neither identity contents nor recovered key is printed or transported.
    env=environment(bundle);prefix=Path(env["PREFIX"]);age=prefix/"bin/age"
    identity=Path(private_read(bundle/"synthetic-identity-ref",4096).decode("utf-8"))
    if identity.parent.name.startswith("luna-recovery-identity-qa.") is not True or identity.name!="identity.txt" or identity.resolve()!=identity or stat.S_IMODE(identity.parent.stat().st_mode)!=0o700:raise ta.Held("identity custody")
    # Verify bounded owner-private regular file, without retaining its bytes.
    assert 0<len(private_read(identity,4096))<=4096
    encrypted=private_read(bundle/"synthetic-recovery.age",8192)
    z=subprocess.run([str(age),"-d","-i",str(identity)],input=encrypted,env=env,capture_output=True,timeout=20)
    if z.returncode!=0:raise ta.Held("synthetic encrypted key authentication")
    key=z.stdout
    if len(key)!=32 or ta.digest(key)!=key_pin:raise ta.Held("independent key pin")
    return key
def controller(bundle,key,stage):
    q.KEY=key
    r=q.seed();closure=q.actual_closure(r,'late' if stage==stages[0] else 'active')
    assert closure.verify() and m.code_map(r)==q.o
    before=m.snapshot(r)
    old_witness=json.loads((r/'old-closure-receipt.json').read_bytes())
    assert old_witness['empty'] and old_witness['closed'] and old_witness['cursor']==before['cursor']==501
    for field in ('owner','history','cursor'):assert old_witness[field+'_sha256']==before['files'][{'owner':m.OWNER,'history':m.HISTORY,'cursor':m.CURSOR}[field]]
    raw=m.canon({'schema':1,'snapshot':before,'bot':42,'closed':True,'empty_cursor':501,'old_pin':m.OLD_PIN,'new_pin':m.NEW_PIN,'new_map_pin':m.NEW_MAP_PIN,'old_map_pin':m.OLD_MAP_PIN,'code_mode':'composed'})
    tag=hmac.digest(key,raw,'sha256')
    env=environment(r)
    a=ta.TransitionAdmission(r,private,closure.verify,env,shell(env),key)
    # Old known writers are drained. The independent orchestrator starts
    # a real isolated runsv while this controller is still alive and CLOSED.
    seals={name:g.tree_snapshot(r/name) for name in g.SEALS}
    with q.joined(r) as (token,lock_verify):
        def verify():lock_verify();return a.verify()
        def checkpoint(_):verify()
        backup,restored,data_tag,data=q.protected_backup(r,verify)
        m.begin(r,raw,tag,key,verify)
        code.prepare(r,q.new,descriptor,token,checkpoint)
        plan=code.read_plan(r/code.TXN)
        a.stage(plan['policy_pin'])
        code.apply_code(r,descriptor,token,verify,checkpoint)
        m.apply(r,raw,tag,key,verify)
        assert q.data_read(r,verify)==data and m.snapshot(r)==before
        receipt=private_read(r/g.JOURNAL,g.MAX_MANIFEST)
        assert ta.digest(g.json_bytes(g.journal_read(r,plan['receipt_sha256'],code.PACKAGE_PIN,token)))==plan['receipt_sha256']
        # All state needed for the distinct recovery process is authenticated
        # and persisted while the actual transaction + admission locks are held.
        ctl={'schema':1,'stage':stage,'pid':os.getpid(),'root':str(r),'admission':str(a.base),
             'old_seals':seals,'identity_anchor':raw.decode('ascii'),'identity_tag':tag.hex(),
             'code_plan_sha':ta.digest(private_read(r/code.TXN/code.PLAN,g.MAX_MANIFEST)),
             'code_receipt_sha':ta.digest(receipt),'backup':str(backup),'data_tag':data_tag.hex(),
             'data_manifest_sha':ta.digest(q.manifest(data)),'known_writers_reaped':True}
        ta.write_new(bundle/"saved-code-receipt.json",receipt,0o600)
        store(bundle/"controller.json",ctl,key)
        if stage==stages[1]:
            code.release(r,descriptor,token,'new',lambda *_:verify(),lambda _:verify(),checkpoint)
            assert not (r/g.JOURNAL).exists() and (r/m.JOURNAL).exists()
        else:assert (r/g.JOURNAL).exists() and (r/m.JOURNAL).exists()
        verify();a.held_attempt('whole_controller_pre_kill')
        print("WHOLE_CONTROLLER_READY_FOR_KILL",stage,flush=True)
        time.sleep(120)
        raise AssertionError("test controller should have been killed")
def reconstruct_admission(base,r,key,closure,env):
    initial=load(base/"initial-receipt.json",key);plan=load(base/"candidate-receipt.json",key)
    if set(initial)!={"schema","root","lock","old","inert","service","old_slot"} or initial['schema']!=1 or initial['root']!=str(r):raise ta.Held("initial receipt schema")
    if set(plan)!=set(initial)|{"new","policy","new_slot"} or any(plan[k]!=v for k,v in initial.items()):raise ta.Held("candidate binding")
    a=ta.TransitionAdmission.__new__(ta.TransitionAdmission)
    a.key=key;a.root=r;a.private=private;a.closure=closure;a.env=env;a.shell=shell(env)
    a.base=base;a.receipt=base/"initial-receipt.json";a.initial=initial;a.plan_receipt=base/"candidate-receipt.json";a.plan=plan
    a.old=initial['old'];a.inert=initial['inert'];a.new=plan['new'];a.current=a.new;a.pin=plan['policy']
    a.old_slot=base/"old-held";a.new_slot=base/"inert-held";a.run=base/"prefix/var/service/luna-actualizaciones/run";a.down=a.run.with_name("down")
    a.lock=base/"admission";a.identity=tuple(initial['lock'])
    if str(a.run)!=initial['service'] or str(a.old_slot)!=initial['old_slot'] or str(a.new_slot)!=plan['new_slot']:raise ta.Held("wrapper path")
    a.fd=os.open(a.lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:fcntl.flock(a.fd,fcntl.LOCK_EX|fcntl.LOCK_NB);a.verify()
    except BaseException:os.close(a.fd);raise
    return a
def recover(bundle,key,stage):
    q.KEY=key
    ctl=load(bundle/"controller.json",key)
    death=load(bundle/"death.json",key)
    if ctl['stage']!=stage or death!={'schema':1,'pid':ctl['pid'],'status':-9,'stage':stage} or ctl['known_writers_reaped'] is not True:raise ta.Held("controller death/closure")
    r=Path(ctl['root']);base=Path(ctl['admission']);env=environment(r)
    survivor=load(bundle/"supervisor.json",key)
    if survivor.get("controller")!=ctl["pid"] or survivor.get("stage")!=stage or survivor.get("wrapper")!=ctl["admission"]:raise ta.Held("supervisor binding")
    receipt_supervisor=survivor["process"]
    if sup.process(receipt_supervisor["pid"],base,env)!=receipt_supervisor:raise ta.Held("supervisor receipt mismatch")
    sup.down(base,env)
    # The fixture orchestrator independently waited for the exact controller
    # child. Old writer reaping was observed and authenticated before kill.
    # No proof of other external processes; this is not physical closure.
    closure=lambda:True
    a=reconstruct_admission(base,r,key,closure,env)
    raw=ctl['identity_anchor'].encode('ascii');tag=bytes.fromhex(ctl['identity_tag'])
    if not hmac.compare_digest(hmac.digest(key,raw,'sha256'),tag):raise ta.Held("identity anchor")
    receipt=private_read(bundle/"saved-code-receipt.json",g.MAX_MANIFEST)
    if ta.digest(receipt)!=ctl['code_receipt_sha']:raise ta.Held("code receipt custody")
    envelope=json.loads(receipt,object_pairs_hook=g.unique_pairs)
    assert set(envelope)=={'receipt','sha256'} and g.json_bytes(envelope)==receipt
    rec=envelope['receipt']
    plan=code.read_plan(r/code.TXN)
    if (ta.digest(private_read(r/code.TXN/code.PLAN,g.MAX_MANIFEST))!=ctl['code_plan_sha'] or plan['receipt_sha256']!=ta.digest(g.json_bytes(rec)) or envelope['sha256']!=plan['receipt_sha256'] or plan['policy_pin']!=a.pin):
        raise ta.Held("transaction plan custody")
    a.held_attempt('after_whole_controller_death')
    with q.joined(r) as (token,lock_verify):
        def verify():lock_verify();return a.verify()
        def checkpoint(_):verify()
        # Verify ALL known data and authenticated isolated copy before any recovery write.
        backup=Path(ctl['backup']);restored=Path(tempfile.mkdtemp(prefix='luna-recovery-restored.'))
        data=q.restore_copy(backup,restored,bytes.fromhex(ctl['data_tag']))
        if ta.digest(q.manifest(data))!=ctl['data_manifest_sha'] or q.data_read(r,verify)!=data:raise ta.Held("data recovery mismatch")
        if rec['old_seals']!=ctl['old_seals'] or rec['managed_old']!=q.o or rec['managed_new']!=q.n:raise ta.Held("code map custody")
        ns=plan['new_seals'];tx=r/code.TXN;cand=tx/"candidate"
        g.verify_phase(r,rec,ns,'new',token)
        code.verify_archived(tx,rec);code.verify_slots(tx,rec,cand)
        code.check_policy_receipt(r,tx,rec,ns,cand,a.pin)
        # All code, data, identity and external admission preflights passed.
        # Close only the exact independently authenticated still-live supervisor.
        sup.reclaim(base,env,receipt_supervisor)
        store(bundle/"supervisor-exit.json",{"pid":receipt_supervisor["pid"],"controller":ctl["pid"],"stage":stage,"pidfd_exit":True},key)
        if stage==stages[0]:
            assert private_read(r/g.JOURNAL,g.MAX_MANIFEST)==receipt
            code.rollback(r,descriptor,token,verify,checkpoint)
            a.rollback_wrapper()
            code.release(r,descriptor,token,'old',lambda *_:verify(),lambda _:verify(),checkpoint)
            m.finish(r,raw,tag,key,verify,'rollback')
            assert m.code_map(r)==q.o
        else:
            assert not os.path.lexists(r/g.JOURNAL)
            m.finish(r,raw,tag,key,verify,'commit')
            assert m.code_map(r)==q.n
        assert q.data_read(r,verify)==data
        a.held_attempt('after_recovered_journals_before_unlock')
    if stage==stages[0]:
        a.restore_old();q.child(r,'test_old_normal.py',r,'resume')
        assert (r/m.CURSOR).read_text()=='503'
        q.child(r,'channel_worker.py','resume','8.0.43')
        print("WHOLE_CONTROLLER_DEATH_ROLLBACK_OLD_NORMAL_PASS",flush=True)
    else:
        q.child(r,'test_new_normal.py')
        assert (r/m.CURSOR).read_text()=='506'
        # Reopen only after both journals and exclusive locks are gone;
        # use actual new runsv, not a direct stand-in for admission.
        a.verify();pol=ManagedPolicy.load(r,r/code.TXN/code.POLICY,a.pin,code.PACKAGE_PIN)
        assert pol.ready() is True and a.current==a.new
        os.pwrite(a.fd,b"OPEN\n",0);os.ftruncate(a.fd,5);os.fsync(a.fd)
        fcntl.flock(a.fd,fcntl.LOCK_UN);os.close(a.fd)
        sup.new_once(base,env)
        print("WHOLE_CONTROLLER_DEATH_RESUME_COMMIT_NEW_NORMAL_PASS",flush=True)
def orchestrate():
    for stage in stages:
        bundle=Path(tempfile.mkdtemp(prefix='luna-recovery-qa.'))
        key=os.urandom(32);pin=ta.digest(key)
        env=environment(bundle);prefix=Path(env["PREFIX"]);age=prefix/"bin/age";keygen=prefix/"bin/age-keygen"
        assert age.is_file() and keygen.is_file() and os.access(age,os.X_OK) and os.access(keygen,os.X_OK)
        ident_dir=Path(tempfile.mkdtemp(prefix="luna-recovery-identity-qa."));identity=ident_dir/"identity.txt"
        z=subprocess.run([str(keygen),"-o",str(identity)],env=env,capture_output=True,timeout=20)
        assert z.returncode==0 and 0<len(private_read(identity,4096))<=4096
        z=subprocess.run([str(keygen),"-y",str(identity)],env=env,capture_output=True,timeout=20)
        recipient=z.stdout.decode("ascii").strip()
        assert z.returncode==0 and recipient.startswith("age1")
        z=subprocess.run([str(age),"-r",recipient],input=key,env=env,capture_output=True,timeout=20)
        assert z.returncode==0 and z.stdout.startswith(b"age-encryption.org/v1\n")
        ta.write_new(bundle/"synthetic-recovery.age",z.stdout,0o600)
        ta.write_new(bundle/"synthetic-identity-ref",str(identity).encode(),0o600)
        assert not os.path.lexists(bundle/"synthetic-recovery.key") and key_read(bundle,pin)==key
        print("SYNTHETIC_AGE_ENCRYPTED_KEY_CUSTODY_VERIFIED",stage,flush=True)
        base=[sys.executable,'-I','-S','-B',str(Path(__file__)),str(q.old),str(q.new),str(q.old42)]
        env=environment(bundle);args=[str(bundle),pin,stage]
        p=subprocess.Popen([*base,'controller',*args],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        server=None;fd=None
        try:
            try:
                until=time.monotonic()+120
                while True:
                    assert p.poll() is None and time.monotonic()<until
                    line=p.stdout.readline()
                    print(line,end='',flush=True)
                    if line.strip()=="WHOLE_CONTROLLER_READY_FOR_KILL "+stage:break
                ctl=load(bundle/"controller.json",key)
                assert ctl['pid']==p.pid
                r=Path(ctl["root"]);gate=Path(ctl["admission"]);senvenv=environment(r)
                ap=load(gate/"candidate-receipt.json",key)
                assert ta.entry(gate/"prefix/var/service/luna-actualizaciones/run")==ap["new"]
                server,superlog,sreceipt=sup.start(gate,senvenv,"surviving-runsv")
                fd=q.verified_pidfd(server.pid)
                assert p.poll() is None and not sup.ready(fd)
                store(bundle/"supervisor.json",{"controller":p.pid,"stage":stage,"wrapper":str(gate),"process":sreceipt},key)
                print("INDEPENDENT_RUNSV_LIVE_BEFORE_CONTROLLER_KILL",stage,flush=True)
                p.kill();p.communicate(timeout=10);assert p.returncode==-9
                store(bundle/"death.json",{'schema':1,'pid':p.pid,'status':-9,'stage':stage},key)
                print("WHOLE_CONTROLLER_SIGKILL_REAPED",stage,flush=True)
            finally:
                if p.poll() is None:p.kill();p.communicate(timeout=10)
            # Real runsv independently remains live after controller death.
            # Durable closure alone blocks a genuine once command during the gap.
            r=Path(ctl['root']);gate=Path(ctl['admission'])
            run=gate/"prefix/var/service/luna-actualizaciones/run"
            ap=load(gate/"candidate-receipt.json",key);assert ta.entry(run)==ap['new']
            state=r/"estado_actualizaciones.json";before=state.read_bytes()
            assert server.poll() is None and not sup.ready(fd) and sup.process(server.pid,gate,senvenv)==sreceipt
            delta=sup.once(gate,senvenv,superlog,sreceipt,fd,"ADMISSION_HELD")
            assert "ADMISSION_SHARED_LEASE_ACQUIRED" not in delta and state.read_bytes()==before
            print("DURABLE_GATE_REFUSES_WITH_NO_CONTROLLER_PROCESS",stage,flush=True)
            print("SURVIVING_RUNSV_ACTUAL_ONCE_REFUSED",stage,flush=True)
            # New process with an intentionally wrong pinned key must refuse
            # before any recovery action. Key contents never emitted.
            z=subprocess.run([*base,'recover',str(bundle),'0'*64,stage],env=env,capture_output=True,text=True,timeout=60)
            assert z.returncode!=0 and 'independent key pin' in z.stderr
            print("RECOVERY_WRONG_INDEPENDENT_KEY_PIN_HELD",stage,flush=True)
            assert server.poll() is None and not sup.ready(fd)
            if stage==stages[0]:
                # Authentic receipt with wrong start identity, valid MAC: must reject.
                sfile=bundle/"supervisor.json";stag=sfile.with_suffix(".tag")
                goodraw=sfile.read_bytes();goodtag=stag.read_bytes();val=load(sfile,key)
                val["process"]["start"]+=1;bad=g.json_bytes(val)
                sfile.write_bytes(bad);stag.write_bytes(hmac.digest(key,bad,"sha256"))
                z=subprocess.run([*base,'recover',*args],env=env,capture_output=True,text=True,timeout=60)
                assert z.returncode!=0 and "supervisor receipt mismatch" in z.stderr
                assert server.poll() is None and not sup.ready(fd) and state.read_bytes()==before
                sfile.write_bytes(goodraw);stag.write_bytes(goodtag)
                print("RECOVERY_WRONG_SUPERVISOR_IDENTITY_HELD",flush=True)
                encrypted=bundle/"synthetic-recovery.age"
                good_cipher=encrypted.read_bytes()
                encrypted.write_bytes(good_cipher[:-1]+bytes([good_cipher[-1]^1]))
                z=subprocess.run([*base,'recover',*args],env=env,capture_output=True,text=True,timeout=60)
                assert z.returncode!=0 and 'synthetic encrypted key authentication' in z.stderr
                assert state.read_bytes()==before and private_read(gate/"admission",8)==b"CLOSED\n"
                encrypted.write_bytes(good_cipher)
                print("RECOVERY_TAMPERED_AGE_CIPHERTEXT_HELD",flush=True)
                # Test unknown live code on the synthetic copy only. A complete
                # new recovery controller must refuse without altering active
                # code, journals, identity or channel state.
                f=r/"telegram_luna.py";good=f.read_bytes();f.write_bytes(good+b"\n# corrupt synthetic fixture\n")
                captured=(m.code_map(r),private_read(r/g.JOURNAL,g.MAX_MANIFEST),private_read(r/m.JOURNAL,8192),q.snapshot_data(r))
                z=subprocess.run([*base,'recover',*args],env=env,capture_output=True,text=True,timeout=120)
                assert z.returncode!=0 and ('unknown live source' in z.stderr or 'unknown' in z.stderr or 'changed' in z.stderr),(z.stdout,z.stderr)
                assert captured==(m.code_map(r),private_read(r/g.JOURNAL,g.MAX_MANIFEST),private_read(r/m.JOURNAL,8192),q.snapshot_data(r))
                assert state.read_bytes()==before and private_read(gate/"admission",8)==b"CLOSED\n"
                assert server.poll() is None and not sup.ready(fd)
                f.write_bytes(good) # restore exact synthetic fixture before positive case
                assert m.code_map(r)==q.n
                print("RECOVERY_UNKNOWN_CODE_HELD_ACTIVE_UNCHANGED",flush=True)
            z=subprocess.run([*base,'recover',*args],env=env,capture_output=True,text=True,timeout=120)
            print(z.stdout,end='',flush=True)
            if z.returncode!=0:
                for line in z.stderr.splitlines()[-12:]:
                    for i in range(0,min(len(line),1600),200):print("RECOVERY_DIAGNOSTIC",line[i:i+200],flush=True)
                raise AssertionError("independent recovery process failed")
            assert load(bundle/"supervisor-exit.json",key)=={"pid":server.pid,"controller":ctl["pid"],"stage":stage,"pidfd_exit":True}
            assert sup.ready(fd,15000);server.wait(timeout=15);assert server.returncode==0
            print("INDEPENDENT_SURVIVING_RUNSV_REAPED_BY_ORCHESTRATOR",stage,flush=True)
        finally:
            if server is not None and server.poll() is None:
                server.terminate();server.wait(timeout=10)
            if fd is not None:os.close(fd)
if __name__=="__main__":
    if len(sys.argv)==4:orchestrate()
    else:
        mode,bundle,pin,stage=sys.argv[4:];bundle=Path(bundle);assert stage in stages
        key=key_read(bundle,pin)
        if mode=='controller':controller(bundle,key,stage)
        elif mode=='recover':recover(bundle,key,stage)
        else:raise ta.Held("mode")
