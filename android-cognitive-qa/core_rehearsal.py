#!/usr/bin/env python3
"""Android-15 UI rehearsal of an APK-bundled GGUF. Only synthetic CI emulator data."""
import argparse
import hashlib
import json
import contextlib
import pathlib
import re
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from ui_rehearsal import adb, click, label, launch, need, snapshot, tap

APP = "org.luna.autonoma"
PRIVATE = "/data/user/0/" + APP
CACHE = PRIVATE + "/files/luna-gguf"
FILLER = "/data/local/tmp/luna-cog-qa-only-space"
MODEL = "Modelo en este móvil · guardado en este móvil"
FIRST = "Escribe una frase corta donde una linterna azul ayude a una nina llamada Elira. No expliques nada mas."
SECOND = "Continua esa historia con una frase nueva. Conserva el nombre y el color y pon la escena junto al rio."
NEGATIVE = "Inventa una frase breve sobre una mochila naranja que flota por el campo."
MIB = 1024 * 1024


def qa_root(script):
    return adb("shell", "su 0 sh -c " + shlex.quote(script))


def offline(settle_seconds=0):
    # Radio shutdown is asynchronous just after emulator boot. Never run inference
    # until the guest actually loses its default network; host egress remains isolated.
    deadline = time.monotonic() + settle_seconds
    observed = None
    while True:
        conn = adb("shell", "dumpsys", "connectivity")
        observed = re.search(r"^\s*Active default network:[ \t]*([^\r\n]+)", conn, re.I | re.M)
        # Netd can retain a cached default network ID. Check the kernel carrier
        # independently; no non-loopback interface may have the administrative UP flag.
        link_state = qa_root("ip -o link show")
        links = re.findall(r"^\d+:\s+([^@:\s]+)(?:@[^:\s]+)?:\s*<([^>]+)>", link_state, re.M)
        if links and any(name == "lo" for name, _ in links) and all(
                name == "lo" or "UP" not in flags.split(",") for name, flags in links):
            selected = observed and observed[1].strip().lower() not in ("none", "null")
            print(f"luna_cognitive_guest_nonloopback_down=PASS framework_cached_default={bool(selected)}", flush=True)
            return
        if observed and observed[1].strip().lower() in ("none", "null"):
            print("luna_cognitive_guest_no_default_network=PASS", flush=True)
            return
        if time.monotonic() >= deadline:
            value = "absent" if observed is None else (
                "selected" if observed[1].strip().isdigit() else "unrecognized")
            live = [name for name, flags in links if name != "lo" and "UP" in flags.split(",")]
            defaults = []
            for family in ("-4", "-6"):
                routes = qa_root("ip " + family + " route show table all")
                defaults.append(sum(line.startswith("default ") for line in routes.splitlines()))
            print(f"luna_guest_isolation_diagnostic active_links={live!r} default_route_counts={defaults!r}",
                  flush=True)
            raise RuntimeError(f"Android guest did not reach no-default-network (field={value})")
        time.sleep(2)


def installed_activity():
    raw = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
              "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", APP)
    component = next((s for s in raw.splitlines() if s.startswith(APP + "/")), "")
    if not component:
        raise RuntimeError("APK has no genuine Android launcher")
    return component


def restart(activity):
    adb("shell", "am", "force-stop", APP)
    launch(activity)
    need(("Enviar",), {APP}, timeout=30)


def nodes():
    return [n for n in snapshot() if n.get("package") == APP]


def edit():
    boxes = [n for n in nodes() if n.get("class") == "android.widget.EditText"]
    if len(boxes) != 1:
        raise RuntimeError("Expected one native compose box")
    return boxes[0]


def send(prompt):
    field = edit()
    if label(field).strip() not in ("", "Escribe a Luna"):
        raise RuntimeError("Previous draft unexpectedly nonempty before a fixture")
    tap(field)
    adb("shell", "input text " + shlex.quote(prompt.replace(" ", "%s")))
    if unicodedata.normalize("NFC", label(edit()).strip()) != prompt:
        raise RuntimeError("Android did not type the exact synthetic prompt")
    started = time.monotonic()
    click(("Enviar",), {APP})
    return started


def _decode_history(main, wal):
    if main is None:
        if wal:
            raise sqlite3.DatabaseError("WAL exists without a database")
        return []
    if not main.startswith(b"SQLite format 3\0"):
        raise sqlite3.DatabaseError("No complete SQLite header")
    if wal and (len(wal) < 32 or wal[:4] not in (b"\x37\x7f\x06\x82", b"\x37\x7f\x06\x83")):
        raise sqlite3.DatabaseError("No complete WAL header")
    with tempfile.TemporaryDirectory(prefix="luna-cog-synthetic-") as work:
        path = pathlib.Path(work) / "luna-local.db"
        path.write_bytes(main)
        if wal:
            pathlib.Path(str(path) + "-wal").write_bytes(wal)
        with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise sqlite3.DatabaseError("Copied database did not pass quick_check")
            return db.execute("SELECT id,uid,prompt,reply FROM turns ORDER BY id").fetchall()


def _stable_history(capture, *, attempts=4, pause=time.sleep):
    # Main/WAL are separate ADB transfers and can straddle a checkpoint.
    last_error = None
    for _ in range(attempts):
        first = capture()
        if first == capture():
            try:
                return _decode_history(*first)
            except sqlite3.DatabaseError as exc:
                last_error = exc
        pause(0.10)
    raise RuntimeError("Unable to read a stable and valid SQLite snapshot in the emulator") from last_error


def read_history():
    # QA only: callers validate their disposable emulator; no app file is changed.
    def capture():
        result = []
        for suffix in ("", "-wal"):
            p = subprocess.run(("adb", "exec-out", "su", "0", "cat",
                                PRIVATE + "/databases/luna-local.db" + suffix),
                               capture_output=True, timeout=15)
            absent_out = p.stdout.startswith(b"cat: ") and b"No such file or directory" in p.stdout
            if absent_out or b"No such file or directory" in p.stderr:
                result.append(None)
            elif p.returncode == 0:
                result.append(p.stdout)
            else:
                raise RuntimeError("Could not read the app's QA SQLite files through ADB")
        return tuple(result)
    return _stable_history(capture)


def normalized(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def words(s):
    return set(re.findall(r"[a-z]+", normalized(s)))


def semantic(rows):
    a, b = rows
    a_tokens, b_tokens = words(a[3]), words(b[3])
    return {"first_kept_name_color": {"elira", "azul", "linterna"} <= a_tokens,
            "second_kept_context_not_present_in_prompt": {"elira", "azul", "rio"} <= b_tokens,
            "not_a_repeat": normalized(a[3]).strip() != normalized(b[3]).strip(),
            "answer_not_a_prompt_echo": a[3] != FIRST and b[3] != SECOND
                and "no expliques nada" not in normalized(a[3]) and "conserva el nombre" not in normalized(b[3])}


def pss_kib():
    data = adb("shell", "dumpsys", "meminfo", APP, timeout=15)
    vals = [int(x) for x in re.findall(r"TOTAL PSS:\s*([0-9]+)", data)]
    if not vals:
        vals = [int(x) for x in re.findall(r"^\s*TOTAL\s+([0-9]+)", data, re.M)]
    return sum(vals)


def private_kib():
    result = qa_root("du -sk " + PRIVATE).split()
    if not result or not re.fullmatch(r"\d+", result[0]):
        raise RuntimeError("Cannot measure private app space in disposable emulator")
    return int(result[0])


def expected_model_file():
    raw = qa_root("find " + CACHE + " -maxdepth 1 -type f -name '*.gguf' -print")
    files = [s for s in raw.splitlines() if re.fullmatch(re.escape(CACHE)+r"/[A-Za-z0-9._-]+\.gguf", s)]
    if len(files) != 1:
        raise RuntimeError("Expected exactly one verified extracted GGUF matching the bundled asset")
    return files[0]


def require_no_model_copy():
    if qa_root(f"if test -e {shlex.quote(CACHE)}; then echo present; else echo absent; fi").strip() != "absent":
        raise RuntimeError("Direct APK inference created a private GGUF cache")


def live_editor_snapshot(phase, *, require_focus=False):
    for _ in range(3):
        current = snapshot()
        editors = [n for n in current if n.get("package") == APP
                   and n.get("class") == "android.widget.EditText"]
        if len(editors) == 1 and (not require_focus or editors[0].get("focused") == "true"):
            return current, editors[0]
        print(f"luna_chat_editor_wait phase={phase} nodes={len(current)} "
              f"packages={sorted({n.get('package') or '' for n in current})!r} "
              f"editors={len(editors)} focus={[n.get('focused') for n in editors]!r}", flush=True)
        time.sleep(0.35)
    raise RuntimeError(f"Synthetic editor did not appear in UI snapshots ({phase})")


def replace_synthetic_editor(expected, replacement, phase):
    # The prompt can wrap on screen. Select the whole editor instead of relying
    # on MOVE_END, which may move only to the end of one visual line.
    _, field = live_editor_snapshot(phase)
    if label(field).strip() != expected:
        raise RuntimeError(f"Synthetic editor did not contain expected pre-edit text ({phase})")
    if field.get("focused") == "true":
        focused = field
    else:
        tap(field)
        _, focused = live_editor_snapshot(phase + "-focus", require_focus=True)
    if focused.get("focused") != "true" or focused.get("enabled") != "true":
        raise RuntimeError(f"Synthetic editor lacks focus after tap ({phase}) "
                           f"focused={focused.get('focused')} enabled={focused.get('enabled')}")
    adb("shell", "input keycombination KEYCODE_CTRL_LEFT KEYCODE_A", timeout=10)
    if replacement:
        adb("shell", "input text " + shlex.quote(replacement.replace(" ", "%s")), timeout=10)
    else:
        adb("shell", "input keyevent KEYCODE_DEL", timeout=10)
    after, editor = live_editor_snapshot(phase + "-readback")
    result = label(editor).strip()
    print(f"luna_chat_editor_probe phase={phase} focused_before={focused.get('focused')} "
          f"focused_after={editor.get('focused')} "
          f"expected_len={len(replacement)} observed_len={len(result)} actual={result!r}", flush=True)
    if result != replacement and not (not replacement and result == "Escribe a Luna"):
        raise RuntimeError(f"Synthetic editor did not apply exact replacement ({phase})")
    return [n for n in after if n.get("package") == APP]


def calibrate_live_editor(activity):
    # Calibrate on the same APK, keyboard and wrapped text without starting inference.
    box = edit()
    if label(box).strip() not in ("", "Escribe a Luna"):
        raise RuntimeError("Editor is not initially empty for input calibration")
    tap(box)
    adb("shell", "input text " + shlex.quote(FIRST.replace(" ", "%s")), timeout=10)
    base = read_history()
    replace_synthetic_editor(FIRST, FIRST + "BORRADORQA", "idle")
    replace_synthetic_editor(FIRST + "BORRADORQA", "", "reset")
    if read_history() != base:
        raise RuntimeError("Idle editor calibration changed persisted history")
    restart(activity)
    print("luna_chat_idle_editor_calibration=PASS", flush=True)


LOCAL_REJECTION = {
    "El modelo copió tu solicitud. Conservé tu borrador.": "request_copy",
    "El modelo no respondió a tu pregunta. Conservé tu borrador.": "unresponsive",
    "El motor no devolvió texto. Conservé tu borrador.": "empty_generation",
}


def rejection_snapshot(current, expected_draft):
    """Report only exact app statuses, from the same UI snapshot as the controls."""
    matches = {LOCAL_REJECTION[label(n)] for n in current
               if n.get("class") == "android.widget.TextView" and label(n) in LOCAL_REJECTION}
    buttons = [n for n in current if n.get("class") == "android.widget.Button" and label(n) == "Enviar"]
    editors = [n for n in current if n.get("class") == "android.widget.EditText"]
    if len(matches) != 1 or len(buttons) != 1 or buttons[0].get("enabled") != "true":
        return None
    if len(editors) != 1 or unicodedata.normalize("NFC", label(editors[0])) != expected_draft:
        return None
    return next(iter(matches))


def infer(prompt, timeout, *, diagnose=False, check_live_edit=False, rejection_prior=None,
          after_send=None):
    started = send(prompt)
    if after_send is not None:
        after_send()
    measured = []
    end = started + timeout
    stages = ("Procesando en el móvil…", "Preparando el modelo local…",
              "Generando con el modelo local…", "Liberando el modelo local…", MODEL)
    prior_stage = None
    live_edit_checked = False
    expected_draft = prompt + "BORRADORQA"
    while time.monotonic() < end:
        measured.append(pss_kib())
        current = nodes()
        visible = {label(n).strip() for n in current}
        if diagnose:
            stage = next((name for name in stages if name in visible), "other")
            if stage != prior_stage:
                print(f"luna_chat_elapsed_s={time.monotonic() - started:.2f} ui_stage={stage}", flush=True)
                prior_stage = stage
        if check_live_edit and not live_edit_checked and stages[2] in visible:
            start_edit = time.monotonic()
            snapshot_after_typing = replace_synthetic_editor(prompt, expected_draft, "generating")
            if stages[2] not in {label(n).strip() for n in snapshot_after_typing}:
                raise RuntimeError("Live editor probe did not overlap native generation")
            live_edit_checked = True
            print(f"luna_chat_draft_edit_during_native_generation=PASS elapsed_probe_s={time.monotonic()-start_edit:.2f}", flush=True)
        if rejection_prior is not None and not check_live_edit:
            terminal = rejection_snapshot(current, prompt)
            if terminal is not None:
                rows = read_history()
                if rows != rejection_prior:
                    raise RuntimeError("Known local rejection changed prior history")
                print(f"luna_chat_local_rejection={terminal} send_enabled=true "
                      f"draft=retained unchanged_rows={len(rows)}", flush=True)
                raise RuntimeError(f"Local reply rejected: {terminal}; no answer was saved")
        allowed_draft = (expected_draft,) if check_live_edit else ("", "Escribe a Luna")
        if MODEL in visible and label(edit()).strip() in allowed_draft:
            if check_live_edit and not live_edit_checked:
                raise RuntimeError("Model completed without an overlapping live editor check")
            rows = read_history()
            if rows and rows[-1][2] == prompt and rows[-1][3].strip():
                elapsed = round(time.monotonic() - started, 2)
                if not max(measured):
                    raise RuntimeError("Inference returned but no process PSS observed")
                print(f"luna_cognitive_neural_saved=true elapsed_observed_s={elapsed} peak_sampled_pss_kib={max(measured)} samples={len(measured)}", flush=True)
                if check_live_edit:
                    print("luna_chat_draft_survives_saved_neural_answer=PASS", flush=True)
                return rows
        time.sleep(0.35)
    if diagnose:
        visible = {label(n).strip() for n in nodes()}
        try:
            draft = label(edit()).strip()
            draft_state = "retained" if draft == prompt else (
                "empty" if draft in ("", "Escribe a Luna") else "other")
        except RuntimeError:
            draft_state = "editor_missing"
        rows = read_history()
        errors = {
            "ram": "ram física disponible insuficiente",
            "thermal": "demasiado caliente",
            "thermal_engine": "dispositivo está caliente",
            "integrity": "no alineada o no verificada",
            "native": "no se pudo cargar el motor",
            "generic": "no se pudo responder",
            "prompt": "mensaje supera el límite",
        }
        flags = sorted(key for key, fragment in errors.items()
                       if any(fragment in text.casefold() for text in visible))
        print(f"luna_chat_timeout persisted_rows={len(rows)} last_prompt_matches={bool(rows and rows[-1][2] == prompt)} "
              f"draft={draft_state} route_label_visible={MODEL in visible} "
              f"ui_errors={flags!r} stages={[name for name in stages if name in visible]!r}", flush=True)
        for line in adb("logcat", "-d", "-s", "LunaAssetQA:I", "*:S", check=False).splitlines():
            if re.search(r"LunaAssetQA: (?:checksum_ms=\d+|native_ms=\d+ threads=\d+|phase=[a-z_]+ elapsed_ms=\d+ tokens=\d+)$", line):
                print(line, flush=True)
    raise RuntimeError("Timed out before both the actual local model route and synthetic saved reply")


def sha_and_size(path):
    out = qa_root("sha256sum " + shlex.quote(path) + " && stat -c %s " + shlex.quote(path)).splitlines()
    return out[0].split()[0], int(out[-1])


def free_data_kib():
    out = adb("shell", "df -k /data").strip().splitlines()[-1].split()
    if len(out) < 6 or not out[-3].isdigit():
        raise RuntimeError("Could not measure validated private /data capacity")
    return int(out[-3])


def check_low_space(activity, model, prior, expected_digest):
    hidden = model + ".qa-held"
    adb("shell", "am", "force-stop", APP)
    freeze = free_data_kib()
    reserved = 300 * 1024
    if freeze <= reserved + 4*1024:
        raise RuntimeError("Synthetic emulator lacks initial headroom for controlled low-space case")
    try:
        # Keep the byte-exact existing private cache intact in a same-filesystem QA-only sibling.
        qa_root(f"set -e; test ! -e {shlex.quote(hidden)}; test ! -e {FILLER}; "
                f"mv {shlex.quote(model)} {shlex.quote(hidden)}; "
                f"if command -v fallocate >/dev/null; then fallocate -l {(freeze - reserved)*1024} {FILLER}; "
                f"else dd if=/dev/zero of={FILLER} bs=1M count={(freeze - reserved)//1024}; fi")
        if not 96*1024 < free_data_kib() < 375*1024:
            raise RuntimeError("Unsafe or ineffective synthetic disk-fill bound")
        restart(activity)
        sent = time.monotonic()
        # Some builds may fail on eager model check; valid user proof requires native draft + Send.
        send(NEGATIVE)
        deadline = sent + 50
        observed = ""
        while time.monotonic() < deadline:
            labels = [label(n).strip() for n in nodes()]
            observed = next((t for t in labels if ("espacio" in normalized(t)
                                                   and t not in (FIRST, SECOND, NEGATIVE))), "")
            if observed and label(edit()).strip() == NEGATIVE:
                break
            time.sleep(0.35)
        if not observed:
            raise RuntimeError("No visible no-space failure; cannot claim safe protected handling")
        if label(edit()).strip() != NEGATIVE or read_history() != prior:
            raise RuntimeError("Low-space failure modified draft or persisted history")
        exists = qa_root(f"if test -f {shlex.quote(model)}; then echo installed; else echo absent; fi").strip()
        if exists != "absent":
            raise RuntimeError("Failed model publication exposed a partial final GGUF")
        if sha_and_size(hidden) != expected_digest:
            raise RuntimeError("Previously verified cache was mutated during failure")
        print("luna_cognitive_insufficient_space_closed_draft_and_history_preserved=PASS", flush=True)
    finally:
        adb("shell", "am", "force-stop", APP)
        qa_root(f"rm -f {FILLER}; if test -f {shlex.quote(hidden)}; then "
                f"mv -f {shlex.quote(hidden)} {shlex.quote(model)}; fi")
    if sha_and_size(model) != expected_digest or read_history() != prior:
        raise RuntimeError("Synthetic QA recovery did not restore original cache/history")
    print("luna_cognitive_disk_failure_cleanup_and_original_cache_exact=PASS", flush=True)


def check_native_tool_routes(activity, prior):
    # Exercise exact decimal arithmetic and the restored 1.2.2 capability report via Send.
    # Run after the generative checks so these fixtures cannot prime the model.
    restart(activity)
    fixtures = [
        ("/calcular (53+12)*3/4", lambda r: r.strip() == "= 48,75", "calculator_decimal"),
        ("Que puedes hacer sin Internet",
         lambda r: all(s in normalized(r) for s in (
             "todavia no he probado", "respaldo externo no esta habilitado",
             "no hago busquedas automaticas")),
         "capabilities_local_only"),
    ]
    baseline = prior
    for prompt, answer_ok, marker in fixtures:
        send(prompt)
        need(("Herramienta local · guardado en este móvil",), {APP}, timeout=30)
        saved = read_history()
        if (len(saved) != len(baseline) + 1 or saved[:-1] != baseline
                or saved[-1][2] != prompt or not answer_ok(saved[-1][3])):
            raise RuntimeError(f"Native tool failed exact output or modified prior turns: {marker}")
        restart(activity)
        if read_history() != saved:
            raise RuntimeError(f"Native tool result was lost after restart: {marker}")
        print(f"luna_cognitive_native_{marker}_exact_persisted=PASS", flush=True)
        baseline = saved


def check_private_facts(activity):
    # Synthetic local record only, no interaction with the model.
    baseline = read_history()
    file = PRIVATE + "/no_backup/luna-confirmed-facts.v1"
    name, old, updated = "CasoQA67", "ClaveFicticia793", "Correccion842"
    def open_form():
        click(("Opciones",), {APP})
        click(("Datos privados confirmados",), {APP})
    def fill(hint, value):
        control = need((hint,), {APP})
        tap(control)
        adb("shell", "input text " + shlex.quote(value))
        need((value,), {APP})
        ime = adb("shell", "dumpsys", "input_method")
        if "mInputShown=true" in ime or "mIsInputViewShown=true" in ime:
            adb("shell", "input", "keyevent", "4")
        # Wait for the keyboard to settle, then assert exact field and use fresh button bounds.
        time.sleep(0.7)
        field = need((value,), {APP})
        if field.get("class") != "android.widget.EditText":
            raise RuntimeError("The exact fixture did not remain in the private editor")
    def save(value, title):
        fill("Etiqueta del dato", name)
        fill("Dato que quieres guardar", value)
        click(("Guardar",), {APP})
        need((title,), {APP})
        click(("Confirmar",), {APP})
        need(("Dato cifrado guardado en este móvil.",), {APP})
    restart(activity)
    open_form()
    save(old, "Guardar dato nuevo")
    restart(activity)
    open_form()
    fill("Etiqueta del dato", name)
    click(("Consultar",), {APP})
    need((name + ": " + old,), {APP})
    click(("Cerrar",), {APP})
    open_form()
    save(updated, "Corregir dato guardado")
    old_snapshot = subprocess.run(("adb", "exec-out", "su", "0", "cat", file),
                                  capture_output=True, timeout=15, check=True).stdout
    if len(old_snapshot) < 46 or any(s.encode() in old_snapshot for s in (name, old, updated)):
        raise RuntimeError("The synthetic local fact was not present as encrypted bytes")
    restart(activity)
    open_form()
    fill("Etiqueta del dato", name)
    click(("Consultar",), {APP})
    need((name + ": " + updated,), {APP})
    if read_history() != baseline:
        raise RuntimeError("Private fact commands changed existing chat history")
    print("luna_cognitive_confirmed_facts_keystore_correction_and_restart=PASS", flush=True)
    # Flip an authentication-tag byte in the disposable fixture, not user data.
    # Preserve the exact encrypted original and restore it even if the UI check fails.
    altered = old_snapshot[:-1] + bytes([old_snapshot[-1] ^ 1])
    staged = "/data/local/tmp/luna-qa-private-fact-fixture"
    def replace_fixture(payload):
        with tempfile.TemporaryDirectory(prefix="luna-fact-fixture-") as work:
            local = pathlib.Path(work) / "fixture.bin"
            local.write_bytes(payload)
            adb("push", str(local), staged)
        try:
            qa_root("cat " + shlex.quote(staged) + " > " + shlex.quote(file))
        finally:
            adb("shell", "rm", "-f", staged)
    def fact_bytes():
        return subprocess.run(("adb", "exec-out", "su", "0", "cat", file),
                              capture_output=True, timeout=15, check=True).stdout
    adb("shell", "am", "force-stop", APP)
    try:
        replace_fixture(altered)
        restart(activity)
        open_form()
        fill("Etiqueta del dato", name)
        click(("Consultar",), {APP})
        need(("No se pudo leer el registro privado. No se modificó.",), {APP})
        if fact_bytes() != altered or read_history() != baseline:
            raise RuntimeError("Tampered local facts or existing chat were changed during rejection")
    finally:
        adb("shell", "am", "force-stop", APP)
        replace_fixture(old_snapshot)
    restart(activity)
    open_form()
    fill("Etiqueta del dato", name)
    click(("Consultar",), {APP})
    need((name + ": " + updated,), {APP})
    if fact_bytes() != old_snapshot or read_history() != baseline:
        raise RuntimeError("Restored synthetic private bytes or history did not match exactly")
    print("luna_cognitive_fact_tamper_rejected_fixture_restored=PASS", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-sha", required=True)
    parser.add_argument("--model-size", required=True, type=int)
    parser.add_argument("--turn-timeout", type=int, default=190)
    parser.add_argument("--facts-only", action="store_true")
    parser.add_argument("--direct-asset", action="store_true")
    parser.add_argument("--check-live-edit", action="store_true")
    parser.add_argument("--expected-prior-history", type=pathlib.Path)
    a = parser.parse_args()
    if a.check_live_edit and not a.direct_asset:
        parser.error("--check-live-edit requires --direct-asset")
    if a.direct_asset and a.facts_only:
        parser.error("--direct-asset and --facts-only are mutually exclusive")
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Refusing to run fixture-only app-private checks outside Android 15 emulator")
    guest_mem = int(re.search(r"^MemTotal:\s+([0-9]+)", adb("shell", "cat", "/proc/meminfo"), re.M)[1])
    if not 3*1024*1024 <= guest_mem <= 4400*1024:
        raise RuntimeError(f"Incorrect RAM profile for nominal 4 GiB Android guest: {guest_mem}")
    print(f"luna_cognitive_guest_mem_kib={guest_mem}", flush=True)
    offline(settle_seconds=60)
    activity = installed_activity()
    if a.facts_only:
        check_private_facts(activity)
        offline()
        return
    before = private_kib()
    free_before = free_data_kib()
    restart(activity)
    need(("Modelo incluido · sin Internet",), {APP}, prefix=True, timeout=45)
    prior = [tuple(row) for row in json.loads(a.expected_prior_history.read_text())] if a.expected_prior_history else []
    if read_history() != prior or (a.expected_prior_history and not prior):
        raise RuntimeError("Installed chat history differs from the synthetic baseline")
    if prior:
        print("luna_signed_release_legacy_rows_preserved_before_inference=PASS", flush=True)
    if a.direct_asset:
        require_no_model_copy()
    if a.check_live_edit:
        calibrate_live_editor(activity)
    first = infer(FIRST, a.turn_timeout, diagnose=a.direct_asset, check_live_edit=a.check_live_edit)
    if len(first) != len(prior) + 1 or first[:-1] != prior:
        raise RuntimeError("Expected exactly one new persisted model turn")
    if a.direct_asset:
        require_no_model_copy()
        print(f"luna_chat_direct_asset_private_before_kib={before} private_after_first_kib={private_kib()}", flush=True)
    else:
        cache = expected_model_file()
        expected = (a.model_sha, a.model_size)
        if sha_and_size(cache) != expected:
            raise RuntimeError("Installed model was not byte-identical to the embedded GGUF")
        print(f"luna_cognitive_embedded_model_extraction_bytes={a.model_size} app_private_before_kib={before} "
              f"app_private_after_first_kib={private_kib()} data_free_before_kib={free_before} "
              f"data_free_after_first_kib={free_data_kib()}", flush=True)
    restart(activity)
    if read_history() != first:
        raise RuntimeError("First model turn lost after real force-stop/relaunch")
    need((FIRST,), {APP}, timeout=20)
    need((first[-1][3],), {APP}, timeout=20)
    rows = infer(SECOND, a.turn_timeout, diagnose=a.direct_asset)
    if len(rows) != len(prior) + 2 or rows[:-1] != first:
        raise RuntimeError("Second model reply replaced prior recorded turns")
    verdict = semantic(rows[-2:])
    print(f"luna_cognitive_semantic_assertions={verdict!r}", flush=True)
    if not all(verdict.values()):
        print(f"luna_cognitive_failed_synthetic_answers={[r[3] for r in rows]!r}", flush=True)
    restart(activity)
    if read_history() != rows:
        raise RuntimeError("SQLite history changed after second force-stop")
    need((SECOND,), {APP}, timeout=20)
    need((rows[-1][3],), {APP}, timeout=20)
    print("luna_cognitive_model_turns_persist_after_restart=PASS", flush=True)
    if a.direct_asset:
        if not all(verdict.values()):
            raise RuntimeError("Direct APK inference did not preserve the synthetic context")
        require_no_model_copy()
        offline()
        print("luna_android_asset_chat_two_turns_restarted_no_copy=PASS", flush=True)
        return
    check_low_space(activity, cache, rows, expected)
    check_native_tool_routes(activity, rows)
    check_private_facts(activity)
    offline()
    if not all(verdict.values()):
        raise RuntimeError("Neural inference verified but Spanish continuity acceptance failed")


if __name__ == "__main__":
    main()
