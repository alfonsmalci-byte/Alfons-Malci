"""Extend only the exact disposable native acceptance fixture with service recovery.
No product changes, no real Telegram, no model invocation, no device access.
"""
import hashlib,sys
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==2
lab=Path(sys.argv[1]).resolve(strict=True)
f=lab/"native_single_canonical_1205_qa.py"
bundle=lab/"current-manual-QA.py"
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(f)=="30287bd42b8a29d6c8ba56a85d18b1036d8d013fce32001940199ae281087f60"
assert sha(bundle)=="76c23705f5b7fd9500f35116b7a754e0c02a4ef128dfc6a12134444954a39af1"
s=f.read_text()
a='                if text=="Resultado local: 1":kind="math_fraction_1"'
assert s.count(a)==1
s=s.replace(a,a+'''
                if "Indica cantidad, precio por unidad y presupuesto" in text and all(v not in text for v in ("56 €","6 €","4 €")):
                    kind="budget_reconfirm"
                if text.startswith("Resultado local: "):
                    v=text.removeprefix("Resultado local: ")
                    if v.isascii() and v.isdecimal() and len(v)==6 and 120001<=int(v)<=120020:
                        kind="soak_"+v
'''.rstrip("\n"),1)
a='            print("NATIVE_SINGLE_1205_REAL_AUTOMEJORA_CYCLE_PASS",flush=True)'
assert s.count(a)==1
s=s.replace(a,a+'''
            # Discarded fixture only: three supervised service identities, with
            # actual process deaths, persistence, and normal runit relaunch.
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
            # Existing policy is fail-closed across restart: typed preceding-turn
            # acknowledgement lives only in the process. Do not equate history
            # persistence with an acknowledged contextual fact. Verify refusal,
            # then fresh explicit input and continuation (not a weakened guard).
            ask("En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?","budget_start")
            seq+=1
            kill_and_recover("luna-telegram")
            ask("¿Y cuánto me falta?","budget_reconfirm")
            seq+=1
            print("NATIVE_STABILITY_CONTEXT_REFUSED_AFTER_RESTART_PASS",flush=True)
            ask("En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?","budget_start")
            seq+=1
            ask("¿Y cuánto me falta?","budget_follow")
            seq+=1
            print("NATIVE_STABILITY_CONTEXT_REBUILT_AFTER_RESTART_PASS",flush=True)
            stamp=(root/"estado_automejora.json").stat().st_mtime_ns
            for i,name in enumerate(("luna-keys","luna-automejora","luna-telegram","luna-telegram")):
                kill_and_recover(name)
                val=120001+i
                ask("/calcular "+str(val-1)+"+1","soak_"+str(val))
                seq+=1
            # Two minutes of measured elapsed time with 12 unique commands.
            stable=wait(states,timeout=45)
            t0=time.monotonic();rss={}
            for i in range(12):
                time.sleep(max(0,t0+(i+1)*10-time.monotonic()))
                st=wait(states,timeout=15)
                assert all(st[n]["start_id"]==stable[n]["start_id"] for n in sup)
                val=120005+i
                ask("/calcular "+str(val-1)+"+1","soak_"+str(val))
                seq+=1
                snapshot()
                for n,v in st.items():
                    try:
                        line=next(x for x in Path("/proc",str(v["pid"]),"status").read_text().splitlines() if x.startswith("VmRSS:"))
                        rss.setdefault(n,[]).append(int(line.split()[1]))
                    except (OSError,ValueError,StopIteration,IndexError):pass
            elapsed=time.monotonic()-t0
            assert elapsed>=120 and all(records().count("soak_"+str(n))==1 for n in range(120001,120017))
            assert cursor()==seq
            print("NATIVE_STABILITY_120S_16_UNIQUE_REPLIES_PASS",round(elapsed,2),flush=True)
            print("NATIVE_STABILITY_RSS_KIB_MEASURED",{n:[min(v),max(v),len(v)] for n,v in rss.items()},flush=True)
            # A fresh successful maintenance report, not a stale report.
            def fresh_report():
                if (root/"estado_automejora.json").stat().st_mtime_ns<=stamp:return None
                return completed()
            fresh=wait(fresh_report,timeout=220)
            assert fresh["agentes"]["verificacion"]!="pruebas FALLARON",fresh["verificacion"]
            print("NATIVE_STABILITY_FRESH_AUTOMEJORA_PASS",flush=True)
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
            print("NATIVE_STABILITY_SQLITE_INTEGRITY_PASS",len(files),flush=True)
            print("NATIVE_STABILITY_COMPLETE_QA_ONLY_NO_PHONE",flush=True)
'''.rstrip("\n"),1)
# The inner source contains a literal escape sequence, not an embedded NUL.
assert "\x00" not in s
compile(s,str(f),"exec")
f.write_text(s)
assert sha(bundle)=="76c23705f5b7fd9500f35116b7a754e0c02a4ef128dfc6a12134444954a39af1"
print("STABILITY_FIXTURE_ONLY_EXACT_BUNDLE_PASS",sha(f),flush=True)
