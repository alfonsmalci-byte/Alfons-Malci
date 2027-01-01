"""HELD synthetic steady admission for known sources plus opaque metadata.
Authenticated durable source/identity/wrapper/boot closure before opening
gate. Only actual runsv child can obtain runtime role lease. Unknown content
remains unread and never importable. No physical or production authority.
"""
import os,sys,stat,fcntl,hmac,json
from pathlib import Path
from contextlib import contextmanager,ExitStack
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as mp
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
import owner_steady_commit as prior
import boot_guard_exchange as bg
from owner_runsv_proof_held import shared_gate,exact_supervisors,process,selected_environment,pidfd,alive,active_invocations,status,command
from owner_wrapper_bank import ROLE,inspect_bank,BOOTSTRAP as WRAPPER_BOOTSTRAP
import owner_opaque_custody_held as v
import owner_opaque_source_transaction_held as src
import owner_opaque_identity_held as oi
import owner_opaque_joint_held as oj
import owner_opaque_process_scope_held as procs
SCHEMA='LUNA-OPAQUE-STEADY-HELD-V1'
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def mac(key,raw):return hmac.digest(key,b'LUNA-OPAQUE-STEADY-HELD-V1\0'+raw,'sha256')
def release(layout):return layout.home/'.luna-release'
def paths(layout):r=release(layout);return r/'opaque-steady.json',r/'opaque-steady.tag'
def source_ready(layout,gateid,key,keypin,doc,*,released,before_start=False):
 r,c,st=src.authority_readonly(layout,gateid,key,keypin,released=released)
 require(j.sha(j.canon(r))==doc['source'] and r['custody']==doc['custody'] and r['stage_pin']==doc['stage'] and st['actual']==doc['actual_source'],'opaque source runtime authority')
 q,z,states,oldseals,newseal=src.inspect_state(layout,r,c,st)
 require(q==r and z==c and set(states.values())=={'new'} and all(x in ('vault','absent') for x in oldseals.values()) and newseal=='live','opaque source not steady')
 require(oi.historical(layout,key,doc['identity'],r,c,before_start=before_start),'historical identity');return r,c,st

def prepare(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin):
 args=(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin);joint,r,states=oj.load(*args);require(set(states.values())=={'new'},'opaque joint new wrappers')
 gateid=v.scope(layout,gate,fd,token);p,t=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(t),'pending opaque steady')
 src_ready=source_ready(layout,gateid,key,keypin,joint,released=False,before_start=True)
 roles=release(layout)/'roles';wx.mk(roles)
 for n in (v[2] for v in ROLE.values()):wx.put(roles/n,b'',0o600)
 doc={'schema':SCHEMA,'held':True,'release':releasepin,'joint':j.sha(j.canon(joint)),'source':joint['source'],'custody':joint['custody'],'stage':joint['stage'],'actual_source':joint['actual_source'],'descriptor':joint['descriptor'],'identity':joint['identity'],'wrapper':joint['wrapper'],'boot':joint['boot'],'layout':j.normal(layout.identities),'gate':gateid,'key':v.key_identity(layout,key,keypin),'runtime':prior.runtime_identity(),'role_dir':wx.d_id(roles),'roles':{n:prior.lock_id(roles/n) for n in (v[2] for v in ROLE.values())},'locks':{n:prior.lock_id(layout.root/n) for n in j.ALL_LOCKS}}
 raw=j.canon(doc);wx.put(p,raw,0o600);wx.put(t,mac(key,raw),0o600);load(layout,gate,fd,original,key,keypin,releasepin);return j.sha(raw)

def load(layout,gate,fd,original,key,keypin,releasepin,*,opened=False):
 gateid=shared_gate(layout,gate,fd) if opened else wx.gate_identity(layout,gate,fd);p,t=paths(layout);raw=j.read(p,65536);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,mac(key,raw)),'opaque steady HMAC');doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(doc)==raw and set(doc)=={'schema','held','release','joint','source','custody','stage','actual_source','descriptor','identity','wrapper','boot','layout','gate','key','runtime','role_dir','roles','locks'} and doc['schema']==SCHEMA and doc['held'] is True and doc['release']==releasepin and doc['layout']==j.normal(layout.identities) and doc['gate']==gateid and doc['key']==v.key_identity(layout,key,keypin) and doc['runtime']==prior.runtime_identity(),'opaque steady scope')
 joint=oj.authority(layout,gateid,key,keypin,releasepin)
 require(j.sha(j.canon(joint))==doc['joint'] and all(joint[n]==doc[n] for n in ('source','custody','stage','actual_source','descriptor','identity','wrapper','boot')),'opaque joint closure')
 roles=release(layout)/'roles';require(doc['role_dir']==wx.d_id(roles) and set(doc['roles'])==set(v[2] for v in ROLE.values()) and all(prior.lock_id(roles/n)==x for n,x in doc['roles'].items()),'opaque role locks')
 require(doc['locks']=={n:prior.lock_id(layout.root/n) for n in j.ALL_LOCKS},'opaque root locks')
 _,w,wraw=wx.journal(layout,gate,fd,original,key,keypin,releasepin,doc['descriptor'],opened=opened);require(j.sha(wraw)==doc['wrapper'],'opaque wrapper closure')
 if doc['boot'] is not None:
  _,state=bg.load(layout,original,gate,fd,key,keypin,releasepin,opened=opened);require(state=='new' and j.sha(j.read(bg.paths(layout)[2]/'journal.json',32768))==doc['boot'],'opaque boot closure')
 else:require(not os.path.lexists(bg.paths(layout)[2]),'unexpected boot transaction')
 require(j.read(p,65536)==raw and j.read(t,32)==tag,'opaque steady changed');return doc,w,gateid

def finish(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin,*,checkpoint=None):
 j.verify_locks(layout.root,token);doc,_,gateid=load(layout,gate,fd,original,key,keypin,releasepin)
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor']);require(set(states.values())=={'new'} and j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin)==doc['boot'],'opaque final quiet')
 if os.path.lexists(layout.root/src.MARK):
  r,c,st=source_ready(layout,gateid,key,keypin,doc,released=False,before_start=True);require(procs.quiet(layout.root,c['live']['opaque']),'opaque consumer present')
  with g.directory(layout.root) as rf:os.unlink(src.MARK,dir_fd=rf);os.fsync(rf)
  if checkpoint is not None:checkpoint()
 doc,_,gateid=load(layout,gate,fd,original,key,keypin,releasepin);r,c,st=source_ready(layout,gateid,key,keypin,doc,released=True,before_start=True);require(procs.quiet(layout.root,c['live']['opaque']),'opaque consumer present')
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor']);require(set(states.values())=={'new'} and j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin)==doc['boot'],'opaque final quiescence')
 j.verify_locks(layout.root,token);wx.gate_identity(layout,gate,fd);require(os.pwrite(fd,b'OPENED\n',0)==7,'gate write');os.fsync(fd);require(os.pread(fd,8,0)==b'OPENED\n','gate durable');return True

def bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role):
 doc,w,gateid=load(layout,gate,fd,original,key,keypin,releasepin,opened=True);r,c,st=source_ready(layout,gateid,key,keypin,doc,released=True)
 ids=exact_supervisors(layout,runsv);require(not any(active_invocations(layout,python).values()),'legacy consumer remains')
 names={v[2]:n for n,v in ROLE.items()};require(role in names,'opaque role');name=names[role]
 require(os.getppid()==ids[name] and status(layout,name)==os.getpid(),'launcher not direct runsv child')
 with ExitStack() as stack:
  witnesses={}
  for n,pid in ids.items():
   f=pidfd(pid);stack.callback(os.close,f);cwd=layout.prefix/'var/service'/n;a=process(pid,runsv,cwd);selected_environment(pid,layout);require(alive(f) and process(pid,runsv,cwd)==a,'runsv changed');witnesses[n]=(f,a)
  pins={n:(x['old']['sha256'],x['new']['sha256']) for n,x in w['roles'].items()};rows=inspect_bank(layout,python,{n:layout.identities for n in ROLE},w['launcher_pin'],transition_pins=pins);tx=wx.tx_path(layout)
  for row in rows:
   x=w['roles'][row.name];current={'sha256':row.old_run_sha,'id':wx.file_id(row.run_identity)}
   require(current==x['new'] and j.normal(row.directory)==x['directory'] and row.log_sha==x['log'] and wx.get(tx/'backup'/row.name)[0]==x['backup'] and wx.get(tx/'slot'/row.name)[0]==x['old'],'opaque wrapper changed')
  require(exact_supervisors(layout,runsv)==ids and status(layout,name)==os.getpid(),'launcher parent changed')
  for n,pid in ids.items():
   f,a=witnesses[n];require(alive(f) and process(pid,runsv,layout.prefix/'var/service'/n)==a,'runsv changed')
  allowed=[]
  for n,pid in ids.items():
   child=status(layout,n)
   if child:
    expected=(str(layout.prefix/'bin/python'),'-I','-S','-B','-c',WRAPPER_BOOTSTRAP,str(release(layout)/'launcher.py'),w['launcher_pin'],'--role',ROLE[n][2])
    require(process(child,python,layout.root)[1]==pid and command(child)==expected,'active role not exact runsv launcher');selected_environment(child,layout);allowed.append(child)
  require(procs.quiet(layout.root,c['live']['opaque'],allowed),'opaque consumer present')
  require(shared_gate(layout,gate,fd)==gateid,'opaque gate changed')
 return doc,r,c,st

class Policy:
 def __init__(self,layout,r,c,st,check):
  self.root=layout.root;self.managed=dict(r['new']);self.preserved=dict(st['preserved_known']);self.opaque=tuple(c['live']['opaque']);self.modules={Path(n).stem:n for n in self.managed if n.endswith('.py')};self.extra_modules={Path(n).stem for n in tuple(self.preserved)+self.opaque if n.endswith('.py')};self.modes={n:r['new_seal']['files'][n]['mode'] for n in self.managed};self._check=check
  require(not set(self.modules)&self.extra_modules,'opaque import collision');mp.verify_roles(self)
 def ready(self):return self._check()
 def read_managed(self,source,n):
  require(Path(source)==self.root and n in self.managed,'not managed; no read')
  with g.directory(source) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
  require(g.sha(raw)==self.managed[n] and mode==self.modes[n],'managed bytes changed');return raw,mode

@contextmanager
def lease(layout,runsv,python,gate,original,key,keypin,releasepin,role):
 fd=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC);rf=None
 try:
  shared_gate(layout,gate,fd);doc,r,c,st=bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role)
  path=release(layout)/'roles'/role;rf=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  require(prior.lock_id(path)==doc['roles'][role] and (os.fstat(rf).st_dev,os.fstat(rf).st_ino)==tuple(doc['roles'][role][:2]),'role lock changed')
  try:fcntl.flock(rf,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('role occupied') from None
  def check():
   require(prior.lock_id(path)==doc['roles'][role],'role lock replaced');q,a,b,d=bank(layout,runsv,python,gate,fd,original,key,keypin,releasepin,role);require(q==doc and a==r and b==c and d==st,'opaque steady closure changed');return True
  pol=Policy(layout,r,c,st,check);check();yield pol,check;check()
 finally:
  if rf is not None:os.close(rf)
  os.close(fd)
