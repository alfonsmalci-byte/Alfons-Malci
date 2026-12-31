"""Held QA, data-only derivation and directed role/launch controls, never an installer."""
import ast,hashlib,json,pathlib,shutil,subprocess,sys
P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda d:json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==3
work=P(sys.argv[1]).resolve(strict=True); old=P(sys.argv[2]).resolve(strict=True)
assert work.name=='p1-voice-composition-held' and old.name=='p1-cumulative-automation'
def pinned(p,h):
 b=p.read_bytes();assert sha(b)==h,(p.name,sha(b));return b
comp0=old/'retry/luna-termux-official/composed';orig43=comp0.parent/'exact43'
oldsource='ab07e3c7a1c571ae509c842cb17411b29d03a301d0414c54bd4c445ec6ce05d5'
newsource='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
oldmap='259e98379ce828d6b4b9cf9724fabbc221ee76707d920db50c3fc5aac6f16ab2'
olddelta='44282c6ece3558be421843193d114b18f9b16089845e90ccaaae36ba22653080'
oldvoice='053bb788739c59097a4b16dda1798918e8b4a5b48a841142eb03cbc1edc34639'
n='luna_voz_local.py'; rolepin='82a2edb66add8c27db448d9901718299df759218a892ab11e2bfb19fe1948d46'
m=json.loads(pinned(old/'source-map.json',oldsource));assert len(m)==206
assert {p.name:sha(p.read_bytes()) for p in (old/'stage').glob('*.py')}==m
stage=work/'stage'; shutil.copytree(old/'stage',stage)
assert m[n]==oldvoice
pinned(work/'voice.patch','f9cdd8b511d4e0641103b63e473c5c5f5cc587a871cd393b9111ab2565913b1d')
subprocess.run(['/usr/bin/patch','--batch','--forward','--fuzz=0','-p1','-i',str(work/'voice.patch')],cwd=stage,check=True)
new=dict(m);new[n]=sha((stage/n).read_bytes());assert sha(canon(new))==newsource
assert {p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==new
(work/'source-map.json').write_bytes(canon(new))
ledger=json.loads(pinned(work/'role-ledger.json',rolepin))
assert {k:v['sha256'] for k,v in ledger['roles'].items()}==new
assert sum(v['role']=='verification-only' for v in ledger['roles'].values())==129
pinned(comp0/'adaptive_managed_stage_qa.py','6c9fab3abc8b8ec6ddac873502b59356a1031d314a3e250b51cfb34771aecfe1')
sys.path.insert(0,str(comp0));import adaptive_managed_stage_qa as a;sys.path.pop(0)
before,after,base,delta=a.maps_and_delta(pinned(comp0/'map.json',oldmap),pinned(comp0/'delta.literal',olddelta));assert after==m
canonical={p.name:p.read_bytes() for p in orig43.glob('*.py')}
assert {k:sha(v) for k,v in a.apply_delta_canonical(canonical,before,after,base,delta).items()}==m
rev=dict(delta); assert delta[n]['final']==oldvoice and before[n]==sha(canonical[n])
rev[n]={'base':delta[n]['base'],'final':new[n],'ediciones':[(0,len(a.normalize(canonical[n].decode()).splitlines(keepends=True)),(stage/n).read_text())]}
assert {k for k in rev if rev[k]!=delta[k]}=={n}
d=('BASES = '+repr({base:rev})+'\n').encode();pm=canon({'old':before,'new':new})
assert len(d)<2*1024*1024 and ast.literal_eval(ast.parse(d.decode()).body[0].value)=={base:rev}
out=a.apply_delta_canonical(canonical,before,new,base,rev)
assert all(out[k]==(stage/k).read_bytes() for k in new)
assert {k:sha(v) for k,v in out.items()}==new
comp=work/'composed';shutil.copytree(comp0,comp)
(comp/'map.json').write_bytes(pm);(comp/'delta.literal').write_bytes(d)
changes={}
subs={oldmap:sha(pm),olddelta:sha(d),oldsource:newsource}
expected={'adaptive_managed_stage_qa.py':{oldmap,olddelta},'adaptive_code_transaction_qa.py':{olddelta},'identity_migration_held.py':{oldsource},'pdf_binding_qa.py':{oldsource,olddelta}}
actual={x.name:{k for k in subs if k in x.read_text()} for x in comp.glob('*.py')}
assert {k:v for k,v in actual.items() if v}==expected
for name,keys in expected.items():
 p=comp/name;s=p.read_text()
 for k in keys:s=s.replace(k,subs[k])
 p.write_text(s);compile(s,name,'exec');changes[name]=sha(p.read_bytes())
rolebase=comp/'adaptive_managed_maintenance_qa.py';pinned(rolebase,'78df57017b477f766625fbe8d9c92ff376e4fa90b018b9ffe4bb25ccf2a38ad7')
pinned(work/'runtime-role-guard.patch','0548409d43cc445ec9743c661d3ec6bcf964b5a3f27ecd24b1087a3b64ec6b5d')
subprocess.run(['/usr/bin/patch','--batch','--forward','--fuzz=0','-p1','-i',str(work/'runtime-role-guard.patch')],cwd=comp,check=True)
rolehash=sha(rolebase.read_bytes()); node=ast.parse(rolebase.read_text());assert rolepin in rolebase.read_text();changes[rolebase.name]=rolehash
r={'schema':'luna-held-voice-role-composition-v1','source_map':newsource,'old_source_map':oldsource,'source_delta':{n:[oldvoice,new[n]]},'delta':sha(d),'package_map':sha(pm),'role_ledger':rolepin,'qa_changes':changes}
(work/'composition-receipt.json').write_bytes(canon(r));print(json.dumps(r,indent=2)); print('EXACT_206_DERIVED_VOICE_ONLY_AND_ROLE_PIN_PASS')
