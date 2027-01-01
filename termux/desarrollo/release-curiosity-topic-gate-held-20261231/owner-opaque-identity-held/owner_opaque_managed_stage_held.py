"""HELD known-source stage while opaque live/seal entries stay unread/inert."""
import os,hmac,json,stat
from pathlib import Path
import adaptive_managed_stage_qa as a
import adaptive_lifecycle_seal_qa as g
import owner_opaque_custody_held as v
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
SCHEMA='LUNA-OPAQUE-KNOWN-STAGE-HELD-V1'
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def auth(key,raw):return hmac.digest(key,b'LUNA-OPAQUE-KNOWN-STAGE-HELD-V1\0'+raw,'sha256')
def paths(layout):r=layout.home/'.luna-release';return r/'known-stage',r/'known-stage.json',r/'known-stage.tag'
def make(layout,gate,fd,token,key,keypin,raw_maps,raw_delta):
 doc,_=v.load(layout,gate,fd,token,key,keypin);old,new,base,delta=a.maps_and_delta(raw_maps,raw_delta)
 require(old==doc['old_map'] and new==doc['new_map'],'known stage payload map')
 stage,p,t=paths(layout);require(not any(os.path.lexists(x) for x in (stage,p,t)),'known stage exists')
 known=doc['live']['known'];opaque={n:doc['live']['metadata'][n] for n in doc['live']['opaque']};actual={};canonical={}
 with g.directory(layout.root) as rfd:
  for n,expected in old.items():
   raw,mode,ident=g.read_at(rfd,n,g.MAX_FILE);require(g.sha(raw)==known[n] and v.meta(ident)==doc['live']['metadata'][n],'known live source changed')
   actual[n]=raw;canonical[n]=raw if g.sha(raw)==expected else a.exact_lf(raw,expected)
 staged=a.apply_delta_canonical(canonical,old,new,base,delta)
 for n in old:
  if n not in delta:staged[n]=actual[n]
 for n,b in staged.items():
  if n in delta:require(g.sha(b)==new[n],'known changed source digest')
  compile(b,n,'exec')
 target={n:g.sha(b) for n,b in staged.items()};require(set(target)==set(new) and not set(target)&set(opaque),'opaque collision')
 wx.mk(stage)
 with g.directory(stage) as sfd:
  for n,b in sorted(staged.items()):g.write_private_new(sfd,n,b,0o600)
  os.fsync(sfd)
 require(g.top_hashes(stage,allowed=target)==target,'known stage bytes')
 vdoc,_=v.load(layout,gate,fd,token,key,keypin);require(vdoc==doc,'custody changed during known stage')
 receipt={'schema':SCHEMA,'held':True,'custody':j.sha(j.canon(doc)),'stage':wx.d_id(stage),'source':wx.SOURCE,'actual':j.sha(g.json_bytes(target)),'managed_old':{n:known[n] for n in old},'managed_new':target,'preserved_known':{n:known[n] for n in known if n not in old},'opaque_metadata_pin':j.sha(g.json_bytes(opaque))}
 raw=j.canon(receipt);wx.put(p,raw,0o600);wx.put(t,auth(key,raw),0o600);load(layout,gate,fd,token,key,keypin);return receipt

def load(layout,gate,fd,token,key,keypin):
 doc,_=v.load(layout,gate,fd,token,key,keypin);stage,p,t=paths(layout);raw=j.read(p,g.MAX_MANIFEST);tag=j.read(t,32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'known stage HMAC')
 r=json.loads(raw,object_pairs_hook=g.unique_pairs);require(j.canon(r)==raw and set(r)=={'schema','held','custody','stage','source','actual','managed_old','managed_new','preserved_known','opaque_metadata_pin'} and r['schema']==SCHEMA and r['held'] is True and r['custody']==j.sha(j.canon(doc)) and r['stage']==wx.d_id(stage) and r['source']==wx.SOURCE,'known stage authority')
 old,new=doc['old_map'],doc['new_map'];known=doc['live']['known'];require(r['managed_old']=={n:known[n] for n in old} and r['preserved_known']=={n:known[n] for n in known if n not in old},'known stage record')
 opaque={n:doc['live']['metadata'][n] for n in doc['live']['opaque']};require(r['opaque_metadata_pin']==j.sha(g.json_bytes(opaque)),'opaque metadata pin')
 target=r['managed_new'];expect={n:(known[n] if n in old and new[n]==old[n] else h) for n,h in new.items()}
 # Canonical candidates whose authored delta changes no bytes are not
 # variants; exactly the reviewed known map may preserve existing LF.
 require(target==expect and r['actual']==j.sha(g.json_bytes(target)) and g.top_hashes(stage,allowed=target)==target,'known stage map')
 require(j.read(p,g.MAX_MANIFEST)==raw and j.read(t,32)==tag,'known stage changed');return r
