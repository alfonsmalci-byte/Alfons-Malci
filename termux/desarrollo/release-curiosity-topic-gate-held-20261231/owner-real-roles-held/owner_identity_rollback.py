"""Durable synthetic rollback direction for source, wrappers and identity.
Only while the original source journal exists; never a post-admission downgrade.
A physical or production installation is not authorized by this QA module.
"""
import hmac,json,os
from pathlib import Path
import owner_joint_transaction as j
import owner_identity_closure_held as i
import owner_wrapper_exchange as wx
import owner_steady_commit as s
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as c
SCHEMA='LUNA-OWNER-ROLLBACK-IDENTITY-HELD-V1'
def paths(layout):return tuple(layout.home/'.luna-release'/n for n in ('identity-rollback.json','identity-rollback.tag'))
def auth(key,raw):return hmac.digest(key,b'LUNA-OWNER-ROLLBACK-IDENTITY-HELD-V1\0'+raw,'sha256')
def require(ok,msg):
 if not ok:raise j.Held(msg)
def held(layout,gate,fd,token):
 j.verify_locks(layout.root,token);wx.gate_identity(layout,gate,fd);return True
def prepare(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin):
 # A new durable rollback intent is permitted only with both original
 # transaction journals present and all four known wrappers already held.
 args=(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin)
 i.scope(layout);doc,tx,receipt,ns,states=j.load(*args);joint,jpin=s.joint_raw(layout,key)
 require(doc==joint and set(states.values())<= {'old','new'},'joint rollback context')
 ip=i.pending(layout,key,lambda:held(layout,gate,fd,token))
 p,t=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(t),'pending rollback')
 d={'schema':SCHEMA,'held':True,'release':releasepin,'descriptor':doc['descriptor'],'source_plan':doc['source_plan'],'joint':jpin,'source_receipt':receipt,'new_seals_pin':j.sha(g.json_bytes(ns)),'wrapper':doc['wrapper_journal'],'boot':doc['boot_journal'],'identity':ip,'layout':j.normal(layout.identities),'gate':wx.gate_identity(layout,gate,fd),'authority':s.key_file(layout,key,keypin)}
 raw=j.canon(d);require(len(raw)<=g.MAX_MANIFEST,'rollback bound')
 wx.put(p,raw,0o600);wx.put(t,auth(key,raw),0o600)
 load(*args);return j.sha(raw)
def load(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin):
 i.scope(layout);held(layout,gate,fd,token);p,t=paths(layout);raw=j.read(p,g.MAX_MANIFEST);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'rollback HMAC')
 d=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(d)==raw and set(d)=={'schema','held','release','descriptor','source_plan','joint','source_receipt','new_seals_pin','wrapper','boot','identity','layout','gate','authority'} and d['schema']==SCHEMA and d['held'] is True and d['release']==releasepin and d['descriptor']==j.receipt_pin(sr),'rollback scope')
 require(d['authority']==s.key_file(layout,key,keypin) and d['layout']==j.normal(layout.identities) and d['gate']==wx.gate_identity(layout,gate,fd),'rollback authority')
 joint,jpin=s.joint_raw(layout,key)
 require(d['joint']==jpin and joint['release']==releasepin and joint['descriptor']==d['descriptor'] and joint['source_plan']==d['source_plan'] and joint['wrapper_journal']==d['wrapper'] and joint['boot_journal']==d['boot'],'rollback joint closure')
 require(j.sha(i.anchor(layout,key)[0])==d['identity']['anchor'],'rollback identity anchor')
 tx=layout.root/c.TXN;plan=c.read_plan(tx)
 require(j.sha(g.json_bytes(plan))==d['source_plan'] and plan['receipt_sha256']==j.sha(g.json_bytes(d['source_receipt'])) and j.sha(g.json_bytes(plan['new_seals']))==d['new_seals_pin'],'rollback source plan')
 _,w,wraw=wx.journal(layout,gate,fd,original,key,keypin,releasepin,d['descriptor']);require(j.sha(wraw)==d['wrapper'],'rollback wrapper journal')
 require(j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin)==d['boot'],'rollback boot proof')
 require(j.read(p,g.MAX_MANIFEST)==raw and j.read(t,32)==tag,'rollback intent changed')
 return d

def restore(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin,*,after_source=None,identity_checkpoint=lambda _:None):
 args=(layout,runsv,python,gate,fd,sr,token,original,key,keypin,releasepin);root=layout.root;d=load(*args)
 def guard():return held(layout,gate,fd,token)
 if os.path.lexists(root/g.JOURNAL):
  require(i.pending(layout,key,guard)==d['identity'],'rollback identity pending')
  j.rollback(*args)
  def old_phase(phase,*_):
   q,tx,r,ns,states=j.load(*args)
   return phase=='old' and q['source_plan']==d['source_plan'] and r==d['source_receipt'] and j.sha(g.json_bytes(ns))==d['new_seals_pin'] and j.source_phase(root,r,ns,token,'old') and set(states.values())=={'old'}
  c.release(root,sr,token,'old',old_phase,old_phase)
  if after_source is not None:after_source()
 d=load(*args);tx=root/c.TXN;r=d['source_receipt'];ns=c.read_plan(tx)['new_seals']
 require(j.source_phase(root,r,ns,token,'old'),'old source restoration')
 c.verify_archived(tx,r);c.verify_slots(tx,r,tx/'candidate')
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,d['descriptor']);require(set(states.values())=={'old'},'old wrapper restoration')
 require(i.rollback_finish(layout,key,d['identity'],guard,identity_checkpoint),'identity restoration')
 require(d==load(*args) and i.rolled_back(layout,key,d['identity']),'rollback terminal closure')
 # Do not enable old wrappers automatically; keep persistent down and the
 # original gate CLOSED until explicit separately authorized recovery.
 guard();return True
