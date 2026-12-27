"""Exercise new acknowledged context across actual runit process deaths.
Only disposable native fixture, synthetic transport, no model or physical device.
"""
import hashlib,sys
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==2
lab=Path(sys.argv[1]).resolve(strict=True)
f=lab/"native_single_canonical_1205_qa.py"
bundle=lab/"current-manual-QA.py"
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert f.is_file() and not f.is_symlink()
assert sha(bundle)==(lab/"current-manual-QA.sha256").read_text().strip()
s=f.read_text()
a='                if text=="Resultado local: 1":kind="math_fraction_1"'
assert s.count(a)==1
s=s.replace(a,a+'''
                if "Indica cantidad, precio por unidad y presupuesto" in text and all(v not in text for v in ("56 €","6 €","4 €")):
                    kind="budget_reconfirm"
                if "257,49504" in text:kind="speed_start"
                if "85,83168 km" in text:kind="speed_follow"
'''.rstrip("\n"),1)
a='            print("NATIVE_SINGLE_1205_REAL_AUTOMEJORA_CYCLE_PASS",flush=True)'
assert s.count(a)==1
s=s.replace(a,a+'''
            # Disposable fixture only: real process death and runit relaunch.
            # Do not deliberately interrupt an in-flight reply; that remains
            # a different delivery-semantics test.
            assert root==home/"luna" and prefix==original
            assert Path.home()==home and all(p.parent==services for p in new_adapter.paths.values())
            assert set(sup)=={"luna-telegram","luna-automejora","luna-keys"}
            def states():
                st={n:new_adapter.observe(n) for n in sup}
                if not all(x["state"]=="running" and not x["marker"] for x in st.values()):return None
                if not consumer_lock(root/".luna_telegram.lock",st["luna-telegram"]["pid"]):return None
                return st
            def snapshot():
                assert code_map(root)==maps["new"] and verify_seal(root,maps["new"],"8.0.44")
                assert not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
                assert b.inspect()[0]=="guarded" and verify_ocr(root/"ocr-data")
                assert all(p.read_bytes()==v for p,v in preserved.items())
                json.loads((root/"memoria_telegram.json").read_text())
                assert all(p.poll() is None for p in sup.values())
            sv=str(prefix/"bin/sv")
            def kill_and_recover(name):
                st=wait(states,timeout=45);old=st[name]["start_id"]
                assert all(p.poll() is None for p in sup.values())
                q=subprocess.run([sv,"kill",str(services/name)],capture_output=True,text=True,timeout=10)
                assert q.returncode==0,(name,q.returncode,q.stdout,q.stderr)
                after=wait(lambda: (v if (v:=states()) and v[name]["start_id"]!=old else None),timeout=60)
                assert after[name]["pid"]>0
                print("NATIVE_STABILITY_RESTART_PASS",name,flush=True)
                snapshot()
                return after
            seq=506
            def ask(text,event):
                before=records().count(event)
                send_rows([row(seq,text)])
                try:wait(lambda:cursor()==seq+1 and records().count(event)==before+1,timeout=45)
                except RuntimeError:
                    print("NATIVE_STABILITY_REPLY_MISMATCH",seq,event,cursor(),records()[-12:],flush=True)
                    raise
            # The real handler sent a typed result and committed its receipt.
            # Wait for the new mode-0600 sidecar before killing the process.
            ctx=root/".luna_contexto_local_ack.json"
            def saved(typ,i):
                try:
                    d=json.loads(ctx.read_text())
                    r=json.loads((root/"estado_entrega_telegram.json").read_text())
                    return (ctx.stat().st_mode&0o777==0o600 and d["owner"]==123
                            and d["key"][2]==i+1 and d["fact"][0]==typ
                            and r["active"] is None and r["cursor"]==i+1)
                except (OSError,ValueError,TypeError,KeyError,IndexError):return False
            ask("En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?","budget_start")
            wait(lambda:saved("budget",seq),timeout=15)
            seq+=1
            kill_and_recover("luna-telegram")
            ask("¿Y cuánto me falta?","budget_follow")
            wait(lambda:saved("budget",seq),timeout=15)
            seq+=1
            print("NATIVE_DURABLE_BUDGET_RESTART_PASS",flush=True)
            ask("Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?","budget_correct")
            wait(lambda:saved("budget",seq),timeout=15)
            seq+=1
            ask("17+35×2","math_87")
            seq+=1
            wait(lambda:ctx.read_bytes()==b"null",timeout=15)
            kill_and_recover("luna-telegram")
            ask("¿Y cuánto me falta?","budget_reconfirm")
            seq+=1
            print("NATIVE_DURABLE_TOPIC_INVALIDATION_RESTART_PASS",flush=True)
            ask("Quando kilómetros son 160mph","speed_start")
            wait(lambda:saved("speed",seq),timeout=15)
            seq+=1
            kill_and_recover("luna-telegram")
            ask("¿Y cuánto recorrería en 20 minutos a esa velocidad?","speed_follow")
            seq+=1
            wait(lambda:ctx.read_bytes()==b"null",timeout=15)
            print("NATIVE_DURABLE_SPEED_RESTART_PASS",flush=True)
            # Actual SQLite data seeded before update, read-only integrity.
            import sqlite3,urllib.parse
            files=[]
            for p in sorted(root.glob("*")):
                if p.is_file() and not p.is_symlink() and p.stat().st_size>=16:
                    with p.open("rb") as f:
                        if f.read(16)==b"SQLite format 3\\x00":files.append(p)
            assert files,"no persistent SQLite databases found in fixture root"
            for p in files:
                with sqlite3.connect("file:"+urllib.parse.quote(str(p))+"?mode=ro",uri=True,timeout=15) as db:
                    assert db.execute("PRAGMA quick_check").fetchall()==[("ok",)],p.name
            snapshot()
            print("NATIVE_DURABLE_SQLITE_INTEGRITY_PASS",len(files),flush=True)
            print("NATIVE_DURABLE_COMPLETE_QA_ONLY_NO_PHONE",flush=True)
'''.rstrip("\n"),1)
# The inner source contains a literal escape sequence, not an embedded NUL.
assert "\x00" not in s
compile(s,str(f),"exec")
f.write_text(s)
assert sha(bundle)==(lab/"current-manual-QA.sha256").read_text().strip()
print("DURABLE_NATIVE_FIXTURE_PIN",sha(f),flush=True)
