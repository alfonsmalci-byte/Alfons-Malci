"""HELD owner-local HTTPS transport with hard child-process deadline.

The future authenticated installer must supply a trusted signed helper pin,
CA package pin, isolated interpreter, private directory, locally loaded token
and closed-gate observer. None are discovered or deployed here.
"""
import hashlib,json,os,re,stat,subprocess,tempfile,time
from pathlib import Path
MAX_CA=2*1024*1024
MAX_SOURCE=64*1024
MAX_ID=2**63-2
ALLOWED={'getMe':{},'getWebhookInfo':{},'getUpdates':{'limit':1,'timeout':0}}
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pairs(values):
 d={}
 for k,v in values:
  require(k not in d,'duplicate worker response field');d[k]=v
 return d
def stamp(st):return (st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def pinned(path,pin,limit):
 path=Path(path);require(path.is_absolute() and path.resolve(strict=True)==path and re.fullmatch('[a-f0-9]{64}',pin or '') is not None,'pinned input unavailable')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=path.lstat();require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and 0<st.st_size<=limit and stamp(st)==stamp(z),'pinned input identity')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
  require(len(raw)==st.st_size and sha(raw)==pin and stamp(st)==stamp(os.fstat(fd))==stamp(path.lstat()),'pinned input changed')
  return raw,stamp(st)
 finally:os.close(fd)
def private(work):
 work=Path(work);st=work.lstat()
 require(work.is_absolute() and work.resolve(strict=True)==work and stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'private worker scratch unavailable')
 return work,(st.st_dev,st.st_ino,st.st_uid,st.st_mode)

# Only public code and CA bytes cross inherited files. The token exists only
# in the local parent and child's stdin, never in argv, env, file or output.
BOOTSTRAP=r"""
import hashlib,json,os,resource,sys,types
def read(fd,expected,limit):
 with os.fdopen(fd,'rb') as f:raw=f.read(limit+1)
 if not 0<len(raw)<=limit or hashlib.sha256(raw).hexdigest()!=expected:raise ValueError()
 return raw
try:
 if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode) or len(sys.argv)!=6:raise ValueError()
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 raw=read(int(sys.argv[1]),sys.argv[3],64*1024)
 pem=read(int(sys.argv[2]),sys.argv[4],2*1024*1024)
 method=sys.argv[5]
 mod=types.ModuleType('owner_queue_snapshot');mod.__file__='<signed-queue-snapshot>';sys.modules[mod.__name__]=mod
 exec(compile(raw,mod.__file__,'exec',dont_inherit=True),mod.__dict__)
 if method not in ('getMe','getWebhookInfo','getUpdates'):raise ValueError()
 secret=sys.stdin.buffer.read(257)
 if not 0<len(secret)<=256:raise ValueError()
 token=secret.decode('ascii');t=mod.Transport.from_pem(token,pem)
 result=t(method,dict(mod.ALLOWED[method]))
 # No remote bodies or actual webhook URL leave this process.
 if method=='getMe':
  if type(result) is not dict or type(result.get('id')) is not int or result.get('is_bot') is not True:raise ValueError()
  result={'id':result['id'],'is_bot':True}
 elif method=='getWebhookInfo':
  if type(result) is not dict or type(result.get('url')) is not str or type(result.get('pending_update_count')) is not int:raise ValueError()
  result={'url':'' if result['url']=='' else 'NONEMPTY','pending_update_count':result['pending_update_count']}
 else:
  if type(result) is not list:raise ValueError()
  result=[{}] if result else []
 sys.stdout.write(json.dumps({'result':result},separators=(',',':'),ensure_ascii=True))
except BaseException:
 sys.exit(72)
"""
def child_process(python,work,source,sourcepin,ca,capin,method,secret,*,deadline=6):
 """Actual hard deadline, no retry. A timeout kills and reaps this exact child."""
 require(type(deadline) in (float,int) and 0<deadline<=8,'worker deadline')
 python=Path(python);require(python.is_absolute() and python.resolve(strict=True)==python and os.path.samefile(python,'/proc/self/exe'),'same trusted interpreter required')
 work,want=private(work);start=time.monotonic()
 with tempfile.TemporaryFile(dir=work) as code,tempfile.TemporaryFile(dir=work) as trust:
  code.write(source);code.seek(0);trust.write(ca);trust.seek(0)
  cmd=[str(python),'-I','-S','-B','-c',BOOTSTRAP,str(code.fileno()),str(trust.fileno()),sourcepin,capin,method]
  env={'HOME':str(work),'TMPDIR':str(work),'PATH':'/system/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
  p=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(code.fileno(),trust.fileno()),start_new_session=True)
  try:
   remain=deadline-(time.monotonic()-start)
   if remain<=0:raise subprocess.TimeoutExpired(cmd,deadline)
   out,err=p.communicate(secret,timeout=remain)
  except subprocess.TimeoutExpired:
   if p.poll() is None:p.kill()
   p.communicate(timeout=2);require(p.returncode is not None,'bounded child not reaped')
   raise Held('Telegram observation deadline exceeded; child reaped') from None
  finally:
   if p.poll() is None:p.kill();p.wait(timeout=2)
  require(p.returncode==0 and not err and 0<len(out)<=4096 and time.monotonic()-start<=deadline and private(work)[1]==want,'Telegram observation child held')
 try:
  d=json.loads(out,object_pairs_hook=pairs)
 except (UnicodeError,ValueError,RecursionError):raise Held('bounded response invalid') from None
 require(type(d) is dict and set(d)=={'result'},'bounded response shape')
 return d['result']
class BoundedTransport:
 def __init__(self,token,cafile,capin,helper,helperpin,work,python):
  require(type(token) is str and re.fullmatch(r'[1-9][0-9]{0,18}:[A-Za-z0-9_-]{20,128}',token) is not None and int(token.split(':',1)[0])<=MAX_ID,'local bot identity invalid')
  self._secret=token.encode('ascii');self.bot=int(token.split(':',1)[0]);self._ca=Path(cafile);self._capin=capin;self._helper=Path(helper);self._helperpin=helperpin
  self._work,self._workid=private(work);self._python=Path(python)
  self._source,self._sourceid=pinned(self._helper,helperpin,MAX_SOURCE);self._pem,self._caid=pinned(self._ca,capin,MAX_CA)
 def __call__(self,method,payload):
  require(type(payload) is dict and method in ALLOWED and payload==ALLOWED[method] and all(type(x) is int for x in payload.values()),'unapproved method')
  def pins():
   require(private(self._work)[1]==self._workid and pinned(self._helper,self._helperpin,MAX_SOURCE)==(self._source,self._sourceid) and pinned(self._ca,self._capin,MAX_CA)==(self._pem,self._caid),'worker authority changed')
  pins();r=child_process(self._python,self._work,self._source,self._helperpin,self._pem,self._capin,method,self._secret);pins()
  if method=='getMe':require(type(r) is dict and set(r)=={'id','is_bot'} and type(r.get('id')) is int and r['id']==self.bot and r['is_bot'] is True,'bot identity changed')
  elif method=='getWebhookInfo':require(type(r) is dict and set(r)=={'url','pending_update_count'} and r['url'] in ('','NONEMPTY') and type(r['pending_update_count']) is int,'webhook observation invalid')
  else:require(type(r) is list and (not r or r==[{}]),'queue observation invalid')
  return r
