#!/usr/bin/env python3
"""Check recovery in a release build without any internal tracing hooks."""
import base64
import re
import time
from core_rehearsal import (APP, adb, click, edit, installed_activity, label, launch, need,
                            offline, qa_root, read_history, require_no_model_copy, restart, send)
from explicit_comparison_rehearsal import guest, turn
from interrupted_submission_qa import RECORD, encrypted_record


PROMPT=("Redacta un aviso nuevo en dos frases sobre un taller de ceramica. "
        "Di que sera en la biblioteca municipal el jueves a las 16:30.")
SAVED="Modelo en este móvil · guardado en este móvil"


def pid():
    result=adb("shell","ps","-A","-o","PID,NAME")
    if result.splitlines()[0].split()!=["PID","NAME"]:
        raise AssertionError("Unexpected Android process listing")
    return [int(x) for x in re.findall(r"^\s*(\d+)\s+"+re.escape(APP)+r"$",result,re.M)]


def check_occupied_archive(activity, history):
    archive = RECORD + ".invalid"
    original = encrypted_record()
    damaged = original[:-1] + bytes([original[-1] ^ 1])
    adb("shell", "am", "force-stop", APP)
    for path, data in ((RECORD, damaged), (archive, original)):
        encoded = base64.b64encode(data).decode("ascii")
        qa_root(f"printf '%s' '{encoded}' | base64 -d > '{path}'")
    launch(activity)
    need(("No se pudo leer el borrador protegido. Luna no lo sobrescribió.",), {APP}, timeout=30)
    click(("Recuperación de borrador",), {APP})
    click(("Conservar aparte",), {APP})
    need(("No se pudo apartar el borrador. Luna no borró ningún archivo.",), {APP}, timeout=30)
    if encrypted_record() != damaged or encrypted_record(archive) != original or read_history() != history:
        raise AssertionError("Isolation with an occupied archive changed either draft or history")
    qa_root(f"rm -- '{archive}'")  # Only the synthetic archive created above.
    click(("Recuperación de borrador",), {APP})
    click(("Conservar aparte",), {APP})
    need(("Conservé el archivo aparte. Puedes volver a enviar.",), {APP}, timeout=30)
    if encrypted_record(archive) != damaged or read_history() != history:
        raise AssertionError("The explicit recovery did not retain the damaged draft")
    print("LUNA_CLEAN_OCCUPIED_DRAFT_ARCHIVE_PRESERVED_PASS", flush=True)


def main():
    guest()
    offline()
    activity=installed_activity()
    restart(activity)
    prior=read_history()
    if not prior:
        raise AssertionError("Expected earlier stock Android UI chat data")
    send(PROMPT)
    need(("Generando con el modelo local…",), {APP},timeout=55)
    original=pid()
    if len(original)!=1:
        raise AssertionError("Luna process not observed")
    adb("shell","am","force-stop",APP)
    if pid() or read_history()!=prior:
        raise AssertionError("Did not observe a process stop before any new response was committed")
    launch(activity)
    need(("Recuperé el borrador enviado. Revísalo antes de volver a enviarlo.",),{APP},timeout=25)
    need(("Enviar",),{APP})
    reopened=pid()
    time.sleep(2)
    if len(reopened)!=1 or reopened==original or label(edit()).strip()!=PROMPT or read_history()!=prior:
        raise AssertionError("The exact draft did not reopen without changing history")
    click(("Enviar",),{APP})
    need((SAVED,),{APP},timeout=150)
    confirmed=read_history()
    if len(confirmed)!=len(prior)+1 or confirmed[:-1]!=prior or confirmed[-1][2]!=PROMPT:
        raise AssertionError("Expected exactly one new row after explicit resubmission")
    restart(activity)
    if label(edit()).strip() not in ("","Escribe a Luna") or read_history()!=confirmed:
        raise AssertionError("A committed submission was shown or sent again")
    check_occupied_archive(activity, confirmed)
    turn(activity,"Calcula 24 + 6","= 30",())
    require_no_model_copy()
    offline()
    print("LUNA_CLEAN_BUILD_DRAFT_RECOVERY_AND_MANUAL_SEND_PASS",flush=True)


if __name__=="__main__":
    main()
