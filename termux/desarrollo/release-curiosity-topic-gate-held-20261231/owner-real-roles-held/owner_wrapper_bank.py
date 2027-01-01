"""Owner-local wrapper preparation for one future installer; no live writes.

Fixed four roles. The earlier exact three-role run script grammar is extended
only for the public 8.0.43 channel producer. No arbitrary shell evaluation.
Caller must authenticate the existing runsv environment and owner provenance.
"""
from pathlib import Path
from dataclasses import dataclass
from contextlib import ExitStack
import os,stat,re,shlex,hashlib
class Held(ValueError):pass
def require(v,label):
 if not v:raise Held(label)
ROLE={
 'luna-telegram':('telegram_luna.py',(), 'telegram'),
 'luna-automejora':('automejora_luna.py',('--daemon',), 'maintenance'),
 'luna-actualizaciones':('luna_canal_entrega.py',('--daemon',), 'channel'),
 'luna-keys':('gestor_keys_luna.py',('servicio',), 'keys'),
}
FLAGS=frozenset(('-u','-B','-I','-E','-s'))
def ident(s):return s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)
def fileident(s):return (*ident(s),s.st_nlink,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
def sha(b):return hashlib.sha256(b).hexdigest()

def validate_legacy(data,name,layout,python,*,environment_verified=False):
 require(name in ROLE and type(data) is bytes and 0<len(data)<=65536 and data.endswith(b'\n') and not any(b<32 and b not in (9,10) or b==127 for b in data),'run no reconocido')
 root,prefix=layout.root,layout.prefix;script,options,_=ROLE[name]
 parts=data.decode('ascii','strict').split('\n')
 require(parts[0]=='#!'+str(prefix/'bin/sh'),'intérprete no reconocido')
 body=[x.strip() for x in parts[1:] if x.strip()]
 if any('$' in line for line in body):
  require(environment_verified is True and root==layout.home/'luna','entorno anterior no autenticado')
  substitutions={
   '"$HOME/luna"':str(root),'"$HOME/luna/'+script+'"':str(root/script),
   '"$PREFIX/bin/python"':str(prefix/'bin/python'),'"$PREFIX/bin/python3"':str(prefix/'bin/python3'),
  }
  for a,b in substitutions.items():
   body=[re.sub(r'(?<!\S)'+re.escape(a)+r'(?!\S)',lambda _:shlex.quote(b),line) for line in body]
 if body and body[0]=='exec 2>&1':body.pop(0)
 if body and body[0].startswith('cd '):
  cd=body.pop(0)
  if cd.endswith(' || exit 1'):cd=cd[:-10].rstrip()
  require(re.fullmatch(r"[A-Za-z0-9_./'\x22 -]+",cd) is not None and shlex.split(cd)==['cd',str(root)],'cd no reconocido')
 require(len(body)==1,'órdenes de servicio adicionales')
 cmd=body[0]
 for suffix in (' >/dev/null 2>&1',' 2>&1'):
  if cmd.endswith(suffix):cmd=cmd[:-len(suffix)];break
 require(re.fullmatch(r"[A-Za-z0-9_./'\x22 -]+",cmd) is not None,'sintaxis de servicio no reconocida')
 args=shlex.split(cmd);require(len(args)>=3 and args[0]=='exec','exec no reconocido')
 exe=Path(args[1]);require(exe.is_absolute() and exe.parent==prefix/'bin' and exe.resolve(strict=True)==Path(python).resolve(strict=True),'Python de servicio no reconocido')
 i=2
 while i<len(args) and args[i] in FLAGS:i+=1
 require(i<len(args) and args[i]==str(root/script),'script de servicio no reconocido')
 permitted={options}
 if name=='luna-automejora':permitted.update({('--daemon','--no-notify'),('--no-notify','--daemon')})
 require(tuple(args[i+1:]) in permitted,'argumentos de servicio no reconocidos')
 return sha(data)

# Derived from the already exercised exact QA bootstrap, now anchor the
# launcher in the private HOME directory and verify independent release SHA.
BOOTSTRAP = """import hashlib,os,stat,sys
from pathlib import Path
name,pin,flag,role=sys.argv[1:]
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and flag=='--role' and role in ('telegram','maintenance','channel','keys')):sys.exit(72)
path=Path(name);parent=Path.home()/'.luna-release'
if path!=parent/'launcher.py':sys.exit(72)
d=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
try:
 ds=os.fstat(d);ps=parent.lstat()
 if not stat.S_ISDIR(ds.st_mode) or ds.st_uid!=os.getuid() or stat.S_IMODE(ds.st_mode)!=0o700 or (ds.st_dev,ds.st_ino)!=(ps.st_dev,ps.st_ino):sys.exit(72)
 fd=os.open('launcher.py',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
 try:
  s=os.fstat(fd);z=os.stat('launcher.py',dir_fd=d,follow_symlinks=False)
  ident=lambda x:(x.st_dev,x.st_ino,x.st_uid,x.st_gid,x.st_mode,x.st_nlink,x.st_size,x.st_ctime_ns,x.st_mtime_ns)
  if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or stat.S_IMODE(s.st_mode)!=0o600 or not 0<s.st_size<=131072 or ident(s)!=ident(z):sys.exit(72)
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(131073)
  if len(raw)!=s.st_size or hashlib.sha256(raw).hexdigest()!=pin or ident(s)!=ident(os.fstat(fd)) or ident(s)!=ident(os.stat('launcher.py',dir_fd=d,follow_symlinks=False)):sys.exit(72)
 finally:os.close(fd)
 if (parent.lstat().st_dev,parent.lstat().st_ino)!=(ds.st_dev,ds.st_ino):sys.exit(72)
finally:os.close(d)
sys.argv=[name,flag,role]
exec(compile(raw,name,'exec',dont_inherit=True),{'__file__':name,'__name__':'__main__','__package__':None})
"""
def render_run(layout,name,launcher_pin):
 require(name in ROLE and type(launcher_pin) is str and re.fullmatch(r"[a-f0-9]{64}",launcher_pin) is not None,'rol o pin desconocido')
 h,p=layout.home,layout.prefix;role=ROLE[name][2]
 # Only fixed owner paths and a fixed role. No data, secret, token or shell
 # argument generated from the user. Launcher still requires signed release
 # and durable admission before importing any product.
 for path in (h,p):require(re.fullmatch(r'/[A-Za-z0-9_./-]+',str(path)) is not None,'ruta no segura')
 return ('#!'+str(p/'bin/sh')+'\nset -eu\numask 077\n'
         +'[ "${HOME:-}" = '+shlex.quote(str(h))+' ] || exit 2\n'
         +'[ "${PREFIX:-}" = '+shlex.quote(str(p))+' ] || exit 2\n'
         +'cd '+shlex.quote(str(layout.root))+' || exit 2\n'
         +'exec '+shlex.join([str(p/'bin/python'),'-I','-S','-B','-c',BOOTSTRAP,str(h/'.luna-release/launcher.py'),launcher_pin,'--role',role])+'\n').encode()

def legacy_log(layout,name):
 p=layout.prefix
 # Published historical logging-only pattern. Accept it only byte-for-byte.
 return ('#!'+str(p/'bin/sh')+'\nmkdir -p "$PREFIX/var/log/sv/'+name+'"\n'
         +'exec "$PREFIX/bin/svlogd" -tt "$PREFIX/var/log/sv/'+name+'"\n').encode()

@dataclass(frozen=True)
class WrapperReceipt:
 name:str
 directory:tuple
 run_identity:tuple
 old_run_sha:str
 planned_run_sha:str
 log_sha:str|None
 originally_disabled:bool

def inspect_bank(layout,python,authenticated_environments,launcher_pin,*,transition_pins=None):
 require(layout.check(),'rutas originales cambiaron')
 # These proofs must come from the earlier exact runsv environment checker;
 # no fallback to shell variables or a guessed service name.
 require(type(authenticated_environments) is dict and set(authenticated_environments)==set(ROLE),'roles físicos sin comprobar')
 require(all(authenticated_environments[n]==layout.identities for n in ROLE),'entorno anterior no autenticado')
 if transition_pins is not None:
  require(type(transition_pins) is dict and set(transition_pins)==set(ROLE) and all(type(v) is tuple and len(v)==2 and all(re.fullmatch(r"[a-f0-9]{64}",h) is not None for h in v) for v in transition_pins.values()),"pines de transición no comprobados")
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC;uid=os.getuid()
 with ExitStack() as stack:
  opened=[]
  def directory(parent,name,optional=False):
   kw={} if parent is None else {'dir_fd':parent}
   try:f=os.open(name,flags,**kw)
   except FileNotFoundError:
    if optional:return None
    raise
   stack.callback(os.close,f);st=os.fstat(f)
   require(stat.S_ISDIR(st.st_mode) and st.st_uid==uid and not st.st_mode&0o022 and ident(st)==ident(os.stat(name,follow_symlinks=False,**kw)),'directorio de servicio no comprobable')
   opened.append((f,name,kw,ident(st)));return f
  def present(fd,n):
   try:os.stat(n,dir_fd=fd,follow_symlinks=False);return True
   except FileNotFoundError:return False
  def read(fd,n,lim,mode=None):
   f=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
   try:
    st=os.fstat(f)
    require(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=lim,'archivo de servicio no comprobable')
    if mode is not None:require(stat.S_IMODE(st.st_mode)==mode,'modo de servicio no comprobable')
    with os.fdopen(f,'rb',closefd=False) as r:b=r.read(lim+1)
    require(len(b)==st.st_size and fileident(st)==fileident(os.fstat(f))==fileident(os.stat(n,dir_fd=fd,follow_symlinks=False)),'archivo de servicio cambió')
    return b,fileident(st)
   finally:os.close(f)
  prefix=directory(None,layout.prefix);var=directory(prefix,'var');services=directory(var,'service')
  names=os.listdir(services)
  require(set(ROLE)<=set(names) and not any(n.casefold().startswith('luna') and n not in ROLE for n in names),'servicios Luna adicionales o ausentes')
  rows=[];live={}
  for n in ROLE:
   s=directory(services,n)
   require(not any(present(s,k) for k in ('finish','check')),'hooks de servicio no comprobados')
   control=directory(s,'control',True)
   require(control is None or not os.listdir(control),'hooks de control no comprobados')
   data,ri=read(s,'run',65536,0o700)
   if transition_pins is None:
    prior=validate_legacy(data,n,layout,python,environment_verified=True)
   else:
    prior=sha(data);old,new=transition_pins[n]
    require(old!=new and new==sha(render_run(layout,n,launcher_pin)) and prior in (old,new),'run fuera de transición')
    if prior==old:require(validate_legacy(data,n,layout,python,environment_verified=True)==old,'run anterior no reconocido')
    else:require(data==render_run(layout,n,launcher_pin),'run nuevo no reconocido')
   log=directory(s,'log',True);log_sha=None
   if log is not None:
    require(not any(present(log,k) for k in ('finish','check','control')),'hooks de log no comprobados')
    b,_=read(log,'run',65536,0o700)
    require(b==legacy_log(layout,n),'log no reconocido')
    log_sha=sha(b)
   disabled=present(s,'down')
   if disabled:
    b,_=read(s,'down',0,0o600);require(b==b'','down no reconocido')
   rows.append(WrapperReceipt(n,ident(os.fstat(s)),ri,prior,sha(render_run(layout,n,launcher_pin)),log_sha,disabled))
   live[n]=(s,ri)
  require(os.listdir(services)==names,'servicios cambiaron')
  for n,(s,ri) in live.items():require(read(s,'run',65536,0o700)[1]==ri,'run cambió')
  for f,name,kw,stamp in opened:require(ident(os.fstat(f))==stamp==ident(os.stat(name,follow_symlinks=False,**kw)),'directorio de servicio cambió')
  require(layout.check(),'rutas originales cambiaron')
  return tuple(rows)
