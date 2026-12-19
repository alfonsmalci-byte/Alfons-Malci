"""Check the Redmi-reported greeting regression on the disposable Android fixture."""
import re
import time
import unicodedata
from core_rehearsal import offline, pss_kib, APP, adb, installed_activity, need, read_history, require_no_model_copy, restart, send, nodes, label


def norm(text):
    text = ''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', text))


def check_reply(user, raw, prior):
    reply = norm(raw)
    if not reply or reply == norm(user):
        raise AssertionError("empty reply or echo")
    if prior and re.match(r'^hola(?: alfons)? (?:como estas|que tal)\b', reply):
        raise AssertionError("greeting loop")
    words = reply.split()
    for size in range(3, min(32, len(words) // 3) + 1):
        if words[-size:] * 3 == words[-3 * size:]:
            raise AssertionError("repeated phrase at end of reply")
    if reply in prior:
        raise AssertionError("repeated reply in conversation")
    return reply


def main():
    if adb("shell", "getprop", "ro.kernel.qemu").strip() != "1":
        raise RuntimeError("requires disposable Android 15 emulator")
    if adb("shell", "getprop", "ro.build.version.sdk").strip() != "35":
        raise RuntimeError("requires disposable Android 15 emulator")
    offline()
    activity=installed_activity()
    restart(activity)
    initial=read_history()
    if not initial:
        raise AssertionError("missing synthetic upgrade history")
    rows=initial
    prior=set()
    for i, user in enumerate(("Que tal", "Bien gracias", "Estoy bien y tu")):
        offline()
        started=time.monotonic()
        send(user)
        deadline=started+175
        next_status=started+25
        while time.monotonic()<deadline:
            if time.monotonic()>=next_status:
                labels=[label(node) for node in nodes()]
                if any("Conservé tu borrador" in item or "Conservé el borrador" in item for item in labels):
                    raise AssertionError(f"Android rejected turn {i+1} and kept draft; elapsed={time.monotonic()-started:.1f}s")
                next_status=time.monotonic()+15
            updated=read_history()
            if len(updated)>len(rows):
                break
            time.sleep(2)
        else:
            raise AssertionError(f"turn {i+1} did not persist within test budget; pss_kib={pss_kib()}")
        if updated[:-1] != rows or updated[-1][2] != user:
            raise AssertionError("unexpected conversation transition")
        prior.add(check_reply(user, updated[-1][3], prior))
        elapsed=time.monotonic()-started
        offline()
        memory=pss_kib()
        if memory <= 0:
            raise RuntimeError("missing PSS sample")
        print(f"turn={i+1} persisted_seconds={elapsed:.2f} pss_kib={memory}", flush=True)
        rows=updated
    require_no_model_copy()
    restart(activity)
    need((rows[-1][3],), {APP}, timeout=35)
    if read_history() != rows or rows[:len(initial)] != initial:
        raise AssertionError("history changed after restart")
    offline()
    print("LUNA_GREETING_ANDROID_NO_REPEATED_OPENING_AND_HISTORY_PASS",flush=True)


if __name__=="__main__":
    main()
