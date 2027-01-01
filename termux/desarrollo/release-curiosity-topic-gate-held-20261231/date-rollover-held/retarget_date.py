"""Rebind exact held QA closure after one verification-only wall-clock fix."""
import ast, difflib, hashlib, json, sys
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda d:json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def pinned(p,h):
 b=p.read_bytes();assert sha(b)==h,(p.name,sha(b));return b
final,cur,orig,pins_path=map(Path,sys.argv[1:5])
name='test_luna_referencia_guardada_qa.py'
oldhash='291a0d6dea421a67f847629246a7e20c53fe72c7b38bcfb3418265b378c909e3'
newhash='775fb27bfda35e7567bd21f051af70b7de2a89c1d9195ff08114396930c9bf37'
old_source='f3345b11af390a549a2abf2384f64a4c7b4eaf8d799d1267b80a72f08bc2a13d'
old_map='7044fe852e68550d159043026ec2e504f85c44ed782c30636504a86ec30cb85d'
old_delta='dc0c453d9d472bb276e1800e4e33167cb809d1ac8987270d39eb6b724b9aee2c'
old_roles='1f5dcf6f7d7691f21477b13abd85406fe1bb403d38b75b8eed2099376c063b6c'
pins=json.loads(pinned(pins_path,'b30e96d95b8416a440a3e8643f8b0bd5b1880766f38ee39f7a5b543cbb7dbeda'))
raw={p.name:p.read_bytes() for p in final.glob('*.py')}
assert {n:sha(b) for n,b in raw.items()}==pins and len(set(pins.values()))==len(pins)
source=json.loads(pinned(cur/'source-map.json',old_source))
maps=pinned(final/'map.json',old_map);delta=pinned(final/'delta.literal',old_delta);roles=json.loads(pinned(final/'role-ledger.json',old_roles))
assert len(source)==206 and source[name]==oldhash and {n:v['sha256'] for n,v in roles['roles'].items()}==source
assert roles['roles'][name]['role']=='verification-only' and not [x for x in roles['dynamic_call_sites_to_review'] if x['file']==name]
assert roles['canonical_product_map_sha256']==old_source
new=dict(source,**{name:newhash});stage=cur/'fixture-stage'
assert {p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==new
fixed=pinned(stage/name,newhash).decode()
sys.path.insert(0,str(final));import adaptive_managed_stage_qa as a;sys.path.pop(0)
old,prior,base,entries=a.maps_and_delta(maps,delta);assert prior==source
assert name not in old and entries[name]['base'] is None and entries[name]['final']==oldhash and sha(entries[name]['nuevo'].encode())==oldhash
updated=dict(entries,**{name:{'base':None,'final':newhash,'nuevo':fixed}})
canonical={p.name:p.read_bytes() for p in orig.glob('*.py')}
ren=a.apply_delta_canonical(canonical,old,new,base,updated);assert all(ren[n]==(stage/n).read_bytes() for n in new)
newmap=canon({'old':old,'new':new});newdelta=('BASES = '+repr({base:updated})+'\n').encode()
assert len(newdelta)<2*1024*1024 and ast.literal_eval(ast.parse(newdelta.decode()).body[0].value)=={base:updated}
roles['roles'][name]['sha256']=newhash;ns=canon(new);roles['canonical_product_map_sha256']=sha(ns);nr=canon(roles)
sub={old_source:sha(ns),old_map:sha(newmap),old_delta:sha(newdelta),old_roles:sha(nr)}
# Resolve a graph of literal authenticated helper SHA dependencies. All inputs
# are pinned before use; each edited byte must reverse to the exact input.
deps={n:{k for k,h in pins.items() if h.encode() in b} for n,b in raw.items()}
remaining=set(raw);out={};changed={}
while remaining:
 ready=sorted(n for n in remaining if not deps[n]&remaining)
 assert ready,'circular helper pin'
 for n in ready:
  b=raw[n]
  for x,y in sub.items():b=b.replace(x.encode(),y.encode())
  for k in sorted(deps[n]):
   if k in changed:b=b.replace(pins[k].encode(),changed[k].encode())
  compile(b,n,'exec')
  out[n]=b
  if b!=raw[n]:changed[n]=sha(b)
  remaining.remove(n)
assert 'adaptive_actual_descriptor_qa.py' not in changed
assert 'steady_all_roles_supervisor.py' in changed and 'recovery_scope_qa.py' in changed
back={v:k for k,v in {**sub,**{pins[k]:v for k,v in changed.items()}}.items()}
assert len(back)==len(sub)+len(changed)
for n,b in out.items():
 assert not any(h.encode() in b for h in sub)
 assert not any(pins[k].encode() in b for k in changed)
 rev=b
 for k,v in back.items():rev=rev.replace(k.encode(),v.encode())
 assert rev==raw[n],n
for n,b in out.items():
 if n in changed:(final/n).write_bytes(b)
(final/'map.json').write_bytes(newmap);(final/'delta.literal').write_bytes(newdelta);(final/'role-ledger.json').write_bytes(nr)
(cur/'source-map.json').write_bytes(ns)
receipt={'schema':'luna-held-date-rollover-v1','source_map':sha(ns),'package_map':sha(newmap),'delta':sha(newdelta),'role_ledger':sha(nr),'source_delta':{name:[oldhash,newhash]},'unchanged_sources':205,'changed_helpers':{n:[pins[n],h] for n,h in sorted(changed.items())},'held':True}
(cur/'date-rollover-receipt.json').write_bytes(canon(receipt))
print('EXACT_205_RUNTIME_AND_OTHER_SOURCES_UNCHANGED_DATE_VERIFICATION_ONLY',receipt['source_map'],len(changed))
