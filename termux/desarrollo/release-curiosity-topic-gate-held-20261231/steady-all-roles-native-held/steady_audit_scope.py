"""HELD QA only: authenticate durable transition scope on inherited shared OFD."""
import os,stat,sys,hmac,json
from pathlib import Path
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def verify(sm,shared,g,mp,code,ap,root,base,bundle,policyfile,pin,receiptpin,key,keypin,gatefd,rolefd,parent):
 require(type(key) is bytes and len(key)==32 and sm.sha(key)==keypin,'independent fixture key')
 require(type(parent) is int and parent>0 and parent in (os.getpid(),os.getppid()),'current maintenance owner')
 require(Path.home()==root and not (root/'.env').exists(),'fixture HOME')
 helpers=Path(sm.__file__).parent.resolve()
 scope=sm.scopes(root,base,bundle,helpers)
 require(policyfile==root/code.TXN/code.POLICY,'policy path')
 raw=sm.snapshot(base/'steady.json',g.MAX_MANIFEST);tag=sm.snapshot(base/'steady.tag',32)
 require(sm.sha(raw)==receiptpin and hmac.compare_digest(tag,hmac.digest(key,b'LUNA-STABLE-HELD-V4\0'+raw,'sha256')),'steady receipt HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(g.json_bytes(doc)==raw and doc['schema']==sm.SCHEMA and doc['held'] is True and doc['directory']==scope and doc['policy']==pin,'steady scope')
 reap=sm.snapshot(bundle/'parent-reap.json',g.MAX_MANIFEST);rt=sm.snapshot(bundle/'parent-reap.tag',32)
 require(sm.sha(reap)==doc['reap_proof'] and hmac.compare_digest(rt,hmac.digest(key,reap,'sha256')),'historic reap')
 start=sm.snapshot(bundle/'key-start.json',g.MAX_MANIFEST);st=sm.snapshot(bundle/'key-start.tag',32)
 require(sm.sha(start)==doc['key_home']['start'] and hmac.compare_digest(st,hmac.digest(key,start,'sha256')),'historic key start')
 starting=json.loads(start,object_pairs_hook=g.unique_pairs);keyhome=Path(doc['key_home']['path'])
 require(g.json_bytes(starting)==start and starting['request']['home']==str(keyhome) and starting['request']['root']==str(root),'key home authenticated')
 def held():
  require(shared.verify_shared(gatefd,base/'admission',doc['gate'],parent),'shared transition gate')
  p=base/'steady-maintenance-role';st=os.fstat(rolefd)
  require(sm.file_id(p)==sm.identity(st)==doc['maintenance_role'],'maintenance role identity')
  shared.lock_receipt(rolefd,st,parent,'WRITE')
 held()
 require(sm.stable(root,base,bundle,helpers,g,mp,code,ap,doc['profile'],pin,doc['plan'],doc['wrapper'],sm.sha(reap),keyhome,sm.sha(start))==doc,'steady closure')
 held()
 return doc
