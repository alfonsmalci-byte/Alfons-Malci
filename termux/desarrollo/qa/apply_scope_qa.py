"""QA only: historical scope literal retrieval from exact 1150; no authorization."""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
p=root/"manual_1150_installed_maps.json";assert sha(p)=="8a379cc8138d1307b537136cbcf23a87f59ea6f0ea801d6b442c0c4fbb111446"
m=json.loads(p.read_text());assert code(new)==m["new"] and code(old)==m["old"]
p=root/"scope-evidence-QA.patch";assert sha(p)=="4c5c12a868257a4f81da198e16c654309c10e117667825ddb147bd813908a1bb"
with p.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
assert sha(new/"luna_evidencia_chat.py")=="839dad0236a5e089c8b8bc2b8bc3aa46ae0f895da2cfdc394fa138740b126f64d1"
p=root/"test_luna_scope_evidence_qa.py";assert sha(p)=="cf88fba6e8c7ead7711c24110dbc45486261128620c860c479f867c94694750e"
dest=new/p.name;assert not dest.exists();dest.write_bytes(p.read_bytes())
candidate=code(new)
assert set(candidate)-set(m["new"])=={p.name}
assert {n for n in m["new"] if candidate[n]!=m["new"][n]}=={"luna_evidencia_chat.py"} and code(old)==m["old"]
print("SCOPE_1160_EXACT_MAP",json.dumps({n:candidate[n] for n in ("luna_evidencia_chat.py",p.name)},sort_keys=True),flush=True)
