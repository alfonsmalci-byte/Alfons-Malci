#!/usr/bin/env python3
"""Minimal Luna 8 health-only installation; rollback code/config on failure."""
import os, sys, pathlib, subprocess, shutil, tempfile, secrets, hashlib, time, json, urllib.request, urllib.error, fcntl
os.umask(0o077)
root=pathlib.Path.home()/"luna"
source=pathlib.Path(__file__).resolve().parent
def sv(*args):
    return subprocess.check_output(["sv", *args], text=True, stderr=subprocess.STDOUT, timeout=40)
def status(name):
    return sv("status",name).startswith("run:")
def patch(s):
    pairs=[
      ("    offset = cargar_offset()\n    espera = 2", """    from puente_luna import iniciar_puente
    puente = iniciar_puente(
        entorno["LUNA_ANDROID_TOKEN"], lambda texto: None,
        lambda: aplicacion.propietario.chat_id is not None,
        chat_habilitado=lambda: False)
    offset = cargar_offset()
    espera = 2"""),
      ("    finally:\n        vigilante.detener()\n        bloqueo.close()", "    finally:\n        puente.shutdown()\n        puente.server_close()\n        vigilante.detener()\n        bloqueo.close()")]
    for old,new in pairs:
        if s.count(old)!=1: raise RuntimeError("Unsupported source")
        s=s.replace(old,new)
    return s
def main():
    original=root/"telegram_luna.py"
    if hashlib.sha256(original.read_bytes()).hexdigest()!="d19f4a8d36fd86d0b8d3953a680c92aa6999b04d2264058bc114532f9ce4f2":
        raise RuntimeError("Unexpected Luna revision; no changes made")
    if (root/"puente_luna.py").exists(): raise RuntimeError("Bridge already exists")
    updated=patch(original.read_text())
    compile(updated,str(original),"exec")
    bridge=(source/"puente_luna.py").read_bytes()
    compile(bridge,"puente_luna.py","exec")
    if not status("luna-telegram"): raise RuntimeError("Telegram not running")
    auto=status("luna-automejora")
    backup=pathlib.Path(tempfile.mkdtemp(prefix="luna-android-backup-",dir=pathlib.Path.home()))
    token=secrets.token_urlsafe(48)
    changed=False
    try:
        if auto: sv("-w","30","down","luna-automejora")
        sv("-w","30","down","luna-telegram")
        if status("luna-telegram") or status("luna-automejora"): raise RuntimeError("Service still running")
        with (root/".luna_telegram.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for name in ("telegram_luna.py",".env",".telegram_owner","memoria_telegram.json","memoria_telegram_offset.json"):
                p=root/name
                if p.exists(): shutil.copy2(p,backup/name)
            env=(root/".env").read_text()
            if "LUNA_ANDROID_TOKEN" in env: raise RuntimeError("Existing token configuration")
            changed=True
            def put(name,data):
                fd,p=tempfile.mkstemp(dir=root)
                with os.fdopen(fd,"wb") as f: f.write(data)
                os.replace(p,root/name)
            put("puente_luna.py",bridge)
            put("telegram_luna.py",updated.encode())
            put(".env",(env+"\nLUNA_ANDROID_TOKEN="+token+"\n").encode())
        sv("up","luna-telegram")
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(45):
            try:
                req=urllib.request.Request("http://127.0.0.1:8765/health",headers={"Authorization":"Bearer "+token})
                with opener.open(req,timeout=2) as f:
                    if json.load(f)=={"ready":True,"chat_enabled":False} and status("luna-telegram"): break
            except (OSError,ValueError): pass
            time.sleep(1)
        else: raise RuntimeError("Health check failed")
        print("HEALTH OK; chat disabled. Backup:",backup)
        print("Token (private, do not share):",token)
        print("Updater remains paused until integration is reviewed.")
    except BaseException:
        if changed:
            sv("-w","30","down","luna-telegram")
            for name in ("telegram_luna.py",".env"): shutil.copy2(backup/name,root/name)
            (root/"puente_luna.py").unlink(missing_ok=True)
        sv("up","luna-telegram")
        if auto: sv("up","luna-automejora")
        raise
if __name__=="__main__": main()
