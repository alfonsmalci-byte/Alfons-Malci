"""Cumulative same-APK Android15 integration: DOCX private path, reference/check + model.
The single neural prompt tests observed execution and persisted reply only, not meaning or accuracy.
Synthetic document, history, and query; no phone/owner state or provider."""
import pathlib,sys,re,time
from core_rehearsal import (APP,adb,edit,installed_activity,offline,read_history,
    replace_synthetic_editor,restart,require_no_model_copy)
from explicit_comparison_rehearsal import guest
from quality_candidate_ui_qa import exercise
from ui_rehearsal import find,need,tap,snapshot,label
from docx_preview_ui_qa import (create_fixtures,preview_pick,preview_text,protected_draft,
    preserved,NAMES,DRAFT,DOCX)
from docx_literal_line_ui_qa import open_tool,compare,type_query

QUERY="CONSULTA_PRIVADA_INTEGRACION_QA"
PROMPT=("Texto de referencia: Informe de prueba: La caja N17 contiene 6 litros. "
        "La caja R22 contiene 9 litros. No se registra el peso. Segun el texto, "
        "Es cierto que la caja N17 contiene 9 litros? Explica tu respuesta.")
def no_document(rows):
    forbidden=(DOCX,QUERY,"OCULTO_DIRECTO_QA","OCULTO_HEREDADO_QA","INSERCION_QA")
    assert not any(t in str(rows) for t in forbidden),"Private document/query entered history"
def main(apk):
    guest();offline()
    assert f"package:{APP}" not in adb("shell","pm","list","packages",APP)
    create_fixtures()
    adb("install",str(apk),timeout=240)
    activity=installed_activity();restart(activity);assert not read_history()
    initial,calc=exercise("cumulative_calc_before","calcula 6+7",False)
    assert calc is not None and "13" in calc
    saved_draft=protected_draft()
    tap(edit());adb("shell","input","text",DRAFT);assert label(edit()).strip()==DRAFT
    ime=adb("shell","dumpsys","input_method")
    if re.search(r"\b(?:mInputShown|mIsInputViewShown|mShowRequested)=true\b",ime) or any("inputmethod" in (n.get("package") or "") for n in snapshot()):
        adb("shell","input","keyevent","4")
    need(("Adjuntar",),{APP})
    # One real SAF path on the cumulative *model-bearing* APK.
    preview_pick("docx",NAMES["docx"]);shown=preview_text("Word DOCX local",DOCX)
    assert "Puede incluir texto oculto por el formato" in shown
    open_tool()
    compare(DOCX,"Coincidencias de línea exacta: 1.",("Primera línea extraída: 1.",))
    type_query(QUERY)
    adb("shell","input","keyevent","KEYCODE_HOME");time.sleep(.6)
    adb("shell","am","start","--activity-reorder-to-front","-n",activity)
    need(("Adjuntar",),{APP},timeout=20)
    assert find(("Contraste literal local","Lectura local sin chat"),{APP},timeout=2) is None
    assert not any(QUERY in label(n) for n in snapshot() if n.get("package")==APP)
    preserved(initial,saved_draft);no_document(initial);require_no_model_copy()
    print("LUNA_CUMULATIVE_DOCX_TO_CHAT_NO_WRITE_PASS",flush=True)
    # Clear only the exact synthetic unsent main editor; not user or stored state.
    replace_synthetic_editor(DRAFT,"","cumulative-fixture-ready")
    rows,reply=exercise("cumulative_reference",PROMPT,False)
    assert reply is not None and reply.startswith("No, el texto contradice")
    assert "La caja N17 contiene 6 litros." in reply
    assert "No he comprobado su veracidad fuera del texto." in reply
    assert rows[:-1]==initial
    no_document(rows);require_no_model_copy()
    restart(activity);assert read_history()==rows
    print("LUNA_CUMULATIVE_REFERENCE_REOPEN_PASS",flush=True)
    # Same pinned model as previous experiments. Observe a genuine local generation
    # after unrelated reference/preview. No test of the semantic answer.
    neural_rows,neural_reply=exercise("cumulative_neural_observation","Para que sirve un termometro?",True)
    assert neural_reply is not None and neural_reply.strip() and neural_rows[:-1]==rows,\
        "Integrated local model did not persist a reply"
    no_document(neural_rows)
    restart(activity);assert read_history()==neural_rows
    assert find(("Lectura local sin chat","Contraste literal local"),{APP},timeout=2) is None
    print("LUNA_CUMULATIVE_NEURAL_PERSISTENCE_ONLY_PASS",flush=True)
    final,calc=exercise("cumulative_calc_after","calcula 17+35*2",False)
    assert calc is not None and "87" in calc and final[:-1]==neural_rows
    no_document(final);restart(activity);assert read_history()==final
    guest();offline();print("LUNA_CUMULATIVE_CROSS_PATH_REOPEN_PASS",flush=True)
if __name__=="__main__":
    try:main(pathlib.Path(sys.argv[1]).resolve(strict=True))
    except Exception:
        try:print("CUMULATIVE_SYNTHETIC_UI_FAILURE",[(n.get("package"),label(n)[:160]) for n in snapshot() if label(n)][:30],flush=True)
        except Exception as diagnostic:print("CUMULATIVE_UI_DIAGNOSTIC_LIMIT",type(diagnostic).__name__,flush=True)
        raise
