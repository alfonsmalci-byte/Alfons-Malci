"""Owner-local read-only classifier for opaque source/seal custody (HELD).

Admits only public catalog paths whose manifest claims match known hashes,
then verifies their actual bytes. Other paths: metadata only, never opened.
No private state, credentials, mutation, service operation or CLI.
"""
import os
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_actual_descriptor_qa as d
import owner_opaque_custody_held as v
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
def check(guard):require(guard() is True,'owner-local inventory scope')
def manifest(path,*,optional=False):
 path=Path(path)
 if not os.path.lexists(path):
  require(optional,'active seal missing');return None
 with g.directory(path) as fd:
  raw,mode,st=g.read_at(fd,'manifest.json',g.MAX_MANIFEST)
  m=g.parse_manifest(raw)
  return m,g.sha(raw),v.meta(st)
def capture(root,old,new,guard):
 """The guard is from the future authenticated owner-local caller. Read-only
 classifier can also run on an isolated synthetic root in a laboratory.
 """
 root=Path(root);require(root.is_absolute() and root.resolve(strict=True)==root,'owner root identity');check(guard)
 active=manifest(root/g.SEALS[0]);prev=manifest(root/g.SEALS[1],optional=True)
 m,h,meta=active;require(m['version']=='8.0.43' and set(old)<=set(m['files']),'legacy manifest provenance')
 claims=m['files'];known={}
 # Reject a changed managed name before opening its bytes. Manifest is only
 # a filter; actual live and copied bytes must still match public catalog.
 for n,want in old.items():
  digest=claims[n]
  require(d.safe_legacy_relative(n,digest,old,new),'managed public provenance unavailable')
  known[n]=digest
 with g.directory(root) as fd:
  names=set(os.listdir(fd));require(len(names)<=2048,'root inventory bound')
 for n in sorted(set(d.EXTRAS)&set(claims)&names):
  digest=claims[n]
  if digest in d.EXTRAS[n]:known[n]=digest
 known_prev={}
 if prev is not None:
  pm,ph,ps=prev;require(pm['version'] in ('8.0.42','8.0.43'),'previous seal version')
  for n,digest in pm['files'].items():
   if d.safe_legacy_relative(n,digest,old,new,previous=True):known_prev[n]=digest
 live=v.top(root,known,old,new)
 active_tree=v.tree(root/g.SEALS[0],known,old,new,want_version='8.0.43')
 previous_tree=v.tree(root/g.SEALS[1],known_prev,old,new,previous=True,want_version=None if prev is None else prev[0]['version'])
 require(active_tree is not None and active_tree['manifest']=={'sha':h,'metadata':meta},'active manifest changed')
 require(all(active_tree['files'][n][4]==live['metadata'][n][4] and active_tree['files'][n][6]==live['metadata'][n][6] for n in known),'known live/seal metadata differs')
 if prev is None:require(previous_tree is None,'previous seal appeared')
 else:require(previous_tree is not None and previous_tree['manifest']=={'sha':ph,'metadata':ps},'previous manifest changed')
 check(guard)
 require(v.top(root,known,old,new)==live and v.tree(root/g.SEALS[0],known,old,new,want_version='8.0.43')==active_tree and v.tree(root/g.SEALS[1],known_prev,old,new,previous=True,want_version=None if prev is None else prev[0]['version'])==previous_tree,'inventory changed')
 check(guard)
 return {'known_live':known,'known_previous':known_prev,'live':live,'active':active_tree,'previous':previous_tree}
def counts(report,old):
 """Only counts of known/opaque entries; never export private receipt,
 unrecognized names, hashes, metadata or nested paths."""
 return {'managed_known':len(old),'public_extras_known':len(report['known_live'])-len(old),
         'top_opaque_metadata_only':len(report['live']['opaque']),
         'active_manifest_entries':len(report['active']['files']),
         'active_opaque_metadata_only':len(report['active']['opaque']),
         'previous_manifest_entries':None if report['previous'] is None else len(report['previous']['files']),
         'opaque_bytes_verified':False,'installation_authorized':False}
