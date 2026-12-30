"""HELD PDF adapter. Actual parser child, bounded pipes, exact process reaping.
Host/native laboratory runtime provenance is not a certificate of a physical Redmi.
"""
import hashlib,json,os,selectors,subprocess,sys,tempfile,time
from pathlib import Path
PIN='50c4b0088c31dfa2bec9f6f4d5000ffbb8c8eed9839c7df4e972a24f849eda83';MAX_INPUT=12*1024*1024;MAX_OUTPUT=256*1024
sha=lambda b:hashlib.sha256(b).hexdigest()
class Held(ValueError):pass

def unique(pairs):
 r={}
 for k,v in pairs:
  if k in r:raise Held('duplicate response')
  r[k]=v
 return r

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
  end=time.monotonic()+budget;out=bytearray();err=bytearray();reason=None
  p=subprocess.Popen([str(exe),'-I','-S','-B','-c',entry,str(package)],cwd=tmp,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
  try:
   with selectors.DefaultSelector() as sel:
    for f,b,kind in ((p.stdout,out,'out'),(p.stderr,err,'err')):
     os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,(kind,b))
    os.set_blocking(p.stdin.fileno(),False);sel.register(p.stdin,selectors.EVENT_WRITE,('in',None));sent=0;view=memoryview(data)
    while sel.get_map():
     remain=end-time.monotonic()
     if remain<=0:reason='deadline';break
     for k,_ in sel.select(remain):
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
    remain=end-time.monotonic()
    if remain<=0:reason='deadline'
    else:
     try:reason='exit' if p.wait(timeout=remain) else None
     except subprocess.TimeoutExpired:reason='deadline'
    if time.monotonic()>end:reason='deadline'
   if reason:raise Held(reason)
   if err:raise Held('stderr')
   doc=json.loads(out,object_pairs_hook=unique)
   if isinstance(doc,dict) and set(doc)=={'error','stage'} and doc['error']=='PDF_HELD' and doc['stage'] in ('entry','limits','source','import','input','parse'):raise Held('PDF refused/'+doc['stage'])
   if not isinstance(doc,dict) or set(doc)!={'texto','paginas','total','parcial','rss_kib'}:raise Held('PDF refused')
   if not isinstance(doc['texto'],str) or not doc['texto'].strip() or len(doc['texto'])>45100 or type(doc['paginas']) is not int or type(doc['total']) is not int or type(doc['parcial']) is not bool or not 1<=doc['paginas']<=min(60,doc['total']) or type(doc['rss_kib']) is not int or not 0<doc['rss_kib']<=384*1024:raise Held('response shape')
   if doc['paginas']<doc['total'] and not doc['parcial']:raise Held('partial not reported')
   return doc
  finally:
   if p.poll() is None:p.kill();p.wait(timeout=1)
   for f in (p.stdin,p.stdout,p.stderr):f.close()
   try:os.waitpid(p.pid,os.WNOHANG)
   except ChildProcessError:pass
   else:raise AssertionError('not reaped')
