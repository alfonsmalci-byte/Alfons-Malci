"""Held owner-shaped commit/steady receipt, no production service entry.

Persist the authenticated final source receipt before unlinking the inner
source journal. A crash there must leave the outer gate CLOSED; a fresh
owner-local recovery checks exact source/seals, original wrapper/boot
backups and launcher before opening. The read-only lease below does not
execute product code or contact providers.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
import hashlib,hmac,json,os,re,sys,stat,fcntl
import owner_joint_transaction as j
import owner_identity_closure_held as identity
import owner_wrapper_exchange as wx
import boot_guard_exchange as bg
from owner_runsv_proof_held import shared_gate,exact_supervisors,process,selected_environment,pidfd,alive,active_invocations,status,command
from owner_wrapper_bank import ROLE,inspect_bank,BOOTSTRAP as WRAPPER_BOOTSTRAP
import adaptive_code_transaction_qa as code
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as mp
SCHEMA='LUNA-OWNER-STEADY-IDENTITY-HELD-V2'
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def normal(v):return json.loads(canon(v))
def auth(key,raw):return hmac.digest(key,b'LUNA-OWNER-STEADY-IDENTITY-HELD-V2\0'+raw,'sha256')
def release(layout):return layout.home/'.luna-release'
def no_rollback(layout):
 require(not any(os.path.lexists(release(layout)/n) for n in ('identity-rollback.json','identity-rollback.tag')),'durable rollback direction')
def paths(layout):
 p=release(layout);return p/'steady-held.json',p/'steady-held.tag'
def key_file(layout,key,keypin):
 wx.check_key(key,keypin);m,b=wx.get(release(layout)/'authority.key',32,0o600)
 require(len(b)==32 and hmac.compare_digest(b,key),'durable local key differs')
 return m
def lock_id(p):
 s=p.lstat();require(stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==os.getuid() and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size<=128,'steady lock identity')
 return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode)]
def runtime_identity():
 path=Path(sys.executable).resolve(strict=True)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  s=os.fstat(fd);require(stat.S_ISREG(s.st_mode) and not s.st_mode&0o022 and 0<s.st_size<=32*1024*1024,'interpreter scope')
  stamp=lambda a:(a.st_dev,a.st_ino,a.st_uid,a.st_gid,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
  with os.fdopen(fd,'rb',closefd=False) as f:d=hashlib.file_digest(f,'sha256').hexdigest()
  require(stamp(s)==stamp(os.fstat(fd))==stamp(path.lstat()) and os.path.samefile(path,'/proc/self/exe'),'interpreter changed')
  return {'path':str(path),'identity':list(stamp(s)),'sha':d,'version':list(sys.version_info[:3])}
 finally:os.close(fd)
def joint_raw(layout,key):
 p,t=j.paths(layout);raw=j.read(p,65536);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,j.auth(key,raw)),'joint HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs);require(canon(doc)==raw and doc['schema']==j.SCHEMA and doc['held'] is True,'joint ledger')
 return doc,sha(raw)
def load(layout,gate,fd,original,key,keypin,releasepin,*,opened=False):
 no_rollback(layout);p,t=paths(layout);raw=j.read(p,g.MAX_MANIFEST);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'steady HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(canon(doc)==raw and set(doc)=={'schema','held','release','descriptor','source','actual_source','profile','package','joint','source_receipt','source_plan','policy','seal','wrapper','boot','key','layout','gate','roles','role_dir','locks','runtime','identity'} and doc['schema']==SCHEMA and doc['held'] is True and doc['source']==wx.SOURCE and doc['package']==code.PACKAGE_PIN and doc['release']==releasepin,'steady scope')
 require(doc['key']==key_file(layout,key,keypin) and doc['layout']==normal(layout.identities) and doc['gate']==(shared_gate(layout,gate,fd) if opened else wx.gate_identity(layout,gate,fd)),'steady authority')
 require(doc['runtime']==runtime_identity(),'runtime identity')
 require(sha(identity.anchor(layout,key)[0])==doc['identity']['anchor'],'identity anchor closure')
 if opened:identity.historical(layout,key,doc['identity'])
 joint,jpin=joint_raw(layout,key)
 require(jpin==doc['joint'] and joint['release']==releasepin and joint['actual_source']==doc['actual_source'] and joint['profile']==doc['profile'] and joint['descriptor']==doc['descriptor'] and joint['source_plan']==doc['source_plan'] and joint['policy']==doc['policy'] and joint['wrapper_journal']==doc['wrapper'] and joint['boot_journal']==doc['boot'],'joint closure')
 j.load_profile(layout,doc['profile'])
 require(doc['role_dir']==wx.d_id(release(layout)/'roles') and set(doc['roles'])==set(v[2] for v in ROLE.values()) and all(lock_id(release(layout)/'roles'/n)==v for n,v in doc['roles'].items()),'role lock closure')
 require(doc['locks']=={n:lock_id(layout.root/n) for n in j.ALL_LOCKS},'root locks changed')
 _,wdoc,wraw=wx.journal(layout,gate,fd,original,key,keypin,releasepin,doc['descriptor'],opened=opened)
 require(sha(wraw)==doc['wrapper'],'wrapper journal')
 if doc['boot'] is not None:
  _,state=bg.load(layout,original,gate,fd,key,keypin,releasepin,opened=opened)
  require(state=='new' and sha(j.read(bg.paths(layout)[2]/'journal.json',32768))==doc['boot'],'boot journal')
 else:require(not os.path.lexists(bg.paths(layout)[2]),'new boot transaction')
 require(j.read(p,g.MAX_MANIFEST)==raw and j.read(t,32)==tag,'steady changed')
 return doc,wdoc,raw
def prepare(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin):
 no_rollback(layout);doc,tx,r,ns,states=j.load(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin)
 require(j.source_phase(layout.root,r,ns,token,'new') and set(states.values())=={'new'},'joint new phase')
 def held():
  j.verify_locks(layout.root,token);wx.gate_identity(layout,gate,fd);return True
 ip=identity.pending(layout,key,held,apply=True)
 p,t=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(t),'pending steady')
 k=key_file(layout,key,keypin);joint,jpin=joint_raw(layout,key)
 roles=release(layout)/'roles';wx.mk(roles)
 for n in (v[2] for v in ROLE.values()):wx.put(roles/n,b'',0o600)
 steady={'schema':SCHEMA,'held':True,'release':releasepin,'descriptor':doc['descriptor'],'source':wx.SOURCE,'actual_source':doc['actual_source'],'profile':doc['profile'],'package':code.PACKAGE_PIN,'joint':jpin,'source_receipt':r,'source_plan':doc['source_plan'],'policy':doc['policy'],'seal':sha(g.json_bytes(ns[g.SEALS[0]])),'wrapper':doc['wrapper_journal'],'boot':doc['boot_journal'],'key':k,'layout':normal(layout.identities),'gate':wx.gate_identity(layout,gate,fd),'roles':{n:lock_id(roles/n) for n in (v[2] for v in ROLE.values())},'role_dir':wx.d_id(roles),'locks':{n:lock_id(layout.root/n) for n in j.ALL_LOCKS},'runtime':runtime_identity(),'identity':ip}
 raw=canon(steady);require(len(raw)<=g.MAX_MANIFEST,'steady bound');wx.put(p,raw,0o600);wx.put(t,auth(key,raw),0o600)
 load(layout,gate,fd,original,key,keypin,releasepin);return sha(raw)
def source_ready(layout,doc):
 root=layout.root;tx=root/code.TXN;plan=code.read_plan(tx)
 require(sha(g.json_bytes(plan))==doc['source_plan'] and plan['policy_pin']==doc['policy'] and plan['receipt_sha256']==sha(g.json_bytes(doc['source_receipt'])),'retained source plan')
 pol=mp.ManagedPolicy.load(root,tx/code.POLICY,doc['policy'],code.PACKAGE_PIN)
 profile=j.load_profile(layout,doc['profile'])
 require(pol.ready() and sha(g.json_bytes(pol.managed))==doc['actual_source'] and sha(g.json_bytes(pol.seal()))==doc['seal'],'source or seal changed')
 if profile is not None:require(j.ap.verify_managed_policy(pol) and pol.managed==profile['managed_new'] and pol.preserved==profile['preserved_top'],'adapted runtime policy')
 else:require(doc['actual_source']==wx.SOURCE and not pol.preserved,'canonical runtime source')
 mp.verify_roles(pol);code.verify_archived(tx,doc['source_receipt']);code.verify_slots(tx,doc['source_receipt'],tx/'candidate')
 return pol
def finish(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin,*,checkpoint=None,identity_checkpoint=None):
 j.verify_locks(layout.root,token);doc,_,_=load(layout,gate,fd,original,key,keypin,releasepin)
 require(doc['descriptor']==j.receipt_pin(sr),'stage descriptor')
 def held():
  j.verify_locks(layout.root,token);wx.gate_identity(layout,gate,fd);return True
 if os.path.lexists(layout.root/g.JOURNAL):
  require(identity.pending(layout,key,held)==doc['identity'],'pending identity')
  args=(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin)
  def proof(phase,*_):
   q,tx,r,ns,states=j.load(*args)
   return phase=='new' and q['policy']==doc['policy'] and r==doc['source_receipt'] and j.source_phase(layout.root,r,ns,token,'new') and set(states.values())=={'new'}
  code.release(layout.root,sr,token,'new',proof,proof)
  if checkpoint is not None:
   require(layout.home.parent.name.startswith('luna-runsv-bank-native-held.') and layout.home!=Path('/data/data/com.termux/files/home'),'test checkpoint scope')
   checkpoint()
 doc,_,_=load(layout,gate,fd,original,key,keypin,releasepin)
 identity.finish(layout,key,doc['identity'],held)
 if identity_checkpoint is not None:
  require(layout.home.parent.name.startswith('luna-runsv-bank-native-held.') and layout.home!=Path('/data/data/com.termux/files/home'),'identity checkpoint scope')
  identity_checkpoint()
 source_ready(layout,doc)
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor'])
 require(set(states.values())=={'new'} and doc['boot']==j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin),'final joint quiet')
 j.verify_locks(layout.root,token);wx.gate_identity(layout,gate,fd)
 # No service enable here. Only a fixed-length durable gate transition.
 require(os.pwrite(fd,b'OPENED\n',0)==7,'gate write');os.fsync(fd)
 require(os.pread(fd,8,0)==b'OPENED\n','gate not durable');return True

def steady_bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role,*,consumer_pid=None):
 doc,wdoc,_=load(layout,gate,fd,original,key,keypin,releasepin,opened=True);pol=source_ready(layout,doc)
 ids=exact_supervisors(layout,runsv);require(not any(active_invocations(layout,python).values()),'legacy consumer remains')
 names={v[2]:n for n,v in ROLE.items()};require(role in names,'unknown role');name=names[role]
 consumer=os.getpid() if consumer_pid is None else consumer_pid
 if consumer_pid is None:require(os.getppid()==ids[name],'launcher not direct runsv child')
 else:
  require(consumer==os.getppid() and process(consumer,python,layout.root)[1]==ids[name] and command(consumer)==(str(layout.prefix/'bin/python'),'-I','-S','-B','-c',WRAPPER_BOOTSTRAP,str(release(layout)/'launcher.py'),wdoc['launcher_pin'],'--role',role),'inherited consumer not direct runsv launcher')
  selected_environment(consumer,layout)
 require(status(layout,name)==consumer,'launcher status changed')
 with ExitStack() as stack:
  witnesses={}
  for n,pid in ids.items():
   f=pidfd(pid);stack.callback(os.close,f);cwd=layout.prefix/'var/service'/n;a=process(pid,runsv,cwd);selected_environment(pid,layout)
   require(alive(f) and process(pid,runsv,cwd)==a,'runsv changed');witnesses[n]=(f,a)
  pins={n:(r['old']['sha256'],r['new']['sha256']) for n,r in wdoc['roles'].items()}
  rows=inspect_bank(layout,python,{n:layout.identities for n in ROLE},wdoc['launcher_pin'],transition_pins=pins)
  tx=wx.tx_path(layout)
  for row in rows:
   r=wdoc['roles'][row.name];current={'sha256':row.old_run_sha,'id':wx.file_id(row.run_identity)}
   require(current==r['new'] and normal(row.directory)==r['directory'] and row.log_sha==r['log'] and wx.get(tx/'backup'/row.name)[0]==r['backup'] and wx.get(tx/'slot'/row.name)[0]==r['old'],'steady wrapper changed')
  require(exact_supervisors(layout,runsv)==ids and status(layout,name)==consumer,'launcher parent changed')
  for n,pid in ids.items():
   f,a=witnesses[n];require(alive(f) and process(pid,runsv,layout.prefix/'var/service'/n)==a,'runsv changed')
  shared_gate(layout,gate,fd)
 return doc,pol
@contextmanager
def lease(layout,runsv,python,gate,original,key,keypin,releasepin,role,*,with_fds=False):
 fd=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC);rf=None
 try:
  shared_gate(layout,gate,fd);doc,pol=steady_bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role)
  path=release(layout)/'roles'/role;rf=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  require(lock_id(path)==doc['roles'][role] and (os.fstat(rf).st_dev,os.fstat(rf).st_ino)==tuple(doc['roles'][role][:2]),'role lock changed')
  try:fcntl.flock(rf,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('role occupied') from None
  def check():
   require(lock_id(path)==doc['roles'][role],'role lock replaced')
   q,_=steady_bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role);require(q==doc,'steady closure changed');return True
  check();yield (pol,check,fd,rf) if with_fds else (pol,check);check()
 finally:
  if rf is not None:os.close(rf)
  os.close(fd)
