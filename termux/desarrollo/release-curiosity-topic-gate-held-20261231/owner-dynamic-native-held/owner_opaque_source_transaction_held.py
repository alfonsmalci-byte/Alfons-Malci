"""HELD synthetic-only known source exchange plus opaque directory custody.
Original unreviewed content never opened; same-inode rollback, gate stays closed.
No product service, credentials, signing, production authorization or install.
"""
import os,hmac,json,stat
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as c
import owner_opaque_custody_held as v
import owner_opaque_managed_stage_held as st
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
SCHEMA='LUNA-OPAQUE-KNOWN-SOURCE-HELD-V1'
MARK='.luna_opaque_source_HELD_QA.json'
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def auth(key,raw):return hmac.digest(key,b'LUNA-OPAQUE-KNOWN-SOURCE-HELD-V1\0'+raw,'sha256')
def txdir(layout):return layout.home/'.luna-release'/'opaque-source-held'
def source_entry(path,n):
 if not os.path.lexists(path/n):return None
 with g.directory(path) as fd:raw,mode,info=g.read_at(fd,n,g.MAX_FILE)
 return {'sha':g.sha(raw),'meta':v.meta(info,relocated=True)}
def unchanged_entry(path,n,h,meta):
 with g.directory(path) as fd:raw,mode,info=g.read_at(fd,n,g.MAX_FILE)
 require(g.sha(raw)==h and v.meta(info)==meta,'unchanged known source')
def stage_authority(layout,key,expected):
 stage,p,t=st.paths(layout);raw=j.read(p,g.MAX_MANIFEST);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,st.auth(key,raw)) and j.sha(raw)==expected,'known stage authority')
 r=json.loads(raw,object_pairs_hook=g.unique_pairs);require(j.canon(r)==raw and r['stage']==wx.d_id(stage) and g.top_hashes(stage,allowed=r['managed_new'])==r['managed_new'],'known stage bytes');return r

def prepare(layout,gate,fd,token,key,keypin,*,publish_marker=True):
 custody,states=v.load(layout,gate,fd,token,key,keypin);stage=st.load(layout,gate,fd,token,key,keypin);x=txdir(layout)
 require(not os.path.lexists(x) and not os.path.lexists(layout.root/MARK) and all(y in ('live','absent') for y in states.values()),'source transaction already present')
 src=layout.root;source_stage=st.paths(layout)[0];wx.mk(x);slots=x/'slots';wx.mk(slots);seal=x/'known-active';wx.mk(seal)
 old,new=stage['managed_old'],stage['managed_new'];oldmeta=custody['live']['metadata'];changed=sorted(n for n in old if old[n]!=new[n]);added=sorted(set(new)-set(old));expected=[];working={}
 with g.directory(source_stage) as sf,g.directory(slots) as wf,g.directory(seal) as nf:
  for n,h in sorted(new.items()):
   raw,_,_=g.read_at(sf,n,g.MAX_FILE);require(g.sha(raw)==h,'known candidate source')
   mode=stat.S_IMODE(oldmeta[n][4]) if n in old else 0o600
   if n in changed or n in added:g.write_private_new(wf,n,raw,mode)
   g.write_private_new(nf,n,raw,mode)
  manifest=g.json_bytes({'version':'8.0.44','creado':'QA_KNOWN_ONLY_OPAQUE_CUSTODY','files':new});g.write_private_new(nf,'manifest.json',manifest,0o600)
 for n in changed+added:working[n]=source_entry(slots,n)
 newseal=g.tree_snapshot(seal,want_version='8.0.44',expected_hashes=new)
 doc={'schema':SCHEMA,'held':True,'layout':j.normal(layout.identities),'gate':v.scope(layout,gate,fd,token),'key':v.key_identity(layout,key,keypin),'tx':wx.d_id(x),'slots':wx.d_id(slots),'custody':j.sha(j.canon(custody)),'stage_pin':j.sha(j.canon(stage)),'old':old,'new':new,'changed':changed,'added':added,'working':working,'new_seal':newseal,'new_seal_inode':v.meta(seal.lstat(),relocated=True)}
 raw=j.canon(doc);require(len(raw)<=g.MAX_MANIFEST,'source journal bound');wx.put(x/'journal.json',raw,0o600);wx.put(x/'journal.tag',auth(key,raw),0o600)
 if publish_marker:
  publish_prepared_marker(layout,gate,fd,token,key,keypin)
 else:
  r,c,stageproof=prepared_without_marker(layout,gate,fd,token,key,keypin);require(j.sha(j.canon(r))==j.sha(raw),'premarker source plan')
 return j.sha(raw)

def prepared_without_marker(layout,gate,fd,token,key,keypin):
 # Private slots and journals exist, but no live source pending marker or
 # exchange is admitted until a dynamically authenticated queue proof.
 gateid=v.scope(layout,gate,fd,token);r,c,st=authority_readonly(layout,gateid,key,keypin,released=True)
 q,z,states,old_seals,new_seal=inspect_state(layout,r,c,st)
 require(q==r and z==c and all(x=='old' for x in states.values()) and all(x in ('live','absent') for x in old_seals.values()) and new_seal=='stage','private source plan not old before marker')
 return r,c,st

def publish_prepared_marker(layout,gate,fd,token,key,keypin):
 r,c,st=prepared_without_marker(layout,gate,fd,token,key,keypin)
 with g.directory(layout.root) as rfd:
  g.write_private_new(rfd,MARK,j.canon({'held':True,'journal':j.sha(j.canon(r))}),0o600)
 q,z,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin)
 require(q==r and z==c and all(x=='old' for x in states.values()) and all(x in ('live','absent') for x in old_seals.values()) and new_seal=='stage','published source marker mismatch')
 return True

def authority_readonly(layout,gateid,key,keypin,*,released=False):
 v.synthetic_scope(layout);x=txdir(layout);raw=j.read(x/'journal.json',g.MAX_MANIFEST);tag=j.read(x/'journal.tag',32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'known source HMAC');r=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(r)==raw and set(r)=={'schema','held','layout','gate','key','tx','slots','custody','stage_pin','old','new','changed','added','working','new_seal','new_seal_inode'} and r['schema']==SCHEMA and r['held'] is True and r['layout']==j.normal(layout.identities) and r['gate']==gateid and r['key']==v.key_identity(layout,key,keypin) and r['tx']==wx.d_id(x) and r['slots']==wx.d_id(x/'slots'),'known source journal scope')
 if released:require(not os.path.lexists(layout.root/MARK),'source transition still pending')
 else:require(j.read(layout.root/MARK,256)==j.canon({'held':True,'journal':j.sha(raw)}),'source admission marker')
 custody=v.authority_readonly(layout,gateid,key,keypin);stage=stage_authority(layout,key,r['stage_pin'])
 require(r['custody']==j.sha(j.canon(custody)) and stage['custody']==r['custody'] and r['old']==stage['managed_old'] and r['new']==stage['managed_new'],'source/custody/stage closure')
 require(r['changed']==sorted(n for n,h in r['old'].items() if h!=r['new'][n]) and r['added']==sorted(set(r['new'])-set(r['old'])) and set(r['working'])==set(r['changed'])|set(r['added']),'source change scope')
 require(j.read(x/'journal.json',g.MAX_MANIFEST)==raw and j.read(x/'journal.tag',32)==tag,'source journal changed');return r,custody,stage

def read_doc(layout,gate,fd,token,key,keypin):return authority_readonly(layout,v.scope(layout,gate,fd,token),key,keypin)

def classify_member(root,slots,n,r,custody):
 live=source_entry(root,n);slot=source_entry(slots,n);candidate=r['working'][n]
 if n in r['old']:
  original={'sha':r['old'][n],'meta':custody['live']['metadata'][n][:-1]}
  if live==original and slot==candidate:return 'old'
  if live==candidate and slot==original:return 'new'
 else:
  if live is None and slot==candidate:return 'old'
  if live==candidate and slot is None:return 'new'
 raise Held('known source slot ambiguous')

def seals(layout,r,custody):
 root=layout.root;vault=v.vault(layout);x=txdir(layout);old_states={};new_paths=[]
 for n,expected in custody['seals'].items():
  live=root/n;arch=vault/n
  if expected is None:
   require(not os.path.lexists(live) and not os.path.lexists(arch),'unexpected original seal');old_states[n]='absent';continue
  if os.path.lexists(arch):
   require(v.tree(arch,expected['known'],custody['old_map'],custody['new_map'],previous=n!=g.SEALS[0],want_version=expected['version'])==expected,'opaque archive metadata changed');old_states[n]='vault'
  else:
   require(os.path.lexists(live) and v.tree(live,expected['known'],custody['old_map'],custody['new_map'],previous=n!=g.SEALS[0],want_version=expected['version'])==expected,'original seal missing or changed');old_states[n]='live'
  if n==g.SEALS[0] and old_states[n]=='vault' and os.path.lexists(live):new_paths.append(live)
  if n!=g.SEALS[0] and old_states[n]=='vault':require(not os.path.lexists(live),'ambiguous previous seal')
 if os.path.lexists(x/'known-active'):new_paths.append(x/'known-active')
 require(len(new_paths)==1 and v.meta(new_paths[0].lstat(),relocated=True)==r['new_seal_inode'],'new known seal endpoint')
 g.same_tree(new_paths[0],r['new_seal']);return old_states,'live' if new_paths[0].parent==root else 'stage'

def inspect_state(layout,r,custody,stage):
 root=layout.root;x=txdir(layout);slots=x/'slots';states={}
 opaque=set(custody['live']['opaque']);known_extra=set(stage['preserved_known']);unchanged=set(r['old'])-set(r['changed']);all_known=set(r['new'])|known_extra
 with g.directory(root) as rfd:
  names=os.listdir(rfd);require(len(names)<=2048 and not any(n.endswith(('.pyc','.pyo','.so','.pyd','.dylib','.dll')) for n in names),'root scope')
  execs={n for n in names if n.endswith(('.py','.sh'))};require(execs<=all_known|opaque and opaque<=execs,'opaque executable inventory changed')
  shadow=set(__import__('sys').stdlib_module_names)|{'sitecustomize','usercustomize','conftest'}|{Path(n).stem for n in all_known|opaque if n.endswith('.py')}
  for n in names:
   if n in shadow:
    q=os.stat(n,dir_fd=rfd,follow_symlinks=False);require(not(stat.S_ISDIR(q.st_mode) or stat.S_ISLNK(q.st_mode)),'shadow path')
  for n in opaque:
   q=os.stat(n,dir_fd=rfd,follow_symlinks=False);v.regular(q);require(v.meta(q)==custody['live']['metadata'][n],'opaque metadata changed')
 for n in unchanged|known_extra:unchanged_entry(root,n,custody['live']['known'][n],custody['live']['metadata'][n])
 for n in r['changed']+r['added']:states[n]=classify_member(root,slots,n,r,custody)
 wanted=set(r['old'])|known_extra|opaque|{n for n in r['added'] if states[n]=='new'}
 require(execs==wanted,'known root executable inventory')
 require(set(os.listdir(slots))==set(r['changed'])|{n for n in r['added'] if states[n]=='old'},'known slot inventory')
 old_seals,new_seal=seals(layout,r,custody)
 if any(s=='new' for s in states.values()):require(all(s in ('vault','absent') for s in old_seals.values()),'source changed before old seal custody')
 if new_seal=='live':require(all(s=='new' for s in states.values()),'new seal before complete managed source')
 return r,custody,states,old_seals,new_seal

def inspect(layout,gate,fd,token,key,keypin):return inspect_state(layout,*read_doc(layout,gate,fd,token,key,keypin))

def move(src,dst,name):
 with g.directory(src) as sf,g.directory(dst) as df:g.move_noreplace(sf,name,df,name)

def apply(layout,gate,fd,token,key,keypin,checkpoint=lambda _:None):
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);root=layout.root;x=txdir(layout);slots=x/'slots';vault=v.vault(layout)
 for n in g.SEALS:
  if old_seals[n]=='live':move(root,vault,n);checkpoint('opaque_seal_archived:'+n)
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin)
 for n in r['changed']+r['added']:
  if classify_member(root,slots,n,r,custody)=='new':continue
  if n in r['changed']:
   with g.directory(root) as rf,g.directory(slots) as sf:c.exchange(rf,n,sf,n)
  else:move(slots,root,n)
  require(classify_member(root,slots,n,r,custody)=='new','known source exchange failed');checkpoint('known_source_new:'+n)
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);require(all(x=='new' for x in states.values()),'known source not complete')
 if new_seal=='stage':
  with g.directory(x) as sf,g.directory(root) as rf:g.move_noreplace(sf,'known-active',rf,g.SEALS[0]);checkpoint('known_active_seal_published')
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);require(all(x=='new' for x in states.values()) and all(x in ('vault','absent') for x in old_seals.values()) and new_seal=='live','known source phase');return True

def rollback(layout,gate,fd,token,key,keypin,checkpoint=lambda _:None):
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);root=layout.root;x=txdir(layout);slots=x/'slots';vault=v.vault(layout)
 if new_seal=='live':
  with g.directory(root) as rf,g.directory(x) as sf:g.move_noreplace(rf,g.SEALS[0],sf,'known-active');checkpoint('known_active_retracted')
 for n in reversed(r['changed']+r['added']):
  if classify_member(root,slots,n,r,custody)=='old':continue
  if n in r['changed']:
   with g.directory(root) as rf,g.directory(slots) as sf:c.exchange(rf,n,sf,n)
  else:move(root,slots,n)
  require(classify_member(root,slots,n,r,custody)=='old','known source rollback failed');checkpoint('known_source_old:'+n)
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);require(all(x=='old' for x in states.values()) and new_seal=='stage','known rollback incomplete')
 for n in reversed(g.SEALS):
  if old_seals[n]=='vault':move(vault,root,n);checkpoint('opaque_seal_restored:'+n)
 r,custody,states,old_seals,new_seal=inspect(layout,gate,fd,token,key,keypin);require(all(x=='old' for x in states.values()) and all(x in ('live','absent') for x in old_seals.values()) and new_seal=='stage','known rollback phase');return True
