"""Reconstruct only the prior public 112-source old synthetic provenance seed.
Pinned recipe from exact historical source reconstruction/old half of assembler.
No installer execution, provider, new stage or broad tests.
"""
import ast,sys,hashlib,shutil,tarfile,re,json
from pathlib import Path
D=Path(__file__).parent
h=lambda b:hashlib.sha256(b).hexdigest()
assert h((D/'42.tgz').read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
assert h((D/'43.py').read_bytes())=='fbfee71efbcc6c60b33a67fc7d2d3b0ae9348bc227b6b84652ce4824b7732fc8'
assert h((D/'descriptor.json').read_bytes())=='91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0'
old42=D/'exact42';old42.mkdir(mode=0o700)
with tarfile.open(D/'42.tgz','r:gz') as archive:
    members=archive.getmembers();assert len(members)==109
    for m in members:
        assert m.isfile() and re.fullmatch(r'[A-Za-z0-9_]+\.py',m.name)
        with (old42/m.name).open('xb') as f:f.write(archive.extractfile(m).read())
sys.path.insert(0,str(old42.resolve()));import luna_actualizador_motor as motor
def assignment(s,n):return next(ast.literal_eval(x.value) for x in ast.parse(s).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n)
package=assignment((D/'43.py').read_text(),'PACKAGE');assert h(package.encode())=='16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20'
old=D/'exact43';shutil.copytree(old42,old);motor.BASES=assignment(package,'BASES')
for n,v in motor.preparar(old).items():(old/n).write_text(v,encoding='utf-8')
o={p.name:p.read_bytes() for p in sorted(old.glob('*.py'))};assert len(o)==112
f=json.loads((D/'descriptor.json').read_bytes())['fixture'];changed={k for k in o if h(o[k])!=f['managed_actual_old'][k]};assert changed=={'gestor_keys_luna.py','inventario_luna.py','luna_master_system.py','nube_luna.py','viajes_luna.py'}
v=dict(o)
for k in changed:v[k]=o[k].rstrip(b'\n')+(b'\n\n' if k=='luna_master_system.py' else b'\n')
assert {k:h(b) for k,b in v.items()}==f['managed_actual_old']
pub={}
for k,x in f['preserved_top'].items():
    if k=='test_fixture_side_effect.py':b=b"from pathlib import Path\nPath('/tmp/LUNA_MUST_NOT_EXECUTE').write_text('BAD')\n"
    elif k=='fixture_only.sh':b=b'#!/bin/sh\nexit 0\n'
    else:b=(D/k).read_bytes()
    assert h(b)==x;pub[k]=b
nested={**{f'legacy/p{i}.py':b'pass\n' for i in range(46)},**{f'legacy/s{i}.sh':b'exit 0\n' for i in range(21)},**{f'legacy/n{i}.md':b'SYNTHETIC_PROTECTED' for i in range(6)}}
root=D/'seed';root.mkdir(mode=0o700)
def put(p,b):p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
merged={**v,**pub,**nested};assert len(merged)==196
for k,b in merged.items():put(root/k,b);put(root/'.luna_last_good'/k,b)
put(root/'.luna_last_good'/'manifest.json',json.dumps({'version':'8.0.43','creado':'QA_SYNTHETIC_20261228','files':{k:h(b) for k,b in merged.items()}},sort_keys=True).encode())
for k,b in o.items():put(root/'.luna_last_good.previous'/k,b)
put(root/'.luna_last_good.previous'/'manifest.json',json.dumps({'version':'8.0.42','creado':'QA_SYNTHETIC_20261228','files':{k:h(b) for k,b in o.items()}},sort_keys=True).encode())
for k in ('.luna_canal.lock','.luna_automejora.lock'):put(root/k,b'')
put(root/'.env',b'SYNTHETIC_PRIVATE');put(root/'memory.sqlite',b'SYNTHETIC_DB')
print('EXACT_PREVIOUS_112_PLUS_11_TOP_196_SYNTHETIC_SEED_PASS')
