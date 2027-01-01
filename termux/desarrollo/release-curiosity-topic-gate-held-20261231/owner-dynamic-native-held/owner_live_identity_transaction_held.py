"""Dynamic, private delivery-receipt transaction over exact opaque source phase.

HELD: reuses fixture-gated source transaction and its no-replace operations.
No physical authority, no CLI, no data transmission or service startup.
"""
import os,json,hmac
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
import owner_opaque_identity_held as legacy
import owner_opaque_source_transaction_held as src
import owner_opaque_process_scope_held as procs
import owner_live_identity_held as live
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
def paths(layout):
 p=layout.home/'.luna-release'/'identity-live-held'
 return p,p/'anchor.json',p/'anchor.tag',p/'receipt.json'
def binding(r,c,releasepin):
 require(r['custody']==j.sha(j.canon(c)),'private identity custody binding')
 return live.bindings({'source':j.sha(j.canon(r)),'custody':r['custody'],'stage':r['stage_pin'],'release':releasepin})
def stage(layout):return layout.home/'.luna-release'/'authority-stage'
def guard_for(args,phase,r,c,extra=None):
 def guard():
  require(legacy.source_phase(args,phase)==(r,c),'dynamic private source phase changed')
  require(procs.quiet(args[0].root,c['live']['opaque']),'unadmitted opaque consumer')
  if extra is not None:require(extra() is True,'actual old supervisors not drained')
  return True
 return guard
def plan(prepared,source):
 return j.canon({'schema':4,'mode':'dynamic-owner-held','anchor_sha':j.sha(prepared.anchor),'receipt_sha':j.sha(prepared.receipt),'source':source})
def pins(prepared,wire):
 return {'anchor':j.sha(prepared.anchor),'plan':j.sha(wire),'receipt':j.sha(prepared.receipt)}
def read_bundle(layout,key,r,c,releasepin):
 p,a,t,rr=paths(layout);require(wx.d_id(p),'private dynamic identity directory')
 prepared=live.Prepared(j.read(a,16384),j.read(t,32),j.read(rr,32768))
 require(len(prepared.tag)==32 and hmac.compare_digest(prepared.tag,live.mac(key,prepared.anchor)),'dynamic identity HMAC')
 anchor=json.loads(prepared.anchor,object_pairs_hook=g.unique_pairs)
 b=binding(r,c,releasepin)
 require(j.canon(anchor)==prepared.anchor and set(anchor)=={'schema','held','bindings','snapshot','env_meta','bot','cursor','empty','closed','receipt_sha'} and anchor['schema']==live.SCHEMA and anchor['held'] is True and anchor['empty'] is True and anchor['closed'] is True and anchor['bindings']==b and anchor['receipt_sha']==j.sha(prepared.receipt),'dynamic identity binding')
 require(type(anchor['bot']) is int and 0<anchor['bot']<=live.MAX_ID and type(anchor['cursor']) is int and 0<=anchor['cursor']<=live.MAX_ID+1 and anchor['snapshot']['cursor']==anchor['cursor'],'dynamic identity numeric boundary')
 wire=plan(prepared,b['source'])
 require(j.read(a,16384)==prepared.anchor and j.read(t,32)==prepared.tag and j.read(rr,32768)==prepared.receipt,'dynamic authority changed')
 return prepared,wire
def observe_before_marker(*args,releasepin,consent,transport_factory,old_drained):
 layout,gate,fd,token,key,keypin=args;r,c,st=src.prepared_without_marker(*args)
 def guard():
  require(src.prepared_without_marker(*args)==(r,c,st),'private premarker source plan changed')
  require(procs.quiet(layout.root,c['live']['opaque']) and old_drained() is True,'actual old supervisors not drained')
  return True
 prepared=live.prepare(layout.root,stage(layout),key,binding(r,c,releasepin),guard,consent,transport_factory)
 require(live.validate(prepared,layout.root,stage(layout),key,binding(r,c,releasepin),guard),'premarker dynamic state changed')
 return prepared

def prepare_local(*args,releasepin,consent,transport_factory,old_drained):
 """Called only after exact source journal is durable but still OLD."""
 layout,gate,fd,token,key,keypin=args;r,c=legacy.source_phase(args,'old')
 guard=guard_for(args,'old',r,c,old_drained)
 prepared=live.prepare(layout.root,stage(layout),key,binding(r,c,releasepin),guard,consent,transport_factory)
 return create(*args,releasepin=releasepin,prepared=prepared,old_drained=old_drained)
def create(*args,releasepin,prepared,old_drained):
 layout,gate,fd,token,key,keypin=args;r,c=legacy.source_phase(args,'old');guard=guard_for(args,'old',r,c,old_drained)
 require(live.validate(prepared,layout.root,stage(layout),key,binding(r,c,releasepin),guard),'prepared private identity changed')
 m=legacy.migration(layout,c);p,a,t,rr=paths(layout)
 require(not os.path.lexists(p),'dynamic identity observation already exists')
 m.absent(layout.root,m.TX);m.absent(layout.root,m.JOURNAL);m.absent(layout.root,m.ent.ARCHIVO)
 wx.mk(p);wx.put(a,prepared.anchor,0o600);wx.put(t,prepared.tag,0o600);wx.put(rr,prepared.receipt,0o600)
 got,wire=read_bundle(layout,key,r,c,releasepin);require(got==prepared,'dynamic prepared observation changed')
 tx=layout.root/m.TX
 with g.directory(layout.root) as rf:os.mkdir(m.TX,0o700,dir_fd=rf);os.fsync(rf)
 with g.directory(tx) as tf:g.write_private_new(tf,'plan',wire);g.write_private_new(tf,'prepared',prepared.receipt);g.write_private_new(tf,'pending-journal',wire)
 m.relocate(tx,'pending-journal',layout.root,m.JOURNAL,wire)
 _,_,read_receipt,read_wire=pending(args,'old',releasepin);require((read_receipt,read_wire)==(prepared.receipt,wire),'dynamic journal prepared')
 return pins(prepared,wire)
def verified_bundle(args,phase,releasepin):
 layout,gate,fd,token,key,keypin=args;r,c=legacy.source_phase(args,phase);m=legacy.migration(layout,c)
 prepared,wire=read_bundle(layout,key,r,c,releasepin)
 require(live.validate(prepared,layout.root,stage(layout),key,binding(r,c,releasepin),guard_for(args,phase,r,c)),'dynamic private snapshot changed')
 return m,prepared,wire
def pending(args,phase,releasepin):
 layout=args[0];m,prepared,wire=verified_bundle(args,phase,releasepin);tx=layout.root/m.TX
 require(m.exact(tx,'plan',wire) and m.exact(layout.root,m.JOURNAL,wire),'dynamic pending marker')
 m.absent(tx,'committed');m.absent(tx,'rolledback')
 return m,tx,prepared.receipt,wire
def apply(*args,releasepin,checkpoint=lambda _:None):
 layout=args[0];m,tx,receipt,wire=pending(args,'new',releasepin)
 if not m.exact(layout.root,m.ent.ARCHIVO,receipt):
  m.relocate(tx,'prepared',layout.root,m.ent.ARCHIVO,receipt);checkpoint('dynamic_identity_receipt_published')
 else:m.absent(tx,'prepared')
 pending(args,'new',releasepin);return True
def terminal(args,phase,releasepin,pin):
 layout=args[0];m,prepared,wire=verified_bundle(args,phase,releasepin);tx=layout.root/m.TX;target='committed' if phase=='new' else 'rolledback'
 require(pins(prepared,wire)==pin and m.exact(tx,'plan',wire) and m.exact(tx,target,wire),'dynamic terminal pin')
 m.absent(layout.root,m.JOURNAL)
 if phase=='new':
  require(m.exact(layout.root,m.ent.ARCHIVO,prepared.receipt),'dynamic delivered receipt');m.absent(tx,'prepared');m.absent(tx,'rolledback')
 else:
  m.absent(layout.root,m.ent.ARCHIVO);m.absent(tx,'committed')
  require(sum(m.exact(tx,n,prepared.receipt) for n in ('prepared','rolled-back-receipt'))==1,'dynamic rollback receipt archive')
 return True
def finish(*args,phase,releasepin,pin,checkpoint=lambda _:None):
 layout=args[0];m,prepared,wire=verified_bundle(args,phase,releasepin);tx=layout.root/m.TX
 if not os.path.lexists(layout.root/m.JOURNAL):return terminal(args,phase,releasepin,pin)
 pending(args,phase,releasepin);require(pins(prepared,wire)==pin,'dynamic terminal binding')
 if phase=='new':
  require(m.exact(layout.root,m.ent.ARCHIVO,prepared.receipt),'dynamic new receipt missing');m.absent(tx,'prepared');target='committed'
 else:
  if m.exact(layout.root,m.ent.ARCHIVO,prepared.receipt):
   m.relocate(layout.root,m.ent.ARCHIVO,tx,'rolled-back-receipt',prepared.receipt);checkpoint('dynamic_identity_receipt_archived')
  require(sum(m.exact(tx,n,prepared.receipt) for n in ('prepared','rolled-back-receipt'))==1,'dynamic rollback archive')
  m.absent(layout.root,m.ent.ARCHIVO);target='rolledback'
 pending(args,phase,releasepin);m.relocate(layout.root,m.JOURNAL,tx,target,wire);checkpoint('dynamic_identity_marker_committed')
 return terminal(args,phase,releasepin,pin)
def historical(layout,key,pin,r,c,releasepin,*,before_start=False,closed_guard=None):
 """Runtime cannot read or bind subsequently changing history/cursor/token."""
 prepared,wire=read_bundle(layout,key,r,c,releasepin);tx=layout.root/'.luna_identity_migration_HELD_QA'
 require(pins(prepared,wire)==pin and j.read(tx/'plan',4096)==wire and j.read(tx/'committed',4096)==wire and not any(os.path.lexists(x) for x in (layout.root/'.luna_manual_lifecycle_qa.json',tx/'prepared',tx/'rolledback')),'dynamic historical terminal')
 if before_start:
  require(closed_guard is not None and closed_guard() is True,'actual closed pre-start guard required')
  require(live.validate(prepared,layout.root,stage(layout),key,binding(r,c,releasepin),closed_guard),'dynamic pre-start private state')
  m=legacy.migration(layout,c);require(m.exact(layout.root,m.ent.ARCHIVO,prepared.receipt),'dynamic initial receipt')
 return True
