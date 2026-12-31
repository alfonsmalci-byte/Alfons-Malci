"""Data-only held candidate derivation: exact f3 -> one topic gate delta."""
import ast,hashlib,json,pathlib,subprocess,sys
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent; old=here.parent/'p1-voice-composition-held'; comp=old/'composed'
orig=here.parent/'p1-cumulative-automation/retry/luna-termux-official/exact43'
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda d:json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def pinned(path,pin):
 b=path.read_bytes();assert sha(b)==pin,(path.name,sha(b));return b
n='luna_curiosidad.py';o='f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9';p='c06aac4a42936c9f0b144a4838a2bffae2f07371b0608af6715672dd626f7e18'
sm='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
oldmap='f553ddb418f208ecbc4d3be98d7bdb51c0957f155ea5cebf39fa888fb1f7f6d9';olddelta='5649c7a878ab158d755e8df768ffd4c55527c4bfdd9896758e98cf943a936c26'
# Full exact hashes from the previous composition receipt, also pin that receipt against map/delta below.
r=json.loads(pinned(old/'composition-receipt.json','a9d3266ba37901e48b19f3dcc84581e725b70b85efad9921cb4dfb56cbeb644f'));assert r['source_map']==sm and r['package_map']==oldmap and r['delta']==olddelta
oldmap=r['package_map'];olddelta=r['delta']
m=json.loads(pinned(old/'source-map.json',sm));assert len(m)==206 and m[n]==o
assert {q.name:sha(q.read_bytes()) for q in (old/'stage').glob('*.py')}==m
assert {q.name:sha(q.read_bytes()) for q in (here/'fixture-stage').glob('*.py')}==dict(m,**{n:p})
assert sha((here/'candidate.py').read_bytes())==p
pinned(here/'curiosity-public-topic.patch','512cdd23482abac0deefc094d3984a676818eee146ea3fc6ddda825e84993925')
# Apply exact patch to the baseline using a separate private fresh file and verify byte-for-byte.
base=pinned(old/'stage'/n,o);work=here/'apply-check';work.mkdir(exist_ok=True);target=work/n;target.write_bytes(base)
subprocess.run(['/usr/bin/patch','--batch','--forward','--fuzz=0','-p1','-i',str(here/'curiosity-public-topic.patch')],cwd=work,check=True)
assert target.read_bytes()==(here/'candidate.py').read_bytes()
new=dict(m);new[n]=p;mapnew=canon(new)
role=json.loads(pinned(old/'role-ledger.json','82a2edb66add8c27db448d9901718299df759218a892ab11e2bfb19fe1948d46'))
assert {k:v['sha256'] for k,v in role['roles'].items()}==m
role['roles'][n]['sha256']=p
assert role['canonical_product_map_sha256']==sm;role['canonical_product_map_sha256']=sha(mapnew)
oldcalls=[x for x in role['dynamic_call_sites_to_review'] if x['file']==n]
assert oldcalls==[{'file':n,'line':201,'operation':'subprocess.run'}]
newcalls=[x for x in ast.walk(ast.parse((here/'candidate.py').read_text())) if isinstance(x,ast.Call) and ast.unparse(x.func)=='subprocess.run'];assert len(newcalls)==1
oldcalls[0]['line']=newcalls[0].lineno
rolebytes=canon(role);assert {k:v['sha256'] for k,v in role['roles'].items()}==new
# Authenticated data-only stage algorithm; no helper from actual phone or unknown role.
helper=comp/'adaptive_managed_stage_qa.py';pinned(helper,r['qa_changes'][helper.name]);sys.path.insert(0,str(comp));import adaptive_managed_stage_qa as a;sys.path.pop(0)
before,after,baseid,delta=a.maps_and_delta(pinned(comp/'map.json',oldmap),pinned(comp/'delta.literal',olddelta));assert after==m
canonical={q.name:q.read_bytes() for q in orig.glob('*.py')}
assert {k:sha(v) for k,v in a.apply_delta_canonical(canonical,before,after,baseid,delta).items()}==m
assert n not in delta and before[n]==sha(canonical[n])==o;rev=dict(delta)
rev[n]={'base':before[n],'final':p,'ediciones':[(0,len(a.normalize(canonical[n].decode()).splitlines(keepends=True)),(here/'candidate.py').read_text())]}
assert set(rev)==set(delta)|{n} and all(rev[k]==v for k,v in delta.items())
d=('BASES = '+repr({baseid:rev})+'\n').encode();pm=canon({'old':before,'new':new});assert len(d)<2*1024*1024 and ast.literal_eval(ast.parse(d.decode()).body[0].value)=={baseid:rev}
out=a.apply_delta_canonical(canonical,before,new,baseid,rev)
assert all(out[k]==(here/'fixture-stage'/k).read_bytes() for k in new)
for path,b in [('source-map.json',mapnew),('map.json',pm),('delta.literal',d),('role-ledger.json',rolebytes)]: (here/path).write_bytes(b)
receipt={'schema':'luna-held-curiosity-topic-gate-v1','old_source_map':sm,'source_map':sha(mapnew),'source_delta':{n:[o,p]},'package_map':sha(pm),'delta':sha(d),'role_ledger':sha(rolebytes),'unchanged_files':205,'held':True}
(here/'composition-receipt.json').write_bytes(canon(receipt));print(json.dumps(receipt,indent=2));print('EXACT_206_DERIVED_PRIVACY_ONLY_PASSED')
