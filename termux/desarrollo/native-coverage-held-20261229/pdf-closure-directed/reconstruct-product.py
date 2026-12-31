import ast,hashlib,tarfile,re,sys,json
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from adaptive_managed_stage_qa import maps_and_delta,apply_delta_canonical
def sha(x):return hashlib.sha256(x).hexdigest()
archive,delta,output=map(Path,sys.argv[1:])
assert sha(archive.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
raw=(here/'old43.py').read_bytes();assert sha(raw)=='fbfee71efbcc6c60b33a67fc7d2d3b0ae9348bc227b6b84652ce4824b7732fc8'
def assignment(raw,name):
    nodes=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name]
    assert len(nodes)==1
    return ast.literal_eval(nodes[0].value)
def normalized(s):return s.rstrip('\n')+'\n'
def textsha(s):return sha(normalized(s).encode())
old={}
with tarfile.open(archive,'r:gz') as f:
    members=f.getmembers();assert len(members)==109
    for m in members:
        assert m.isfile() and re.fullmatch(r'[A-Za-z0-9_]+[.]py',m.name) and m.name not in old and m.size<2*1024*1024
        old[m.name]=f.extractfile(m).read()
package=assignment(raw,'PACKAGE');assert sha(package.encode())=='16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20'
ops=assignment(package,'BASES')[textsha(old['sabiduria_luna.py'].decode())]
for n,desc in ops.items():
    assert re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*[.]py',n) and n not in {'luna_actualizador_motor.py','luna_canal_entrega.py'}
    if desc['base'] is None:
        assert n not in old
        s=normalized(desc['nuevo'])
    else:
        s=normalized(old[n].decode());assert textsha(s)==desc['base']
        lines=s.splitlines(keepends=True)
        for i,j,val in reversed(desc['ediciones']):lines[i:j]=val.splitlines(keepends=True)
        s=''.join(lines)
    assert textsha(s)==desc['final'];old[n]=s.encode()
old_map,new_map,base,changes=maps_and_delta((here/'map.json').read_bytes(),delta.read_bytes())
assert {n:sha(b) for n,b in old.items()}==old_map
new=apply_delta_canonical(old,old_map,new_map,base,changes)
raw=(here/'product-map.json').read_bytes();assert sha(raw)=='227c80cf1f9057f9dc79df498e2c7261bec73018b084ea3e8bad11c646c5798f' and json.loads(raw)==new_map
output.mkdir(mode=0o700)
for n,b in new.items():
    with (output/n).open('xb') as f:f.write(b)
    (output/n).chmod(0o600)
assert {p.name:sha(p.read_bytes()) for p in output.iterdir()}==new_map
print('EXACT_RECONSTRUCT_112_TO_206_PASS')
