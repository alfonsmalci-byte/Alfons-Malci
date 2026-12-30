"""HELD PDF adapter. Actual parser child, bounded pipes, exact process reaping.
Host/native laboratory runtime provenance is not a certificate of a physical Redmi.
"""
import hashlib,json,os,selectors,subprocess,sys,tempfile,time,stat
from pathlib import Path
PIN='521a4a9620da902fb061b8e4e9baa3caf7382c6985efbd5c5be483424dcc87d5';MAX_INPUT=12*1024*1024;MAX_OUTPUT=256*1024
sha=lambda b:hashlib.sha256(b).hexdigest()
class Held(ValueError):pass

def unique(pairs):
 r={}
 for k,v in pairs:
  if k in r:raise Held('duplicate response')
  r[k]=v
 return r

def stage_package(package,target):
 # Incoming tar modes can vary; admit exact bytes in a fresh private stage.
 # Only independently pinned public source, no symlinks or unrelated files.
 pin='9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1'
 def read_known(p,limit):
  st=p.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o022 or not 0<=st.st_size<=limit:raise Held('incoming package metadata')
  f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
  try:
   a=os.fstat(f)
   def ident(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid)
   if ident(a)!=ident(st):raise Held('incoming package changed')
   with os.fdopen(f,'rb',closefd=False) as stream:b=stream.read(limit+1)
   if len(b)!=a.st_size or ident(os.fstat(f))!=ident(a) or ident(p.lstat())!=ident(a):raise Held('incoming package changed')
   return b
  finally:os.close(f)
 raw=read_known(package/'manifest.json',16384)
 if sha(raw)!=pin:raise Held('incoming package pin')
 wanted=json.loads(raw,object_pairs_hook=unique)
 if len(wanted)!=62:raise Held('incoming package shape')
 observed=set()
 for d,dirs,files in os.walk(package,followlinks=False):
  p=Path(d);st=p.lstat()
  if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022:raise Held('incoming package directory')
  if any((p/n).is_symlink() for n in dirs):raise Held('incoming package link')
  observed.update(str((p/n).relative_to(package)) for n in files)
 if observed!=set(wanted)|{'manifest.json'}:raise Held('incoming package closure')
 target.mkdir(mode=0o700)
 for rel,digest in wanted.items():
  src=package/rel
  if src.resolve(strict=True)!=src or not src.is_relative_to(package):raise Held('incoming path')
  b=read_known(src,600000)
  if sha(b)!=digest:raise Held('incoming source pin')
  q=target
  for part in Path(rel).parts[:-1]:
   q=q/part;q.mkdir(mode=0o700,exist_ok=True)
  q=q/Path(rel).name
  fd=os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:f.write(b);os.fchmod(f.fileno(),0o600)
 fd=os.open(target/'manifest.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);os.fchmod(f.fileno(),0o600)
 return target

def reader(data,package,entry,work,*,budget=6.0,runtime_env=None):
 if not isinstance(data,bytes) or not 1<=len(data)<=MAX_INPUT or not 0<budget<=10:raise Held('input bound')
 if sha(entry.encode())!=PIN:raise Held('entry identity')
 exe=Path(sys.executable).resolve(strict=True);st=exe.stat();proc=Path('/proc/self/exe').stat()
 if (st.st_dev,st.st_ino)!=(proc.st_dev,proc.st_ino):raise Held('runtime identity')
 package=Path(package).resolve(strict=True);work=Path(work).resolve(strict=True)
 if work==package or package in work.parents:raise Held('work scope')
 with tempfile.TemporaryDirectory(prefix='luna-pdf-child-qa.',dir=work) as tmp:
  env={'HOME':tmp,'TMPDIR':tmp,'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
  if runtime_env is not None:
   # Native QA caller must be the previously signed/disposable runtime harness.
   # No ambient provider variable or user-supplied path is admitted.
   allowed={'PREFIX','LD_LIBRARY_PATH','PATH','LUNA_QA_APP_PREFIX'}
   if set(runtime_env)!=allowed:raise Held('runtime fields')
   prefix=Path(runtime_env['PREFIX']).resolve(strict=True);app=Path(runtime_env['LUNA_QA_APP_PREFIX'])
   if app!=Path('/data/data/com.termux/files/usr') or exe.parent!=(prefix/'bin').resolve() or runtime_env['LD_LIBRARY_PATH']!=str(prefix/'lib')+':'+str(app/'lib') or runtime_env['PATH']!=str(prefix/'bin')+':'+str(app/'bin')+':/system/bin':raise Held('runtime path')
   if any(os.path.lexists(p/'lib'/'python314.zip') for p in (prefix,app)):raise Held('unexpected Python zip')
   env.update(runtime_env)
  staged=stage_package(package,Path(tmp)/'parser')
  end=time.monotonic()+budget;out=bytearray();err=bytearray();reason=None
  p=subprocess.Popen([str(exe),'-I','-S','-B','-c',entry,str(staged)],cwd=tmp,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
  max_rss=192*1024
  samples=[]
  def exit_transition():
   # Android/Linux may have destroyed mm before waitpid reports exit.
   # Do not transfer more bytes or accept a result while measurement is
   # absent. Only a bounded, observable exit can resolve this transition.
   remain=end-time.monotonic()
   if remain<=0:raise Held('deadline')
   try:p.wait(timeout=min(remain,.025))
   except subprocess.TimeoutExpired:raise Held('live memory unmeasurable') from None
  def rss_guard():
   # Unreaped direct child PID cannot be reused. Missing memory on a
   # genuinely live process remains a hard refusal, not a bypass.
   if p.poll() is not None:return
   try:
    rows=Path(f'/proc/{p.pid}/status').read_text().splitlines();values={}
    for row in rows:
     k,sep,v=row.partition(':')
     if k in ('VmRSS','VmHWM') and sep:
      n,unit=v.split();assert unit=='kB';values[k]=int(n)
   except (OSError,ValueError,AssertionError):
    exit_transition();return
   if set(values)!={'VmRSS','VmHWM'}:exit_transition();return
   peak=max(values.values());samples.append(peak)
   if peak>max_rss:raise Held('RSS cap')
  try:
   with selectors.DefaultSelector() as sel:
    for f,b,kind in ((p.stdout,out,'out'),(p.stderr,err,'err')):
     os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,(kind,b))
    os.set_blocking(p.stdin.fileno(),False);sel.register(p.stdin,selectors.EVENT_WRITE,('in',None));sent=0;view=memoryview(data)
    while sel.get_map():
     remain=end-time.monotonic()
     if remain<=0:reason='deadline';break
     rss_guard()
     for k,_ in sel.select(min(remain,.025)):
      if time.monotonic()>=end:reason='deadline';break
      f=k.fileobj;kind,b=k.data
      try:
       if kind=='in':
        sent+=os.write(f.fileno(),view[sent:sent+65536])
        if sent==len(data):sel.unregister(f);f.close()
       else:
        cap=MAX_OUTPUT-len(out)-len(err);x=os.read(f.fileno(),min(8192,cap+1))
        if not x:sel.unregister(f);f.close()
        elif len(x)>cap:reason='output';break
        else:b.extend(x)
      except BlockingIOError:pass
      except BrokenPipeError:reason='input';break
     if reason:break
   if not reason:
    while p.poll() is None:
     remain=end-time.monotonic()
     if remain<=0:reason='deadline';break
     rss_guard();time.sleep(min(remain,.025))
    if not reason and p.returncode:
     # Diagnose actual child exit without including stderr or PDF content.
     # POSIX signal is encoded as a negative return code by Popen.
     rc=p.returncode
     if rc<0:reason='exit signal '+str(-rc)
     else:reason='exit status '+str(rc)
     # Only a coarse marker, no raw error or data.
     if err:
      marker='fatal-runtime' if b'Fatal Python error' in err else 'traceback' if b'Traceback (most recent call last)' in err else 'nonempty'
      reason+=' stderr '+marker
    if time.monotonic()>end:reason='deadline'
   if reason:raise Held(reason)
   if err:raise Held('stderr')
   doc=json.loads(out,object_pairs_hook=unique)
   if isinstance(doc,dict) and set(doc)=={'error','stage','reason','vm_before_kib'} and doc['error']=='PDF_HELD' and doc['stage'] in ('entry','limits','source','import','input','parse') and isinstance(doc['reason'],str) and len(doc['reason'])<64 and type(doc['vm_before_kib']) is int:raise Held('PDF refused/'+doc['stage']+'/'+doc['reason']+'/VmKiB='+str(doc['vm_before_kib']))
   if not isinstance(doc,dict) or set(doc)!={'texto','paginas','total','parcial','rss_kib'}:raise Held('PDF refused')
   if not isinstance(doc['texto'],str) or not doc['texto'].strip() or len(doc['texto'])>45100 or type(doc['paginas']) is not int or type(doc['total']) is not int or type(doc['parcial']) is not bool or not 1<=doc['paginas']<=min(60,doc['total']) or type(doc['rss_kib']) is not int or not 0<doc['rss_kib']<=max_rss or not samples or max(samples)>max_rss:raise Held('response shape')
   if doc['paginas']<doc['total'] and not doc['parcial']:raise Held('partial not reported')
   return doc
  finally:
   if p.poll() is None:p.kill();p.wait(timeout=1)
   for f in (p.stdin,p.stdout,p.stderr):f.close()
   try:os.waitpid(p.pid,os.WNOHANG)
   except ChildProcessError:pass
   else:raise AssertionError('not reaped')
