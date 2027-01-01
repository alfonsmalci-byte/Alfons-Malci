"""Private dynamic owner-local identity preparation, HELD.

Reads only the four known Telegram state paths and one local token *after*
explicit caller consent and a continuously closed-gate observer. All
identity values and hashes are private; no CLI, output, mutation or install.
Exact product history and receipt validators are pinned public sources.
"""
import hashlib,hmac,json,os,re,stat,sys,types
from pathlib import Path
from dataclasses import dataclass,field
import owner_queue_bounded_held as bounded
import owner_queue_observe_held as queue
PINS={'luna_historial_guard.py':'76b1cd40adca3161075ec61bdc0aee665d068135b07835c18026cd1f534a883d','luna_entrega_telegram.py':'7c5eec28f4d6393c2e1759131c762e65e8f616ea49e388dfa9b4d907298061a1'}
OWNER='.telegram_owner';CURSOR='memoria_telegram_offset.json';HISTORY='memoria_telegram.json';RESERVE='memoria_telegram_reserva.json'
MAX_ID=2**63-2
LIMITS={OWNER:32,CURSOR:32,HISTORY:1_000_000,RESERVE:2_000_000,'.env':65536}
SCHEMA='LUNA-OWNER-LIVE-IDENTITY-HELD-V1'
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def mac(key,raw):return hmac.digest(key,b'LUNA-OWNER-LIVE-IDENTITY-HELD-V1\0'+raw,'sha256')
def stamp(st):return list(bounded.stamp(st))
def root_id(st):return [st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode]
def checked_guard(guard):require(guard() is True,'owner-local closed gate and drained consumers not proven')
def bindings(pins):
 require(type(pins) is dict and set(pins)=={'source','custody','stage','release'} and all(type(x) is str and re.fullmatch('[a-f0-9]{64}',x) is not None for x in pins.values()),'authenticated transaction bindings required')
 return dict(pins)
def helpers(stage):
 stage=Path(stage);require(stage.is_absolute() and stage.resolve(strict=True)==stage,'verified product stage required')
 modules={}
 for n,pin in PINS.items():
  raw,_=bounded.pinned(stage/n,pin,65536)
  mod=types.ModuleType('owner_pinned_'+n[:-3]);exec(compile(raw,'<pinned '+n+'>','exec',dont_inherit=True),mod.__dict__)
  modules[n]=mod
 return modules['luna_historial_guard.py'],modules['luna_entrega_telegram.py']
def root_fd(root):
 root=Path(root);require(root.is_absolute() and root.resolve(strict=True)==root,'owner root identity')
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=root.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o022 and root_id(st)==root_id(z),'owner root changed')
  return fd,root_id(st)
 except BaseException:os.close(fd);raise
def private_file(d,n,*,optional=False):
 require(n in LIMITS,'unapproved private state path')
 try:fd=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
 except FileNotFoundError:
  if optional:return None,None
  raise Held('required private identity file missing') from None
 try:
  st=os.fstat(fd);z=os.stat(n,dir_fd=d,follow_symlinks=False)
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=LIMITS[n] and stamp(st)==stamp(z),'private identity mode or bound')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(LIMITS[n]+1)
  require(len(raw)==st.st_size and stamp(st)==stamp(os.fstat(fd))==stamp(os.stat(n,dir_fd=d,follow_symlinks=False)),'private state changed')
  return raw,stamp(st)
 finally:os.close(fd)
@dataclass(frozen=True)
class Snapshot:
 value:dict=field(repr=False)
 env_meta:list=field(repr=False)
@dataclass(frozen=True)
class Prepared:
 anchor:bytes=field(repr=False)
 tag:bytes=field(repr=False)
 receipt:bytes=field(repr=False)
def capture(root,guard,hist,ent):
 checked_guard(guard);fd,identity=root_fd(root)
 try:
  result={};meta={};owner=cursor=None;history=None
  for n in (OWNER,CURSOR,HISTORY,RESERVE):
   raw,st=private_file(fd,n,optional=n==RESERVE)
   result[n]=None if raw is None else sha(raw);meta[n]=st
   if n==OWNER:
    require(re.fullmatch(rb'[1-9][0-9]{0,18}\n?',raw) is not None and 0<int(raw)<=MAX_ID,'legacy private owner invalid');owner=int(raw)
   elif n==CURSOR:
    cursor=ent._offset(raw);require(type(cursor) is int and 0<=cursor<=MAX_ID+1,'legacy cursor invalid')
   elif n==HISTORY:
    hist.parse(raw);history=result[n]
   elif raw is not None:
    record=hist.validate_reserve(raw);require(record[1]==history,'pending private history reserve')
  # Check token file metadata without opening it at this stage.
  en=os.stat('.env',dir_fd=fd,follow_symlinks=False)
  require(stat.S_ISREG(en.st_mode) and en.st_uid==os.getuid() and en.st_nlink==1 and stat.S_IMODE(en.st_mode)==0o600 and 0<en.st_size<=LIMITS['.env'],'private token file metadata')
  for n,v in meta.items():
   if v is None:
    try:os.stat(n,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:pass
    else:raise Held('private state changed')
   else:require(stamp(os.stat(n,dir_fd=fd,follow_symlinks=False))==v,'private state changed')
  require(root_id(os.fstat(fd))==identity==root_id(Path(root).lstat()),'owner root changed')
  checked_guard(guard);return Snapshot({'files':result,'metadata':meta,'root':identity,'owner':owner,'cursor':cursor},stamp(en))
 finally:os.close(fd)
def local_token(root,snapshot,guard,consent):
 # A caller's local installation consent is required; no file/credential
 # access happens merely from importing or inventorying this module.
 require(consent() is True,'owner-local Telegram observation not authorized');checked_guard(guard);fd,ident=root_fd(root)
 try:
  require(ident==snapshot.value['root'],'owner root changed');raw,meta=private_file(fd,'.env');require(meta==snapshot.env_meta,'private token file changed')
  values=[]
  for line in raw.splitlines():
   line=line.strip()
   if not line or line.startswith(b'#'):continue
   if line.startswith(b'export '):line=line[7:].lstrip()
   n,sep,value=line.partition(b'=')
   if sep and n.strip()==b'TELEGRAM_TOKEN':
    value=value.strip()
    if len(value)>=2 and value[0]==value[-1] and value[0] in (34,39):value=value[1:-1]
    values.append(value)
  require(len(values)==1,'unique Telegram token not available locally')
  try:token=values[0].decode('ascii');queue.token_id(token)
  except (UnicodeError,ValueError):raise Held('local Telegram identity invalid') from None
  checked_guard(guard);return token
 finally:os.close(fd)
def prepare(root,stage,key,pins,guard,consent,transport_factory):
 require(type(key) is bytes and len(key)==32,'local journal authority required');p=bindings(pins)
 checked_guard(guard);require(consent() is True,'owner-local Telegram observation not authorized')
 hist,ent=helpers(stage);before=capture(root,guard,hist,ent);token=local_token(root,before,guard,consent)
 proof=queue.observe(transport_factory(token),queue.token_id(token),before.value['cursor'],guard)
 require(proof.closed and proof.empty and capture(root,guard,hist,ent)==before and local_token(root,before,guard,consent)==token,'private state changed during observation')
 receipt=ent._fresh();receipt.update(bot=proof.bot,cursor=proof.cursor,cola_vacia=True);ent._validate(receipt);receipt=canon(receipt)
 anchor=canon({'schema':SCHEMA,'held':True,'bindings':p,'snapshot':before.value,'env_meta':before.env_meta,'bot':proof.bot,'cursor':proof.cursor,'empty':True,'closed':True,'receipt_sha':sha(receipt)})
 checked_guard(guard);return Prepared(anchor,mac(key,anchor),receipt)
def validate(prepared,root,stage,key,pins,guard):
 require(type(prepared) is Prepared and type(key) is bytes and len(key)==32 and len(prepared.anchor)<=16384 and len(prepared.receipt)<=32768 and hmac.compare_digest(prepared.tag,mac(key,prepared.anchor)),'private identity authority')
 checked_guard(guard);hist,ent=helpers(stage)
 a=json.loads(prepared.anchor,object_pairs_hook=bounded.pairs);r=json.loads(prepared.receipt,object_pairs_hook=bounded.pairs)
 require(canon(a)==prepared.anchor and canon(r)==prepared.receipt and set(a)=={'schema','held','bindings','snapshot','env_meta','bot','cursor','empty','closed','receipt_sha'} and a['schema']==SCHEMA and a['held'] is True and a['bindings']==bindings(pins) and a['empty'] is True and a['closed'] is True and a['receipt_sha']==sha(prepared.receipt),'private anchor schema')
 now=capture(root,guard,hist,ent);require(now.value==a['snapshot'] and now.env_meta==a['env_meta'] and now.value['cursor']==a['cursor'],'private identity state changed')
 expected=ent._fresh();expected.update(bot=a['bot'],cursor=a['cursor'],cola_vacia=True);ent._validate(expected);ent._validate(r)
 require(expected==r,'private receipt does not match observation');checked_guard(guard);return True
