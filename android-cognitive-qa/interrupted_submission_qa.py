#!/usr/bin/env python3
"""Compare durable history and the submitted draft across a disposable Android process stop."""
import argparse
import base64
import subprocess
import time

from core_rehearsal import (APP, PRIVATE, adb, click, edit, installed_activity, label, launch, need,
                            offline, qa_root, read_history, require_no_model_copy, restart, send)
from explicit_comparison_rehearsal import guest


PROMPT = ("Redacta un aviso nuevo en dos frases sobre un taller de ceramica. "
          "Di que sera en la biblioteca municipal el jueves a las 16:30.")


def app_pid():
    # Keep adb transport failures fatal. Unlike pidof, a successful process
    # listing also exits zero when the exact app process is not present.
    rows = adb("shell", "ps", "-A", "-o", "PID,NAME").splitlines()
    if not rows or rows[0].split() != ["PID", "NAME"]:
        raise AssertionError("Unexpected Android process listing")
    matches = []
    for row in rows[1:]:
        parts = row.split(None, 1)
        if len(parts) != 2 or not parts[0].isdigit():
            raise AssertionError("Invalid Android process row")
        if parts[1] == APP:
            matches.append(parts[0])
    if len(matches) > 1:
        raise AssertionError("More than one exact Luna process")
    return matches[0] if matches else ""


def count_events():
    text = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S")
    lines = [line.strip() for line in text.splitlines()]
    return (sum(x.startswith("native=1 ") for x in lines),
            sum(x.startswith("phase=decode_done ") for x in lines))


RECORD = PRIVATE + "/no_backup/luna-submitted-draft.v1"


def encrypted_record(path=RECORD):
    p = subprocess.run(("adb", "exec-out", "su", "0", "cat", path),
                       check=True, capture_output=True, timeout=15)
    data = p.stdout
    if not data.startswith(b"LUNADRF\x01") or not 54 < len(data) < 6500:
        raise AssertionError("Missing or unrecognized no-backup draft record")
    if PROMPT.encode("utf-8") in data or b"taller de ceramica" in data:
        raise AssertionError("Synthetic draft was found in the clear")
    return data


def main(resubmit_timeout):
    guest()
    offline()
    activity = installed_activity()
    restart(activity)
    previous = read_history()
    if not previous or any(row[2] == PROMPT for row in previous):
        raise AssertionError("Expected earlier synthetic history without the interruption case")
    before = count_events()
    send(PROMPT)
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline and count_events()[0] == before[0]:
        time.sleep(0.20)
    if count_events() != (before[0]+1,before[1]):
        raise AssertionError("No uncompleted native generation observed for interruption")
    old_pid = app_pid()
    if not old_pid:
        raise AssertionError("Expected a live Luna process")
    adb("shell","am","force-stop",APP)
    events = count_events()
    if app_pid():
        raise AssertionError("The Android process did not stop")
    stopped = read_history()
    if events[1] != before[1] or stopped != previous:
        raise AssertionError("The chosen interruption did not precede response commit; no draft-loss verdict")
    launch(activity)
    need(("Enviar",), {APP}, timeout=30)
    reopened = read_history()
    restored = label(edit()).strip() == PROMPT
    new_pid = app_pid()
    if not new_pid or new_pid == old_pid or reopened != previous:
        raise AssertionError("Expected a new process and exact preserved completed history")
    time.sleep(1.0)
    if count_events() != events or read_history() != previous:
        raise AssertionError("The interrupted request was automatically submitted")
    print(f"LUNA_PROCESS_STOP_OBSERVED history_unchanged=true auto_resubmitted=false draft_retained={restored}",flush=True)
    require_no_model_copy()
    offline()
    if not restored:
        raise AssertionError("A submitted draft was lost across process death")
    need(("Recuperé el borrador enviado. Revísalo antes de volver a enviarlo.",), {APP})
    first_ciphertext = encrypted_record()
    print("LUNA_PROCESS_STOP_DRAFT_RECOVERY_PASS",flush=True)

    # The exact original prompt runs once only on explicit resubmission.
    click(("Enviar",), {APP})
    need(("Modelo en este móvil · guardado en este móvil",), {APP}, timeout=resubmit_timeout)
    committed = read_history()
    if len(committed)!=len(previous)+1 or committed[:len(previous)] != previous or committed[-1][2]!=PROMPT:
        raise AssertionError("Expected exactly one new committed turn after explicit send")
    second_ciphertext=encrypted_record()
    if second_ciphertext==first_ciphertext:
        raise AssertionError("Explicit new send reused the prior encrypted draft record")
    events=count_events()
    restart(activity)
    if label(edit()).strip() not in ("", "Escribe a Luna") or read_history()!=committed or count_events()!=events:
        raise AssertionError("A committed submission was shown or sent again")
    print("LUNA_COMMITTED_DRAFT_NOT_RESTORED_PASS",flush=True)

    # Deliberately corrupt the authentication tag in the disposable emulator only.
    changed=second_ciphertext[:-1]+bytes([second_ciphertext[-1]^1])
    encoded=base64.b64encode(changed).decode("ascii")
    adb("shell","am","force-stop",APP)
    qa_root(f"printf '%s' '{encoded}' | base64 -d > '{RECORD}'")
    launch(activity)
    need(("No se pudo leer el borrador protegido. Luna no lo sobrescribió.",), {APP}, timeout=30)
    need(("Enviar",), {APP}, timeout=15)
    send("Calcula 24 + 6")
    need(("No se pudo proteger el borrador. Luna no inició la respuesta.",), {APP}, timeout=30)
    if encrypted_record()!=changed or read_history()!=committed or count_events()!=events:
        raise AssertionError("Unauthenticated record or completed history was changed")
    offline()
    print("LUNA_CORRUPT_DRAFT_PRESERVED_NO_REPLAY_PASS",flush=True)

    click(("Recuperación de borrador",), {APP})
    click(("Cancelar",), {APP})
    if encrypted_record()!=changed or read_history()!=committed:
        raise AssertionError("Cancel changed the damaged draft or chat history")
    # An occupied archive must survive a second isolation attempt unchanged.
    archive = RECORD + ".invalid"
    archive_fixture = base64.b64encode(second_ciphertext).decode("ascii")
    qa_root(f"printf '%s' '{archive_fixture}' | base64 -d > '{archive}'")
    click(("Recuperación de borrador",), {APP})
    click(("Conservar aparte",), {APP})
    need(("No se pudo apartar el borrador. Luna no borró ningún archivo.",), {APP}, timeout=30)
    if (encrypted_record(archive) != second_ciphertext or encrypted_record() != changed
            or read_history() != committed or count_events() != events):
        raise AssertionError("An occupied archive altered a draft, history, or inference count")
    qa_root(f"rm -- '{archive}'")  # Only the synthetic archive created above.
    print("LUNA_OCCUPIED_DRAFT_ARCHIVE_PRESERVED_PASS", flush=True)

    click(("Recuperación de borrador",), {APP})
    click(("Conservar aparte",), {APP})
    need(("Conservé el archivo aparte. Puedes volver a enviar.",), {APP}, timeout=30)
    if encrypted_record(RECORD+".invalid")!=changed or read_history()!=committed:
        raise AssertionError("Explicit isolation did not preserve the damaged bytes and history")
    if label(edit()).strip() != "Calcula 24 + 6":
        raise AssertionError("New editable text changed during draft isolation")
    click(("Enviar",), {APP})
    need(("Herramienta local · guardado en este móvil",), {APP}, timeout=30)
    final=read_history()
    if (len(final)!=len(committed)+1 or final[:-1]!=committed or final[-1][2]!="Calcula 24 + 6"
            or "= 30" not in final[-1][3] or count_events()!=events
            or encrypted_record(RECORD+".invalid")!=changed):
        raise AssertionError("Explicit recovery did not restore local chat or touched prior bytes")
    restart(activity)
    if read_history()!=final or label(edit()).strip() not in ("", "Escribe a Luna") or count_events()!=events:
        raise AssertionError("Explicit recovery produced an unexpected replay after restart")
    print("LUNA_CORRUPT_DRAFT_ISOLATION_USER_CONFIRMED_PASS",flush=True)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--resubmit-timeout", type=int, choices=(70, 120), default=70)
    main(cli.parse_args().resubmit_timeout)
