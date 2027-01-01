"""Synthetic-only authenticated old queue closure, migration, and historical admission.
No Telegram credentials, no network, no production authority."""
import hashlib,hmac,json,os,sys,subprocess
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
OLD_MAP='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
NEW_MAP=wx.SOURCE
OLD_PIN='b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808'
NEW_PIN='3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d'
OLD_CHILD='ec25b5a9661b4c3dd09019c0aea6018d631e87a8b4a1652a66c4bf4100621385'
TX='.luna_identity_migration_HELD_QA';JOURNAL='.luna_manual_lifecycle_qa.json';RECEIPT='estado_entrega_telegram.json'
def require(ok,s):
 if not ok:raise j.Held(s)
def paths(layout):return tuple(layout.home/'.luna-release'/n for n in ('identity-anchor.json','identity-anchor.tag','old-closure-observed.json'))
def scope(layout):
 require(layout.home.parent.name.startswith('luna-runsv-bank-native-held.') and layout.root==layout.home/'luna' and layout.home!=Path('/data/data/com.termux/files/home'),'synthetic owner scope')
 require(j.read(layout.root/'.luna_synthetic_fixture_ONLY',64)==b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n','synthetic marker')
def map_pin(p):return j.sha(j.canon({n:v['sha256'] for n,v in g.top_snapshot(p).items()}))
def migration(layout,profile=None):
 scope(layout);stage=layout.home/('.luna-release/authority-stage' if profile is not None else '.luna-release/stage');require(map_pin(stage)==NEW_MAP,'private stage map')
 prior=sys.modules.get('identity_migration_held')
 if prior is not None:
  require(Path(prior.telegram.__file__).parent==stage,'identity cached source');return prior
 sys.path.insert(0,str(stage))
 try:import identity_migration_held as m
 finally:sys.path.remove(str(stage))
 require(Path(m.telegram.__file__).parent==stage and j.sha(Path(m.telegram.__file__).read_bytes())==NEW_PIN,'migration source')
 return m
def auth_key(key):return hmac.digest(key,b'LUNA-OWNER-IDENTITY-HELD-V1\0','sha256')
def observe_old(layout,python,here,env,gate,fd,witness,key,*,old_map=OLD_MAP):
 scope(layout);require(witness.check_drained() is True and map_pin(layout.root)==old_map,'old source or drain')
 wx.gate_identity(layout,gate,fd)
 child=here/'old_owner_normal.py';require(j.sha(j.read(child,65536))==OLD_CHILD,'old closure executable')
 name=layout.root/'old-closure-receipt.json';require(not os.path.lexists(name),'stale old closure')
 r=subprocess.run([str(python),'-I','-S','-B',str(child),str(layout.root),'normal'],cwd=layout.root,env=env,capture_output=True,timeout=60)
 require(r.returncode==0 and b'OWNER_LAYOUT_OLD112_ACTUAL_NORMAL_ENTRY_CALC87_EMPTY_CURSOR501_HEALTH_SILENT_FAILURE_NOTICE_JOINED_PASS' in r.stdout,'old queue child failed '+str(r.returncode)+repr(r.stderr[-1000:]))
 require(witness.check_drained() is True and map_pin(layout.root)==old_map,'old queue reap or source')
 raw=j.read(name,4096);d=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(set(d)=={'cursor','empty','closed','owner_sha256','history_sha256','cursor_sha256','bot'} and d['empty'] is True and d['closed'] is True and d['bot']==42 and d['cursor']==501,'old queue closure')
 for n,k,lim in (('.telegram_owner','owner_sha256',32),('memoria_telegram_offset.json','cursor_sha256',32),('memoria_telegram.json','history_sha256',65536)):
  require(j.sha(j.read(layout.root/n,lim))==d[k],'old closure state')
 p,t,o=paths(layout);require(not any(os.path.lexists(x) for x in (p,t,o)),'anchor already exists')
 # Authenticated receipt created only after the actual pinned child exited.
 payload=j.canon({'closure':d,'child':OLD_CHILD,'root':j.normal(layout.identities),'old_map':old_map})
 wx.put(o,payload+hmac.digest(auth_key(key),b'observation\0'+payload,'sha256'),0o600)
 print('OWNER_IDENTITY_ACTUAL_OLD_QUEUE_CHILD_REAPED_AND_BOUND_PASS',flush=True)
def create(layout,key,verify,profile=None):
 m=migration(layout,profile);verify();p,t,o=paths(layout)
 obs=j.read(o,32768);raw,tag=obs[:-32],obs[-32:]
 require(hmac.compare_digest(tag,hmac.digest(auth_key(key),b'observation\0'+raw,'sha256')),'observation HMAC')
 d=json.loads(raw,object_pairs_hook=g.unique_pairs);require(j.canon(d)==raw and d['child']==OLD_CHILD and d['old_map']==(j.sha(g.json_bytes({**profile['managed_old'],**profile['preserved_top']})) if profile is not None else OLD_MAP) and d['root']==j.normal(layout.identities),'observation closure')
 snap=m.snapshot(layout.root);c=d['closure'];f=snap['files']
 require(snap['cursor']==c['cursor'] and f[m.OWNER]==c['owner_sha256'] and f[m.HISTORY]==c['history_sha256'] and f[m.CURSOR]==c['cursor_sha256'] and c['closed'] is True and c['empty'] is True,'closure snapshot changed')
 a={'schema':1,'snapshot':snap,'bot':c['bot'],'closed':True,'empty_cursor':c['cursor'],'old_pin':OLD_PIN,'new_pin':NEW_PIN,'new_map_pin':NEW_MAP,'old_map_pin':OLD_MAP,'code_mode':'composed'}
 if profile is not None:
  ppin=j.ap.pin(profile);require(j.load_profile(layout,ppin)==profile,'persisted adaptation profile');a.update(schema=2,code_mode='adapted',adaptation_pin=ppin)
 raw=m.canon(a);tag=hmac.digest(auth_key(key),raw,'sha256');wx.put(p,raw,0o600);wx.put(t,tag,0o600)
 m.begin(layout.root,raw,tag,auth_key(key),verify,profile=profile);return pending(layout,key,verify)
def anchor(layout,key):
 scope(layout);p,t,o=paths(layout);raw=j.read(p,10000);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,hmac.digest(auth_key(key),raw,'sha256')),'identity HMAC')
 a=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(a)==raw and a['schema'] in (1,2) and a['closed'] is True and a['code_mode']==('composed' if a['schema']==1 else 'adapted') and a['old_map_pin']==OLD_MAP and a['new_map_pin']==NEW_MAP and a['snapshot']['cursor']==a['empty_cursor'] and a['bot']==42,'anchor schema')
 profile_for(layout,a)
 return raw,tag,a
def profile_for(layout,a):
 return j.load_profile(layout,a.get('adaptation_pin') if a['schema']==2 else None)
def pending(layout,key,verify,apply=False):
 raw,tag,a=anchor(layout,key);profile=profile_for(layout,a);m=migration(layout,profile)
 tx,receipt,plan=m.pending(layout.root,raw,tag,auth_key(key),verify,profile=profile)
 if apply:m.apply(layout.root,raw,tag,auth_key(key),verify,profile=profile)
 return {'anchor':j.sha(raw),'plan':j.sha(plan),'receipt':j.sha(receipt)}
def historical(layout,key,pin):
 raw,tag,a=anchor(layout,key);root=layout.root;tx=root/TX
 require(set(pin)=={'anchor','plan','receipt'} and j.sha(raw)==pin['anchor'] and not os.path.lexists(root/JOURNAL) and not os.path.lexists(tx/'rolledback') and not os.path.lexists(tx/'prepared'),'identity commit marker')
 plan=j.read(tx/'plan',4096);z=json.loads(plan,object_pairs_hook=g.unique_pairs)
 require(j.canon(z)==plan and set(z)=={'schema','anchor_sha','receipt_sha'} and z['schema']==1 and z['anchor_sha']==pin['anchor'] and z['receipt_sha']==pin['receipt'] and j.sha(plan)==pin['plan'] and j.read(tx/'committed',4096)==plan,'identity committed receipt')
 # Historical proof is immutable; mutable Telegram cursor, history, and
 # receipt are checked by the actual product, not frozen by this launcher.
 return z
def finish(layout,key,pin,verify):
 raw,tag,a=anchor(layout,key);profile=profile_for(layout,a);m=migration(layout,profile);require(j.sha(raw)==pin['anchor'],'identity anchor pin')
 if os.path.lexists(layout.root/JOURNAL):
  require(pending(layout,key,verify)==pin,'identity pending binding')
  require(m.finish(layout.root,raw,tag,auth_key(key),verify,'commit',profile=profile)=='committed','identity finish')
 z=historical(layout,key,pin);require(m.snapshot(layout.root)==a['snapshot'] and j.sha(j.read(layout.root/RECEIPT,65536))==z['receipt_sha'],'before-start identity state')
 verify();return True

def rolled_back(layout,key,pin):
 raw,tag,a=anchor(layout,key);root=layout.root;tx=root/TX
 require(set(pin)=={'anchor','plan','receipt'} and j.sha(raw)==pin['anchor'] and not any(os.path.lexists(p) for p in (root/JOURNAL,root/RECEIPT,tx/'committed')),'identity rollback marker')
 plan=j.read(tx/'plan',4096);z=json.loads(plan,object_pairs_hook=g.unique_pairs)
 require(j.canon(z)==plan and set(z)=={'schema','anchor_sha','receipt_sha'} and z['schema']==1 and z['anchor_sha']==pin['anchor'] and z['receipt_sha']==pin['receipt'] and j.sha(plan)==pin['plan'] and j.read(tx/'rolledback',4096)==plan,'identity rolledback receipt')
 copies=[p for p in (tx/'rolled-back-receipt',tx/'prepared') if os.path.lexists(p)]
 require(len(copies)==1 and j.sha(j.read(copies[0],65536))==pin['receipt'],'identity rollback archive')
 return z

def rollback_finish(layout,key,pin,verify,checkpoint=lambda _:None):
 # Caller authenticates a durable joint rollback intent and exact old phase;
 # never infer rollback from a missing code journal. Both gates stay CLOSED.
 raw,tag,a=anchor(layout,key);profile=profile_for(layout,a);m=migration(layout,profile);require(j.sha(raw)==pin['anchor'],'rollback identity anchor')
 if os.path.lexists(layout.root/JOURNAL):
  require(pending(layout,key,verify)==pin,'rollback pending identity')
  require(m.finish(layout.root,raw,tag,auth_key(key),verify,'rollback',checkpoint,profile=profile)=='rolledback','identity rollback finish')
 z=rolled_back(layout,key,pin);require(m.snapshot(layout.root)==a['snapshot'] and map_pin(layout.root)==(j.sha(g.json_bytes({**profile['managed_old'],**profile['preserved_top']})) if profile is not None else OLD_MAP),'pre-start old identity state')
 verify();return True
