"""QA only: apply exact public patches to the prior isolated runit fixture."""
import hashlib,json,pathlib,subprocess
root=pathlib.Path(__file__).resolve().parent
old=root/'exact43';new=root/'quietQA'
def digest(path):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in path.glob('*.py')}
def check(n):
    maps=json.loads((root/f'manual_{n}_code_maps.json').read_bytes())
    assert digest(old)==maps['old'] and digest(new)==maps['new'],n
    print("EXACT_SOURCE_MAP",n,len(maps['old']),len(maps['new']),flush=True)
check(1032)
for n in (1046,1054,1062,1073,1095,1096,1113,1122,1125,1126):
    with (root/f'{n}.patch').open('rb') as f:
        subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
    check(n)
# Motor .43 normalizes only updated files. Other original trailing LFs stay
# intact. The raw candidate map has now been proven; only age has one extra LF.
p=new/'luna_ingreso_age.py';raw=p.read_bytes()
assert raw.endswith(b'\n\n') and not raw.endswith(b'\n\n\n')
p.write_bytes(raw[:-1])
installed=json.loads((root/'manual_1126_installed_maps.json').read_bytes())
assert digest(old)==installed['old'] and digest(new)==installed['new']
print("EXACT_1126_INSTALLED_MAP_LF_NORMALIZATION_PASS",len(installed['old']),len(installed['new']),flush=True)
