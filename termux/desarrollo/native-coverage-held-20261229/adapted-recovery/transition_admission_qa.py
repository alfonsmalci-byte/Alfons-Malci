"""Private fixture only. Compose external admission and exact wrapper receipts
with the existing lifecycle transaction. No real service activation or install.
The caller must prove independently that every old supervisor and writer stopped.
"""
import os,sys,stat,fcntl,hashlib,hmac,json,shlex,tempfile,subprocess,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as code
import adaptive_managed_maintenance_qa as policy
class Held(RuntimeError):pass
def digest(b):return hashlib.sha256(b).hexdigest()
def entry(p):
    with g.directory(p.parent) as fd:
        b,mode,_=g.read_at(fd,p.name,8192)
    if mode!=0o700:raise Held("wrapper mode")
    return digest(b)
def write_new(p,b,mode):
    with g.directory(p.parent) as fd:g.write_private_new(fd,p.name,b,mode)
def swap(a,b):
    with g.directory(a.parent) as f,g.directory(b.parent) as h:code.exchange(f,a.name,h,b.name)
class TransitionAdmission:
    def __init__(self,root,private,closure,env,shell,key):
        assert root.name.startswith("luna-old-normal-home.") and closure() is True
        self.root=root;self.private=private;self.closure=closure;self.env=env;self.shell=shell
        self.key=key;assert len(key)==32
        self.base=Path(tempfile.mkdtemp(prefix="luna-admission-qa."))
        prefix=self.base/"prefix";(prefix/"var/service").mkdir(parents=True)
        import luna_canal_entrega as legacy
        assert digest(Path(legacy.__file__).read_bytes())=="000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31"
        with patch.dict(os.environ,{"PREFIX":str(prefix)}),patch("shutil.which",return_value="/synthetic/sv"),patch("subprocess.run",return_value=SimpleNamespace(returncode=0,stdout=b"run: fixture")),patch("time.sleep"):
            legacy.instalar_servicio(root)
        self.run=prefix/"var/service/luna-actualizaciones/run"
        self.down=self.run.with_name("down")
        self.old=entry(self.run)
        expected=("#!"+str(prefix/"bin/sh")+"\nexec "+shlex.quote(sys.executable)+" "+shlex.quote(str(root/"luna_canal_entrega.py"))+" --daemon >/dev/null 2>&1\n").encode()
        assert self.old==digest(expected)
        self.lock=self.base/"admission";write_new(self.lock,b"CLOSED\n",0o600)
        self.fd=os.open(self.lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
        fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        a=os.fstat(self.fd);self.identity=(a.st_dev,a.st_ino)
        # Exact old bytes retained on exchange; old wrapper not executed.
        write_new(self.down,b"",0o600)
        self.old_slot=self.base/"old-held"
        inert=("#!"+str(shell)+"\nprintf 'TRANSITION_INERT_HELD\\n'\nexit 2\n").encode()
        write_new(self.old_slot,inert,0o700);self.inert=digest(inert)
        self.receipt=self.base/"initial-receipt.json"
        self.initial={"schema":1,"root":str(root),"lock":list(self.identity),"old":self.old,"inert":self.inert,"service":str(self.run),"old_slot":str(self.old_slot)}
        self.seal_receipt(self.receipt,self.initial)
        swap(self.run,self.old_slot);self.current=self.inert
        self.new_slot=None;self.new=None;self.pin=None
        self.verify()
        self.start_supervisor()
    def start_supervisor(self):
        prefix=Path(self.env["PREFIX"]);app=Path(self.env["LUNA_QA_APP_PREFIX"])
        assert app==Path("/data/data/com.termux/files/usr") and self.shell.resolve()==(app/"bin/sh").resolve()
        self.sv=prefix/"bin/sv";runsv=prefix/"bin/runsv"
        assert all(p.is_file() and os.access(p,os.X_OK) for p in (self.sv,runsv))
        self.log=self.base/"runsv.log";self.out=self.log.open("xb")
        self.server=subprocess.Popen([str(runsv),str(self.run.parent)],env=self.env,cwd=self.base,stdout=self.out,stderr=subprocess.STDOUT)
        until=time.monotonic()+15
        status=self.run.parent/"supervise/status"
        while not status.is_file() or status.stat().st_size!=20:
            assert self.server.poll() is None and time.monotonic()<until;time.sleep(.03)
        assert "down:" in self.control("status")
    def control(self,cmd):
        z=subprocess.run([str(self.sv),"-w","5",cmd,str(self.run.parent)],env=self.env,capture_output=True,text=True,timeout=10)
        assert z.returncode==0,(cmd,z.stdout,z.stderr)
        return z.stdout
    def once(self,marker):
        assert self.server.poll() is None and "down:" in self.control("status")
        before=self.log.read_bytes()
        self.control("once");until=time.monotonic()+40
        while True:
            raw=self.log.read_bytes();assert raw.startswith(before) and len(raw)<65536
            delta=raw[len(before):].decode()
            if marker in delta and "down:" in self.control("status"):break
            assert self.server.poll() is None and time.monotonic()<until,(marker,delta)
            time.sleep(.04)
        assert delta.count(marker)==1 and self.down.exists()
        return delta
    def close_supervisor(self):
        assert "down:" in self.control("status")
        self.control("exit");self.server.wait(timeout=15);assert self.server.returncode==0
        self.out.close();print("TRANSITION_RUNSV_REAPED_DOWN",flush=True)
    def seal_receipt(self,path,doc):
        raw=g.json_bytes(doc)
        write_new(path,raw,0o600);write_new(path.with_suffix(".tag"),hmac.digest(self.key,raw,"sha256"),0o600)
    def check_receipt(self,path,doc):
        with g.directory(path.parent) as fd:
            raw,mode,_=g.read_at(fd,path.name,8192)
            tag,tagmode,_=g.read_at(fd,path.with_suffix(".tag").name,32)
        if mode!=0o600 or tagmode!=0o600 or not hmac.compare_digest(tag,hmac.digest(self.key,raw,"sha256")) or g.json_bytes(doc)!=raw:
            raise Held("wrapper receipt not authenticated")
    def verify(self):
        self.check_receipt(self.receipt,self.initial)
        if self.new_slot is not None:self.check_receipt(self.plan_receipt,self.plan)
        if hasattr(self,"failed_slot"):
            self.check_receipt(self.plan_receipt,self.plan)
            if entry(self.failed_slot)!=self.new:raise Held("failed wrapper changed")
        if self.closure() is not True:raise Held("closure")
        a=os.fstat(self.fd);b=self.lock.lstat()
        if (a.st_dev,a.st_ino)!=self.identity or (b.st_dev,b.st_ino)!=self.identity or a.st_nlink!=1 or stat.S_IMODE(a.st_mode)!=0o600 or os.pread(self.fd,8,0)!=b"CLOSED\n":raise Held("persistent closure lost")
        # Independent open must not acquire shared while we hold exclusive.
        other=os.open(self.lock,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            try:fcntl.flock(other,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:raise Held("exclusive lease lost")
        finally:os.close(other)
        if self.down.is_symlink() or self.down.read_bytes()!=b"" or self.down.stat().st_mode&0o777!=0o600:raise Held("down receipt")
        if entry(self.run)!=self.current or entry(self.old_slot)!=self.old:raise Held("old/run pin")
        if self.new_slot is not None and entry(self.new_slot)!=self.inert:raise Held("inert slot changed")
        return True
    def held_attempt(self,label):
        self.verify();state=self.root/"estado_actualizaciones.json";before=state.read_bytes()
        delta=self.once("TRANSITION_INERT_HELD" if self.current==self.inert else "ADMISSION_HELD")
        assert "ADMISSION_SHARED_LEASE_ACQUIRED" not in delta and state.read_bytes()==before
        print("TRANSITION_RUN_REFUSED",label,flush=True)
    def stage(self,pin):
        self.verify();self.pin=pin
        st=os.fstat(self.fd)
        cmd=[sys.executable,"-I","-S","-B",str(self.private/"channel_admission_qa.py"),str(self.lock),str(st.st_dev),str(st.st_ino),str(self.root),pin,"resume"]
        raw=("#!"+str(self.shell)+"\nexec "+shlex.join(cmd)+"\n").encode()
        self.new=digest(raw);self.new_slot=self.base/"inert-held"
        write_new(self.new_slot,raw,0o700)
        self.plan_receipt=self.base/"candidate-receipt.json"
        self.plan={**self.initial,"new":self.new,"policy":pin,"new_slot":str(self.new_slot)}
        self.seal_receipt(self.plan_receipt,self.plan)
        # Re-read authenticated intent before changing the service entry.
        self.check_receipt(self.plan_receipt,self.plan)
        # A separate helper performs actual atomic exchange and fsync; kill it
        # before acknowledgment, then recover by exact two-sided receipts.
        helper=Path(__file__).with_name("wrapper_exchange_child.py")
        z=subprocess.Popen([sys.executable,"-I","-S","-B",str(helper),str(self.run),str(self.new_slot),self.inert,self.new],env=self.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            assert z.stdout.readline().strip()=="EXCHANGE_DURABLE"
            z.kill();z.communicate(timeout=10);assert z.returncode==-9
        finally:
            if z.poll() is None:z.kill();z.communicate(timeout=10)
        self.check_receipt(self.plan_receipt,self.plan)
        if (entry(self.run),entry(self.new_slot))!=(self.new,self.inert):raise Held("unknown exchange position")
        self.current=self.new;self.verify()
        print("TRANSITION_HELPER_SIGKILL_EXACT_WRAPPER_PAIR_RECOVERED",flush=True)
        # Test altered independent durable tag; no real control files touched.
        bad=self.base/"bad-receipt.json"
        write_new(bad,g.json_bytes(self.plan),0o600);write_new(bad.with_suffix(".tag"),b"X"*32,0o600)
        try:self.check_receipt(bad,self.plan)
        except Held:pass
        else:raise AssertionError("altered receipt accepted")
        assert self.verify()
        print("TRANSITION_ALTERED_RECEIPT_REJECTED",flush=True)
    def rollback_wrapper(self):
        self.verify()
        if self.new_slot is not None:
            swap(self.run,self.new_slot)
            self.current=self.inert
            assert entry(self.new_slot)==self.new
            self.failed_slot=self.new_slot;self.new_slot=None
        self.verify()
    def reopen_new(self):
        self.verify()
        # This is after both code and identity journals close, and after the
        # exact code map and backups have independently been checked.
        pol=policy.ManagedPolicy.load(self.root,self.root/code.TXN/code.POLICY,self.pin,code.PACKAGE_PIN)
        assert pol.ready() is True
        assert self.current==self.new and entry(self.run)==self.new
        os.pwrite(self.fd,b"OPEN\n",0);os.ftruncate(self.fd,5);os.fsync(self.fd)
        fcntl.flock(self.fd,fcntl.LOCK_UN);os.close(self.fd)
        # The down sentinel remains. Only this one explicit isolated execution.
        delta=self.once("ADMISSION_OBSERVER_RETURNED_UNDER_SHARED_LEASE")
        assert "ACTUAL_CHANNEL_AVAILABLE_NO_PAYLOAD_OR_INSTALL resume 8.0.44 PASS" in delta
        self.close_supervisor()
        print("TRANSITION_FINAL_POLICY_RELEASE_ACTUAL_GUARDED_RUN_PASS",flush=True)
    def restore_old(self):
        self.verify()
        if self.current!=self.inert or any(os.path.lexists(self.root/n) for n in policy.JOURNALS):raise Held("rollback phase unresolved")
        self.close_supervisor()
        swap(self.run,self.old_slot)
        assert entry(self.run)==self.old and entry(self.old_slot)==self.inert and self.down.exists()
        assert os.pread(self.fd,8,0)==b"CLOSED\n" and entry(self.failed_slot)==self.new
        # Old wrapper byte exact, but stays down; no automatic activation.
        fcntl.flock(self.fd,fcntl.LOCK_UN);os.close(self.fd)
        print("TRANSITION_ROLLBACK_OLD_WRAPPER_EXACT_DOWN_NO_ACTIVATION_PASS",flush=True)
