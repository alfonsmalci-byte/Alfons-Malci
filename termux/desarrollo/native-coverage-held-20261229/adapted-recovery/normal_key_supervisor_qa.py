"""Fresh key supervisor under a release receipt after both journal closures.
Only the orchestrated synthetic root/home/gate, no owner service or credentials.
"""
import os,sys,stat,subprocess,tempfile,time,fcntl,shlex,re
from pathlib import Path
import fixture_helpers as q
import integrated_key_role_qa as keys
import key_supervisor_binding_qa as b
import external_key_state_qa as ex
import adaptive_identity_profile_qa as ap
import adaptive_managed_maintenance_qa as mp
here=Path(__file__).parent.resolve()
g=q.g;code=q.code;m=q.m
def normal(role,profile,phase,plan,extdata,key):
    assert role.verify()
    r=role.root;home=role.home;gatebase=role.base
    base=Path(tempfile.mkdtemp(prefix='luna-key-normal-qa.'));env=keys.env_for(r,home,base)
    service=base/'luna-keys';service.mkdir(mode=0o700);b.put(service/'down',b'')
    exe=Path(env['PREFIX'])/'bin/runsv'
    source='old' if phase=='rollback' else 'new'
    lock_names=q.ALL_LOCKS
    def no_pending():assert not any(os.path.lexists(r/n) for n in mp.JOURNALS)
    def closed():return role.verify()
    no_pending();assert ap.verify_phase(r,profile,phase)
    assert ex.snapshot(home,closed)[1]==extdata
    rootid=b.ident(r);homeid=b.ident(home);gateid=role.req['gate']
    policy=mp.ManagedPolicy.load(r,r/code.TXN/code.POLICY,plan['policy_pin'],code.PACKAGE_PIN)
    if source=='new':assert ap.verify_managed_policy(policy)
    else:policy.shadow_guard()
    state=ex.snapshot(home,closed)[0]
    locks={n:b.ident(r/n) for n in lock_names}
    doc={'schema':1,'phase':phase,'profile':profile,'profile_pin':ap.pin(profile),'plan_sha':b.sha(keys.records().read_private(r/code.TXN/code.PLAN,g.MAX_MANIFEST)),'policy_pin':plan['policy_pin'],'source':source,'root':rootid,'home':homeid,'gate':gateid,'locks':locks,'worker':b.sha((here/'key_watcher_worker.py').read_bytes()),'state':state}
    keys.records().store(base/'release.json',doc,key)
    raw=keys.records().read_private(base/'release.json',g.MAX_MANIFEST)
    def receipt():
        assert keys.records().read_signed(base/'release.json',key)[0]==doc
        assert keys.records().read_private(base/'release.json',g.MAX_MANIFEST)==raw
        assert b.ident(r)==rootid and b.ident(home)==homeid and b.ident(gatebase/'admission')==gateid
        return True
    args=[sys.executable,'-I','-S','-B',str(here/'normal_key_worker_qa.py'),str(r),str(base),str(home),str(gatebase),b.sha(raw)]
    run=('#!'+str(Path(env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode()
    b.put(service/'run',run,0o700);log=base/'supervisor.log'
    with log.open('xb') as f:proc=subprocess.Popen([str(exe),str(service)],cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT)
    sf=None;wf=None;opened=False
    def check_gate(want):
        keys.verify_gate(gatebase,role.lock,gateid)
        assert os.pread(role.lock,8,0)==want
        return True
    try:
        b.poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
        b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
        sup=keys.service_identity(base,env,proc.pid);sf=b.pidfd(proc.pid)
        assert sup['process']['parent']==os.getpid() and not b.ready(sf)
        def supervisor():assert keys.service_identity(base,env,proc.pid)==sup and proc.poll() is None and not b.ready(sf)
        def quiet():
            supervisor()
            assert 'down:' in b.sv(env,service,'status') and int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
            return True
        def snapshot():
            assert quiet()
            return ex.snapshot(home,lambda:check_gate(b'OPEN\n' if opened else b'CLOSED\n'))
        def negative(expected):
            before=snapshot();start=log.read_text()
            b.sv(env,service,'once')
            b.poll_until(lambda:'NORMAL_KEY_HELD' in log.read_text()[len(start):])
            b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
            delta=log.read_text()[len(start):]
            assert delta.count('NORMAL_KEY_HELD')==1 and expected in delta and 'NORMAL_KEY_ADMISSION_VERIFIED_BEFORE_PRODUCT' not in delta and 'ACTUAL_WATCHER_CYCLE_CLOSED' not in delta and snapshot()==before,(expected,delta)
        negative('gate busy')
        assert receipt() and role.verify()
        # Independently reconfirm all four cooperative root locks, exact
        # released code/old seals, both journals absent and authenticated
        # release. Exit that scope before opening the same durable key gate.
        with q.joined(r) as (_,verify):
            verify();no_pending();assert ap.verify_phase(r,profile,phase) and receipt()
            assert ex.snapshot(home,closed)[1]==extdata
        no_pending();assert receipt() and role.verify()
        os.pwrite(role.lock,b'OPEN\n',0);os.ftruncate(role.lock,5);os.fsync(role.lock)
        fcntl.flock(role.lock,fcntl.LOCK_UN);opened=True
        # Deliberate private fixture mutations, immediately restored; the
        # actual runsv once must refuse before any product load or state write.
        p=base/'release.json';p.write_bytes(raw+b' ')
        try:negative('release pin')
        finally:p.write_bytes(raw)
        assert receipt()
        for name in (g.JOURNAL,m.JOURNAL):
            pending=r/name;assert not os.path.lexists(pending);b.put(pending,b'QA pending ONLY\n')
            try:negative('pending journal')
            finally:pending.unlink()
        lock=os.open(r/lock_names[0],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);negative('root lock busy')
        finally:os.close(lock)
        pp=r/code.TXN/code.POLICY;original=keys.records().read_private(pp,g.MAX_MANIFEST)
        pp.write_bytes(original+b' ')
        try:negative('PolicyHeld')
        finally:pp.write_bytes(original)
        no_pending();assert receipt() and ap.verify_phase(r,profile,phase)
        assert snapshot()[1]==extdata
        print('NORMAL_KEY_CLOSED_PIN_BOTH_JOURNALS_LOCK_POLICY_HELD',phase,flush=True)
        start=log.read_text();b.sv(env,service,'once')
        b.poll_until(lambda:'NORMAL_KEY_ACTUAL_CYCLE_RETURNED_HOLD_LEASE '+source in log.read_text()[len(start):],40)
        st=b.sv(env,service,'status');match=re.search(r'run: .*?\(pid (\d+)\)',st);assert match,st
        child=int(match.group(1));wf=b.pidfd(child)
        wr=b.proc_receipt(child,Path(sys.executable),args,proc.pid)
        assert not b.ready(wf)
        testfd=keys.gate_fd(gatebase,gateid)
        try:
            try:fcntl.flock(testfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:raise AssertionError('normal key shared lease missing')
        finally:os.close(testfd)
        assert supervisor() is None and b.proc_receipt(child,Path(sys.executable),args,proc.pid)==wr
        b.put(base/'worker-release',b'RELEASE\n')
        assert b.ready(wf,15000)
        b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
        keys.original_gone(wr);assert quiet()
        delta=log.read_text()[len(start):]
        assert delta.count('NORMAL_KEY_ADMISSION_VERIFIED_BEFORE_PRODUCT '+source)==1 and delta.count('ACTUAL_WATCHER_CYCLE_CLOSED_NO_KEYS_NO_NETWORK '+source+' resume')==1 and delta.count('NORMAL_KEY_EXACT_WORKER_FINISHED '+source)==1 and 'NORMAL_KEY_HELD' not in delta
        assert snapshot()[1]==extdata and receipt() and ap.verify_phase(r,profile,phase)
        b.sv(env,service,'exit');assert b.ready(sf,15000);proc.wait(timeout=15);assert proc.returncode==0
        # Fixture teardown only; leave no running service, gate closed and
        # revalidated with original custody. Never reopen a user service.
        fcntl.flock(role.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        os.pwrite(role.lock,b'CLOSED\n',0);os.ftruncate(role.lock,7);os.fsync(role.lock);opened=False
        assert role.verify()
        print('NORMAL_KEY_ACTUAL_RUNSV_PIDFD_WORKER_REAP_SUPERVISOR_REAP',phase,flush=True)
        print('NORMAL_KEY_RELEASE_VERIFIED_STATE_UNCHANGED',phase,flush=True)
    finally:
        if proc.poll() is None:
            try:
                if not (base/'worker-release').exists():b.put(base/'worker-release',b'RELEASE\n')
                b.sv(env,service,'exit');proc.wait(timeout=15)
            except BaseException:proc.terminate();proc.wait(timeout=10)
        if opened:
            fcntl.flock(role.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            os.pwrite(role.lock,b'CLOSED\n',0);os.ftruncate(role.lock,7);os.fsync(role.lock)
        for fd in (wf,sf):
            if fd is not None:os.close(fd)
