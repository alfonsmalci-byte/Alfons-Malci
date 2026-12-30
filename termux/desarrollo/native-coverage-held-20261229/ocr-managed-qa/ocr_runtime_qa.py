"""HELD admitted OCR runtime with exact language pack set and bounded child execution.
This QA binds host or actual disposable Termux runtime. No production trust authority."""
import hashlib,json,os,selectors,stat,subprocess,sys,tempfile,time
from pathlib import Path
ENTRY_SHA='4c462b3d7b9f6a28f8d95a89dab18512cf206a3c6ca20089e2dad637467278be'
PINS_SHA='a9eab791c90f9305739ebda20985e995305c4869616dc9c2621d2768d2fa8380'
MAX_OUTPUT=131072; MAX_RSS_KIB=192*1024;MAX_IMAGE=12*1024*1024
sha=lambda b:hashlib.sha256(b).hexdigest()
class Held(ValueError):pass

def known_file(p,pin,size=None,limit=32*1024*1024):
 p=Path(p)
 if p.parent.resolve(strict=True)!=p.parent or p.is_symlink():raise Held('Autoridad OCR no comprobable.')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  old=os.fstat(f.fileno())
  if not stat.S_ISREG(old.st_mode) or old.st_size<=0 or old.st_size>limit or (size is not None and old.st_size!=size) or old.st_mode&0o022:raise Held('Autoridad OCR no comprobable.')
  h=hashlib.sha256();count=0
  while True:
   data=f.read(262144)
   if not data:break
   count+=len(data);h.update(data)
   if count>limit:raise Held('Autoridad OCR no comprobable.')
  new=os.fstat(f.fileno()); visible=p.lstat()
  def identity(x):return x.st_dev,x.st_ino,x.st_size,x.st_mode,x.st_mtime_ns,x.st_ctime_ns
  if count!=old.st_size or h.hexdigest()!=pin or identity(old)!=identity(new) or identity(new)!=identity(visible):raise Held('Autoridad OCR no comprobable.')
  return identity(new)

def unique(rows):
 out={}
 for k,v in rows:
  if k in out:raise Held('Autoridad OCR no comprobable.')
  out[k]=v
 return out

def bounded(binary,binary_sha,models,mode,data,entry,work,env,budget,diag_list=False):
 if not 0<budget<=10 or type(data) is not bytes or len(data)>MAX_IMAGE or (mode=='list' and data):raise Held('Límite OCR gestionado.')
 exe=Path(sys.executable).resolve(strict=True)
 if os.stat(exe).st_ino!=os.stat('/proc/self/exe').st_ino or os.stat(exe).st_dev!=os.stat('/proc/self/exe').st_dev:raise Held('Runtime OCR no comprobable.')
 p=subprocess.Popen([str(exe),'-I','-S','-B','-c',entry,str(binary),binary_sha,str(models),mode],cwd=work,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
 end=time.monotonic()+budget;out=bytearray();err=bytearray();samples=[]
 def rss():
  if p.poll() is not None:return
  try:
   m={}
   for s in Path(f'/proc/{p.pid}/status').read_text().splitlines():
    n,_,v=s.partition(':')
    if n in ('VmRSS','VmHWM'):
     x,u=v.split();assert u=='kB';m[n]=int(x)
   if set(m)!={'VmRSS','VmHWM'}:raise ValueError()
  except (OSError,ValueError,AssertionError):
   try:p.wait(timeout=min(.025,max(.001,end-time.monotonic())))
   except subprocess.TimeoutExpired:raise Held('Memoria OCR no comprobable.') from None
   return
  peak=max(m.values());samples.append(peak)
  if peak>MAX_RSS_KIB:raise Held('Límite de memoria OCR.')
 try:
  with selectors.DefaultSelector() as sel:
   for stream,buf in ((p.stdout,out),(p.stderr,err)):
    os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,buf)
   if data:os.set_blocking(p.stdin.fileno(),False);sel.register(p.stdin,selectors.EVENT_WRITE,None)
   else:p.stdin.close()
   offset=0;write_failed=False
   while sel.get_map():
    rem=end-time.monotonic()
    if rem<=0:raise Held('Plazo OCR agotado.')
    rss()
    for key,_ in sel.select(min(rem,.025)):
     f=key.fileobj;buf=key.data
     try:
      if buf is None:
       offset+=os.write(f.fileno(),data[offset:offset+65536])
       if offset==len(data):sel.unregister(f);f.close()
      else:
       cap=MAX_OUTPUT-len(out)-len(err);b=os.read(f.fileno(),min(8192,cap+1))
       if not b:sel.unregister(f);f.close()
       elif len(b)>cap:raise Held('Salida OCR demasiado extensa.')
       else:buf.extend(b)
     except BlockingIOError:pass
     except BrokenPipeError:
      if buf is not None:raise
      # Preserve the actual exit status after an early child exit. Drain both
      # bounded output pipes; still reject a successful but incomplete input.
      write_failed=True;sel.unregister(f);f.close()
  while p.poll() is None:
   rem=end-time.monotonic()
   if rem<=0:raise Held('Plazo OCR agotado.')
   rss();time.sleep(min(.025,rem))
  if p.returncode!=0:
   # Only disposable synthetic input: report bounded classification, never OCR text.
   low=bytes(err).lower()
   diagnostic={'scudo':b'scudo','allocation':b'allocate','ENOMEM':b'out of memory','thread':b'thread','linker':b'linker','operation_not_permitted':b'operation not permitted','permission_denied':b'permission denied','abort':b'abort','bad_syscall':b'bad system call','cannot_link':b'cannot link','dlopen':b'dlopen','failed_to_map':b'failed to map','mmap':b'mmap','memory':b'memory','file':b'file'}
   print('QA_SYNTHETIC_OCR_CHILD_STATUS',mode,p.returncode,'sent',offset,'of',len(data),'broken_pipe',write_failed,'stderr_bytes',len(err),'classes',','.join(k for k,v in diagnostic.items() if v.lower() in low) or 'none',flush=True)
   if diag_list and mode=='list' and not data:
    # Explicit disposable, no-image diagnostic. Only exact signed tool startup stderr.
    for i,line in enumerate(bytes(err[:1200]).decode('utf-8','replace').splitlines()[:12]):
     print('QA_SYNTHETIC_LIST_STARTUP_STDERR',i,ascii(line[:280]),flush=True)
   categorias={90:'flags',91:'argumentos',92:'identidad',93:'modo',94:'entorno',95:'arquitectura',96:'barrera',97:'socket',98:'exec descriptor',99:'permiso descriptor',100:'presupuesto virtual CFI'}
   if p.returncode in categorias:raise Held('Aislamiento OCR no comprobable: '+categorias[p.returncode]+'.')
   if p.returncode<0:raise Held('OCR detenido por límite o fallo del motor.')
   raise Held('Tesseract no pudo leer la imagen; formato o imagen no válidos.')
  if hasattr(sys,'getandroidapilevel'):
   # The admitted child must prove its exact effective kernel budgets.
   rows=bytes(err).splitlines()
   receipts=[x for x in rows if x.startswith(b'LUNA_OCR_CFI_BUDGET_V1 ')]
   try:
    tag,sv,sc,sd=receipts[0].split()
    if len(receipts)!=1 or rows[0]!=receipts[0]:raise ValueError()
    v,cap,dat=map(int,(sv,sc,sd))
    if v<=0 or cap!=v+2*1024**3+256*1024**2 or dat!=256*1024**2:raise ValueError()
   except (ValueError,IndexError):raise Held('Presupuesto virtual CFI no comprobable.') from None
  if write_failed or offset!=len(data):raise Held('Entrada OCR incompleta.')
  if time.monotonic()>end or not samples:raise Held('Ejecución OCR no comprobable.')
  # stderr may contain engine diagnostics/image-derived content: never reveal it.
  return out.decode('utf-8',errors='strict'),max(samples)
 finally:
  if p.poll() is None:p.kill();p.wait(timeout=2)
  for f in (p.stdin,p.stdout,p.stderr):f.close()
  try:os.waitpid(p.pid,os.WNOHANG)
  except ChildProcessError:pass
  else:raise AssertionError('OCR child not reaped')

class Runtime:
 def __init__(self,binary,binary_sha,models,pins,entry,work,*,native_lib=None,admission=None,diag_list=False):
  self.binary=Path(binary);self.binary_sha=binary_sha;self.models=Path(models);self.pins=Path(pins);self.entry_path=Path(entry);self.work=Path(work)
  if any(p.resolve(strict=True)!=p for p in (self.binary,self.models,self.pins,self.entry_path,self.work)):raise Held('Rutas OCR no comprobables.')
  self.native_lib=Path(native_lib) if native_lib else None;self.admission=admission;self.diag_list=diag_list
  if self.native_lib is not None and self.native_lib.resolve(strict=True)!=self.native_lib:raise Held('Runtime OCR no comprobable.')
  if hasattr(sys,'getandroidapilevel') and self.native_lib is None:raise Held('Runtime OCR nativo pendiente.')
  self.calls=[];self._check()
 def _check(self):
  if self.admission is not None:self.admission()
  known_file(self.pins,PINS_SHA,limit=8192);pin_bytes=self.pins.read_bytes()
  if len(pin_bytes)>8192 or sha(pin_bytes)!=PINS_SHA:raise Held('Autoridad OCR no comprobable.')
  pins=json.loads(pin_bytes,object_pairs_hook=unique)
  if set(pins)!={'LICENSE','eng.traineddata','ita.traineddata','ron.traineddata','spa.traineddata','sqi.traineddata','osd.traineddata'}:raise Held('Inventario OCR no comprobable.')
  root=self.models.stat();
  if not stat.S_ISDIR(root.st_mode) or root.st_uid!=os.getuid() or root.st_mode&0o022:raise Held('Directorio OCR no comprobable.')
  present={p.name for p in self.models.iterdir()}
  for n in sorted(set(pins)-present):
   if n.endswith('.traineddata'):raise Held('Idioma OCR no instalado: '+n[:-12])
   raise Held('Licencia OCR no comprobable.')
  if present!=set(pins):raise Held('Inventario OCR no comprobable.')
  records={n:known_file(self.models/n,x['sha256'],x['bytes']) for n,x in sorted(pins.items())}
  records['directory']=(root.st_dev,root.st_ino,root.st_mode,root.st_mtime_ns,root.st_ctime_ns)
  records['binary']=known_file(self.binary,self.binary_sha,limit=4*1024*1024)
  records['entry']=known_file(self.entry_path,ENTRY_SHA,limit=16384)
  entry=self.entry_path.read_text();assert sha(entry.encode())==ENTRY_SHA
  return records,entry
 def _call(self,mode,data,budget):
  proof,entry=self._check()
  with tempfile.TemporaryDirectory(prefix='luna-ocr-child-qa.',dir=self.work) as tmp:
   env={'HOME':tmp,'TMPDIR':tmp,'LANG':'C.UTF-8','PATH':'/usr/bin:/bin','OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1','TESSDATA_PREFIX':str(self.models)}
   if self.native_lib is not None:env.update(LD_LIBRARY_PATH=str(self.native_lib),PREFIX=str(self.native_lib.parent),PATH=str(self.native_lib.parent/'bin')+':/system/bin')
   text,peak=bounded(self.binary,self.binary_sha,self.models,mode,data,entry,tmp,env,budget,self.diag_list)
  if self._check()!=(proof,entry):raise Held('Autoridad OCR cambió durante lectura.')
  self.calls.append((mode,peak));return text
 def idiomas(self):
  s=self._call('list',b'',4);lines=s.splitlines()
  if not lines or lines[0]!=f'List of available languages in "{self.models}/" (6):' or len(lines)!=7 or set(lines[1:])!={'eng','ita','osd','ron','spa','sqi'}:raise Held('Inventario OCR no comprobable.')
  return tuple(lines[1:])
 def reconocer(self,data,lang,psm,restante):
  return self._call(lang+':'+psm,data,min(8,restante))
