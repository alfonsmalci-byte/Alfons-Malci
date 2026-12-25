"""QA only: show the baseline failure, then apply exact named relationship and personal-action recall changes."""
import hashlib,json, pathlib,shutil,subprocess,sys
root=pathlib.Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
code=lambda p:{x.name:h(x) for x in sorted(p.glob("*.py"))}
before=root/"manual_1170_installed_maps.json";after=root/"manual_1177_installed_maps.json"
assert h(before)=="d542b9054a28c5e13b97ffd425db6896458bb914dc76fff4324a509d5bde36b8"
assert h(after)=="211fa5b257a564dae07c7266038b6a33c40fd3b50fd2a37cd290ac76148b1682"
m=json.loads(before.read_bytes());target=json.loads(after.read_bytes())
assert code(old)==m["old"]==target["old"] and code(new)==m["new"]
patch=root/"actor-context-1177-QA.patch";test=root/"test_luna_actor_context_qa.py"
assert h(patch)=="1082d91d0ad748033a716a1b074b8b3070972f08f1a82e9c0e058fcc05f2675f"
assert h(test)=="0a15b5b27d2ef88a39e5d84c545977e2daf4de2c826a112f13d6b382a36319fd"
assert not (new/test.name).exists()
shutil.copy2(test,new/test.name)
p=subprocess.run([sys.executable,"-B","-m","unittest","-v","test_luna_actor_context_qa.ActorContext.test_matched_benchmark_named_relationship_and_no_inferred_owner_order"],cwd=new,text=True,capture_output=True,timeout=30)
assert p.returncode==1 and "call.responder" in p.stderr and "FAILED (failures=1)" in p.stderr,p.stderr[-1000:]
print("ACTOR_CONTEXT_1170_REAL_HANDLER_BASELINE_NO_LOCAL_ANSWER",flush=True)
with patch.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
assert code(new)==target["new"]
assert {n for n in target["new"] if m["new"].get(n)!=target["new"][n]}=={"luna_evidencia_chat.py","telegram_luna.py","test_luna_actor_context_qa.py"}
print("ACTOR_CONTEXT_1177_EXACT_CANDIDATE_MAP_PASS",flush=True)
