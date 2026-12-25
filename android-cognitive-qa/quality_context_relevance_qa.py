"""Actual local candidate A/B plus neutral fact-check after context change.
Only disposable Android15 emulator synthetic data; no claim of quality if completed.
"""
import json,pathlib,sys
from core_rehearsal import installed_activity,offline,read_history,restart
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise
from quality_context_ab_qa import main as context_ab
def main(apk):
    context_ab(apk)
    rows,reply=exercise("neutral_false_premise",
        "Es cierto que una ventana fria debe alcanzar 100 grados Celsius para empanarse? Explica por que.", True)
    activity=installed_activity();restart(activity);assert read_history()==rows
    guest();offline()
    print("LUNA_CONTEXT_PATCH_PREMISE_COMPLETE "+json.dumps({"reply":reply},ensure_ascii=False),flush=True)
if __name__=="__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
