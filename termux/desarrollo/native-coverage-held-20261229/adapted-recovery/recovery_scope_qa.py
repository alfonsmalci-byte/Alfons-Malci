"""Fresh-process recovery of synthetic adapted transaction and external scope.
Host QA only. No user files, supervisor proof, service install or production gate.
"""
import os,sys,stat,subprocess,tempfile,time,hashlib,hmac,json,fcntl
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
import fixture_helpers as q
import crash_transition_admission_qa as ta
import external_key_state_qa as ex
import adaptive_identity_profile_qa as ap
import supervisor_survival_qa as sup
import integrated_key_role_qa as keys
g=q.g;m=q.m;code=q.code
def read_private(path,limit):
    with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,limit)
    if mode!=0o600:raise ta.Held('receipt mode')
    return raw
def put(path,raw):
    ta.write_new(path,raw,0o600)
def store(path,value,key):
    raw=g.json_bytes(value);put(path,raw);put(path.with_suffix('.tag'),hmac.digest(key,raw,'sha256'))
def read_signed(path,key,limit=g.MAX_MANIFEST):
    raw=read_private(path,limit);tag=read_private(path.with_suffix('.tag'),32)
    if len(tag)!=32 or not hmac.compare_digest(tag,hmac.digest(key,raw,'sha256')):raise ta.Held('receipt MAC')
    doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
    if g.json_bytes(doc)!=raw:raise ta.Held('receipt canonical')
    return doc,raw
def fixture_path(p,prefix):
    path=Path(p)
    if path.resolve(strict=True)!=path or not path.name.startswith(prefix):raise ta.Held('fixture path')
    with g.directory(path) as fd:g.owner_dir(os.fstat(fd))
    return path
def key_read(bundle,key_pin):
    if len(key_pin)!=64 or not g.DIGEST.fullmatch(key_pin):raise ta.Held('independent key pin')
    fixture_path(str(bundle),'luna-key-recovery-')
    env=q.lab_child_env(bundle);age=Path(env['PREFIX'])/'bin/age'
    identity=Path(read_private(bundle/'synthetic-identity-ref',4096).decode('utf-8'))
    fixture_path(str(identity.parent),'luna-recovery-identity-qa.')
    if identity.name!='identity.txt' or identity.resolve()!=identity or not 0<len(read_private(identity,4096))<=4096:raise ta.Held('identity custody')
    encrypted=read_private(bundle/'synthetic-recovery.age',8192)
    z=subprocess.run([str(age),'-d','-i',str(identity)],input=encrypted,env=env,capture_output=True,timeout=20)
    if z.returncode!=0:raise ta.Held('synthetic encrypted key authentication')
    if len(z.stdout)!=32 or m.sha(z.stdout)!=key_pin:raise ta.Held('independent key pin')
    return z.stdout
def role_check(ctl,key,profile,root):
    role_dir=fixture_path(ctl['watcher_role'],'luna-key-admission-')
    home=fixture_path(ctl['watcher_home'],'luna-key-home-')
    role,raw=read_signed(role_dir/'role.json',key,8192)
    if set(role)!={'pid','start','exe','uid','argv_sha','source','home','worker'} or m.sha(raw)!=ctl['role_pin'] or role['uid']!=os.getuid() or role['source']!=profile['managed_old']['gestor_keys_luna.py'] or role['home']!=list(ex.identity(home.stat())) or role['worker']!=m.sha((here/'key_watcher_worker.py').read_bytes()):raise ta.Held('role binding')
    if ctl['role_observed']!={'pidfd_exit':True,'parent_reap':0}:raise ta.Held('role exit not observed')
    if type(role['pid']) is not int or role['pid']<1 or type(role['start']) is not int or role['start']<1:raise ta.Held('role PID schema')
    # The authenticated controller observed exit and reaped this exact child;
    # reject a live process with that original identity. Never signal a PID.
    try:
        text=(Path('/proc')/str(role['pid'])/'stat').read_text()
    except FileNotFoundError:pass
    else:
        if int(text[text.rfind(')')+2:].split()[19])==role['start']:raise ta.Held('original role still present')
    return home
def reconstruct(base,r,key,closure,env):
    initial,_=read_signed(base/'initial-receipt.json',key)
    plan,_=read_signed(base/'candidate-receipt.json',key)
    if set(initial)!={'schema','root','lock','old','inert','service','old_slot'} or initial['schema']!=1 or initial['root']!=str(r):raise ta.Held('initial binding')
    if set(plan)!=set(initial)|{'new','policy','new_slot'} or any(plan[k]!=v for k,v in initial.items()):raise ta.Held('candidate binding')
    a=ta.TransitionAdmission.__new__(ta.TransitionAdmission)
    a.key=key;a.root=r;a.private=here;a.closure=closure;a.env=env;a.shell=Path(env['PREFIX'])/'bin/sh'
    a.base=base;a.receipt=base/'initial-receipt.json';a.initial=initial;a.plan_receipt=base/'candidate-receipt.json';a.plan=plan
    a.old=initial['old'];a.inert=initial['inert'];a.new=plan['new'];a.current=a.new;a.pin=plan['policy']
    a.old_slot=base/'old-held';a.new_slot=base/'inert-held';a.run=base/'prefix/var/service/luna-actualizaciones/run';a.down=a.run.with_name('down')
    a.lock=base/'admission';a.identity=tuple(initial['lock'])
    if str(a.run)!=initial['service'] or str(a.old_slot)!=initial['old_slot'] or str(a.new_slot)!=plan['new_slot']:raise ta.Held('wrapper path')
    a.fd=os.open(a.lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:fcntl.flock(a.fd,fcntl.LOCK_EX|fcntl.LOCK_NB);a.verify()
    except BaseException:os.close(a.fd);raise
    return a
def reap_binding(bundle,key,ctl,phase,recovery_pid,parent_pid):
    a,araw=read_signed(bundle/'supervisor.json',key)
    b,braw=read_signed(bundle/'key-start.json',key)
    exits={}
    for role,original,name,raw in (
            ('channel',a['process'],'supervisor-exit.json',araw),
            ('keys',b['supervisor']['process'],'key-supervisor-exit.json',braw)):
        result,exitraw=read_signed(bundle/name,key)
        if result!={'pid':original['pid'],'controller':ctl['pid'],'phase':phase,'pidfd_exit':True}:raise ta.Held('exit binding')
        exits[role]={'pid':original['pid'],'start':original['start'],'start_receipt_sha':m.sha(raw),'exit_receipt_sha':m.sha(exitraw)}
    return {'schema':1,'controller':ctl['pid'],'phase':phase,'recovery_pid':recovery_pid,'parent_pid':parent_pid,'roles':exits}
def verify_parent_reap(path,key,req,request_raw):
    doc,_=read_signed(path,key)
    want={'schema':1,'request':req,'request_sha':m.sha(request_raw),'wait_status':{'channel':0,'keys':0}}
    if doc!=want:raise ta.Held('parent reap binding')
    for role in req['roles'].values():
        keys.original_gone(role)
    return True
def await_parent_reap(bundle,key,ctl,phase,verify,admission):
    req=reap_binding(bundle,key,ctl,phase,os.getpid(),os.getppid())
    store(bundle/'parent-reap-request.json',req,key)
    _,request_raw=read_signed(bundle/'parent-reap-request.json',key)
    valid=bundle/'parent-reap.json'
    try:verify_parent_reap(valid,key,req,request_raw)
    except FileNotFoundError:pass
    else:raise AssertionError('preexisting parent reap admitted')
    assert verify() and os.pread(admission.fd,8,0)==b'CLOSED\n'
    # The receipt is absent, so no normal route can start. Wait for the
    # actual parent, never treat a PIDFD exit alone as parent reap.
    print('PARENT_REAP_ABSENT_HELD',phase,flush=True)
    end=time.monotonic()+35
    while not (bundle/'parent-reap-ready').exists():
        if time.monotonic()>=end:raise ta.Held('parent reap timeout')
        time.sleep(.025)
    assert read_private(bundle/'parent-reap-ready',0)==b''
    for name,error in (('parent-reap-bad-mac.json','receipt MAC'),('parent-reap-wrong-pid.json','parent reap binding'),('parent-reap-incomplete.json','parent reap binding')):
        try:verify_parent_reap(bundle/name,key,req,request_raw)
        except ta.Held as err:assert error in str(err),(name,str(err))
        else:raise AssertionError('invalid parent reap admitted')
        assert verify() and os.pread(admission.fd,8,0)==b'CLOSED\n'
    print('PARENT_REAP_MAC_PID_MISSING_ROLE_HELD',phase,flush=True)
    assert verify_parent_reap(valid,key,req,request_raw)
    assert read_signed(bundle/'parent-reap-request.json',key)==(req,request_raw)
    assert verify() and os.pread(admission.fd,8,0)==b'CLOSED\n'
    print('PARENT_REAP_BOTH_EXACT_VERIFIED_BEFORE_NORMAL',phase,flush=True)
def recovered(bundle,key,phase):
    q.KEY=key
    ctl,_=read_signed(bundle/'controller.json',key)
    death,_=read_signed(bundle/'death.json',key)
    assert ctl['schema']==1 and ctl['phase']==phase and death=={'schema':1,'pid':ctl['pid'],'phase':phase,'status':-9}
    r=fixture_path(ctl['root'],'luna-old-normal-home.');base=fixture_path(ctl['admission'],'luna-admission-qa.')
    profile=ctl['profile'];old,new,extra,seals=ap.validate(profile);pin=ap.pin(profile);q.o={**old,**extra}
    descriptor={'managed_actual_old':old,'managed_new':new,'preserved_top':extra}
    env=q.lab_child_env(r)
    raw=ctl['identity'].encode('ascii');tag=bytes.fromhex(ctl['identity_tag'])
    if not hmac.compare_digest(tag,hmac.digest(key,raw,'sha256')) or json.loads(raw)['adaptation_pin']!=pin:raise ta.Held('identity anchor')
    survivor,_=read_signed(bundle/'supervisor.json',key)
    if survivor.get('controller')!=ctl['pid'] or survivor.get('phase')!=phase or survivor.get('wrapper')!=str(base):raise ta.Held('supervisor binding')
    receipt_sup=survivor['process']
    if sup.process(receipt_sup['pid'],base,env)!=receipt_sup:raise ta.Held('supervisor receipt mismatch')
    sup.down(base,env)
    keyrole=keys.Recovery(ctl,key,profile,r,bundle);home=keyrole.home
    def closed():return keyrole.verify()
    a=reconstruct(base,r,key,closed,env)
    code_raw=read_private(bundle/'code-receipt.json',g.MAX_MANIFEST)
    if m.sha(code_raw)!=ctl['code_receipt_sha']:raise ta.Held('code receipt custody')
    envelope=json.loads(code_raw,object_pairs_hook=g.unique_pairs)
    rec=envelope['receipt'];plan=code.read_plan(r/code.TXN)
    if g.json_bytes(envelope)!=code_raw or set(envelope)!={'receipt','sha256'} or envelope['sha256']!=plan['receipt_sha256'] or m.sha(g.json_bytes(rec))!=plan['receipt_sha256'] or m.sha(read_private(r/code.TXN/code.PLAN,g.MAX_MANIFEST))!=ctl['plan_sha'] or a.pin!=plan['policy_pin']:raise ta.Held('code plan custody')
    if (rec['managed_old'],rec['managed_new'],rec['preserved_top'],rec['old_seals'])!=(old,new,extra,seals):raise ta.Held('adapted plan scope')
    scope_dir=fixture_path(ctl['scope_dir'],'luna-key-scope-');backup=fixture_path(ctl['external_backup'],'luna-key-copy-')
    with q.joined(r) as (token,lock_verify):
        def base_verify():lock_verify();return a.verify()
        scope,scope_raw=read_signed(scope_dir/'scope.json',key,8192)
        ext_raw=read_private(backup/'manifest.json',8192)
        extag=bytes.fromhex(scope['external_tag'])
        if m.sha(scope_raw)!=ctl['scope_pin'] or scope!={'schema':1,'adaptation':pin,'identity_anchor_sha':m.sha(raw),'role':ctl['role_pin'],'external_manifest_sha':m.sha(ext_raw),'external_tag':extag.hex()}:raise ta.Held('external scope binding')
        restore=Path(tempfile.mkdtemp(prefix='luna-key-restore-'))
        extdata=ex.restore(backup,restore,ext_raw,extag,key,pin,ctl['role_pin'])
        expected=(json.loads(ext_raw)['state'],extdata)
        def verify():
            assert base_verify() and ex.snapshot(home,base_verify)==expected
            assert read_signed(scope_dir/'scope.json',key,8192)==(scope,scope_raw)
            assert ex.verified_copy(backup,ext_raw,extag,key,pin,ctl['role_pin'])==extdata
            return True
        verify()
        restored=Path(tempfile.mkdtemp(prefix='luna-recovery-restored.'))
        data=q.restore_copy(fixture_path(ctl['data_backup'],'luna-'),restored,bytes.fromhex(ctl['data_tag']))
        if m.sha(q.manifest(data))!=ctl['data_map_sha'] or q.data_read(r,verify)!=data:raise ta.Held('data mismatch')
        ns=plan['new_seals'];tx=r/code.TXN;cand=tx/'candidate'
        g.verify_phase(r,rec,ns,'new',token)
        code.verify_archived(tx,rec);code.verify_slots(tx,rec,cand);code.check_policy_receipt(r,tx,rec,ns,cand,a.pin)
        a.held_attempt('fresh_adapted_recovery')
        print('FRESH_RECOVERY_ROLE_EXTERNAL_SCOPE_DATA_AND_CODE_VERIFIED',phase,flush=True)
        keyrole.reclaim()
        sup.reclaim(base,env,receipt_sup)
        store(bundle/'supervisor-exit.json',{'pid':receipt_sup['pid'],'controller':ctl['pid'],'phase':phase,'pidfd_exit':True},key)
        if phase=='rollback':
            assert read_private(r/g.JOURNAL,g.MAX_MANIFEST)==code_raw
            code.rollback(r,descriptor,token,verify);a.rollback_wrapper()
            code.release(r,descriptor,token,'old',lambda *_:verify(),lambda _:verify())
            m.finish(r,raw,tag,key,verify,'rollback',profile=profile)
            assert m.code_map(r)==q.o
        else:
            assert not os.path.lexists(r/g.JOURNAL)
            m.finish(r,raw,tag,key,verify,'commit',profile=profile)
            assert m.code_map(r)=={**new,**extra}
        assert q.data_read(r,verify)==data and verify()
        a.held_attempt('fresh_adapted_recovery_both_closed')
        await_parent_reap(bundle,key,ctl,phase,verify,a)
    from normal_telegram_supervisor_qa import normal as normal_telegram
    normal_telegram(r,bundle,ctl,profile,phase,plan,key,lambda:keyrole.verify() and a.verify())
    if phase=='commit':
        from normal_maintenance_supervisor_qa import normal as normal_maintenance
        normal_maintenance(r,bundle,ctl,profile,phase,plan,key,lambda:keyrole.verify() and a.verify())
    if phase=='rollback':
        a.restore_old()
        assert (r/m.CURSOR).read_text()=='503'
        q.child(r,'channel_worker.py','resume','8.0.43')
        source='old';worker_pin=old['gestor_keys_luna.py']
    else:
        assert (r/m.CURSOR).read_text()=='511'
        from adaptive_managed_maintenance_qa import ManagedPolicy
        a.verify();pol=ManagedPolicy.load(r,r/code.TXN/code.POLICY,a.pin,code.PACKAGE_PIN)
        assert pol.ready() is True and a.current==a.new
        os.pwrite(a.fd,b'OPEN\n',0);os.ftruncate(a.fd,5);os.fsync(a.fd)
        fcntl.flock(a.fd,fcntl.LOCK_UN);os.close(a.fd)
        sup.new_once(base,env);source='new';worker_pin=plan['policy_pin']
    from normal_key_supervisor_qa import normal
    normal(keyrole,profile,phase,plan,extdata,key)
    assert ex.snapshot(home,closed)[1]==extdata
    print('FRESH_ADAPTED_CONTROLLER_DEATH_RECOVERED_NORMAL_WATCHER',phase,flush=True)
    keyrole.close()
def orchestrate():
    assert os.environ.get('LUNA_QA_APP_PREFIX')=='/data/data/com.termux/files/usr' and os.getuid()>=10000
    prefix=Path(os.environ['PREFIX']);age=prefix/'bin/age';keygen=prefix/'bin/age-keygen'
    for phase in ('commit',):
        bundle=Path(tempfile.mkdtemp(prefix='luna-key-recovery-'));key=os.urandom(32);pin=m.sha(key)
        env=q.lab_child_env(bundle)
        ident_dir=Path(tempfile.mkdtemp(prefix='luna-recovery-identity-qa.'));identity=ident_dir/'identity.txt'
        z=subprocess.run([str(keygen),'-o',str(identity)],env=env,capture_output=True,timeout=20)
        assert z.returncode==0 and 0<len(read_private(identity,4096))<=4096
        z=subprocess.run([str(keygen),'-y',str(identity)],env=env,capture_output=True,timeout=20)
        recipient=z.stdout.decode('ascii').strip();assert z.returncode==0 and recipient.startswith('age1')
        z=subprocess.run([str(age),'-r',recipient],input=key,env=env,capture_output=True,timeout=20)
        assert z.returncode==0 and z.stdout.startswith(b'age-encryption.org/v1\n')
        put(bundle/'synthetic-recovery.age',z.stdout);put(bundle/'synthetic-identity-ref',str(identity).encode())
        assert key_read(bundle,pin)==key
        print('NATIVE_SYNTHETIC_AGE_KEY_CUSTODY',phase,flush=True)
        common=[sys.executable,'-I','-S','-B'];args=list(map(str,(q.old,q.new,q.old42,phase,bundle)))
        server=None;fd=None;ks=None;kfd=None
        try:
            with (bundle/'controller.log').open('wb') as log:
                p=subprocess.Popen(common+[str(here/'adapted_controller_qa.py')]+args,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,env=env)
                p.stdin.write(pin.encode('ascii'));p.stdin.close()
                try:
                    until=time.monotonic()+120
                    while b'ADAPTED_CONTROLLER_READY_FOR_KILL' not in (bundle/'controller.log').read_bytes():
                        if p.poll() is not None or time.monotonic()>until:raise RuntimeError((bundle/'controller.log').read_text()[-4000:])
                        if ks is None and (bundle/'key-request.tag').exists():ks,kfd,kreq,kreceipt=keys.parent_start(bundle,key,p.pid,phase)
                        time.sleep(.1)
                    ctl,_=read_signed(bundle/'controller.json',key);assert ctl['pid']==p.pid
                    r=Path(ctl['root']);gate=Path(ctl['admission']);senvenv=q.lab_child_env(r)
                    q.o={**ctl['profile']['managed_old'],**ctl['profile']['preserved_top']}
                    server,superlog,sreceipt=sup.start(gate,senvenv,'surviving-runsv')
                    fd=q.verified_pidfd(server.pid);assert p.poll() is None and not sup.ready(fd)
                    store(bundle/'supervisor.json',{'controller':p.pid,'phase':phase,'wrapper':str(gate),'process':sreceipt},key)
                    p.kill();assert p.wait(timeout=10)==-9
                finally:
                    if p.poll() is None:p.kill();p.wait(timeout=10)
            print((bundle/'controller.log').read_text(),end='',flush=True)
            store(bundle/'death.json',{'schema':1,'pid':p.pid,'phase':phase,'status':-9},key)
            print('ACTUAL_ADAPTED_CONTROLLER_SIGKILL_REAP',phase,flush=True)
            state=r/'estado_actualizaciones.json';before=state.read_bytes()
            assert server.poll() is None and not sup.ready(fd) and sup.process(server.pid,gate,senvenv)==sreceipt
            delta=sup.once(gate,senvenv,superlog,sreceipt,fd,'ADMISSION_HELD')
            assert 'ADMISSION_SHARED_LEASE_ACQUIRED' not in delta and state.read_bytes()==before
            print('ADAPTED_SURVIVING_RUNSV_ONCE_REFUSED',phase,flush=True)
            assert ks is not None and ks.poll() is None
            keys.parent_refusal(kreq,kreceipt,kfd)
            cmd=common+[str(Path(__file__))]+args+['recover']
            def journal_snapshot():
                return (m.code_map(r),tuple((n,read_private(r/n,g.MAX_MANIFEST) if (r/n).exists() else None) for n in (g.JOURNAL,m.JOURNAL)),q.snapshot_data(r))
            def reject(expected,pinarg=pin):
                captured=journal_snapshot()
                bad=subprocess.run(cmd,input=pinarg.encode('ascii'),env=env,capture_output=True,timeout=60)
                assert bad.returncode!=0 and expected in bad.stderr and b'FRESH_RECOVERY_ROLE_EXTERNAL_SCOPE' not in bad.stdout,(bad.stdout[-800:],bad.stderr[-800:])
                assert server.poll() is None and not sup.ready(fd) and state.read_bytes()==before and read_private(gate/'admission',8)==b'CLOSED\n'
                assert journal_snapshot()==captured and ks.poll() is None and not keys.b.ready(kfd)
            reject(b'independent key pin','0'*64)
            print('ADAPTED_WRONG_KEY_PIN_REFUSED',phase,flush=True)
            scope=Path(ctl['scope_dir'])/'scope.tag';original=scope.read_bytes()
            scope.write_bytes(b'X'*32)
            try:reject(b'receipt MAC')
            finally:scope.write_bytes(original)
            print('FRESH_RECOVERY_REJECTED_TAMPERED_SCOPE_BEFORE_RELEASE',phase,flush=True)
            # Authenticated wrong supervisor identity and role pin, plus altered external state bytes.
            sfile=bundle/'supervisor.json';stag=sfile.with_suffix('.tag');goodraw=sfile.read_bytes();goodtag=stag.read_bytes()
            val,_=read_signed(sfile,key);val['process']['start']+=1;bad=g.json_bytes(val)
            sfile.write_bytes(bad);stag.write_bytes(hmac.digest(key,bad,'sha256'))
            try:reject(b'supervisor receipt mismatch')
            finally:sfile.write_bytes(goodraw);stag.write_bytes(goodtag)
            print('ADAPTED_WRONG_SUPERVISOR_RECEIPT_REFUSED',phase,flush=True)
            sf=bundle/'key-start.json';st=sf.with_suffix('.tag');goodraw=sf.read_bytes();goodtag=st.read_bytes()
            val,_=read_signed(sf,key);val['supervisor']['process']['start']+=1;bad=g.json_bytes(val)
            sf.write_bytes(bad);st.write_bytes(hmac.digest(key,bad,'sha256'))
            try:reject(b'key supervisor receipt mismatch')
            finally:sf.write_bytes(goodraw);st.write_bytes(goodtag)
            print('INTEGRATED_KEY_WRONG_SUPERVISOR_RECEIPT_REFUSED',phase,flush=True)
            ext=Path(ctl['external_backup'])/'estado_keys.json';good=ext.read_bytes();ext.write_bytes(good+b' ')
            try:reject(b'backup bytes')
            finally:ext.write_bytes(good)
            print('ADAPTED_TAMPERED_EXTERNAL_COPY_REFUSED',phase,flush=True)
            recovery_log=bundle/'recovery.log'
            with recovery_log.open('xb') as log:
                z=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,env=env)
                z.stdin.write(pin.encode('ascii'));z.stdin.close()
                try:
                    until=time.monotonic()+100
                    while b'PARENT_REAP_ABSENT_HELD' not in recovery_log.read_bytes():
                        if z.poll() is not None or time.monotonic()>until:raise RuntimeError('recovery did not request parent reap: '+recovery_log.read_text()[-3000:])
                        time.sleep(.05)
                    req,reqraw=read_signed(bundle/'parent-reap-request.json',key)
                    assert req==reap_binding(bundle,key,ctl,phase,z.pid,os.getpid())
                    before_receipt=recovery_log.read_bytes()
                    assert b'NORMAL_KEY_ADMISSION_VERIFIED' not in before_receipt and b'CALC20_' not in before_receipt and b'RECOVERY_NEW_RUNSV' not in before_receipt
                    assert read_private(gate/'admission',8)==b'CLOSED\n'
                    assert sup.ready(fd,15000) and keys.b.ready(kfd,15000)
                    server.wait(timeout=15);ks.wait(timeout=15)
                    assert server.returncode==ks.returncode==0
                    assert req['roles']['channel']['pid']==server.pid and req['roles']['keys']['pid']==ks.pid
                    for role in req['roles'].values():keys.original_gone(role)
                    print('ADAPTED_SURVIVING_RUNSV_REAPED',phase,flush=True)
                    print('INTEGRATED_KEY_RUNSV_PARENT_REAPED',phase,flush=True)
                    assert read_private(gate/'admission',8)==b'CLOSED\n' and recovery_log.read_bytes()==before_receipt
                    want={'schema':1,'request':req,'request_sha':m.sha(reqraw),'wait_status':{'channel':0,'keys':0}}
                    raw=g.json_bytes(want)
                    put(bundle/'parent-reap-bad-mac.json',raw);put(bundle/'parent-reap-bad-mac.tag',b'X'*32)
                    wrong=json.loads(raw);wrong['request']['roles']['keys']['pid']+=1
                    store(bundle/'parent-reap-wrong-pid.json',wrong,key)
                    incomplete=json.loads(raw);del incomplete['wait_status']['channel']
                    store(bundle/'parent-reap-incomplete.json',incomplete,key)
                    store(bundle/'parent-reap.json',want,key)
                    put(bundle/'parent-reap-ready',b'')
                    # This composition adds the already bounded normal maintenance
                    # worker (110 s) to the normal Telegram worker (45+25 s),
                    # recovery/admission and key watcher. Bound the orchestration
                    # separately; never change product process deadlines.
                    try:z.wait(timeout=300)
                    except subprocess.TimeoutExpired:
                        with recovery_log.open('rb') as late:
                            late.seek(max(0,recovery_log.stat().st_size-32768))
                            print('RECOVERY_PARENT_DEADLINE_BOUNDED_LOG',late.read(32768).decode('utf-8','replace'),flush=True)
                        raise
                    output=recovery_log.read_text();print(output,end='',flush=True)
                    assert z.returncode==0,'native recovery failed'
                    assert output.index('PARENT_REAP_BOTH_EXACT_VERIFIED_BEFORE_NORMAL')<output.index('NORMAL_KEY_CLOSED_PIN_BOTH_JOURNALS_LOCK_POLICY_HELD')
                finally:
                    if z.poll() is None:z.kill();z.wait(timeout=10)
        finally:
            if server is not None and server.poll() is None:server.terminate();server.wait(timeout=10)
            if fd is not None:os.close(fd)
            if ks is not None and ks.poll() is None:ks.terminate();ks.wait(timeout=10)
            if kfd is not None:os.close(kfd)
if __name__=='__main__':
    if len(sys.argv)==7 and sys.argv[6]=='recover':
        bundle=Path(sys.argv[5]);key=key_read(bundle,sys.stdin.buffer.read(64).decode('ascii'))
        recovered(bundle,key,sys.argv[4])
    else:
        assert len(sys.argv)==4
        orchestrate()
