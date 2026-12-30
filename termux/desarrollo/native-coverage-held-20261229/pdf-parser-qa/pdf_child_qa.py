"""HELD PDF reader: exact patched public source, isolated child, no file output."""
import hashlib,importlib.abc,importlib.util,io,json,os,resource,stat,sys,time
from pathlib import Path
PIN='9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1'
MAX=12*1024*1024;CHARS=45000;STAGE='entry';VM_BEFORE=0
sha=lambda b:hashlib.sha256(b).hexdigest()
class Held(ValueError):pass

def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise Held('duplicate')
  d[k]=v
 return d

def read_local(path,maxsize):
 st=path.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o077 or st.st_size>maxsize:raise Held('file metadata')
 f=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  before=os.fstat(f)
  if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns):raise Held('file changed')
  with os.fdopen(f,'rb',closefd=False) as stream:b=stream.read(maxsize+1)
  after=os.fstat(f);now=path.lstat()
  if len(b)!=before.st_size or (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns) or (now.st_dev,now.st_ino)!=(after.st_dev,after.st_ino):raise Held('source changed')
  return b
 finally:os.close(f)

def capped(limit,soft,hard):
 current=resource.getrlimit(limit)
 cap=lambda v,n:min(v,n) if v!=resource.RLIM_INFINITY else n
 resource.setrlimit(limit,(cap(current[0],soft),cap(current[1],hard)))
 s,h=resource.getrlimit(limit)
 if s==resource.RLIM_INFINITY or h==resource.RLIM_INFINITY or s>soft or h>hard:raise Held('rlimit ineffective')

def run():
 global STAGE,VM_BEFORE
 try:
  for line in Path("/proc/self/status").read_text().splitlines():
   if line.startswith("VmSize:"):VM_BEFORE=int(line.split()[1]);break
 except (OSError,ValueError):pass
 if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):raise Held('entry flags')
 # Pinned code does not execute PDF JavaScript. Independent process bounds
 # address/CPU exposure; a hostile same-UID runtime must still be held.
 STAGE='limits'
 # Bionic may reserve >10 GiB of virtual address space before this code runs.
 # Bound incremental VA, not pretend virtual bytes equal physical RAM. Parent
 # separately samples exact child VmRSS/VmHWM and kills above 192 MiB.
 if 'LUNA_QA_APP_PREFIX' in os.environ:
  app=Path(os.environ['LUNA_QA_APP_PREFIX']);staged=Path(os.environ['PREFIX']).resolve(strict=True)
  if app!=Path('/data/data/com.termux/files/usr') or Path(sys.executable).resolve().parent!=(staged/'bin').resolve() or not 1<=VM_BEFORE<=64*1024*1024:raise Held('native baseline')
  cap_as=(VM_BEFORE+256*1024)*1024
 else:cap_as=384*1024*1024
 capped(resource.RLIMIT_AS,cap_as,cap_as)
 capped(resource.RLIMIT_CPU,2,3)
 capped(resource.RLIMIT_CORE,0,0)
 capped(resource.RLIMIT_FSIZE,0,0)
 STAGE='source'
 root=Path(sys.argv[1]);st=root.lstat()
 if root.resolve(strict=True)!=root or stat.S_IMODE(st.st_mode)!=0o700 or st.st_uid!=os.getuid():raise Held('package root')
 raw=read_local(root/'manifest.json',16384)
 if sha(raw)!=PIN:raise Held('package pin')
 wanted=json.loads(raw,object_pairs_hook=unique)
 if len(wanted)!=62 or set(wanted)-{'LICENSE'}!=set(n for n in wanted if n.startswith('pypdf/')):raise Held('package names')
 observed=set()
 for d,dirs,files in os.walk(root,followlinks=False):
  p=Path(d);ds=p.lstat()
  if not stat.S_ISDIR(ds.st_mode) or ds.st_uid!=os.getuid() or ds.st_mode&0o077:raise Held('directory metadata')
  for n in dirs:
   x=p/n
   if x.is_symlink() or not x.is_dir():raise Held('directory link')
  observed.update(str((p/n).relative_to(root)) for n in files)
 if observed!=set(wanted)|{'manifest.json'}:raise Held('package closure')
 modules={}
 for rel,digest in wanted.items():
  p=root/rel
  if p.resolve(strict=True)!=p or not p.is_relative_to(root):raise Held('source path')
  b=read_local(p,600000)
  if sha(b)!=digest:raise Held('source pin')
  if p.suffix=='.py':
   parts=Path(rel).parts;is_pkg=parts[-1]=='__init__.py';name='.'.join(parts[:-1] if is_pkg else (*parts[:-1],p.stem));modules[name]=(b,str(p),is_pkg)
 if len(modules)!=60 or any(n in sys.modules for n in modules):raise Held('module closure')
 if any(not p or Path(p).resolve()==root or root in Path(p).resolve().parents for p in sys.path):raise Held('package path')
 class Finder(importlib.abc.MetaPathFinder,importlib.abc.Loader):
  def find_spec(self,name,path=None,target=None):
   if name in modules:
    _,origin,pkg=modules[name];return importlib.util.spec_from_loader(name,self,origin=origin,is_package=pkg)
   if name=='pypdf' or name.startswith('pypdf.'):raise ImportError('unknown pypdf module')
   return None
  def create_module(self,spec):return None
  def exec_module(self,mod):
   b,origin,pkg=modules[mod.__name__];mod.__file__=origin
   exec(compile(b,origin,'exec'),mod.__dict__)
 sys.meta_path.insert(0,Finder())
 prefix=Path(sys.base_prefix).resolve(strict=True);allowed={prefix}
 if 'LUNA_QA_APP_PREFIX' in os.environ:
  app=Path(os.environ['LUNA_QA_APP_PREFIX']);staged=Path(os.environ['PREFIX']).resolve(strict=True)
  if app!=Path('/data/data/com.termux/files/usr') or Path(sys.executable).resolve().parent!=(staged/'bin').resolve():raise Held('native runtime paths')
  allowed.update((app,staged))
 STAGE='import'
 def fence(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise OSError('external operation denied')
  if event=='open':
   path,mode,flags=args
   if isinstance(path,int):return
   q=Path(os.fsdecode(path))
   if not q.is_absolute() or not any(q.resolve().is_relative_to(r) for r in allowed) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise OSError('file access denied')
 sys.addaudithook(fence)
 import pypdf
 if Path(pypdf.__file__).parent!=root/'pypdf':raise Held('wrong parser')
 STAGE='input'
 data=sys.stdin.buffer.read(MAX+1)
 if not 8<=len(data)<=MAX or not data.startswith(b'%PDF-'):raise Held('PDF input')
 STAGE='parse'
 reader=pypdf.PdfReader(io.BytesIO(data),strict=True)
 if reader.is_encrypted:raise Held('encrypted PDF')
 count=len(reader.pages);parts=[];used=0;page_count=0;truncated=False
 if count<1:raise Held('no pages')
 for i in range(min(count,60)):
  fragment=reader.pages[i].extract_text() or '';fragment=fragment.replace('\x00','');page_count+=1
  sep='\n\n' if parts else ''
  if used+len(sep)+len(fragment)>CHARS:
   room=max(0,CHARS-used-len(sep))
   if room:parts.append(sep+fragment[:room]);used+=len(sep)+room
   truncated=True;break
  parts.append(sep+fragment);used+=len(sep)+len(fragment)
  if used>=CHARS:truncated=True;break
 text=''.join(parts).strip()
 if not text:raise Held('no text layer')
 if truncated or page_count<count:text+='\n[Lectura parcial: no se procesó todo el PDF]'
 if len(text)>CHARS+100:raise Held('text bound')
 result={'texto':text,'paginas':page_count,'total':count,'parcial':truncated or page_count<count,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False,allow_nan=False).encode())

try:run()
except Exception as exc:
 # Only a fixed categorical reason, no raw source/data/parser message.
 known={"entry flags","rlimit ineffective","native baseline","package root","file metadata","file changed","source changed","package pin","package names","directory metadata","directory link","package closure","source path","source pin","module closure","package path","native runtime paths","wrong parser","PDF input","encrypted PDF","no pages","no text layer","text bound","duplicate"}
 reason=str(exc) if isinstance(exc,Held) and str(exc) in known else ("memory" if isinstance(exc,MemoryError) else "os error" if isinstance(exc,OSError) else "parser or unexpected error")
 sys.stdout.buffer.write(json.dumps({'error':'PDF_HELD','stage':STAGE,'reason':reason,'vm_before_kib':VM_BEFORE},separators=(',',':')).encode())
