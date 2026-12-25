"""QA only: show the baseline failure, then apply exact bounded budget changes."""
import hashlib,json, pathlib,shutil,subprocess,sys
root=pathlib.Path(__file__).parent;new=root/"quietQA";old=root/"exact43"
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
code=lambda p:{x.name:h(x) for x in sorted(p.glob("*.py"))}
before=root/"manual_1163_installed_maps.json";after=root/"manual_1170_installed_maps.json"
assert h(before)=="7a4779d9384d2e94aae5977e84e0e6907d9a0b2c1b0441d4075a4fbd7eb6ac5f"
assert h(after)=="d542b9054a28c5e13b97ffd425db6896458bb914dc76fff4324a509d5bde36b8"
m=json.loads(before.read_bytes());target=json.loads(after.read_bytes())
assert code(old)==m["old"]==target["old"] and code(new)==m["new"]
patch=root/"budget-dialogue-1170-QA.patch";test=root/"test_luna_presupuesto_dialogo_qa.py"
assert h(patch)=="837db645b68c559b3d795e96cb95c08ee06e0684761752612dab305050abe5ac"
assert h(test)=="fc0bf26b4ee4241bbe37885a0031d530970d0d790082a786955dc4f73dbbf8d4"
assert not (new/test.name).exists()
shutil.copy2(test,new/test.name)
p=subprocess.run([sys.executable,"-B","-m","unittest","-v","test_luna_presupuesto_dialogo_qa.BudgetDialogue.test_correct_after_reopen_exact_operands"],cwd=new,text=True,capture_output=True,timeout=30)
assert p.returncode==1 and "motor no disponible" in p.stderr and "FAILED (failures=1)" in p.stderr,p.stderr[-1000:]
print("BUDGET_1163_REAL_HANDLER_BASELINE_NO_LOCAL_ANSWER",flush=True)
with patch.open("rb") as f:subprocess.run(["patch","-p1"],cwd=new,stdin=f,check=True)
assert code(new)==target["new"]
assert {n for n in target["new"] if m["new"].get(n)!=target["new"][n]}=={"luna_historial_guard.py","telegram_luna.py","luna_presupuesto_dialogo.py","test_luna_presupuesto_dialogo_qa.py"}
print("BUDGET_1170_EXACT_CANDIDATE_MAP_PASS",flush=True)
