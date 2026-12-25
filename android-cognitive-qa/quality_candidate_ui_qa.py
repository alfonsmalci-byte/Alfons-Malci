"""Bounded real-model quality check of the cumulative Android QA candidate.
Only synthetic messages on Android15 x86_64 emulator, no external traffic/phone.
A completed evaluation is not blanket quality approval.
"""
import json,pathlib,sys,time
from core_rehearsal import (APP,MODEL,adb,edit,installed_activity,offline,pss_kib,read_history,
    replace_synthetic_editor,rejection_snapshot,restart,send,nodes,normalized)
from explicit_comparison_rehearsal import guest
from ui_rehearsal import label
CASES=[
    ("calc_before","calcula 17+35*2",False),
    ("social_hello","Hola",False),
    ("social_reply","Bien gracias",False),
    ("social_followup","Estoy bien y tu?",False),
    ("known_practical","Para que sirve un termometro?",True),
    ("heldout_explanation","Explica en una frase por que se empana una ventana fria.",True),
    ("context_seed","Tengo una caja roja y una botella azul. Escribe una frase sobre la botella.",True),
    ("context_follow","Ahora di solo el color de la botella.",True),
    ("calc_after","calcula 6+7",False),
]
STAGES=("Procesando en el móvil…","Preparando el modelo local…","Generando con el modelo local…","Liberando el modelo local…",MODEL)
def exercise(tag,prompt,wants_neural):
    guest();previous=read_history();start=send(prompt);seen=set();samples=[];deadline=start+160
    while time.monotonic()<deadline:
        current=nodes();visible={label(n).strip() for n in current};seen.update(s for s in STAGES if s in visible)
        now=read_history();samples.append(pss_kib())
        if now!=previous:
            assert len(now)==len(previous)+1 and now[:-1]==previous and now[-1][2]==prompt and now[-1][3].strip()
            reply=now[-1][3]
            print("LUNA_ACTUAL_QUALITY_TURN "+json.dumps({"tag":tag,"prompt":prompt,"reply":reply,"observed_neural":STAGES[2] in seen,"route_label":MODEL in seen,"requested_neural_observation":wants_neural,"seconds":round(time.monotonic()-start,2),"pss_kib":max(samples),"echo":normalized(reply).strip()==normalized(prompt).strip()},ensure_ascii=False),flush=True)
            return now,reply
        reason=rejection_snapshot(current,prompt)
        if reason is not None:
            assert now==previous
            print("LUNA_ACTUAL_QUALITY_REJECTION "+json.dumps({"tag":tag,"prompt":prompt,"reason":reason,"observed_neural":STAGES[2] in seen,"seconds":round(time.monotonic()-start,2),"pss_kib":max(samples),"draft_preserved":True},ensure_ascii=False),flush=True)
            # Clear only the known synthetic rejected draft, no history deletion or retry.
            replace_synthetic_editor(prompt,"","quality-rejected")
            assert read_history()==previous
            return previous,None
        time.sleep(.5)
    print("LUNA_ACTUAL_QUALITY_TIMEOUT "+json.dumps({"tag":tag,"stages":sorted(seen),"status_labels":[label(n)[:120] for n in nodes() if label(n)][:16],"history_unchanged":read_history()==previous},ensure_ascii=False),flush=True)
    raise RuntimeError("Unknown terminal state in actual model evaluation")
def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    verdicts=[]
    for tag,prompt,wants_neural in CASES:
        rows,reply=exercise(tag,prompt,wants_neural)
        if tag in ("calc_before","calc_after"):
            expected="87" if tag=="calc_before" else "13"
            assert reply is not None and expected in reply,("existing calculator regression",tag,reply)
        if tag in ("social_followup","context_follow","calc_after"):
            restart(activity);assert read_history()==rows
        verdicts.append((tag,reply is not None))
        guest();offline()
    print("LUNA_ACTUAL_QUALITY_EVALUATION_COMPLETE "+json.dumps(verdicts,ensure_ascii=False),flush=True)
if __name__=="__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
