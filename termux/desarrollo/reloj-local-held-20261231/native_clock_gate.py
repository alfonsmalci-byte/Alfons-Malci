"""Directed HELD QA. Full imports and real clock; Telegram transport is synthetic."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from datetime import datetime
from unittest.mock import Mock, patch

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(root, expected):
    files=list(root.glob("*.py"))
    assert len(files)==len(expected)==206
    assert all(f.is_file() and not f.is_symlink() for f in files)
    assert {f.name:sha(f) for f in files}==expected

def deny(event, args):
    if event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn")):
        raise AssertionError("Unexpected network or external command: "+event)

def main():
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    stage=Path(sys.argv[1]).resolve(strict=True)
    oldmap=Path(sys.argv[2])
    assert sha(oldmap)=="227c80cf1f9057f9dc79df498e2c7261bec73018b084ea3e8bad11c646c5798f"
    expected=json.loads(oldmap.read_text())
    assert expected["telegram_luna.py"]=="545b378a638f33219d0b302abbe916fe20123b0c51228e0315760400ee3a63ef"
    expected["telegram_luna.py"]="3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d"
    verify(stage,expected)
    sys.path.insert(0,str(stage))
    sys.addaudithook(deny)
    import telegram_luna as tl
    import luna_evidencia_chat as ev
    assert sha(Path(tl.__file__))==expected["telegram_luna.py"]
    assert sha(Path(ev.__file__))==expected["luna_evidencia_chat.py"]
    print("FULL_EXACT_MODULE_IMPORT_PASS",flush=True)
    def msg(t,**fields):
        return {"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"text":t,**fields}
    assert len(sys.argv)==5 and sys.argv[3]=="native"
    assert os.getuid()>=10000 and Path("/data/data/com.termux/files/home").is_dir()
    assert re.fullmatch(r"[+-][0-9]{4}",sys.argv[4])
    assert "TZ" not in os.environ
    assert datetime.now().astimezone().strftime("%z")==sys.argv[4], "Python local zone disagrees with Android system date"
    print("TERMUX_ANDROID_DEFAULT_CLOCK_OFFSET_PASS",sys.argv[4],flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        owner=root/"owner";owner.write_text("42")
        canary=root/"memoria_telegram.json";canary.write_text('{"synthetic":"unchanged"}')
        def state():return {p.name:p.read_bytes() for p in root.iterdir()}
        with patch.object(tl,"ROOT",root), patch.object(tl,"necesita_web",side_effect=AssertionError("clock reached web router")) as web, patch.object(tl,"buscar_contexto",side_effect=AssertionError("clock reached web")) as search:
            for tz in ("Android default",):
                bot=Mock()
                app=tl.Aplicacion.__new__(tl.Aplicacion)
                app.propietario=tl.Propietario(owner)
                app.telegram=bot
                app.motor=Mock()
                app.memoria_chat=Mock()
                before_state=state()
                for question,kind in (
                    ("Sabes que día es hoy?","fecha"),("Y que hora es?","hora"),
                    ("Y ¿qué hora es?","hora"),("¿Qué día y qué hora es hoy?","ambas"),
                    ("¿Cuál es la hora actual?","hora")):
                    message=msg(question)
                    assert ev.direct_owner_text(message,42,question,tl.proteger_secretos),question
                    bot.reset_mock()
                    before=datetime.now().astimezone()
                    app.manejar(message)
                    after=datetime.now().astimezone()
                    bot.enviar.assert_called_once()
                    cid,answer=bot.enviar.call_args.args
                    assert cid==42 and "reloj del sistema" in answer,answer
                    assert any(f"UTC{d.strftime('%z')[:3]}:{d.strftime('%z')[3:]}" in answer for d in (before,after)),answer
                    if kind in ("fecha","ambas"):
                        months="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
                        days="lunes martes miércoles jueves viernes sábado domingo".split()
                        assert any(f"{days[d.weekday()]}, {d.day} de {months[d.month-1]} de {d.year}" in answer for d in (before,after)),answer
                    if kind in ("hora","ambas"):
                        assert any(d.strftime("%H:%M") in answer for d in (before,after)),answer
                    assert len(bot.mock_calls)==1
                    assert state()==before_state
                for extra in ({"forward_origin":{"type":"user"}},{"quote":{"text":"synthetic"}},{"photo":[{"file_id":"fixture"}]}):
                    bot.reset_mock()
                    app.manejar(msg("¿Qué hora es?",**extra))
                    bot.enviar.assert_called_once()
                    assert "Escribe la consulta" in bot.enviar.call_args.args[1]
                    assert len(bot.mock_calls)==1 and state()==before_state
                bot.reset_mock()
                app.manejar(msg("¿Qué hora es?"),_derivado=True)
                assert "Escribe la consulta" in bot.enviar.call_args.args[1]
                denied=msg("¿Qué hora es?")
                denied["chat"]={"id":43,"type":"private"}
                denied["from"]={"id":43,"is_bot":False}
                bot.reset_mock()
                app.manejar(denied)
                assert bot.enviar.call_args.args==(43,"Este es un bot privado.")
                assert not app.motor.mock_calls and not app.memoria_chat.mock_calls
                assert not web.mock_calls and not search.mock_calls
                assert state()==before_state
                print("FULL_HANDLER_REAL_CLOCK_AND_GUARDS_PASS",tz,flush=True)
    verify(stage,expected)
    print("CLOCK_MAP206_AND_SYNTHETIC_STATE_UNCHANGED_PASS",flush=True)

if __name__=="__main__":
    main()
