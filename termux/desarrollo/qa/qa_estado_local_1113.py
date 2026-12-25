"""Actual .43 writer -> new reader -> old writer -> new reader.
Runs synthetic local plans and objectives only; no provider/bot/config access.
"""
import os,pathlib,subprocess,sys,tempfile
from unittest.mock import Mock,patch
import luna_estado_local as e
from test_telegram_luna import _aplicacion_falsa
from luna_herramientas_v10 import Herramientas
OLD=r"""
import sys,pathlib
from unittest.mock import patch
src,root,phase=sys.argv[1:];sys.path.insert(0,src)
from luna_herramientas_v10 import Herramientas
from luna_cognicion import PlanesLocales
from luna_objetivos import Objetivos
root=pathlib.Path(root);h=Herramientas(root);p=PlanesLocales(root);o=Objetivos(root)
if phase=="seed":
    p.crear("Ensayo antiguo | calcular 2+3 | verificar 2+3=8 | calcular 3*2")
    with patch("luna_cognicion.exigir_ram"):assert "contradicción" in p.ejecutar("1")
    assert "2/3 completados" in p.listar() # baseline defect reproduced, no mutation
    o.crear("calcular 4*5");o.control("autorizar","1")
    with patch("luna_objetivos.mantenimiento_disponible",return_value=(True,"")),patch("luna_cognicion.exigir_ram"):
        assert "20" in o.avanzar()
    h.comando("/tarea","tarea original")
elif phase=="append":
    h.comando("/tarea","segunda tarea del escritor antiguo")
    p.crear("Plan nuevo del escritor antiguo | calcular 7*8")
elif phase=="read":
    assert "tarea original" in h.comando("/tareas","")
    assert "tercera tarea del escritor nuevo" in h.comando("/tareas","")
else:raise AssertionError(phase)
"""
def main():
    source=pathlib.Path(sys.argv[1]).resolve();lab=pathlib.Path(sys.argv[2]).resolve()
    assert len(list(source.glob("*.py")))==112
    with tempfile.TemporaryDirectory(prefix="estado-",dir=lab) as temp:
        root=pathlib.Path(temp)
        def old(phase):
            # -I avoids inherited project paths; only pinned old source.
            subprocess.run([sys.executable,"-I","-B","-c",OLD,str(source),str(root),phase],check=True,timeout=20)
        def snapshot():
            return {p.name:(p.read_bytes(),p.stat().st_mode,p.stat().st_mtime_ns) for p in root.iterdir() if p.is_file()}
        def query(text):
            app=_aplicacion_falsa(Mock());app.memoria_chat=Mock()
            with patch("telegram_luna.ROOT",root):
                app.manejar({"chat":{"id":1,"type":"private"},"from":{"id":1,"is_bot":False},"text":text})
            app.motor.responder.assert_not_called();assert not app.memoria_chat.mock_calls
            return app.telegram.enviados[-1][1]
        old("seed");before=snapshot()
        assert "1/3 con resultado local registrado" in query("¿Qué queda por hacer del plan 1?")
        assert "contradicción" in query("¿Cómo van mis planes?")
        assert "1/2 marcados completados" in query("¿Cómo va el objetivo 1?")
        assert "tarea original" in query("¿Qué tareas tengo pendientes?")
        assert before==snapshot()
        print("LUNA_ACTUAL_43_STATUS_READ_NEW_NO_MUTATION_PASS",flush=True)
        old("append");before=snapshot()
        assert "Plan nuevo del escritor antiguo" in query("¿Cómo van mis planes?")
        assert "segunda tarea del escritor antiguo" in query("¿Qué tareas tengo pendientes?")
        assert "2 pendientes" in query("/tareas");assert before==snapshot()
        print("LUNA_ACTUAL_43_APPEND_AND_READ_NEW_PASS",flush=True)
        Herramientas(root).comando("/tarea","tercera tarea del escritor nuevo")
        old("read");before=snapshot()
        assert "3 pendientes" in query("¿Qué tareas tengo pendientes?")
        assert before==snapshot()
        print("LUNA_ACTUAL_STATUS_OLD_NEW_COMPATIBILITY_PASS",flush=True)
if __name__=="__main__":main()
