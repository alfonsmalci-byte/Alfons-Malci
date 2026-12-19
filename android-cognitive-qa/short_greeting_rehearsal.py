"""Check the Redmi-reported greeting regression on the disposable Android fixture."""
import re
import time
import unicodedata
from core_rehearsal import APP, adb, installed_activity, need, read_history, require_no_model_copy, restart, send


def norm(text):
    text = ''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', text))


def main():
    assert adb("shell", "getprop", "ro.kernel.qemu").strip()=="1"
    assert adb("shell", "getprop", "ro.build.version.sdk").strip()=="35"
    activity=installed_activity()
    restart(activity)
    initial=read_history()
    assert initial, "expected synthetic history from the upgrade rehearsal"
    rows=initial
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
        reply=norm(updated[-1][3])
        assert reply and reply!=norm(user), f"echo at turn {i+1}"
        if i:
            assert not reply.startswith(("hola como estas", "hola que tal")), f"greeting loop at turn {i+1}"
            assert reply!=norm(rows[-1][3]), f"duplicate reply at turn {i+1}"
        rows=updated
    require_no_model_copy()
    restart(activity)
    need((rows[-1][3],), {APP}, timeout=35)
    assert read_history()==rows and rows[:len(initial)]==initial
    print("LUNA_GREETING_ANDROID_NO_REPEATED_OPENING_AND_HISTORY_PASS",flush=True)


if __name__=="__main__":
    main()
