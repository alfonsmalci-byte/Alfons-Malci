#!/usr/bin/env python3
"""Exercise the Android submit/persist path with controlled, debug-only model faults."""
import pathlib
import sys

OK = "Explica para que sirve una brujula roja"
EMPTY = "Describe una lampara amarilla en el patio"
STOP = "Describe un molino verde al amanecer"
ECHO = "Describe un reloj azul en la plaza"
REPLY = "Una brújula indica el norte magnético."
SOURCE = pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma/MainActivity.java")


def inject():
    original = SOURCE.read_text(encoding="utf-8")
    marker = "            LunaBrain.Answerer external=allowExternal?"
    assert original.count(marker) == 1, "The submit injection seam moved"
    fixture = """            // Inserted only into a disposable CI debug build, never checked into the app.
            if (BuildConfig.DEBUG && java.util.Set.of("%s","%s","%s","%s").contains(text)) {
                java.util.concurrent.atomic.AtomicInteger sample=new java.util.concurrent.atomic.AtomicInteger();
                local=ignored->{
                    int attempt=sample.incrementAndGet();
                    String kind=text.equals("%s")?"recover":text.equals("%s")?"empty":text.equals("%s")?"echo":"cancel";
                    android.util.Log.i("LunaEmptyFaultQA",kind+":"+attempt);
                    if(kind.equals("cancel"))throw new java.io.InterruptedIOException("Operación cancelada.");
                    if(kind.equals("empty")||attempt==1)throw new LunaBrain.EmptyAnswer();
                    if(kind.equals("echo"))return "RESPONDE DE FORMA BREVE Y CONCRETA A ESTA SOLICITUD: "+text;
                    return "%s";
                };
            }
""" % (OK, EMPTY, STOP, ECHO, OK, EMPTY, ECHO, REPLY)
    SOURCE.write_text(original.replace(marker, fixture+marker, 1), encoding="utf-8")


def rehearse():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "android-cognitive-qa"))
    from core_rehearsal import (
        APP, MODEL, adb, edit, installed_activity, label, need, offline, read_history, restart, send,
    )
    offline()
    activity = installed_activity()
    restart(activity)
    adb("logcat", "-c")
    baseline = read_history()
    send(OK)
    need((MODEL,), {APP})
    assert label(edit()).strip() in ("", "Escribe a Luna"), "Successful recovery did not clear the draft"
    first = read_history()
    assert first[:-1] == baseline and first[-1][2:] == (OK, REPLY), "Recovery did not persist exactly one final turn"
    restart(activity)
    assert read_history() == first, "Recovered turn not persisted after restart"
    for draft, status in (
        (EMPTY, "El motor no devolvió texto. Conservé tu borrador."),
        (STOP, "Operación cancelada."),
        (ECHO, "El modelo copió tu solicitud. Conservé tu borrador."),
    ):
        send(draft)
        need((status,), {APP})
        assert label(edit()).strip() == draft, "Failure removed the original draft"
        assert read_history() == first, "Failure wrote or changed history"
        # Reset the transient compose widget between distinct synthetic requests.
        restart(activity)
    trace = adb("logcat", "-d", "-s", "LunaEmptyFaultQA:I", "*:S")
    actual = [line.rsplit(": ", 1)[-1].strip() for line in trace.splitlines() if "LunaEmptyFaultQA" in line]
    assert actual == ["recover:1","recover:2","empty:1","empty:2","cancel:1","echo:1","echo:2"], actual
    offline()
    print("luna_android_empty_fault_exactly_one_turn_draft_and_retry_bound=PASS", flush=True)


if __name__ == "__main__":
    (inject if sys.argv[1:] == ["--inject"] else rehearse)()
