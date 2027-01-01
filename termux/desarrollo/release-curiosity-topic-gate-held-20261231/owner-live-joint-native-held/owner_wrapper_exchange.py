"""Held wrapper transaction using the existing atomic exchange primitive.

No CLI or production signer; caller must use an authenticated owner-local
source transaction and closed gate. All four services must have been
persistently stopped/reaped. No service is started; every down marker remains.
Known original wrappers and candidate slots are retained on both commit and
rollback. Unknown or partially prepared state is held, never overwritten.
"""
from pathlib import Path
from dataclasses import asdict
import hashlib,hmac,json,os,re,stat
from owner_runsv_proof_held import Observation,quiet_bank,closed_gate,shared_gate,snapshot
from owner_wrapper_bank import ROLE,render_run
from boot_admission import inspect as inspect_boot
from adaptive_code_transaction_qa import exchange
import adaptive_lifecycle_seal_qa as g
SCHEMA='LUNA-OWNER-WRAPPERS-HELD-V1'
SOURCE='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def normalize(d):return json.loads(canon(d))
def dig(s):return type(s) is str and re.fullmatch(r'[a-f0-9]{64}',s) is not None
def check_key(key,keypin):require(type(key) is bytes and len(key)==32 and dig(keypin) and hmac.compare_digest(sha(key),keypin),'release key authority')
def auth(key,raw):return hmac.digest(key,b'LUNA-OWNER-WRAPPERS-HELD-V1\0'+raw,'sha256')
def d_id(p):
 s=p.lstat();require(stat.S_ISDIR(s.st_mode) and not p.is_symlink() and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700,'private transaction directory')
 return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)]
def file_id(st):
 # Rename exchange changes ctime; inode, mode, size, mtime and exact bytes
 # still distinguish original from candidate. Do not compare old ctime after exchange.
 return list(st[:7])+[st[8]]
def tx_path(layout):
 p=layout.home/'.luna-release';require(p.resolve(strict=True)==p,'private release path');d_id(p)
 return p/'wrapper-transaction-held'
def mk(p):
 with g.directory(p.parent) as fd:os.mkdir(p.name,0o700,dir_fd=fd);os.fsync(fd)
 return d_id(p)
def put(p,b,mode):
 with g.directory(p.parent) as fd:g.write_private_new(fd,p.name,b,mode)
def get(p,limit=65536,mode=0o700):
 b,s=snapshot(p,limit,mode);return {'sha256':sha(b),'id':file_id(s)},b
def gate_identity(layout,path,fd):
 closed_gate(layout,path,fd);s=os.fstat(fd)
 return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)]
def boot_binding(layout,original):
 b=inspect_boot(layout,original);require(b.phase in ('absent','guarded-v2'),'legacy boot hold: install guard first')
 return normalize(asdict(b))
def launcher_binding(layout,pin):
 p=layout.home/'.luna-release/launcher.py';d,b=get(p,131072,0o600)
 require(d['sha256']==pin,'launcher authority')
 return d
def journal(layout,gate,fd,original,key,keypin,release_pin,descriptor_pin,*,opened=False):
 check_key(key,keypin)
 p=tx_path(layout);require(d_id(p),'transaction private')
 require(set(os.listdir(p))=={'backup','slot','journal.json','journal.tag'},'transaction members')
 raw=snapshot(p/'journal.json',128*1024,0o600)[0];tag=snapshot(p/'journal.tag',32,0o600)[0]
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'transaction HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs);require(canon(doc)==raw,'transaction canonical')
 require(set(doc)=={'schema','source','release','descriptor','layout','gate','transaction','backup_dir','slot_dir','launcher_pin','launcher','boot','roles','historical','host_held'} and doc['schema']==SCHEMA and doc['source']==SOURCE and doc['host_held'] is True,'transaction scope')
 require(doc['release']==release_pin and doc['descriptor']==descriptor_pin and all(map(dig,(release_pin,descriptor_pin,doc['launcher_pin']))),'source and release authority')
 require(doc['layout']==normalize(layout.identities) and doc['gate']==(shared_gate(layout,gate,fd) if opened else gate_identity(layout,gate,fd)) and doc['transaction']==d_id(p) and doc['backup_dir']==d_id(p/'backup') and doc['slot_dir']==d_id(p/'slot'),'transaction identity')
 require(doc['boot']==boot_binding(layout,original) and doc['launcher']==launcher_binding(layout,doc['launcher_pin']),'boot or launcher changed')
 require(type(doc['roles']) is dict and set(doc['roles'])==set(ROLE) and type(doc['historical']) is list and {x['name'] for x in doc['historical']}==set(ROLE),'roles missing')
 require(set(os.listdir(p/'backup'))==set(ROLE) and set(os.listdir(p/'slot'))==set(ROLE),'unrecognized slots')
 return p,doc,raw
def classify(layout,runsv,python,gate,fd,original,key,keypin,release_pin,descriptor_pin):
 p,doc,raw=journal(layout,gate,fd,original,key,keypin,release_pin,descriptor_pin)
 pins={n:(r['old']['sha256'],r['new']['sha256']) for n,r in doc['roles'].items()}
 rows=quiet_bank(layout,runsv,python,doc['launcher_pin'],gate,fd,pins)
 states={}
 for row in rows:
  n=row.name;r=doc['roles'][n]
  require(set(r)=={'directory','old','new','backup','log','disabled'} and normalize(row.directory)==r['directory'] and row.log_sha==r['log'] and type(r['disabled']) is bool,'wrapper directory or log changed')
  saved,_=get(p/'backup'/n);slot,_=get(p/'slot'/n)
  current={'sha256':row.old_run_sha,'id':file_id(row.run_identity)}
  require(saved==r['backup'] and saved['sha256']==r['old']['sha256'],'original backup changed')
  if current==r['old'] and slot==r['new']:states[n]='old'
  elif current==r['new'] and slot==r['old']:states[n]='new'
  else:raise Held('unknown displaced wrapper')
 # All roles remain stopped and the durable journal is unchanged.
 require(snapshot(p/'journal.json',128*1024,0o600)[0]==raw and snapshot(p/'journal.tag',32,0o600)[0]==auth(key,raw),'journal changed')
 return p,doc,states

def prepare(observation,original,key,keypin,release_pin,descriptor_pin):
 require(type(observation) is Observation and observation.check_drained() is True,'actual previous reaps required')
 check_key(key,keypin);require(dig(release_pin) and dig(descriptor_pin),'release descriptor pin')
 layout=observation.layout;gate=observation.gate_path;fd=observation.gate_fd
 p=tx_path(layout);require(not os.path.lexists(p),'pending wrapper transaction')
 boot=boot_binding(layout,original);launch=launcher_binding(layout,observation.launcher_pin);gid=gate_identity(layout,gate,fd)
 # Cross-filesystem exchange must never be attempted.
 require(all((layout.prefix/'var/service'/n).lstat().st_dev==p.parent.lstat().st_dev for n in ROLE),'wrapper exchange crosses filesystems')
 txid=mk(p);backupid=mk(p/'backup');slotid=mk(p/'slot');roles={}
 for row in observation.bank:
  n=row.name;live=layout.prefix/'var/service'/n/'run';old,oldraw=get(live)
  require(old=={'sha256':row.old_run_sha,'id':file_id(row.run_identity)},'old wrapper changed')
  new=render_run(layout,n,observation.launcher_pin);require(sha(new)==row.planned_run_sha and new!=oldraw,'candidate wrapper differs incorrectly')
  put(p/'backup'/n,oldraw,0o700);put(p/'slot'/n,new,0o700)
  backup,_=get(p/'backup'/n);newmeta,_=get(p/'slot'/n)
  roles[n]={'directory':normalize(row.directory),'old':old,'new':newmeta,'backup':backup,'log':row.log_sha,'disabled':row.originally_disabled}
 require(observation.check_drained() and boot_binding(layout,original)==boot and launcher_binding(layout,observation.launcher_pin)==launch,'prepare changed')
 doc={'schema':SCHEMA,'source':SOURCE,'release':release_pin,'descriptor':descriptor_pin,'layout':normalize(layout.identities),'gate':gid,'transaction':txid,'backup_dir':backupid,'slot_dir':slotid,'launcher_pin':observation.launcher_pin,'launcher':launch,'boot':boot,'roles':roles,'historical':normalize([asdict(x) for x in observation.proofs]),'host_held':True}
 raw=canon(doc);put(p/'journal.json',raw,0o600);put(p/'journal.tag',auth(key,raw),0o600)
 _,_,states=classify(layout,observation.runsv,observation.python,gate,fd,original,key,keypin,release_pin,descriptor_pin)
 require(set(states.values())=={'old'},'initial wrappers changed')
 return sha(raw)
def transition(layout,runsv,python,gate,fd,original,key,keypin,release_pin,descriptor_pin,target,checkpoint=None):
 require(target in ('old','new'),'invalid transition')
 if checkpoint is not None:
  require(layout.home.parent.name.startswith('luna-runsv-bank-native-held.') and layout.home!=Path('/data/data/com.termux/files/home'),'test checkpoint outside disposable fixture')
 # No service actions or gate release. Interrupted mixed states are recognised
 # from exact swapped inodes and pinned content, not a mutable progress counter.
 def state():return classify(layout,runsv,python,gate,fd,original,key,keypin,release_pin,descriptor_pin)
 p,doc,states=state();names=list(ROLE) if target=='new' else list(reversed(ROLE))
 for n in names:
  p,doc,states=state()
  if states[n]==target:continue
  path=layout.prefix/'var/service'/n
  with g.directory(path) as a,g.directory(p/'slot') as b:
   before_run,_=get(path/'run');before_slot,_=get(p/'slot'/n);r=doc['roles'][n]
   require(before_run==r[states[n]] and before_slot==r[target],'swap inputs changed')
   exchange(b,n,a,'run')
  if checkpoint is not None:checkpoint(n) # only disposable actual crash harness
  _,_,next_state=state();require(next_state=={**states,n:target},'swap verification failed')
 _,_,states=state();require(set(states.values())=={target},'wrapper bank not exact')
 return states
