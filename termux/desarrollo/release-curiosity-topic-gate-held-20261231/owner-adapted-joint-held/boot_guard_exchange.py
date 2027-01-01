"""Held persistent boot guard transaction; no production installer or signal.

The original and displaced known hook are retained. The candidate is staged
outside the Boot enumeration directory. Local owner confirmation is required.
After the guard is committed, the installer must separately prove no old
boot invocation remains and then drain/reap the actual runit services.
"""
from pathlib import Path
import hashlib,hmac,json,os,re,stat
from owner_runsv_proof_held import closed_gate,shared_gate,snapshot
from owner_boot_guard import variants,ORIGINAL_SHA
from boot_admission import inspect
from adaptive_code_transaction_qa import exchange
import adaptive_lifecycle_seal_qa as g
SCHEMA='LUNA-BOOT-GUARD-EXCHANGE-HELD-V1'
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def normal(d):return json.loads(canon(d))
def auth(key,raw):return hmac.digest(key,b'LUNA-BOOT-GUARD-EXCHANGE-HELD-V1\0'+raw,'sha256')
def dig(s):return type(s) is str and re.fullmatch(r'[a-f0-9]{64}',s) is not None
def check_key(key,keypin,releasepin):
 require(type(key) is bytes and len(key)==32 and dig(keypin) and dig(releasepin) and hmac.compare_digest(sha(key),keypin),'guard authority')
def node(s):return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)]
def directory(p,private=False):
 s=p.lstat();require(stat.S_ISDIR(s.st_mode) and not p.is_symlink() and s.st_uid==os.getuid() and not s.st_mode&0o022 and (not private or stat.S_IMODE(s.st_mode)==0o700),'guard directory')
 require(p.resolve(strict=True)==p,'guard scope');return node(s)
def file(p,mode,limit=65536):
 raw,s=snapshot(p,limit,mode);return {'sha256':sha(raw),'id':list(s[:7])+[s[8]]},raw
def put(p,b,mode):
 with g.directory(p.parent) as fd:g.write_private_new(fd,p.name,b,mode)
def mkdir(p):
 with g.directory(p.parent) as fd:os.mkdir(p.name,0o700,dir_fd=fd);os.fsync(fd)
 return directory(p,True)
def ids(layout,gate,fd):
 closed_gate(layout,gate,fd);return normal(layout.identities),node(os.fstat(fd))
def paths(layout):
 home=layout.home;termux=home/'.termux';boot=termux/'boot'
 return boot/'00-luna-telegram',home/'.luna_boot_guard_qa',termux/'.luna-boot-exchange-held'
def verified_backup(backup,original,mode):
 require(directory(backup,True) and set(os.listdir(backup))=={'original.sh','manifest.json'},'guard backup members')
 b=file(backup/'original.sh',0o600)[1];r=file(backup/'manifest.json',0o600,4096)[1]
 require(b==original and json.loads(r,object_pairs_hook=g.unique_pairs)=={'sha256':ORIGINAL_SHA,'mode':mode},'guard original backup')
 return {'directory':directory(backup,True),'original':file(backup/'original.sh',0o600)[0],'manifest':file(backup/'manifest.json',0o600,4096)[0]}
def load(layout,original,gate,fd,key,keypin,releasepin,*,opened=False):
 check_key(key,keypin,releasepin);hook,backup,tx=paths(layout)
 require(directory(tx,True) and set(os.listdir(tx))=={'slot','journal.json','journal.tag'},'guard transaction members')
 raw=snapshot(tx/'journal.json',32768,0o600)[0];tag=snapshot(tx/'journal.tag',32,0o600)[0]
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'guard journal HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(canon(doc)==raw and set(doc)=={'schema','release','layout','gate','boot_dir','termux_dir','transaction','backup','old','new','mode','old_phase'} and doc['schema']==SCHEMA and doc['release']==releasepin,'guard journal scope')
 li,gi=(normal(layout.identities),shared_gate(layout,gate,fd)) if opened else ids(layout,gate,fd);require(doc['layout']==li and doc['gate']==gi,'guard gate changed')
 require(doc['boot_dir']==directory(hook.parent) and doc['termux_dir']==directory(tx.parent) and doc['transaction']==directory(tx,True),'guard directories changed')
 require(doc['backup']==verified_backup(backup,original,doc['mode']),'guard backup changed')
 require(set(os.listdir(hook.parent))=={hook.name},'unknown boot hook')
 legacy,prior,desired=variants(original);old={'legacy':legacy,'guarded-v1':prior}.get(doc['old_phase'])
 require(old is not None and doc['old']['sha256']==sha(old) and doc['new']['sha256']==sha(desired),'guard known bytes')
 current,cr=file(hook,doc['mode']);slot,sr=file(tx/'slot',doc['mode'])
 r=inspect(layout,original)
 if current==doc['old'] and cr==old and slot==doc['new'] and sr==desired:
  require(r.phase==doc['old_phase'] and r.backup,'guard pre-state differs');state='old'
 elif current==doc['new'] and cr==desired and slot==doc['old'] and sr==old:
  require(r.phase=='guarded-v2' and r.backup,'guard post-state differs');state='new'
 else:raise Held('unknown displaced boot hook')
 require(snapshot(tx/'journal.json',32768,0o600)[0]==raw and snapshot(tx/'journal.tag',32,0o600)[0]==tag,'guard journal changed')
 return doc,state

def protect(layout,original,gate,fd,key,keypin,releasepin,*,owner_confirmed=False,checkpoint=None):
 require(owner_confirmed is True,'owner confirmation required');check_key(key,keypin,releasepin)
 li,gi=ids(layout,gate,fd);hook,backup,tx=paths(layout);r=inspect(layout,original)
 if checkpoint is not None:require(layout.home.parent.name.startswith('luna-boot-exchange-qa.') and layout.home!=Path('/data/data/com.termux/files/home'),'test checkpoint outside fixture')
 if not os.path.lexists(tx):
  if r.phase=='absent':return 'absent'
  if r.phase=='guarded-v2':return 'guarded-v2'
  require(r.phase in ('legacy','guarded-v1') and r.mode is not None,'unknown boot state')
  legacy,prior,desired=variants(original);expected=legacy if r.phase=='legacy' else prior
  old,raw=file(hook,r.mode);require(raw==expected and old['sha256']==r.before_sha,'old guard bytes differ')
  if not os.path.lexists(backup):
   mkdir(backup);put(backup/'original.sh',original,0o600);put(backup/'manifest.json',canon({'sha256':ORIGINAL_SHA,'mode':r.mode}),0o600)
  back=verified_backup(backup,original,r.mode)
  require(file(hook,r.mode)[0]==old and inspect(layout,original).phase==r.phase,'guard changed before staging')
  require(tx.parent.lstat().st_dev==hook.parent.lstat().st_dev,'guard exchange cross filesystem')
  tid=mkdir(tx);put(tx/'slot',desired,r.mode);new,_=file(tx/'slot',r.mode)
  doc={'schema':SCHEMA,'release':releasepin,'layout':li,'gate':gi,'boot_dir':directory(hook.parent),'termux_dir':directory(tx.parent),'transaction':tid,'backup':back,'old':old,'new':new,'mode':r.mode,'old_phase':r.phase}
  raw=canon(doc);put(tx/'journal.json',raw,0o600);put(tx/'journal.tag',auth(key,raw),0o600)
 doc,state=load(layout,original,gate,fd,key,keypin,releasepin)
 if state=='old':
  # Never obliterate the displaced inode; commit through actual exchange.
  with g.directory(hook.parent) as a,g.directory(tx) as b:
   require(file(hook,doc['mode'])[0]==doc['old'] and file(tx/'slot',doc['mode'])[0]==doc['new'],'guard changed before exchange')
   exchange(b,'slot',a,hook.name)
  if checkpoint is not None:checkpoint()
  _,state=load(layout,original,gate,fd,key,keypin,releasepin)
 require(state=='new' and inspect(layout,original).phase=='guarded-v2','guard not durable')
 return 'guarded-v2'
