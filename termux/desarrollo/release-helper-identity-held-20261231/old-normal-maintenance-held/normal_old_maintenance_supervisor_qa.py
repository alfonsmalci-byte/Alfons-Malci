"""Fresh supervised old maintenance fixture after authenticated rollback."""
import os,sys,stat,subprocess,tempfile,time,fcntl,shlex,re
from pathlib import Path
import fixture_helpers as q
import integrated_key_role_qa as keys
import key_supervisor_binding_qa as b
import adaptive_identity_profile_qa as ap
import adaptive_managed_maintenance_qa as mp
here=Path(__file__).parent.resolve()
g=q.g;code=q.code;m=q.m
WORKER_PIN='3f51c7ce88b8184cbfbe498164b87877536129595a4df874f3cf5b9fcd6a8ac2'
ENTRY_PIN='93af443a64a00523ff5b756b475cb34dc898d9cfd375021e167162886c02c3be'
WORKER_BOOTSTRAP="import hashlib,os,stat,sys\nname,pin=sys.argv[1:3]\nfd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)\ntry:\n s=os.fstat(fd);z=os.lstat(name)\n if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or s.st_mode&0o022 or not 0<=s.st_size<=131072 or (s.st_dev,s.st_ino)!=(z.st_dev,z.st_ino):sys.exit(72)\n with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(131073)\n end=os.fstat(fd)\n if len(raw)!=s.st_size or hashlib.sha256(raw).hexdigest()!=pin or (s.st_mtime_ns,s.st_ctime_ns,s.st_size)!=(end.st_mtime_ns,end.st_ctime_ns,end.st_size):sys.exit(72)\nfinally:os.close(fd)\nsys.argv=[name,*sys.argv[3:]]\n__file__=name\nexec(compile(raw,name,'exec',dont_inherit=True),globals())\n"
def normal(r,bundle,ctl,profile,phase,plan,key,release_verify):
    import recovery_scope_qa as recovery
    assert phase=='rollback' and release_verify()
    req=recovery.reap_binding(bundle,key,ctl,phase,os.getpid(),os.getppid())
    _,reqraw=recovery.read_signed(bundle/'parent-reap-request.json',key)
    assert recovery.verify_parent_reap(bundle/'parent-reap.json',key,req,reqraw)
    reapraw=recovery.read_private(bundle/'parent-reap.json',g.MAX_MANIFEST)
    base=Path(tempfile.mkdtemp(prefix='luna-maintenance-normal-qa.'));env=q.lab_child_env(r)
    gate=base/'admission';b.put(gate,b'CLOSED\n')
    gd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(gd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    procs=[];fds=[];opened=False;wf=None
    source='old'
    worker=here/'normal_old_maintenance_entry_qa.py'
    worker_launcher=here/'normal_old_maintenance_worker_qa.py'
    assert b.sha(worker.read_bytes())==ENTRY_PIN and b.sha(worker_launcher.read_bytes())==WORKER_PIN
    def proof():
        assert release_verify() and ap.verify_phase(r,profile,phase)
        assert not any(os.path.lexists(r/n) for n in mp.JOURNALS)
        assert recovery.verify_parent_reap(bundle/'parent-reap.json',key,req,reqraw)
        return True
    assert proof()
    doc={'schema':1,'phase':phase,'profile':profile,'profile_pin':ap.pin(profile),'plan_sha':b.sha(recovery.read_private(r/code.TXN/code.PLAN,g.MAX_MANIFEST)),'policy_pin':plan['policy_pin'],'source':source,'root':b.ident(r),'base':b.ident(base),'bundle':b.ident(bundle),'gate':b.ident(gate),'locks':{n:b.ident(r/n) for n in q.ALL_LOCKS},'worker':ENTRY_PIN,'reap_sha':b.sha(reapraw),'cursor':(r/m.CURSOR).read_text(),'owner_sha':b.sha((r/'.telegram_owner').read_bytes()),'history_sha':b.sha((r/'memoria_telegram.json').read_bytes())}
    recovery.store(base/'release.json',doc,key)
    raw=recovery.read_private(base/'release.json',g.MAX_MANIFEST)
    def receipt():assert recovery.read_signed(base/'release.json',key)==(doc,raw)
    args=[sys.executable,'-I','-S','-B','-c',WORKER_BOOTSTRAP,str(worker_launcher),WORKER_PIN,str(r),str(base),str(bundle),b.sha(raw)]
    run=('#!'+str(Path(env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode()
    exe=Path(env['PREFIX'])/'bin/runsv'
    def start(name):
        service=base/name;service.mkdir(mode=0o700);b.put(service/'down',b'');b.put(service/'run',run,0o700);log=base/(name+'.log')
        with log.open('xb') as f:p=subprocess.Popen([str(exe),str(service)],cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT)
        procs.append((p,service));sf=b.pidfd(p.pid);fds.append(sf)
        b.poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
        b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
        init=b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())
        assert not b.ready(sf) and os.path.samefile(Path('/proc')/str(p.pid)/'cwd',service)
        def quiet():
            assert p.poll() is None and not b.ready(sf) and b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())==init
            assert 'down:' in b.sv(env,service,'status') and int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
            return True
        return p,service,log,sf,quiet
    def negative(which,expect):
        p,s,log,sf,quiet=which;assert quiet()
        before=log.read_text();b.sv(env,s,'once')
        b.poll_until(lambda:'NORMAL_OLD_MAINTENANCE_HELD' in log.read_text()[len(before):])
        b.poll_until(lambda:'down:' in b.sv(env,s,'status'))
        d=log.read_text()[len(before):]
        assert d.count('NORMAL_OLD_MAINTENANCE_HELD')==1 and expect in d and 'NORMAL_OLD_MAINTENANCE_ADMISSION_VERIFIED' not in d and quiet(),d
    def gate_locked():
        assert b.ident(gate)==doc['gate']
        assert os.pread(gd,8,0)==(b'OPEN\n' if opened else b'CLOSED\n')
    try:
        primary=start('luna-automejora');rival=start('luna-automejora-rival')
        before=q.snapshot_data(r)
        negative(primary,'consumer busy')
        assert q.snapshot_data(r)==before
        with q.joined(r) as (_,verify):verify();assert proof();receipt()
        os.pwrite(gd,b'OPEN\n',0);os.ftruncate(gd,5);os.fsync(gd);fcntl.flock(gd,fcntl.LOCK_UN);opened=True
        gate_locked()
        p=base/'release.json';p.write_bytes(raw+b' ')
        try:negative(primary,'release pin')
        finally:p.write_bytes(raw)
        receipt();assert q.snapshot_data(r)==before
        rp=bundle/'parent-reap.json';original=recovery.read_private(rp,g.MAX_MANIFEST);rp.write_bytes(original+b' ')
        try:negative(primary,'parent reap pin')
        finally:rp.write_bytes(original)
        assert q.snapshot_data(r)==before and proof()
        p,s,log,sf,quiet=primary;startlog=log.read_text();b.sv(env,s,'once')
        def entered():
            delta=log.read_text()[len(startlog):]
            lines=[line for line in delta.splitlines() if line.startswith('NORMAL_OLD_MAINTENANCE_HELD ')]
            if lines:
                stage='bound' if 'NORMAL_OLD_MAINTENANCE_PDF_BINDING_READY' in delta else ('admitted' if 'NORMAL_OLD_MAINTENANCE_ADMISSION_VERIFIED_BEFORE_PRODUCT' in delta else 'before-admission')
                words=lines[-1].split()
                allowed={'ReaderHeld','PolicyHeld','Held','AssertionError','ModuleNotFoundError','ImportError','OSError','ValueError','TypeError','RuntimeError','PermissionError','FileNotFoundError'}
                category=words[1] if len(words)>1 and words[1] in allowed else 'other'
                reason=lines[-1].split(' ',2)[-1]
                known={'product authority mismatch','product authority scope','product variant not equivalent','policy receipt mismatch','reader authority mismatch','isolated scope','policy scope','launcher flags','managed PDF extraction refused','automejora source','exact cycle anchor'}
                print('NORMAL_OLD_MAINTENANCE_BINDING_FAILURE',stage,category,reason if reason in known else 'other',flush=True)
                diags=[line for line in delta.splitlines() if re.fullmatch(r'NORMAL_OLD_MAINTENANCE_SAFE_DIAG [A-Za-z]{1,32} (?:none|[A-Za-z0-9._:,-]{1,512})',line)]
                if len(diags)==1:print(diags[0],flush=True)
                raise AssertionError('normal maintenance worker held')
            return 'NORMAL_OLD_MAINTENANCE_ACTUAL_QA_HOLDS_LEASE '+source in delta
        b.poll_until(entered,45)
        status=b.sv(env,s,'status');mat=re.search(r'run: .*?\(pid (\d+)\)',status);assert mat,status
        child=int(mat.group(1));wf=b.pidfd(child);wr=b.proc_receipt(child,Path(sys.executable),args,p.pid)
        assert not b.ready(wf) and os.path.samefile(Path('/proc')/str(child)/'cwd',s)
        for name in (gate,r/'.luna_automejora.lock'):
            testfd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                try:fcntl.flock(testfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:pass
                else:raise AssertionError('missing lease '+name.name)
            finally:os.close(testfd)
        cursor=(r/m.CURSOR).read_text()
        assert cursor=='503'
        negative(rival,'consumer busy')
        assert (r/m.CURSOR).read_text()==cursor and b.proc_receipt(child,Path(sys.executable),args,p.pid)==wr and not b.ready(wf)
        print('NORMAL_OLD_MAINTENANCE_SECOND_RUNSV_REFUSED_DURING_ACTUAL_QA',phase,flush=True)
        b.put(base/'worker-release',b'RELEASE\n')
        assert b.ready(wf,110000);b.poll_until(lambda:'down:' in b.sv(env,s,'status'))
        keys.original_gone(wr);assert quiet()
        delta=log.read_text()[len(startlog):]
        assert delta.count('NORMAL_OLD_MAINTENANCE_EXACT_WORKER_FINISHED '+source)==1 and delta.count('NORMAL_OLD_MAINTENANCE_ADMISSION_VERIFIED_BEFORE_PRODUCT '+source)==1 and 'NORMAL_OLD_MAINTENANCE_HELD' not in delta,delta
        marker='OLD_REAL_TWO_CYCLES_CURATED_VERIFIER_OBJECTIVE_CACHE_MAP_PASS'
        assert delta.count(marker)==1 and delta.count('OLD_MAINTENANCE_ACTUAL_VERIFIER 0 ')==1 and (r/m.CURSOR).read_text()==cursor
        assert cursor=='503'
        for line in delta.splitlines():
            if line.startswith(('OLD_MAINTENANCE_ACTUAL_VERIFIER',marker)):print(line,flush=True)
        assert proof() and receipt() is None
        for p,s,lg,sf,quiet in (primary,rival):
            assert quiet();b.sv(env,s,'exit');assert b.ready(sf,15000);p.wait(timeout=15);assert p.returncode==0
        fcntl.flock(gd,fcntl.LOCK_EX|fcntl.LOCK_NB);os.pwrite(gd,b'CLOSED\n',0);os.ftruncate(gd,7);os.fsync(gd);opened=False
        assert proof();gate_locked()
        print('NORMAL_OLD_MAINTENANCE_ACTUAL_RUNSV_PIDFD_WORKER_REAP_BOTH_SUPERVISORS_REAP',phase,flush=True)
    finally:
        if not (base/'worker-release').exists():b.put(base/'worker-release',b'RELEASE\n')
        for p,s in procs:
            if p.poll() is None:
                try:b.sv(env,s,'exit');p.wait(timeout=15)
                except BaseException:p.terminate();p.wait(timeout=10)
        if opened:
            fcntl.flock(gd,fcntl.LOCK_EX|fcntl.LOCK_NB);os.pwrite(gd,b'CLOSED\n',0);os.ftruncate(gd,7);os.fsync(gd)
        for f in fds+[wf,gd]:
            if f is not None:os.close(f)
