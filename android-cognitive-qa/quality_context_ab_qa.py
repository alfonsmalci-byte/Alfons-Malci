"""Isolate model quality vs recent-topic carryover on the exact same APK.
No real phone, user data, or model change; two disposable synthetic histories.
"""
import json,pathlib,sys
from core_rehearsal import APP,adb,installed_activity,offline,read_history,restart
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise
PAIR=[
    ("context_seed","Tengo una caja roja y una botella azul. Escribe una frase sobre la botella."),
    ("context_follow","Ahora di solo el color de la botella."),
]
WARM=[
    ("known_practical","Para que sirve un termometro?"),
    ("heldout_explanation","Explica en una frase por que se empana una ventana fria."),
]
def arm(name,items):
    results=[];rows=read_history()
    assert not rows
    for tag,prompt in items:
        rows,reply=exercise(name+"_"+tag,prompt,True)
        results.append({"tag":tag,"prompt":prompt,"reply":reply})
    assert all(r[2] in {v for _,v in items} for r in rows)
    print("LUNA_CONTEXT_AB_ARM "+json.dumps({"arm":name,"results":results},ensure_ascii=False),flush=True)
    return rows,results
def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    first,results=arm("fresh",PAIR)
    restart(activity);assert read_history()==first
    # Deliberately reset only this freshly installed, disposable emulator's
    # synthetic app state. The first-arm responses remain in the QA log.
    guest();offline()
    assert adb("shell","getprop","ro.kernel.qemu").strip()=="1"
    assert adb("shell","getprop","ro.product.cpu.abi").strip()=="x86_64"
    assert [r[2] for r in first]==[x["prompt"] for x in results if x["reply"] is not None]
    assert adb("shell","pm","clear","--user","0",APP).strip()=="Success"
    restart(activity);assert not read_history()
    print("LUNA_CONTEXT_AB_DISPOSABLE_FIXTURE_RESET_PASS",flush=True)
    second,results2=arm("after_unrelated",WARM+PAIR)
    restart(activity);assert read_history()==second
    guest();offline()
    print("LUNA_CONTEXT_AB_EVALUATION_COMPLETE",flush=True)
if __name__=="__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
