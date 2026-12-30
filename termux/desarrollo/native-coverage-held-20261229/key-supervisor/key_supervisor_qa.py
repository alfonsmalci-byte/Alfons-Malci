"""Actual signed native runsv owns a known synthetic key watcher; no production."""
import os,sys,stat,subprocess,tempfile,time,select,hashlib,fcntl,hmac,json,shlex,re
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
old,new=map(lambda x:Path(x).resolve(),sys.argv[1:3])
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def put(path,raw,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode)
 try:
  with os.fdopen(fd,'wb',closefd=False) as f:f.write(raw);f.flush();os.fsync(fd)
 finally:os.close(fd)
def ident(p):
 s=p.lstat();assert not stat.S_ISLNK(s.st_mode)
 return [s.st_dev,s.st_ino]
def pidfd(pid):
 if hasattr(os,'pidfd_open'):fd=os.pidfd_open(pid,0)
 else:
  import ctypes
  fn=ctypes.CDLL('libc.so',use_errno=True).pidfd_open;fn.argtypes=(ctypes.c_int,ctypes.c_uint);fn.restype=ctypes.c_int
  fd=fn(pid,0);assert fd>=0,ctypes.get_errno()
 assert os.readlink(f'/proc/self/fd/{fd}')=='anon_inode:[pidfd]'
 assert f'Pid:\t{pid}' in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines()
 assert fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC
 return fd
def ready(fd,ms=0):
 p=select.poll();p.register(fd,select.POLLIN)
 r=p.poll(ms);return bool(r and r[0][1]&select.POLLIN and not r[0][1]&(select.POLLERR|select.POLLNVAL))
def proc_receipt(pid,executable,args,parent=None):
 p=Path('/proc')/str(pid);st=(p/'stat').read_bytes().rsplit(b')',1)[1].split()
 assert st[0] not in (b'Z',b'X') and p.stat().st_uid==os.getuid()
 assert (p/'cmdline').read_bytes()==b'\0'.join(os.fsencode(x) for x in args)+b'\0'
 a=(p/'exe').stat();b=executable.stat();assert (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
 if parent is not None:assert int(st[1])==parent
 return {'pid':pid,'start':int(st[19]),'exe':[a.st_dev,a.st_ino],'argv_sha':sha((p/'cmdline').read_bytes()),'uid':os.getuid(),'parent':int(st[1])}
def sv(env,service,verb):
 z=subprocess.run([str(Path(env['PREFIX'])/'bin/sv'),'-w','5',verb,str(service)],env=env,capture_output=True,text=True,timeout=10)
 assert z.returncode==0,(verb,z.stdout,z.stderr)
 return z.stdout
def poll_until(predicate,seconds=25):
 end=time.monotonic()+seconds
 while True:
  v=predicate()
  if v:return v
  assert time.monotonic()<end,'timed out'
  time.sleep(.04)
def snap(home):
 p=home/'.config/luna/estado_keys.json'
 if not p.exists():return None
 return (ident(p),stat.S_IMODE(p.stat().st_mode),sha(p.read_bytes()),p.stat().st_mtime_ns)
def gate_controller(base):
 p=base/'admission';fd=os.open(p,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC)
 fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert os.pread(fd,8,0)==b'OPEN\n'
 os.pwrite(fd,b'CLOSED\n',0);os.ftruncate(fd,7);os.fsync(fd)
 print('KEY_GATE_CLOSED_DURABLE',flush=True)
 time.sleep(120)
 raise AssertionError('controller should be killed')
def recovery_cli(base,home,expected):
 assert base.resolve()==base and base.name.startswith('luna-key-supervisor-qa.') and home.resolve()==home and home.name.startswith('luna-key-home-')
 key=sys.stdin.buffer.read(33);assert len(key)==32
 raw=(base/'receipt.json').read_bytes();tag=(base/'receipt.tag').read_bytes()
 assert sha(raw)==expected and hmac.compare_digest(tag,hmac.digest(key,raw,'sha256'))
 receipt=json.loads(raw);assert canon(receipt)==raw
 assert set(receipt)=={'process','service','supervise','run_sha','gate','home','state','worker','worker_exit','source_map'}
 env=os.environ.copy();service=base/'luna-keys';exe=Path(env['PREFIX'])/'bin/runsv'
 if proc_receipt(receipt['process']['pid'],exe,[str(exe),str(service)])!=receipt['process']:raise ValueError('supervisor identity')
 assert ident(service)==receipt['service'] and ident(service/'supervise')==receipt['supervise'] and sha((service/'run').read_bytes())==receipt['run_sha']
 assert ident(base/'admission')==receipt['gate'] and (base/'admission').read_bytes()==b'CLOSED\n'
 assert ident(home)==receipt['home'] and canon(snap(home))==canon(receipt['state']) and sha((base/'source-map.json').read_bytes())==receipt['source_map']
 assert receipt['worker_exit']=={'pidfd_exit':True,'runsv_reap':True}
 p=Path('/proc')/str(receipt['worker']['pid'])/'stat'
 try:v=p.read_bytes()
 except FileNotFoundError:pass
 else:assert int(v.rsplit(b')',1)[1].split()[19])!=receipt['worker']['start']
 assert 'down:' in sv(env,service,'status')
 sf=pidfd(receipt['process']['pid'])
 fd=os.open(base/'admission',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert not ready(sf)
  assert proc_receipt(receipt['process']['pid'],exe,[str(exe),str(service)])==receipt['process']
  sv(env,service,'exit');assert ready(sf,15000)
  print('KEY_SUPERVISOR_FRESH_RECOVERY_EXACT_PIDFD_EXIT',flush=True)
 finally:os.close(fd);os.close(sf)
def main():
 assert os.environ.get('LUNA_QA_APP_PREFIX')=='/data/data/com.termux/files/usr' and os.getuid()>=10000
 prefix=Path(os.environ['PREFIX']);exe=prefix/'bin/runsv';shell=prefix/'bin/sh'
 for mode,src,count,expected_pin in [('old',old,112,'81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'),('new',new,205,'1cf2af02aeb9e86c766cb6fa3b49fe67cdc8fa4a997340f445a187b3f3dd8a83')]:
  root=Path(tempfile.mkdtemp(prefix='luna-old-normal-home.'));home=Path(tempfile.mkdtemp(prefix='luna-key-home-'));base=Path(tempfile.mkdtemp(prefix='luna-key-supervisor-qa.'))
  mapping={p.name:sha(p.read_bytes()) for p in src.glob('*.py')}
  assert len(mapping)==count and sha(canon(mapping))==expected_pin
  for n in mapping:
   raw=(src/n).read_bytes()
   if mode=='old' and n=='gestor_keys_luna.py':
    raw+=b'\n';assert sha(raw)=='3f5b2d5a97248a8bf3ff1e840a4d2c23a0d46adaaeaa24c2eaec5eafdfb5aebd'
    mapping[n]=sha(raw)
   put(root/n,raw)
  if mode=='old':
   expected_pin='6138631f60b9c0b84357bc4a98648ac682a8c49a8d841df71bd31c63f0ee4462'
   assert sha(canon(mapping))==expected_pin
  put(root/'.luna_synthetic_fixture_ONLY',b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n')
  put(base/'source-map.json',canon(mapping));put(base/'admission',b'OPEN\n')
  env={'HOME':str(home),'TMPDIR':str(base),'LANG':'C.UTF-8','PREFIX':str(prefix),'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX'],'PATH':os.environ['PATH'],'LD_LIBRARY_PATH':os.environ['LD_LIBRARY_PATH']}
  dev,ino=ident(base/'admission')
  args=[sys.executable,'-I','-S','-B',str(here/'key_service_worker.py'),str(root),str(base),str(home),str(dev),str(ino),mode,expected_pin]
  service=base/'luna-keys';service.mkdir(mode=0o700)
  put(service/'down',b'');run=('#!'+str(shell)+'\nexec '+shlex.join(args)+'\n').encode();put(service/'run',run,0o700)
  log=base/'supervisor.log'
  with log.open('xb') as f:server=subprocess.Popen([str(exe),str(service)],cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT)
  sf=None;wf=None
  try:
   poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
   poll_until(lambda:'down:' in sv(env,service,'status'))
   sf=pidfd(server.pid);receipt={'process':proc_receipt(server.pid,exe,[str(exe),str(service)]),'service':ident(service),'supervise':ident(service/'supervise'),'run_sha':sha(run),'gate':ident(base/'admission')}
   assert os.path.samefile(Path('/proc')/str(server.pid)/'cwd',service)
   sv(env,service,'once')
   marker='KEY_SUPERVISOR_PREADMITTED_BEFORE_CYCLE' if mode=='old' else 'KEY_SUPERVISOR_ACTUAL_SLEEP_WRITTEN'
   poll_until(lambda:marker in log.read_text())
   st=sv(env,service,'status');match=re.search(r'run: .*?\(pid (\d+)\)',st);assert match,st
   pid=int(match.group(1));wf=pidfd(pid)
   wr=proc_receipt(pid,Path(sys.executable),args,server.pid)
   assert not ready(wf) and (snap(home) is None)==(mode=='old')
   lock=os.open(base/'admission',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:pass
    else:raise AssertionError('active watcher missed')
   finally:os.close(lock)
   print('KEY_SUPERVISOR_ACTIVE_CHILD_BLOCKS_EXCLUSIVE',mode,flush=True)
   put(base/'release',b'RELEASE\n')
   assert ready(wf,15000)
   poll_until(lambda:'down:' in sv(env,service,'status'))
   # runsv, not orchestrator, is parent and reaps this exact PID.
   assert not (Path('/proc')/str(pid)).exists() and log.read_text().count('KEY_SUPERVISOR_ACTUAL_CYCLE_RETURNED '+mode)==1
   assert int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
   before=snap(home);assert before is not None
   print('KEY_SUPERVISOR_EXACT_PIDFD_EXIT_AND_RUNSV_REAP',mode,flush=True)
   c=subprocess.Popen([sys.executable,'-I','-S','-B',str(Path(__file__)),str(old),str(new),'close',str(base)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   try:
    assert c.stdout.readline().strip()=='KEY_GATE_CLOSED_DURABLE'
    assert server.poll() is None and not ready(sf)
    c.kill();assert c.wait(timeout=10)==-9
   finally:
    if c.poll() is None:c.kill();c.wait(timeout=10)
   start=log.read_text()
   sv(env,service,'once')
   poll_until(lambda:'KEY_SUPERVISOR_ADMISSION_HELD' in log.read_text()[len(start):])
   poll_until(lambda:'down:' in sv(env,service,'status'))
   assert log.read_text()[len(start):].count('KEY_SUPERVISOR_ADMISSION_HELD')==1 and 'KEY_SUPERVISOR_LEASE_ACQUIRED' not in log.read_text()[len(start):] and snap(home)==before
   assert server.poll() is None and not ready(sf)
   print('KEY_SUPERVISOR_ONCE_REFUSED_AFTER_CONTROLLER_SIGKILL',mode,flush=True)
   receipt.update(home=ident(home),state=before,worker=wr,worker_exit={'pidfd_exit':True,'runsv_reap':True},source_map=expected_pin)
   key=os.urandom(32);wrong=json.loads(canon(receipt));wrong['process']['start']+=1;raw=canon(wrong)
   put(base/'receipt.json',raw);put(base/'receipt.tag',hmac.digest(key,raw,'sha256'))
   command=[sys.executable,'-I','-S','-B',str(Path(__file__)),str(old),str(new),'recover',str(base),str(home)]
   bad=subprocess.run(command+[sha(raw)],input=key,env=env,capture_output=True,timeout=30)
   assert bad.returncode!=0 and b'supervisor identity' in bad.stderr and server.poll() is None and snap(home)==before
   raw=canon(receipt);(base/'receipt.json').write_bytes(raw);(base/'receipt.tag').write_bytes(hmac.digest(key,raw,'sha256'))
   good=subprocess.run(command+[sha(raw)],input=key,env=env,capture_output=True,timeout=40)
   assert good.returncode==0 and b'KEY_SUPERVISOR_FRESH_RECOVERY_EXACT_PIDFD_EXIT' in good.stdout,(good.stderr[-1000:],good.stdout)
   print(good.stdout.decode().strip(),mode,flush=True)
   assert ready(sf,15000);server.wait(timeout=15);assert server.returncode==0
   print('KEY_SUPERVISOR_WRONG_RECEIPT_HELD_AND_EXACT_REAP',mode,flush=True)
  finally:
   if server.poll() is None:
    try:sv(env,service,'exit');server.wait(timeout=10)
    except BaseException:server.terminate();server.wait(timeout=10)
   for fd in (wf,sf):
    if fd is not None:os.close(fd)
 print('KEY_SUPERVISOR_NATIVE_BOTH_EXACT_PASS',flush=True)
if len(sys.argv)==5 and sys.argv[3]=='close':gate_controller(Path(sys.argv[4]))
elif len(sys.argv)==7 and sys.argv[3]=='recover':recovery_cli(Path(sys.argv[4]),Path(sys.argv[5]),sys.argv[6])
elif len(sys.argv)==3:main()
else:raise AssertionError('arguments')
