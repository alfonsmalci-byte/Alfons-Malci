"""QA only, exact 1141 -> 1144; safe missing accent on unambiguous forms."""
import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:sha(x) for x in sorted(p.glob("*.py"))}
p=root/"manual_1141_installed_maps.json";assert sha(p)=="973800125ec1eda1c7e2b37b675cf8ffb2b6be610533d8d68262236d40ce9638"
m=json.loads(p.read_text());assert code(new)==m["new"] and code(old)==m["old"]
for n,digest in (("actor-accent-QA.patch","eada4f49668e84e1f2671d9a4239e81256fca2d380da930a9d5dd63983370e38"),("actor-accent-tests-QA.patch","4c08e0b42c9108b9a49cce687321142d1dde9abfd45513806cf7b49608223dcd")):
    p=root/n;assert sha(p)==digest
    with p.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
p=root/"manual_1144_installed_maps.json";assert sha(p)=="89c5eed6960ef0ec3c22000882c51045b25c1d2cf33a65d0de5e7f86b3ac8f68"
n=json.loads(p.read_text())
assert code(new)==n["new"] and code(old)==n["old"] and n["old"]==m["old"]
assert {x for x in n["new"] if n["new"][x]!=m["new"][x]}=={"luna_evidencia_chat.py","test_luna_actor_evidence_qa.py"}
print("ACTOR_1144_EXACT_MAP_PASS",flush=True)
