"""HELD dynamic identity outer joint authority; fixture-gated source and wrappers."""
import os,hmac,json
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
import owner_opaque_custody_held as v
import owner_opaque_source_transaction_held as src
import owner_live_identity_transaction_held as oi
import owner_opaque_process_scope_held as procs
SCHEMA='LUNA-OPAQUE-JOINT-DYNAMIC-HELD-V1'
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def paths(layout):r=layout.home/'.luna-release';return r/'opaque-joint.json',r/'opaque-joint.tag'
def mac(key,raw):return hmac.digest(key,b'LUNA-OPAQUE-JOINT-DYNAMIC-HELD-V1\0'+raw,'sha256')
def prepare(witness,stage,token,original,key,keypin,releasepin,*,consent,transport_factory):
 layout=witness.layout;gate=witness.gate_path;fd=witness.gate_fd;runsv=witness.runsv;python=witness.python
 require(witness.check_drained() is True,'actual old supervisors not drained');gateid=v.scope(layout,gate,fd,token);boot=j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin)
 p,t=paths(layout);require(not os.path.lexists(p) and not os.path.lexists(t),'pending opaque joint')
 c,_=v.load(layout,gate,fd,token,key,keypin);require(procs.quiet(layout.root,c['live']['opaque']),'opaque consumer present')
 args=(layout,gate,fd,token,key,keypin)
 if os.path.lexists(src.txdir(layout)):
  r,c,st=src.prepared_without_marker(*args);sourcepin=j.sha(j.canon(r))
 else:sourcepin=src.prepare(*args,publish_marker=False)
 # Network observation may be held/nonempty. Until it proves empty, the
 # source journal/slots are private only: no live marker, receipt or exchange.
 prepared=oi.observe_before_marker(*args,releasepin=releasepin,consent=consent,transport_factory=transport_factory,old_drained=witness.check_drained)
 require(src.publish_prepared_marker(*args),'dynamic source marker publication')
 identitypin=oi.create(*args,releasepin=releasepin,prepared=prepared,old_drained=witness.check_drained)
 r,c,st=src.read_doc(layout,gate,fd,token,key,keypin);require(sourcepin==j.sha(j.canon(r)) and j.sha(j.canon(st))==r['stage_pin'],'opaque source prepared')
 descriptor=j.sha(j.canon({'source':sourcepin,'identity':identitypin,'custody':r['custody'],'stage':r['stage_pin']}))
 wp=wx.prepare(witness,original,key,keypin,releasepin,descriptor)
 d={'schema':SCHEMA,'held':True,'release':releasepin,'source':sourcepin,'identity':identitypin,'custody':r['custody'],'stage':r['stage_pin'],'actual_source':st['actual'],'descriptor':descriptor,'wrapper':wp,'boot':boot,'layout':j.normal(layout.identities),'gate':gateid,'key':v.key_identity(layout,key,keypin)}
 raw=j.canon(d);wx.put(p,raw,0o600);wx.put(t,mac(key,raw),0o600)
 q,_,_=load(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin);require(q==d,'opaque joint prepared');return j.sha(raw)

def authority(layout,gateid,key,keypin,releasepin):
 v.synthetic_scope(layout);p,t=paths(layout);raw=j.read(p,65536);tag=j.read(t,32);require(len(tag)==32 and hmac.compare_digest(tag,mac(key,raw)),'opaque joint HMAC')
 d=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(d)==raw and set(d)=={'schema','held','release','source','identity','custody','stage','actual_source','descriptor','wrapper','boot','layout','gate','key'} and d['schema']==SCHEMA and d['held'] is True and d['release']==releasepin and d['layout']==j.normal(layout.identities) and d['gate']==gateid and d['key']==v.key_identity(layout,key,keypin),'opaque joint scope')
 require(d['descriptor']==j.sha(j.canon({'source':d['source'],'identity':d['identity'],'custody':d['custody'],'stage':d['stage']})),'opaque joint descriptor');return d

def load(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin):
 gateid=v.scope(layout,gate,fd,token);d=authority(layout,gateid,key,keypin,releasepin);r,c,st=src.read_doc(layout,gate,fd,token,key,keypin)
 require(j.sha(j.canon(r))==d['source'] and r['custody']==d['custody'] and r['stage_pin']==d['stage'] and st['actual']==d['actual_source'],'opaque source joint')
 require(procs.quiet(layout.root,c['live']['opaque']),'opaque consumer present')
 require(j.boot_proof(layout,runsv,gate,fd,original,key,keypin,releasepin)==d['boot'],'opaque boot proof')
 _,w,wraw=wx.journal(layout,gate,fd,original,key,keypin,releasepin,d['descriptor']);require(j.sha(wraw)==d['wrapper'],'opaque wrapper journal')
 _,_,states=wx.classify(layout,runsv,python,gate,fd,original,key,keypin,releasepin,d['descriptor'])
 return d,r,states

def apply(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin):
 args=(layout,runsv,python,gate,fd,token,original,key,keypin,releasepin);d,r,states=load(*args)
 require(src.apply(layout,gate,fd,token,key,keypin),'opaque source apply')
 wx.transition(layout,runsv,python,gate,fd,original,key,keypin,releasepin,d['descriptor'],'new')
 if os.path.lexists(layout.root/'.luna_manual_lifecycle_qa.json'):require(oi.apply(layout,gate,fd,token,key,keypin,releasepin=releasepin),'opaque identity apply')
 require(oi.finish(layout,gate,fd,token,key,keypin,phase='new',releasepin=releasepin,pin=d['identity']),'opaque identity commit')
 q,_,states=load(*args);require(q==d and set(states.values())=={'new'},'opaque joint new phase');return True
