"""One exact lab watcher role, not real-owner process enumeration or production gate."""
import os,sys,stat,subprocess,select,hashlib,hmac,json,tempfile
from pathlib import Path
import fixture_helpers as q
import external_key_state_qa as x
HERE=Path(__file__).parent.resolve()
class Watcher:
    def __init__(self,root,mode,oldpin):
        self.root=root;self.mode=mode;self.oldpin=oldpin
        self.home=Path(tempfile.mkdtemp(prefix='luna-key-home-'))
        self.admitting=True;self.proc=None;self.fd=None
        self.env=q.lab_child_env(root);self.env.update(HOME=str(self.home),TMPDIR=str(self.home))
        self.oldcmd=[sys.executable,'-I','-S','-B',str(HERE/'key_watcher_worker.py'),str(root),mode,'old',oldpin]
        self.proc=self.launch(self.oldcmd)
        # Read through ordinary CLI stdout; both positive checkpoints are
        # emitted only after actual code load (sleep checkpoint after commit).
        wanted='WATCHER_PREADMITTED_BEFORE_CYCLE' if mode=='late' else 'WATCHER_SLEEP_STATE_WRITTEN'
        line=''
        import time
        until=time.monotonic()+15
        while line!=wanted:
            assert self.proc.poll() is None and time.monotonic()<until
            line=self.proc.stdout.readline().strip()
        self.fd=q.verified_pidfd(self.proc.pid)
        self.receipt=self.identity()
        self.raw=x.canon(self.receipt);self.tag=hmac.digest(q.KEY,self.raw,'sha256')
        self.pin=x.digest(self.raw)
        self.receipt_dir=Path(tempfile.mkdtemp(prefix='luna-key-admission-'))
        with q.g.directory(self.receipt_dir) as d:
            q.g.write_private_new(d,'role.json',self.raw,0o600)
            q.g.write_private_new(d,'role.tag',self.tag,0o600)
        self.authenticate()
        assert not self.exited()
        self.admitting=False
        try:self.launch(self.oldcmd)
        except x.Held:pass
        else:raise AssertionError('late watcher started')
    def launch(self,args):
        if not self.admitting:raise x.Held('lab watcher admission closed')
        return subprocess.Popen(args,env=self.env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def identity(self):
        p=Path('/proc')/str(self.proc.pid)
        raw=(p/'stat').read_text();start=int(raw[raw.rfind(')')+2:].split()[19])
        args=(p/'cmdline').read_bytes().split(b'\0')[:-1]
        assert args==[os.fsencode(a) for a in self.oldcmd]
        exe=(p/'exe').stat();expected=Path(sys.executable).stat()
        assert (exe.st_dev,exe.st_ino)==(expected.st_dev,expected.st_ino)
        assert p.stat().st_uid==os.getuid()
        assert hashlib.sha256((self.root/'gestor_keys_luna.py').read_bytes()).hexdigest()==self.oldpin
        return {'pid':self.proc.pid,'start':start,'exe':[exe.st_dev,exe.st_ino],
                'uid':os.getuid(),'argv_sha':x.digest(b'\0'.join(args)),
                'source':self.oldpin,'home':list(x.identity(self.home.stat())),
                'worker':x.digest((HERE/'key_watcher_worker.py').read_bytes())}
    def exited(self):
        p=select.poll();p.register(self.fd,select.POLLIN)
        result=p.poll(0)
        return bool(result and result[0][1]&select.POLLIN and not result[0][1]&(select.POLLERR|select.POLLNVAL))
    def authenticate(self,receipt_dir=None):
        with q.g.directory(self.receipt_dir if receipt_dir is None else receipt_dir) as d:
            raw,mode,_=q.g.read_at(d,'role.json',8192)
            tag,tagmode,_=q.g.read_at(d,'role.tag',32)
        if mode!=0o600 or tagmode!=0o600 or not hmac.compare_digest(tag,hmac.digest(q.KEY,raw,'sha256')) or x.digest(raw)!=self.pin or raw!=x.canon(self.receipt):raise x.Held('watcher receipt')
        if list(x.identity(self.home.stat()))!=self.receipt['home']:raise x.Held('watcher home')
    def verify_closed(self):
        self.authenticate()
        if self.admitting or not self.exited() or self.proc.poll()!=0:raise x.Held('admitted watcher not exited and reaped')
        return True
    def drain(self):
        self.authenticate();assert self.identity()==self.receipt and not self.exited()
        out,err=self.proc.communicate('release\n',timeout=20)
        assert self.proc.returncode==0 and 'ACTUAL_WATCHER_CYCLE_CLOSED_NO_KEYS_NO_NETWORK old '+self.mode in out,(self.proc.returncode,err[-500:])
        assert self.verify_closed()
        # Independent wrong-role receipt has a valid MAC but wrong pinned
        # starttime. No signal to any PID for a rejected receipt.
        altered=dict(self.receipt);altered['start']+=1
        raw=x.canon(altered)
        bad=Path(tempfile.mkdtemp(prefix='luna-key-admission-bad-'))
        with q.g.directory(bad) as d:
            q.g.write_private_new(d,'role.json',raw,0o600)
            q.g.write_private_new(d,'role.tag',hmac.digest(q.KEY,raw,'sha256'),0o600)
        try:self.authenticate(bad)
        except x.Held:pass
        else:raise AssertionError('wrong role accepted')
        print('EXACT_WATCHER_PIDFD_EXIT_AND_PARENT_REAP_AUTH_ROLE',self.mode,flush=True)
    def resume(self,source,pin):
        self.verify_closed()
        cmd=[sys.executable,'-I','-S','-B',str(HERE/'key_watcher_worker.py'),str(self.root),'resume',source,pin]
        z=subprocess.run(cmd,env=self.env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=30)
        assert z.returncode==0 and 'ACTUAL_WATCHER_CYCLE_CLOSED_NO_KEYS_NO_NETWORK '+source+' resume' in z.stdout,(z.returncode,z.stderr[-500:])
        print('ACTUAL_WATCHER_NORMAL_AFTER_RELEASE',source,flush=True)
    def cleanup(self):
        if self.proc is not None and self.proc.poll() is None:
            try:self.proc.communicate('release\n',timeout=10)
            except (subprocess.TimeoutExpired,BrokenPipeError):self.proc.kill();self.proc.communicate(timeout=10)
        if self.fd is not None:os.close(self.fd)
