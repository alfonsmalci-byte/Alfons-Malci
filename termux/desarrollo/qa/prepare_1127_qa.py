"""QA only: derive exact delta 1127 from proven 1126, test fixtures only."""
import hashlib,json,difflib,subprocess
from pathlib import Path
root=Path(__file__).parent;old=root/'exact43';new=root/'quietQA'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:h(x) for x in sorted(p.glob('*.py'))}
m1126=json.loads((root/'manual_1126_installed_maps.json').read_bytes())
assert h(root/'manual_1126_installed_maps.json')=='a1abeac135fd5e325c5782e1a7ec03c59680447de1f241b8c8e1b0aa5b40f0a2'
assert code(old)==m1126['old'] and code(new)==m1126['new']
p=root/'platform-fixtures-posterior-1126-1127-QA.patch'
assert h(p)=='8ae5e44d1f5d6e22f8f8b6b77551de865bec635e8ea607f7a6e422383826015e'
with p.open('rb') as f:subprocess.run(['patch','-p1'],cwd=new,stdin=f,check=True)
raw=(root/'manual_1127_installed_maps.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='9eb9f40938e58af23d886e65295fec58f9aec5dace31d7c37abf2e27539d1662'
m=json.loads(raw);assert code(old)==m['old'] and code(new)==m['new'] and m['old']==m1126['old']
assert [n for n in m['new'] if m['new'][n]!=m1126['new'][n]]==['test_luna_historial_guard_qa.py','test_luna_ocr_840.py','test_luna_recuerdos_ingreso_qa.py']
def normal(s):return s.rstrip('\n')+'\n'
def textsha(s):return hashlib.sha256(normal(s).encode()).hexdigest()
changes={}
for p in sorted(new.glob('*.py')):
    x=old/p.name;b=normal(p.read_text())
    if x.exists():
        a=normal(x.read_text())
        if a==b:continue
        assert p.name not in {'luna_actualizador_motor.py','luna_canal_entrega.py'}
        left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
        edits=[(i,j,''.join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!='equal']
        changes[p.name]={'base':textsha(a),'final':textsha(b),'ediciones':edits}
    else:changes[p.name]={'base':None,'final':textsha(b),'nuevo':b}
package='BASES = '+repr({textsha((old/'sabiduria_luna.py').read_text()):changes})+'\n'
assert len(changes)==122 and hashlib.sha256(package.encode()).hexdigest()=='c4ee674b3a0021d6dc1889cc244f185199d36c7f2b86ae925840345f3566e5fe'
(root/'delta.literal').write_text(package)
# Stable internal name shared by the read-only bundle consumer. The new
# content, not the name, is pinned independently in every helper.
(root/'manual_1126_installed_maps.json').write_bytes(raw)
print('EXACT_1127_TEST_FIXTURES_ONLY_DELTA_PASS',flush=True)
