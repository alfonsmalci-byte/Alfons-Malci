"""HELD synthetic identity/queue authority for opaque known-source transaction.
New schema explicitly binds the actual opaque source journal and exact phase;
never invokes the earlier separate-mode phase bypass or trusts an opaque file.
No production owner data, credentials, installation or open gate.
"""
import os,sys,json,hmac,subprocess
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import owner_opaque_custody_held as v
import owner_opaque_source_transaction_held as src
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
OLD_CHILD='31953dd4147c540740c4d4ac86329373842e8195911b5e95350fca34681b7580'
OLD_PIN='b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808'
NEW_PIN='3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d'
OLD_MAP='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def paths(layout):r=layout.home/'.luna-release';return r/'opaque-identity-observed',r/'opaque-identity-anchor.json',r/'opaque-identity-anchor.tag'
def key_domain(key):return hmac.digest(key,b'LUNA-OPAQUE-IDENTITY-HELD-V3\0','sha256')
def mac(key,raw):return hmac.digest(key_domain(key),raw,'sha256')
def migration(layout,custody):
 stage=layout.home/'.luna-release/authority-stage';require(g.top_hashes(stage,allowed=custody['new_map'])==custody['new_map'] and j.sha(g.json_bytes(custody['new_map']))==wx.SOURCE,'canonical migration authority')
 prior=sys.modules.get('identity_migration_held')
 if prior is not None:require(Path(prior.telegram.__file__).parent==stage,'identity cached source');return prior
 sys.path.insert(0,str(stage))
 try:import identity_migration_held as m
 finally:sys.path.remove(str(stage))
 require(Path(m.telegram.__file__).parent==stage and j.sha(Path(m.telegram.__file__).read_bytes())==NEW_PIN,'migration source');return m

def observe(layout,gate,fd,key,keypin,python,here,env):
 with j.joined(layout.root) as token:
  old,_=v.load(layout,gate,fd,token,key,keypin);require(old['live']['known']['telegram_luna.py']==OLD_PIN and j.sha(g.json_bytes(old['old_map']))==OLD_MAP,'old source authority')
  p,_,_=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(layout.root/'old-closure-receipt.json'),'stale observation')
 probe=here/'old_owner_opaque_normal.py';require(j.sha(j.read(probe,65536))==OLD_CHILD,'old queue child pin')
 # Real old exact source fixture executes in a separate process, no opaque
 # file or external socket allowed. Its exit is observed by this parent.
 r=subprocess.run([str(python),'-I','-S','-B',str(probe),str(layout.root),'normal'],cwd=layout.root,env=env,capture_output=True,timeout=60)
 require(r.returncode==0 and b'OWNER_LAYOUT_OLD112_ACTUAL_NORMAL_ENTRY_CALC87_EMPTY_CURSOR501_HEALTH_SILENT_FAILURE_NOTICE_JOINED_PASS' in r.stdout,'old queue child failed '+str(r.returncode)+repr(r.stderr[-1000:]))
 with j.joined(layout.root) as token:
  now,_=v.load(layout,gate,fd,token,key,keypin);require(now==old,'old custody changed during observed queue')
  raw=j.read(layout.root/'old-closure-receipt.json',4096);d=json.loads(raw,object_pairs_hook=g.unique_pairs)
  require(set(d)=={'cursor','empty','closed','owner_sha256','history_sha256','cursor_sha256','bot'} and d['empty'] is True and d['closed'] is True and d['bot']==42 and d['cursor']==501,'old queue proof')
  for n,k,lim in (('.telegram_owner','owner_sha256',32),('memoria_telegram_offset.json','cursor_sha256',32),('memoria_telegram.json','history_sha256',65536)):
   require(j.sha(j.read(layout.root/n,lim))==d[k],'old queue closure state')
  observation=j.canon({'fixture_old_child':OLD_CHILD,'custody':j.sha(j.canon(old)),'closure':d});wx.put(p,observation+mac(key,b'observation\0'+observation),0o600)
 print('OPAQUE_IDENTITY_ACTUAL_OLD_QUEUE_CHILD_REAPED_BOUND_NO_OPAQUE_OPENS_PASS',flush=True)

def source_phase(args,want):
 r,c,states,oldseals,newseal=src.inspect(*args)
 if want=='old':require(all(x=='old' for x in states.values()) and all(x in ('live','absent') for x in oldseals.values()) and newseal=='stage','identity old source phase')
 elif want=='new':require(all(x=='new' for x in states.values()) and all(x in ('vault','absent') for x in oldseals.values()) and newseal=='live','identity new source phase')
 else:raise Held('identity phase')
 return r,c

def create(*args):
 layout,gate,fd,token,key,keypin=args;r,c=source_phase(args,'old');m=migration(layout,c);p,a,t=paths(layout)
 obs=j.read(p,16384);raw,tag=obs[:-32],obs[-32:];require(hmac.compare_digest(tag,mac(key,b'observation\0'+raw)),'old queue HMAC')
 ob=json.loads(raw,object_pairs_hook=g.unique_pairs);require(j.canon(ob)==raw and ob['fixture_old_child']==OLD_CHILD and ob['custody']==j.sha(j.canon(c)),'old queue authority')
 snap=m.snapshot(layout.root);d=ob['closure'];f=snap['files'];require(snap['cursor']==d['cursor'] and f[m.OWNER]==d['owner_sha256'] and f[m.HISTORY]==d['history_sha256'] and f[m.CURSOR]==d['cursor_sha256'] and d['closed'] is True and d['empty'] is True,'old queue snapshot changed')
 anchor={'schema':3,'code_mode':'opaque-held','snapshot':snap,'bot':d['bot'],'closed':True,'empty_cursor':d['cursor'],'old_pin':OLD_PIN,'new_pin':NEW_PIN,'old_map_pin':OLD_MAP,'new_map_pin':wx.SOURCE,'custody':j.sha(j.canon(c)),'source':j.sha(j.canon(r)),'stage':r['stage_pin']}
 raw=m.canon(anchor);tag=mac(key,raw);wx.put(a,raw,0o600);wx.put(t,tag,0o600)
 tx=layout.root/m.TX;m.absent(layout.root,m.TX);m.absent(layout.root,m.JOURNAL);m.absent(layout.root,m.ent.ARCHIVO)
 with g.directory(layout.root) as rf:os.mkdir(m.TX,0o700,dir_fd=rf);os.fsync(rf)
 receipt=m.receipt(anchor);journal=m.canon({'schema':3,'anchor_sha':j.sha(raw),'receipt_sha':j.sha(receipt),'source':anchor['source']})
 with g.directory(tx) as tf:g.write_private_new(tf,'plan',journal);g.write_private_new(tf,'prepared',receipt);g.write_private_new(tf,'pending-journal',journal)
 m.relocate(tx,'pending-journal',layout.root,m.JOURNAL,journal);p,r,jr=pending(args,'old');return {'anchor':j.sha(raw),'plan':j.sha(jr),'receipt':j.sha(r)}

def anchor_auth(args,phase,*,snapshot=True):
 layout,gate,fd,token,key,keypin=args;r,c=source_phase(args,phase);m=migration(layout,c);_,p,t=paths(layout)
 raw=j.read(p,10000);tag=j.read(t,32);require(len(tag)==32 and hmac.compare_digest(tag,mac(key,raw)),'opaque identity HMAC')
 a=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(m.canon(a)==raw and set(a)=={'schema','code_mode','snapshot','bot','closed','empty_cursor','old_pin','new_pin','old_map_pin','new_map_pin','custody','source','stage'} and a['schema']==3 and a['code_mode']=='opaque-held' and a['closed'] is True and a['bot']==42 and a['empty_cursor']==a['snapshot']['cursor'] and a['old_pin']==OLD_PIN and a['new_pin']==NEW_PIN and a['old_map_pin']==OLD_MAP and a['new_map_pin']==wx.SOURCE and a['custody']==j.sha(j.canon(c)) and a['source']==j.sha(j.canon(r)) and a['stage']==r['stage_pin'],'identity source authority')
 if snapshot:require(m.snapshot(layout.root)==a['snapshot'],'old identity snapshot changed')
 return m,a,raw

def pending(args,phase):
 layout=args[0];m,a,raw=anchor_auth(args,phase);tx=layout.root/m.TX;r=m.receipt(a);journal=m.canon({'schema':3,'anchor_sha':j.sha(raw),'receipt_sha':j.sha(r),'source':a['source']})
 require(m.exact(tx,'plan',journal) and m.exact(layout.root,m.JOURNAL,journal),'identity pending marker');m.absent(tx,'committed');m.absent(tx,'rolledback');return tx,r,journal

def apply(*args,checkpoint=lambda _:None):
 layout=args[0];m,a,raw=anchor_auth(args,'new');tx,r,plan=pending(args,'new')
 if not m.exact(layout.root,m.ent.ARCHIVO,r):m.relocate(tx,'prepared',layout.root,m.ent.ARCHIVO,r);checkpoint('opaque_identity_receipt_published')
 else:m.absent(tx,'prepared')
 pending(args,'new');return True

def terminal(args,phase,pin):
 layout=args[0];m,a,raw=anchor_auth(args,phase);tx=layout.root/m.TX;r=m.receipt(a);plan=m.canon({'schema':3,'anchor_sha':j.sha(raw),'receipt_sha':j.sha(r),'source':a['source']});target='committed' if phase=='new' else 'rolledback'
 require({'anchor':j.sha(raw),'plan':j.sha(plan),'receipt':j.sha(r)}==pin and m.exact(tx,'plan',plan) and m.exact(tx,target,plan),'identity terminal pin');m.absent(layout.root,m.JOURNAL)
 if phase=='new':require(m.exact(layout.root,m.ent.ARCHIVO,r),'identity delivered receipt');m.absent(tx,'prepared');m.absent(tx,'rolledback')
 else:
  m.absent(layout.root,m.ent.ARCHIVO);m.absent(tx,'committed');require(sum(m.exact(tx,n,r) for n in ('prepared','rolled-back-receipt'))==1,'rollback receipt archive')
 return True

def finish(*args,phase,pin,checkpoint=lambda _:None):
 layout=args[0];m,a,raw=anchor_auth(args,phase)
 if not os.path.lexists(layout.root/m.JOURNAL):return terminal(args,phase,pin)
 tx,r,plan=pending(args,phase);require({'anchor':j.sha(raw),'plan':j.sha(plan),'receipt':j.sha(r)}==pin,'identity terminal binding')
 if phase=='new':require(m.exact(layout.root,m.ent.ARCHIVO,r),'new identity receipt missing');m.absent(tx,'prepared');target='committed'
 else:
  if m.exact(layout.root,m.ent.ARCHIVO,r):m.relocate(layout.root,m.ent.ARCHIVO,tx,'rolled-back-receipt',r);checkpoint('opaque_identity_receipt_archived')
  require(sum(m.exact(tx,n,r) for n in ('prepared','rolled-back-receipt'))==1,'rollback receipt archive');m.absent(layout.root,m.ent.ARCHIVO);target='rolledback'
 pending(args,phase);m.relocate(layout.root,m.JOURNAL,tx,target,plan);checkpoint('opaque_identity_marker_committed');return terminal(args,phase,pin)

def historical(layout,key,pin,r,c,*,before_start=False):
 """Immutable terminal evidence; never bind mutable live receipt/cursor/history.
 Only a caller holding the authenticated closed gate may request before_start.
 """
 _,p,t=paths(layout);raw=j.read(p,10000);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,mac(key,raw)) and j.sha(raw)==pin['anchor'],'historical identity HMAC')
 a=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(a)==raw and a['schema']==3 and a['code_mode']=='opaque-held' and a['closed'] is True and a['bot']==42 and a['empty_cursor']==a['snapshot']['cursor'] and a['old_pin']==OLD_PIN and a['new_pin']==NEW_PIN and a['old_map_pin']==OLD_MAP and a['new_map_pin']==wx.SOURCE and a['custody']==j.sha(j.canon(c)) and a['source']==j.sha(j.canon(r)) and a['stage']==r['stage_pin'],'historical identity source')
 tx=layout.root/'.luna_identity_migration_HELD_QA';plan=j.canon({'schema':3,'anchor_sha':pin['anchor'],'receipt_sha':pin['receipt'],'source':a['source']})
 require(j.sha(plan)==pin['plan'] and j.read(tx/'plan',4096)==plan and j.read(tx/'committed',4096)==plan and not any(os.path.lexists(x) for x in (layout.root/'.luna_manual_lifecycle_qa.json',tx/'prepared',tx/'rolledback')),'historical identity terminal')
 if before_start:
  m=migration(layout,c);require(m.snapshot(layout.root)==a['snapshot'] and j.sha(m.receipt(a))==pin['receipt'] and m.exact(layout.root,m.ent.ARCHIVO,m.receipt(a)),'before-start identity state')
 return True
