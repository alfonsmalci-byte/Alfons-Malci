"""One real known key supervisor in the synthetic adaptation transaction.
The orchestrator owns runsv, the controller owns the durable gate lease.
No discovery, signaling, credentials or service installation on a real phone.
"""
import os,sys,stat,subprocess,tempfile,time,hashlib,hmac,fcntl,shlex,re,json
from pathlib import Path
import fixture_helpers as q
import external_key_state_qa as ex
import key_supervisor_binding_qa as b
HERE=Path(__file__).parent.resolve()
def records():
    import recovery_scope_qa as r
    return r
def read(path,key):return records().read_signed(path,key,16384)[0]
def write(path,value,key):return records().store(path,value,key)
def fixture(path,prefix):return records().fixture_path(path,prefix)
def gate_fd(base,identity):
    fd=os.open(base/'admission',os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        verify_gate(base,fd,identity)
        return fd
    except BaseException:os.close(fd);raise
def verify_gate(base,fd,identity):
    a=os.fstat(fd);z=(base/'admission').lstat()
    if not (list((a.st_dev,a.st_ino))==list((z.st_dev,z.st_ino))==identity and a.st_uid==z.st_uid==os.getuid() and stat.S_ISREG(a.st_mode) and stat.S_IMODE(a.st_mode)==0o600 and a.st_nlink==1):raise ex.Held('key gate inode')
def original_gone(p):
    try:v=(Path('/proc')/str(p['pid'])/'stat').read_bytes()
    except FileNotFoundError:return
    if int(v.rsplit(b')',1)[1].split()[19])==p['start']:raise ex.Held('original key role present')
def env_for(root,home,base):
    env=q.lab_child_env(root);env.update(HOME=str(home),TMPDIR=str(base));return env
def service_identity(base,env,pid):
    service=base/'luna-keys';exe=Path(env['PREFIX'])/'bin/runsv'
    p=b.proc_receipt(pid,exe,[str(exe),str(service)])
    if not os.path.samefile(Path('/proc')/str(pid)/'cwd',service):raise ex.Held('key supervisor cwd')
    return {'process':p,'service':b.ident(service),'supervise':b.ident(service/'supervise'),'down':b.ident(service/'down'),'run_sha':b.sha((service/'run').read_bytes()),'exe_sha':b.sha(exe.read_bytes()),'sv_sha':b.sha((exe.parent/'sv').read_bytes())}
def request_view(req,root=None,phase=None):
    if set(req)!={'controller','phase','root','base','home','gate','source_map','run_sha','worker_sha','source'} or req['phase'] not in ('rollback','commit'):raise ex.Held('key request schema')
    base=fixture(req['base'],'luna-key-supervisor-qa.');home=fixture(req['home'],'luna-key-home-');r=fixture(req['root'],'luna-old-normal-home.')
    if root is not None and r!=root or phase is not None and req['phase']!=phase:raise ex.Held('key request binding')
    if req['worker_sha']!=b.sha((HERE/'key_service_worker.py').read_bytes()) or req['run_sha']!=b.sha((base/'luna-keys/run').read_bytes()) or req['source_map']!=b.sha((base/'source-map.json').read_bytes()):raise ex.Held('key request pins')
    if b.ident(base/'admission')!=req['gate'] or (base/'luna-keys/down').read_bytes()!=b'':raise ex.Held('key request gate')
    env=env_for(r,home,base)
    return r,base,home,env
def parent_start(bundle,key,controller,phase):
    req=read(bundle/'key-request.json',key)
    if req['controller']!=controller:raise ex.Held('key controller identity')
    r,base,home,env=request_view(req,phase=phase)
    # Exact fixture requested by the authenticated controller, never user path.
    expected=json.loads((base/'source-map.json').read_bytes())
    if expected!=q.m.code_map(r) or len(expected)!=115 or expected['gestor_keys_luna.py']!=req['source']:raise ex.Held('key old source map')
    if (base/'admission').read_bytes()!=b'OPEN\n':raise ex.Held('key gate not open')
    exe=Path(env['PREFIX'])/'bin/runsv';service=base/'luna-keys'
    with (base/'supervisor.log').open('xb') as log:
        proc=subprocess.Popen([str(exe),str(service)],cwd=base,env=env,stdout=log,stderr=subprocess.STDOUT)
    fd=None
    try:
        b.poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
        b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
        fd=b.pidfd(proc.pid);receipt=service_identity(base,env,proc.pid)
        assert not b.ready(fd)
        write(bundle/'key-start.json',{'request':req,'supervisor':receipt},key)
        return proc,fd,req,receipt
    except BaseException:
        proc.terminate();proc.wait(timeout=10)
        if fd is not None:os.close(fd)
        raise
class Watcher:
    def __init__(self,root,mode,oldpin,bundle,phase):
        self.root=root;self.mode=mode;self.oldpin=oldpin;self.bundle=bundle;self.phase=phase
        self.home=Path(tempfile.mkdtemp(prefix='luna-key-home-'));self.base=Path(tempfile.mkdtemp(prefix='luna-key-supervisor-qa.'))
        self.receipt_dir=Path(tempfile.mkdtemp(prefix='luna-key-admission-'))
        self.env=env_for(root,self.home,self.base);self.service=self.base/'luna-keys';self.service.mkdir(mode=0o700)
        b.put(self.base/'source-map.json',b.canon(q.m.code_map(root)));b.put(self.base/'admission',b'OPEN\n')
        b.put(self.service/'down',b'');gate=b.ident(self.base/'admission')
        srcpin=b.sha((self.base/'source-map.json').read_bytes())
        self.args=[sys.executable,'-I','-S','-B',str(HERE/'key_service_worker.py'),str(root),str(self.base),str(self.home),*map(str,gate),'old' if mode=='late' else 'new',srcpin]
        run=('#!'+str(Path(self.env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(self.args)+'\n').encode();b.put(self.service/'run',run,0o700)
        self.req={'controller':os.getpid(),'phase':phase,'root':str(root),'base':str(self.base),'home':str(self.home),'gate':gate,'source_map':srcpin,'run_sha':b.sha(run),'worker_sha':b.sha((HERE/'key_service_worker.py').read_bytes()),'source':oldpin}
        write(bundle/'key-request.json',self.req,q.KEY)
        b.poll_until(lambda:(bundle/'key-start.tag').exists(),50)
        start=read(bundle/'key-start.json',q.KEY)
        assert start['request']==self.req
        self.supervisor=start['supervisor'];assert service_identity(self.base,self.env,self.supervisor['process']['pid'])==self.supervisor
        assert self.supervisor['process']['parent']==os.getppid()
        self.sf=b.pidfd(self.supervisor['process']['pid']);self.fd=None;self.lock=None;self.pin=None
        b.sv(self.env,self.service,'once')
        marker='KEY_SUPERVISOR_PREADMITTED_BEFORE_CYCLE' if mode=='late' else 'KEY_SUPERVISOR_ACTUAL_SLEEP_WRITTEN'
        b.poll_until(lambda:marker in (self.base/'supervisor.log').read_text())
        st=b.sv(self.env,self.service,'status');match=re.search(r'run: .*?\(pid (\d+)\)',st);assert match,st
        self.worker=b.proc_receipt(int(match.group(1)),Path(sys.executable),self.args,self.supervisor['process']['pid'])
        self.fd=b.pidfd(self.worker['pid']);assert not b.ready(self.fd)
    def exited(self):return self.fd is not None and b.ready(self.fd)
    def verify_closed(self):
        if self.pin is None or self.lock is None or not self.exited():raise ex.Held('admitted key worker not drained')
        verify_gate(self.base,self.lock,self.req['gate'])
        if os.pread(self.lock,8,0)!=b'CLOSED\n':raise ex.Held('key gate not closed')
        if read(self.receipt_dir/'role.json',q.KEY)!=self.receipt or b.ready(self.sf):raise ex.Held('key role receipt')
        if service_identity(self.base,self.env,self.supervisor['process']['pid'])!=self.supervisor:raise ex.Held('key supervisor receipt')
        original_gone(self.worker);return True
    def drain(self):
        lock=gate_fd(self.base,self.req['gate'])
        try:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:raise AssertionError('key shared lease not held')
        finally:os.close(lock)
        assert b.proc_receipt(self.worker['pid'],Path(sys.executable),self.args,self.supervisor['process']['pid'])==self.worker
        b.put(self.base/'release',b'RELEASE\n')
        assert b.ready(self.fd,15000)
        b.poll_until(lambda:'down:' in b.sv(self.env,self.service,'status'))
        original_gone(self.worker)
        assert int.from_bytes((self.service/'supervise/status').read_bytes()[12:16],'little')==0
        assert (self.base/'supervisor.log').read_text().count('KEY_SUPERVISOR_ACTUAL_CYCLE_RETURNED')==1
        self.lock=gate_fd(self.base,self.req['gate']);fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert os.pread(self.lock,8,0)==b'OPEN\n'
        os.pwrite(self.lock,b'CLOSED\n',0);os.ftruncate(self.lock,7);os.fsync(self.lock)
        self.receipt={'request':self.req,'supervisor':self.supervisor,'worker':self.worker,'home':list(ex.identity(self.home.stat())),'worker_exit':{'pidfd_exit':True,'runsv_reap':True}}
        write(self.receipt_dir/'role.json',self.receipt,q.KEY)
        self.pin=q.m.sha(records().read_private(self.receipt_dir/'role.json',16384));assert self.verify_closed()
        print('INTEGRATED_KEY_RUNSV_WORKER_EXIT_REAP_GATE_CLOSED',self.mode,flush=True)
    def cleanup(self):
        for fd in (self.lock,self.fd,self.sf):
            if fd is not None:os.close(fd)
def assert_live(req,supervisor,env):
    try:observed=service_identity(Path(req['base']),env,supervisor['process']['pid'])
    except (AssertionError,FileNotFoundError,OSError) as exc:raise ex.Held('key supervisor receipt mismatch') from exc
    if observed!=supervisor:raise ex.Held('key supervisor receipt mismatch')
def parent_refusal(req,receipt,fd):
    r,base,home,env=request_view(req)
    service=base/'luna-keys';assert_live(req,receipt,env)
    def gate_closed():return (base/'admission').read_bytes()==b'CLOSED\n' and b.ident(base/'admission')==req['gate']
    before=ex.snapshot(home,gate_closed);log=base/'supervisor.log';start=log.read_text()
    b.sv(env,service,'once')
    b.poll_until(lambda:'KEY_SUPERVISOR_ADMISSION_HELD' in log.read_text()[len(start):])
    b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
    delta=log.read_text()[len(start):]
    assert delta.count('KEY_SUPERVISOR_ADMISSION_HELD')==1 and 'KEY_SUPERVISOR_LEASE_ACQUIRED' not in delta and ex.snapshot(home,gate_closed)==before and not b.ready(fd)
    print('INTEGRATED_KEY_RUNSV_ONCE_REFUSED_AFTER_DEATH',req['phase'],flush=True)
class Recovery:
    def __init__(self,ctl,key,profile,root,bundle):
        self.key=key;self.bundle=bundle;self.ctl=ctl
        self.role_dir=fixture(ctl['watcher_role'],'luna-key-admission-');role=read(self.role_dir/'role.json',key);self.role=role
        if set(role)!={'request','supervisor','worker','home','worker_exit'} or q.m.sha(records().read_private(self.role_dir/'role.json',16384))!=ctl['role_pin']:raise ex.Held('key role binding')
        self.req=role['request'];self.root,self.base,self.home,self.env=request_view(self.req,root,ctl['phase'])
        if str(self.home)!=ctl['watcher_home'] or role['home']!=list(ex.identity(self.home.stat())) or self.req['controller']!=ctl['pid'] or self.req['source']!=profile['managed_old']['gestor_keys_luna.py']:raise ex.Held('key role scope')
        if json.loads((self.base/'source-map.json').read_bytes())!={**profile['managed_old'],**profile['preserved_top']}:raise ex.Held('key role exact old map')
        if ctl['role_observed']!={'pidfd_exit':True,'runsv_reap':True} or role['worker_exit']!=ctl['role_observed']:raise ex.Held('key exit receipt')
        start=read(bundle/'key-start.json',key)
        if start!={'request':self.req,'supervisor':role['supervisor']}:raise ex.Held('key supervisor receipt mismatch')
        self.sup=role['supervisor'];assert_live(self.req,self.sup,self.env)
        self.fd=b.pidfd(self.sup['process']['pid']);self.lock=gate_fd(self.base,self.req['gate'])
        fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);self.reclaimed=False
        assert self.verify()
    def verify(self):
        verify_gate(self.base,self.lock,self.req['gate'])
        if os.pread(self.lock,8,0)!=b'CLOSED\n' or read(self.role_dir/'role.json',self.key)!=self.role:raise ex.Held('key durable closure')
        original_gone(self.role['worker'])
        if self.reclaimed:
            if not b.ready(self.fd):raise ex.Held('key supervisor not exited')
        else:
            assert_live(self.req,self.sup,self.env)
            if b.ready(self.fd):raise ex.Held('key supervisor premature exit')
        return True
    def reclaim(self):
        assert self.verify()
        service=self.base/'luna-keys'
        assert 'down:' in b.sv(self.env,service,'status')
        assert int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
        assert self.verify();b.sv(self.env,service,'exit');assert b.ready(self.fd,15000)
        self.reclaimed=True
        write(self.bundle/'key-supervisor-exit.json',{'pid':self.sup['process']['pid'],'controller':self.ctl['pid'],'phase':self.ctl['phase'],'pidfd_exit':True},self.key)
        print('INTEGRATED_KEY_RUNSV_FRESH_RECOVERY_EXIT',self.ctl['phase'],flush=True)
    def close(self):
        os.close(self.fd);os.close(self.lock)
