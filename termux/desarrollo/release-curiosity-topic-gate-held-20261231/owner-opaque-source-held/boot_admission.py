"""Read-only admission of the original owned Termux:Boot hook.

Future manual installer uses this under its exclusive transition gate. It does
not execute, start, create, delete or rewrite anything. Unknown hook sets HOLD.
"""
from pathlib import Path
from dataclasses import dataclass
from contextlib import ExitStack
import os,stat,hashlib,json
from owner_boot_guard import variants,plan,ORIGINAL_SHA
class Held(ValueError):pass
def require(v,label):
 if not v:raise Held(label)
def iddir(s):return (s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))
def idfile(s):return (*iddir(s),s.st_nlink,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
 d={}
 for k,v in xs:
  require(k not in d,'respaldo duplicado');d[k]=v
 return d
@dataclass(frozen=True)
class BootReceipt:
 phase:str
 before_sha:str|None
 after_sha:str|None
 mode:int|None
 identity:tuple|None
 backup:bool

def inspect(layout,original):
 require(layout.check(),'rutas originales')
 legacy,prior,desired=variants(original);uid=os.getuid()
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 with ExitStack() as stack:
  opened=[]
  def directory(parent,name,*,optional=False,private=False):
   kw={} if parent is None else {'dir_fd':parent}
   try:fd=os.open(name,flags,**kw)
   except FileNotFoundError:
    if optional:return None
    raise
   stack.callback(os.close,fd);st=os.fstat(fd)
   require(stat.S_ISDIR(st.st_mode) and st.st_uid==uid and not st.st_mode&0o022 and iddir(st)==iddir(os.stat(name,follow_symlinks=False,**kw)),'directorio arranque no comprobable')
   if private:require(stat.S_IMODE(st.st_mode)==0o700,'respaldo no privado')
   opened.append((fd,name,kw,iddir(st)));return fd
  def snapshot(parent,name,limit,mode=None):
   f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
   try:
    st=os.fstat(f)
    require(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=limit and idfile(st)==idfile(os.stat(name,dir_fd=parent,follow_symlinks=False)),'archivo arranque no comprobable')
    actual_mode=stat.S_IMODE(st.st_mode)
    if mode is not None:require(actual_mode==mode,'modo de respaldo')
    with os.fdopen(f,'rb',closefd=False) as b:raw=b.read(limit+1)
    require(len(raw)==st.st_size and idfile(st)==idfile(os.fstat(f))==idfile(os.stat(name,dir_fd=parent,follow_symlinks=False)),'archivo cambió')
    return raw,actual_mode,idfile(st)
   finally:os.close(f)
  def finish(receipt):
   for fd,name,kw,ident in opened:require(iddir(os.fstat(fd))==ident==iddir(os.stat(name,follow_symlinks=False,**kw)),'directorio arranque cambió')
   require(layout.check(),'rutas originales cambiaron')
   return receipt
  home=directory(None,layout.home,private=True)
  termux=directory(home,'.termux',optional=True)
  if termux is None:return finish(BootReceipt('absent',None,None,None,None,False))
  boot=directory(termux,'boot',optional=True)
  if boot is None:return finish(BootReceipt('absent',None,None,None,None,False))
  names=os.listdir(boot)
  if not names:return finish(BootReceipt('absent',None,None,None,None,False))
  # Never read the contents of any unknown hook, even when the recognized
  # name is also present. The owner may depend on that unrelated script.
  require(set(names)=={'00-luna-telegram'},'otros scripts de arranque no comprobados')
  raw,mode,identity=snapshot(boot,'00-luna-telegram',65536)
  require(mode&stat.S_IXUSR and raw in (legacy,prior,desired),'arranque no reconocido')
  backup=directory(home,'.luna_boot_guard_qa',optional=True,private=True)
  if backup is not None:
   require(set(os.listdir(backup))=={'original.sh','manifest.json'},'respaldo no reconocido')
   saved,_,_=snapshot(backup,'original.sh',65536,0o600)
   receipt,_,_=snapshot(backup,'manifest.json',4096,0o600)
   try:doc=json.loads(receipt,object_pairs_hook=pairs)
   except (ValueError,TypeError) as e:raise Held('respaldo no comprobable') from e
   require(saved==legacy and doc=={'sha256':ORIGINAL_SHA,'mode':mode},'respaldo no comprobable')
  phase,after=plan(original,raw,backup is not None)
  require(os.listdir(boot)==names and snapshot(boot,'00-luna-telegram',65536)==(raw,mode,identity),'arranque cambió')
  return finish(BootReceipt(phase,sha(raw),sha(after),mode,identity,backup is not None))
