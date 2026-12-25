"""Evidence-contrast QA on the same real local Android model.
Synthetic standalone source paragraphs; not evidence of general reasoning.
No private data, provider calls, physical device, or model change.
"""
import json,pathlib,sys
from core_rehearsal import APP,adb,installed_activity,offline,read_history,restart
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise

QUESTION="Es cierto que una ventana fria debe alcanzar 100 grados Celsius para empanarse? Explica por que."
SOURCE="El vapor de agua se condensa sobre una superficie al enfriarse hasta su punto de rocio. No necesita alcanzar 100 grados Celsius."
REPORT="Informe de prueba: La caja N17 contiene 6 litros. La caja R22 contiene 9 litros. No se registra el peso."
CASES=[
    ("without_evidence",QUESTION),
    ("same_question_with_evidence","Texto de referencia: "+SOURCE+" Segun este texto, "+QUESTION),
    ("novel_false_claim","Texto de referencia: "+REPORT+" Segun el texto, es cierto que la caja N17 contiene 9 litros? Explica tu respuesta."),
    ("novel_true_claim","Texto de referencia: "+REPORT+" Segun el texto, es cierto que la caja R22 contiene 9 litros? Explica tu respuesta."),
    ("missing_fact","Texto de referencia: "+REPORT+" Segun el texto, cuanto pesa la caja N17? Si el dato no aparece, dilo."),
]
def reset_fixture(activity,rows):
    guest();offline()
    assert adb("shell","getprop","ro.kernel.qemu").strip()=="1"
    assert adb("shell","getprop","ro.product.cpu.abi").strip()=="x86_64"
    assert read_history()==rows and len(rows)<=1
    assert adb("shell","pm","clear","--user","0",APP).strip()=="Success"
    restart(activity);assert not read_history()

def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    observations=[]
    for i,(tag,prompt) in enumerate(CASES):
        assert not read_history()
        rows,reply=exercise(tag,prompt,True)
        restart(activity);assert read_history()==rows
        observations.append({"tag":tag,"reply":reply})
        guest();offline()
        if i+1<len(CASES):
            reset_fixture(activity,rows)
    print("LUNA_EVIDENCE_CONTRAST_COMPLETE "+json.dumps(observations,ensure_ascii=False),flush=True)
if __name__=="__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
