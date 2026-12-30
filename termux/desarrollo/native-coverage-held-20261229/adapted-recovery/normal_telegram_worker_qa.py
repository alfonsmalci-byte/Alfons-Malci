"""One exact synthetic normal Telegram launch. No production service."""
import sys,os,stat,fcntl,json,hashlib,time,runpy
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root,base,bundle=map(Path,sys.argv[1:4]);pin=sys.argv[4];gatebase=base
here=Path(__file__).parent.resolve()
class Held(Exception):pass
def require(ok,detail):
    if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(p):
    s=p.lstat()
    require(not stat.S_ISLNK(s.st_mode) and s.st_uid==os.getuid(),'identity')
    return [s.st_dev,s.st_ino]
def private_read(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        s=os.fstat(fd);z=path.lstat()
        require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=limit and identity(path)==[s.st_dev,s.st_ino],'receipt mode')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
        n=os.fstat(fd)
        require(len(raw)==s.st_size and (n.st_size,n.st_mtime_ns,n.st_ctime_ns)==(s.st_size,s.st_mtime_ns,s.st_ctime_ns) and identity(path)==[s.st_dev,s.st_ino],'receipt changed')
        return raw
    finally:os.close(fd)
def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'duplicate')
        result[k]=v
    return result
def lock_identity(fd,path,want,limit=128):
    s=os.fstat(fd);v=path.lstat()
    require([s.st_dev,s.st_ino]==want==[v.st_dev,v.st_ino] and stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==v.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=limit,'lock identity')
def gate_open(fd,want):
    lock_identity(fd,gatebase/'admission',want,8)
    require(os.pread(fd,8,0)==b'OPEN\n','gate closed')
def no_pending():
    require(not any(os.path.lexists(root/n) for n in ('.luna_adaptive_lifecycle_HELD_QA.json','.luna_manual_lifecycle_qa.json','.luna_transaccion_actualizacion.json')),'pending journal')
def lock_probe(doc):
    fds=[]
    try:
        for name in ('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock'):
            f=os.open(root/name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK);fds.append(f)
            lock_identity(f,root/name,doc['locks'][name])
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Held('root lock busy')
            lock_identity(f,root/name,doc['locks'][name])
        no_pending()
    finally:
        for f in reversed(fds):os.close(f)
real_sleep=time.sleep
fd=None
try:
    for p,prefix in ((root,'luna-old-normal-home.'),(base,'luna-telegram-normal-qa.'),(bundle,'luna-key-recovery-')):
        require(p.resolve(strict=True)==p and p.name.startswith(prefix) and stat.S_IMODE(p.stat().st_mode)==0o700 and p.stat().st_uid==os.getuid(),'fixture path')
    require(Path.home()==root and not (root/'.env').exists(),'fixture HOME')
    fd=os.open(base/'admission',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise Held('consumer busy')
    require(os.pread(fd,8,0)==b'OPEN\n','gate closed')
    raw=private_read(base/'release.json',1024*1024)
    require(sha(raw)==pin,'release pin')
    doc=json.loads(raw,object_pairs_hook=unique)
    sys.path.insert(0,str(here))
    import adaptive_lifecycle_seal_qa as g
    require(g.json_bytes(doc)==raw,'canonical release')
    require(set(doc)=={'schema','phase','profile','profile_pin','plan_sha','policy_pin','source','root','base','bundle','gate','locks','worker','reap_sha','cursor','owner_sha','history_sha'} and doc['schema']==1 and doc['phase'] in ('commit','rollback'),'receipt schema')
    require(doc['root']==identity(root) and doc['base']==identity(base) and doc['bundle']==identity(bundle),'release scope')
    require(set(doc['locks'])=={'.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock'},'lock scope')
    gate_open(fd,doc['gate']);no_pending();lock_probe(doc)
    import adaptive_identity_profile_qa as ap
    import adaptive_code_transaction_qa as code
    import adaptive_managed_maintenance_qa as mp
    require(ap.pin(doc['profile'])==doc['profile_pin'],'profile pin')
    require(sha(private_read(root/code.TXN/code.PLAN,g.MAX_MANIFEST))==doc['plan_sha'],'plan pin')
    require(ap.verify_phase(root,doc['profile'],doc['phase']),'phase')
    plan=code.read_plan(root/code.TXN)
    require(plan['policy_pin']==doc['policy_pin'],'policy anchor')
    entry=here/('test_old_normal.py' if doc['phase']=='rollback' else 'test_new_normal.py')
    require(sha(entry.read_bytes())==doc['worker'],'worker pin')
    source='old' if doc['phase']=='rollback' else 'new'
    require(doc['source']==source,'source phase')
    policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,doc['policy_pin'],code.PACKAGE_PIN)
    policy.shadow_guard()
    if source=='new':require(ap.verify_managed_policy(policy),'managed policy')
    reapraw=private_read(bundle/'parent-reap.json',g.MAX_MANIFEST)
    require(sha(reapraw)==doc['reap_sha'],'parent reap pin')
    reap=json.loads(reapraw,object_pairs_hook=unique)
    require(reap['wait_status']=={'channel':0,'keys':0} and reap['request']['phase']==doc['phase'] and set(reap['request']['roles'])=={'channel','keys'},'parent reap binding')
    parent_stat=(Path('/proc')/str(os.getppid())/'stat').read_bytes().rsplit(b')',1)[1].split()
    require(int(parent_stat[1])==reap['request']['recovery_pid'],'recovery parent binding')
    for role in reap['request']['roles'].values():
        try:proc=(Path('/proc')/str(role['pid'])/'stat').read_bytes()
        except FileNotFoundError:continue
        require(int(proc.rsplit(b')',1)[1].split()[19])!=role['start'],'original supervisor still present')
    require(private_read(root/'memoria_telegram_offset.json',128).decode()==doc['cursor'],'cursor pin')
    require(sha(private_read(root/'.telegram_owner',128))==doc['owner_sha'] and sha(private_read(root/'memoria_telegram.json',8*1024*1024))==doc['history_sha'],'owner history pin')
    def closure():gate_open(fd,doc['gate']);no_pending()
    lock_probe(doc);closure()
    print('NORMAL_TELEGRAM_ADMISSION_VERIFIED_BEFORE_PRODUCT',source,flush=True)
    def pause():
        closure()
        print('NORMAL_TELEGRAM_ACTUAL_POLL_HOLDS_LEASE',source,flush=True)
        end=time.monotonic()+26
        while not (base/'worker-release').exists():
            require(time.monotonic()<end,'release timeout');real_sleep(.025)
        require(private_read(base/'worker-release',8)==b'RELEASE\n','release marker');closure()
    sys.argv=[str(entry),str(root),'resume'] if source=='old' else [str(entry),doc['policy_pin']]
    runpy.run_path(str(entry),run_name='__main__',init_globals={'QA_PAUSE':pause})
    closure()
    print('NORMAL_TELEGRAM_EXACT_WORKER_FINISHED',source,flush=True)
except (Held,PermissionError,FileNotFoundError) as err:
    print('NORMAL_TELEGRAM_HELD',str(err),flush=True);sys.exit(2)
except Exception as err:
    print('NORMAL_TELEGRAM_HELD',type(err).__name__,str(err)[:300],flush=True);sys.exit(3)
finally:
    if fd is not None:os.close(fd)
