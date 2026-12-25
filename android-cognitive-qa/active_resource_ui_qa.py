"""Disposable Android15 emulator only: injected OS thermal status during mapped GGUF.
Real JNI cancellation + draft/history/retry, not physical temperature or model quality."""
import pathlib,sys,re,time
from core_rehearsal import (APP,MODEL,adb,edit,installed_activity,offline,read_history,
    restart,send,nodes,pss_kib,qa_root)
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise
from docx_preview_ui_qa import protected_draft
from ui_rehearsal import label,click,need

PROMPT="Para que sirve un termometro?"
STAGE="Generando con el modelo local…"
STOPPED="Detuve el modelo por aviso térmico de Android. El borrador sigue aquí."
RETRY="Recuperé el borrador enviado. Revísalo antes de volver a enviarlo."
def labels():
    return {label(n).strip() for n in nodes()}
def thermal(status):
    adb("shell","cmd","thermalservice","override-status",str(status))
    out=adb("shell","dumpsys","thermalservice")
    assert re.search(r"Thermal Status:\s*"+str(status)+r"\b",out,re.I),out[:1600]
def mapped():
    pid=adb("shell","pidof",APP).strip()
    if not pid.isdecimal(): return False
    maps=qa_root("cat /proc/"+pid+"/maps")
    # The copied model file is mapped only in native model loading/decode.
    return "qwen2.5-q4_k_m-74a4da8c.gguf" in maps
def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    initial,calc=exercise("resource_baseline","calcula 6+7",False)
    assert calc=="= 13" and len(initial)==1
    try:
        # Force baseline status NONE in the disposable guest. No real heating.
        thermal(0)
        start=send(PROMPT)
        deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            if STAGE in labels() and mapped():
                active_pss=pss_kib()
                if active_pss>=256*1024 and mapped():break
            assert read_history()==initial,"Finished before thermal injection"
            time.sleep(.25)
        else: raise AssertionError("Did not observe mapped real model while Generating")
        draft=protected_draft()
        assert draft and PROMPT.encode() not in draft
        assert mapped(),"Model released before injected event"
        print("LUNA_ACTIVE_RESOURCE_MAPPED_NATIVE_PASS",active_pss,flush=True)
        injection=time.monotonic()
        thermal(3)
        terminal=injection+18
        while time.monotonic()<terminal:
            current=nodes()
            visible={label(n).strip() for n in current}
            if STOPPED in visible and any(label(n)=="Enviar" and n.get("enabled")=="true" for n in current):
                assert label(edit()).strip()==PROMPT
                assert not mapped()
                break
            assert read_history()==initial,"Answer stored despite thermal event"
            time.sleep(.25)
        else:raise AssertionError("No guarded terminal UI within bounded observation")
        assert read_history()==initial and protected_draft()==draft
        print("LUNA_ACTIVE_RESOURCE_INJECTED_THERMAL_CANCEL_PASS",round(time.monotonic()-injection,2),flush=True)
        thermal(0)
        # Reopen actual activity WITHOUT killing the process. The same LocalEngine
        # must discard the previous guard state and allow only an explicit retry.
        pid=adb("shell","pidof",APP).strip();assert pid.isdecimal()
        adb("shell","input","keyevent","KEYCODE_HOME")
        adb("shell","am","start","--activity-reorder-to-front","-n",activity)
        need(("Enviar",),{APP},timeout=20)
        assert adb("shell","pidof",APP).strip()==pid
        assert label(edit()).strip()==PROMPT and protected_draft()==draft and read_history()==initial
        print("LUNA_ACTIVE_RESOURCE_DRAFT_REOPEN_PASS",flush=True)
        # The user explicitly retries the existing draft, never automatic retry.
        click(("Enviar",),{APP});seen=False;deadline=time.monotonic()+130
        while time.monotonic()<deadline:
            seen |= STAGE in labels()
            rows=read_history()
            if rows!=initial:
                assert len(rows)==len(initial)+1 and rows[:-1]==initial
                assert rows[-1][2]==PROMPT and rows[-1][3].strip() and seen
                break
            assert STOPPED not in labels(),"Old resource event leaked into next session"
            time.sleep(.4)
        else:raise AssertionError("Explicit retry did not persist one reply")
        assert not mapped() and adb("shell","pidof",APP).strip()==pid
        restart(activity);assert read_history()==rows
        print("LUNA_ACTIVE_RESOURCE_EXPLICIT_RETRY_PERSISTENCE_ONLY_PASS",flush=True)
        final,reply=exercise("resource_after","calcula 17+35*2",False)
        assert final[:-1]==rows and reply=="= 87"
        restart(activity);assert read_history()==final
        guest();offline()
        print("LUNA_ACTIVE_RESOURCE_CLEAN_RECOVERY_PASS",flush=True)
    finally:
        adb("shell","cmd","thermalservice","reset")
        print("LUNA_ACTIVE_RESOURCE_GUEST_OVERRIDE_RESET",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:print("LUNA_ACTIVE_RESOURCE_SYNTHETIC_UI_FAILURE",list(labels())[:30],flush=True)
        except Exception as diagnostic:print("LUNA_ACTIVE_RESOURCE_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
