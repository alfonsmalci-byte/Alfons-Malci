"""One held coordinator for exact source/seal and four-wrapper transactions.

The existing signed-runtime source transaction remains fixture-gated. This
module adds an authenticated outer journal and shared closed-gate recovery,
without enabling a user service or claiming a production descriptor/signer.
"""
from pathlib import Path
from dataclasses import asdict
import hashlib,hmac,json,os,fcntl,stat
from contextlib import contextmanager
import adaptive_code_transaction_qa as code
import adaptive_lifecycle_seal_qa as g
import owner_wrapper_exchange as wx
import boot_guard_exchange as bg
import boot_activity as ba
import adaptive_identity_profile_qa as ap
SCHEMA='LUNA-JOINT-SOURCE-WRAPPER-PROFILE-HELD-V2'
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def normal(d):return json.loads(canon(d))
def auth(key,b):return hmac.digest(key,b'LUNA-JOINT-SOURCE-WRAPPER-PROFILE-HELD-V2\0'+b,'sha256')
def receipt_pin(sr):return sha(canon(asdict(sr)))
def paths(layout):
 release=layout.home/'.luna-release'
 require(release.resolve(strict=True)==release,'joint scope')
 return release/'joint-held.json',release/'joint-held.tag'
def read(p,limit):return wx.snapshot(p,limit,0o600)[0]
def profile_path(layout):return layout.home/'.luna-release'/'adaptation-profile.json'
def make_profile(sr,seals):
 p={'schema':1,'package':code.PACKAGE_PIN,'managed_old':dict(sr.managed_old),'managed_new':dict(sr.managed_new),'preserved_top':dict(sr.preserved_top),'old_seals':seals}
 ap.validate(p);return p
def load_profile(layout,pin):
 p=profile_path(layout)
 if pin is None:
  require(not os.path.lexists(p),'unexpected adaptation profile');return None
 raw=read(p,g.MAX_MANIFEST);d=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(canon(d)==raw and ap.pin(d)==pin,'adaptation profile authority');return d
def check_descriptor(sr,seals,profile):
 actual=sha(g.json_bytes(dict(sr.managed_new)))
 if profile is None:
  require(actual==wx.SOURCE and not sr.preserved_top,'exact canonical source required')
 else:
  require(make_profile(sr,seals)==profile,'adaptation descriptor differs')
 return actual

def current_source(root,sr,token):
 tx,r,ns,bak,cand=code.load(root,sr,token);plan=code.read_plan(tx)
 raw=read(tx/code.PLAN,g.MAX_MANIFEST)
 require(sha(raw)==sha(g.json_bytes(plan)),'source plan bytes')
 return tx,r,ns,sha(raw),plan['policy_pin']
def source_phase(root,r,ns,token,phase):
 g.verify_phase(root,r,ns,phase,token);return True
ALL_LOCKS=(*g.LOCKS,'.luna_telegram.lock','.luna_auditoria.lock')
@contextmanager
def joined(root):
 # Exact existing source lock owner, extended to all four roles.
 with g.fixture_locks(root) as token:
  extra=[]
  try:
   for n in ALL_LOCKS[len(g.LOCKS):]:
    q=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=token['fd'])
    extra.append((n,q));fcntl.flock(q,fcntl.LOCK_EX|fcntl.LOCK_NB)
   token['joint_extra']=extra;verify_locks(root,token);yield token;verify_locks(root,token)
  finally:
   for _,q in reversed(extra):os.close(q)
def verify_locks(root,token):
 g.require_locks(root,token);allfds=[*token['locks'],*token.get('joint_extra',())]
 require(tuple(n for n,_ in allfds)==ALL_LOCKS,'four source locks required')
 for n,fd in allfds:
  st=os.fstat(fd);z=os.stat(n,dir_fd=token['fd'],follow_symlinks=False)
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and g.ident(st)==g.ident(z),'source lock identity')
  rival=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=token['fd'])
  try:
   try:fcntl.flock(rival,fcntl.LOCK_SH|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise Held('exclusive source lock not held')
  finally:os.close(rival)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('source lock held by another process') from None
 return True

def boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin):
 hook,_,tx=bg.paths(layout);old_inode=None;pin=None
 if os.path.lexists(tx):
  doc,state=bg.load(layout,original,gate,fd,key,keypin,releasepin)
  require(state=='new','persistent boot guard not committed')
  old_inode=tuple(doc['old']['id'][:2]);pin=sha(read(tx/'journal.json',32768))
 # Refuse the known old direct hook or pending service-enable process even
 # if the new boot bytes have already been exchanged.
 require(ba.assert_quiet(layout,original,layout.prefix/'bin/sh',Path(runsv).resolve(strict=True).with_name('sv'),gate,fd,old_inode=old_inode),'boot still active')
 return pin

def prepare(observation,stage,sr,token,original,key,keypin,releasepin,expected_seals,*,profile=None):
 layout=observation.layout;root=layout.root;gate=observation.gate_path;fd=observation.gate_fd
 verify_locks(root,token);wx.check_key(key,keypin);require(wx.dig(releasepin),'release pin')
 require(observation.check_drained() is True,'real wrapper drain before source preparation')
 bootpin=boot_proof(layout,observation.runsv,gate,fd,original,key,keypin,releasepin)
 p,t=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(t),'pending joint journal')
 descriptor=receipt_pin(sr);actual=check_descriptor(sr,expected_seals,profile);ppin=ap.pin(profile) if profile is not None else None
 if profile is not None:wx.put(profile_path(layout),canon(profile),0o600)
 else:load_profile(layout,None)
 # Neither prepare mutates live source/wrappers. A partial prepare remains
 # held, never treated as authority to apply either half.
 code.prepare(root,stage,sr,token,expected_seals=expected_seals)
 wp=wx.prepare(observation,original,key,keypin,releasepin,descriptor)
 tx,r,ns,sp,policy=current_source(root,sr,token)
 require(source_phase(root,r,ns,token,'old'),'source initial phase')
 _,_,wrappers=wx.classify(layout,observation.runsv,observation.python,gate,fd,original,key,keypin,releasepin,descriptor)
 require(set(wrappers.values())=={'old'},'initial wrappers')
 doc={'schema':SCHEMA,'held':True,'package':code.PACKAGE_PIN,'source':wx.SOURCE,'actual_source':actual,'profile':ppin,'release':releasepin,'descriptor':descriptor,'source_plan':sp,'policy':policy,'wrapper_journal':wp,'boot_journal':bootpin,'layout':normal(layout.identities),'gate':wx.gate_identity(layout,gate,fd)}
 raw=canon(doc);wx.put(p,raw,0o600);wx.put(t,auth(key,raw),0o600)
 return sha(raw)
def load(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin):
 verify_locks(layout.root,token);wx.check_key(key,keypin);p,t=paths(layout);raw=read(p,65536);tag=read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'joint HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(canon(doc)==raw and set(doc)=={'schema','held','package','source','actual_source','profile','release','descriptor','source_plan','policy','wrapper_journal','boot_journal','layout','gate'} and doc['schema']==SCHEMA and doc['held'] is True and doc['package']==code.PACKAGE_PIN and doc['source']==wx.SOURCE and doc['release']==releasepin and doc['descriptor']==receipt_pin(sr),'joint authority')
 require(doc['layout']==normal(layout.identities) and doc['gate']==wx.gate_identity(layout,gate,fd),'owner or gate changed')
 require(doc['boot_journal']==boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin),'boot journal mismatch')
 tx,r,ns,sp,policy=current_source(layout.root,sr,token);require(sp==doc['source_plan'] and policy==doc['policy'],'source plan mismatch')
 profile=load_profile(layout,doc['profile']);require(check_descriptor(sr,r['old_seals'],profile)==doc['actual_source'],'adaptation source map')
 wpath,wdoc,wraw=wx.journal(layout,gate,fd,original,key,keypin,releasepin,doc['descriptor'])
 require(sha(wraw)==doc['wrapper_journal'],'wrapper journal mismatch')
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor'])
 require(read(p,65536)==raw and read(t,32)==tag,'joint journal changed')
 return doc,tx,r,ns,states
def apply(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin,checkpoint=None):
 args=(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin)
 doc,tx,r,ns,states=load(*args);require(set(states.values())=={'old'} and source_phase(layout.root,r,ns,token,'old'),'joint old phase')
 def still_old():
  _,_,_,_,s=load(*args);return set(s.values())=={'old'}
 code.apply_code(layout.root,sr,token,still_old)
 doc,tx,r,ns,states=load(*args)
 require(source_phase(layout.root,r,ns,token,'new') and set(states.values())=={'old'},'source changed under hold')
 # Gate remains closed, no service active while source and wrappers differ.
 wx.transition(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor'],'new',checkpoint)
 doc,tx,r,ns,states=load(*args);require(source_phase(layout.root,r,ns,token,'new') and set(states.values())=={'new'},'joint new phase')
 return True
def rollback(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin):
 args=(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin)
 doc,tx,r,ns,states=load(*args)
 # Undo wrappers while gate remains CLOSED and all down, then undo source.
 wx.transition(layout,runsv,python,gate,fd,original,key,keypin,releasepin,doc['descriptor'],'old')
 def still_old():
  _,_,_,_,s=load(*args);return set(s.values())=={'old'}
 code.rollback(layout.root,sr,token,still_old)
 doc,tx,r,ns,states=load(*args);require(source_phase(layout.root,r,ns,token,'old') and set(states.values())=={'old'},'joint old restoration')
 return True
