"""Directed real execution of the supervisor's fixed worker bootstrap; no installed service."""
import ast,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent
raw=(here/'normal_maintenance_supervisor_qa.py').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c0ed5cd2401fa63c7f0f27a86c0004e0ac920b4449ad8df1e2a3855d4509c851'
vals={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(raw).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('WORKER_PIN','ENTRY_PIN','WORKER_BOOTSTRAP')}
for name,file in (('WORKER_PIN','normal_maintenance_worker_qa.py'),('ENTRY_PIN','normal_maintenance_entry_qa.py')):
    assert hashlib.sha256((here/file).read_bytes()).hexdigest()==vals[name]
with tempfile.TemporaryDirectory() as name:
    p=Path(name);worker=p/'worker.py'
    source=f"import sys\nassert __name__=='__main__' and __file__=={str(worker)!r}\nassert sys.argv==[{str(worker)!r},'r','b','bundle','pin']\nprint('AUTHENTIC_WORKER')\n".encode()
    pin=hashlib.sha256(source).hexdigest()
    def run(exp,expect=''):
        q=subprocess.run([sys.executable,'-I','-S','-B','-c',vals['WORKER_BOOTSTRAP'],str(worker),pin,'r','b','bundle','pin'],capture_output=True,text=True,timeout=5,env={'HOME':name,'TMPDIR':name,'PATH':'/usr/bin:/bin'})
        assert (q.returncode==0)==exp,(q.returncode,q.stdout,q.stderr)
        assert q.stdout.strip()==expect,(q.returncode,q.stdout,q.stderr)
    worker.write_bytes(source);worker.chmod(0o600);run(True,'AUTHENTIC_WORKER')
    worker.write_bytes(b"print('REPLACEMENT')\n");run(False)
    worker.write_bytes(source);worker.chmod(0o666);run(False)
    worker.chmod(0o600);worker.rename(p/'orig');worker.symlink_to(p/'orig');run(False)
    worker.unlink();worker.write_bytes(b' '*131073);run(False)
print('NORMAL_SUPERVISOR_FIXED_BOOTSTRAP_5_PASS')
