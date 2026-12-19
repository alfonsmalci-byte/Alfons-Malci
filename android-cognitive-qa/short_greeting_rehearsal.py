"""Check the Redmi-reported greeting regression on the disposable Android fixture."""
import re
import time
import unicodedata
from core_rehearsal import APP, adb, installed_activity, need, read_history, require_no_model_copy, restart, send


def norm(text):
    text = ''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', text))


def check_reply(user, raw, prior):
    reply = norm(raw)
    if not reply or reply == norm(user):
        raise AssertionError("empty reply or echo")
    if prior and re.match(r'^hola(?: alfons)? (?:como estas|que tal)\b', reply):
        raise AssertionError("greeting loop")
    if reply in prior:
        raise AssertionError("repeated reply in conversation")
    return reply


def main():
    assert adb("shell", "getprop", "ro.kernel.qemu").strip()=="1"
    assert adb("shell", "getprop", "ro.build.version.sdk").strip()=="35"
    activity=installed_activity()
    restart(activity)
    initial=read_history()
    assert initial, "expected synthetic history from the upgrade rehearsal"
    rows=initial
    prior=set()
    for i, user in enumerate(("Que tal", "Bien gracias", "Estoy bien y tu")):
        send(user)
        deadline=time.monotonic()+145
        while time.monotonic()<deadline:
            updated=read_history()
            if len(updated)>len(rows):
                break
            time.sleep(2)
        else:
            raise AssertionError(f"no persisted model reply for turn {i+1}")
        assert updated[:-1]==rows and updated[-1][2]==user
        prior.add(check_reply(user, updated[-1][3], prior))
        rows=updated
    require_no_model_copy()
    restart(activity)
    need((rows[-1][3],), {APP}, timeout=35)
    assert read_history()==rows and rows[:len(initial)]==initial
    print("LUNA_GREETING_ANDROID_NO_REPEATED_OPENING_AND_HISTORY_PASS",flush=True)


if __name__=="__main__":
    main()
