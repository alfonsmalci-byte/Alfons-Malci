"""Las rutas de compatibilidad no crean un motor paralelo ni infieren para autenticar."""
import importlib
import sys
import unittest
from unittest.mock import patch, Mock
import telegram_luna as tl
import gestor_keys_luna as g
class LegacyCost(unittest.TestCase):
    def module(self,name):
        # El instalador incluye dotenv en Android; la prueba en Linux no
        # necesita escribir/leer el .env real ni instalar dependencias.
        fake_dotenv=Mock()
        fake_requests=Mock()
        fake_requests.post.side_effect=AssertionError("unexpected legacy generation")
        with patch.dict(sys.modules,{"dotenv":fake_dotenv,"requests":fake_requests}):
            mod=importlib.import_module(name)
        self.addCleanup(sys.modules.pop,name,None)
        self.addCleanup(fake_requests.post.assert_not_called)
        return mod
    def test_legacy_generation_uses_the_single_protected_motor(self):
        mod=self.module("luna_master_system")
        m=Mock();m.responder.return_value=("synthetic","openrouter","openrouter/free")
        with patch.object(tl,"MotorIA",return_value=m),patch.object(g,"leer_env",return_value={}):
            self.assertEqual(mod.respuesta_inteligente("synthetic"),("synthetic","OPENROUTER"))
        m.responder.assert_called_once_with([{"role":"user","content":"synthetic"}])
        m.responder.side_effect=tl.LunaError("unknown cost")
        with patch.object(tl,"MotorIA",return_value=m),patch.object(g,"leer_env",return_value={}):
            self.assertEqual(mod.respuesta_inteligente("synthetic")[1],"NINGUNO")
    def test_legacy_key_probe_only_readonly_validation(self):
        mod=self.module("luna_auto_updater")
        vals={n:g.Resultado(n,"activa" if n=="openrouter" else "sin_comprobar","synthetic",True) for n in ("groq","gemini","openrouter","cerebras")}
        with patch.object(g,"leer_env",return_value={"OPENROUTER_API_KEY":"synthetic"}),patch.object(g,"validar_todas",return_value=vals) as read:
            self.assertEqual(mod.probar_y_limpiar_keys(),{"GROQ":False,"GEMINI":False,"OPENROUTER":True,"CEREBRAS":False})
        read.assert_called_once_with({"OPENROUTER_API_KEY":"synthetic"})

    def test_import_neither_loads_dotenv_nor_mutates_process_env(self):
        import os
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as h:
            root=Path(h)/"luna";root.mkdir()
            (root/".env").write_text("LUNA_QA_ONLY=synthetic\n")
            fake=Mock()
            with patch.dict(os.environ, {"HOME":h}, clear=True), patch.dict(sys.modules,{"dotenv":fake}):
                before=dict(os.environ)
                for name in ("luna_master_system","luna_auto_updater"):
                    sys.modules.pop(name,None)
                    importlib.import_module(name)
                    self.addCleanup(sys.modules.pop,name,None)
                fake.load_dotenv.assert_not_called()
                self.assertEqual(dict(os.environ),before)

    def test_legacy_sync_never_launches_or_reads_config(self):
        import os
        import subprocess
        import tempfile
        from pathlib import Path
        mod=self.module("luna_master_system")
        with tempfile.TemporaryDirectory() as h:
            key=Path(h)/"synthetic";key.write_text("not a real key")
            with patch.dict(os.environ,{"LUNA_CLOUD_HOST":"qa.invalid","LUNA_CLOUD_USER":"qa","LUNA_CLOUD_KEY":str(key)},clear=True):
                with patch.object(subprocess,"Popen",side_effect=AssertionError("unexpected external process")) as launch, patch.object(g,"leer_env",side_effect=AssertionError("unexpected read")):
                    self.assertIs(mod.sincronizar_nube(),False)
                launch.assert_not_called()

    def test_legacy_key_write_rejected_preserving_bytes_inode_mode(self):
        import os
        import stat
        import tempfile
        from pathlib import Path
        mod=self.module("luna_auto_updater")
        with tempfile.TemporaryDirectory() as h:
            conf=Path(h)/".env";conf.write_text("LUNA_QA_ONLY=synthetic\n");conf.chmod(0o600)
            before=(conf.read_bytes(),conf.stat().st_ino,stat.S_IMODE(conf.stat().st_mode))
            with patch.object(mod,"ENV_PATH",str(conf)):
                for call,args in ((mod.cargar_env,()),(mod.agregar_nueva_key,("qa","dummy-value\nINJECTED=1"))):
                    with self.assertRaises(RuntimeError) as err: call(*args)
                    self.assertNotIn("dummy-value",str(err.exception))
            self.assertEqual((conf.read_bytes(),conf.stat().st_ino,stat.S_IMODE(conf.stat().st_mode)),before)
            self.assertEqual(set(p.name for p in Path(h).iterdir()),{".env"})

    def test_legacy_single_motor_lazy_configuration_preserves_global_env(self):
        import os
        import tempfile
        from pathlib import Path
        mod=self.module("luna_master_system")
        m=Mock();m.responder.return_value=("synthetic","openrouter","openrouter/free")
        with tempfile.TemporaryDirectory() as h:
            root=Path(h)/"luna";root.mkdir()
            (root/".env").write_text("LUNA_QA_ONLY=from-file\nLUNA_QA_SECOND=from-file\n")
            with patch.dict(os.environ,{"HOME":h,"LUNA_QA_ONLY":"from-env"},clear=True),patch.object(tl,"MotorIA",return_value=m) as motor:
                before=dict(os.environ)
                self.assertEqual(mod.respuesta_inteligente("synthetic"),("synthetic","OPENROUTER"))
                self.assertEqual(dict(os.environ),before)
            self.assertEqual(motor.call_args.args[0]["LUNA_QA_ONLY"],"from-env")
            self.assertEqual(motor.call_args.args[0]["LUNA_QA_SECOND"],"from-file")
            m.responder.assert_called_once_with([{"role":"user","content":"synthetic"}])

    def test_legacy_single_motor_does_not_run_on_config_error(self):
        mod=self.module("luna_master_system")
        with patch.object(g,"leer_env",side_effect=OSError("internal detail")),patch.object(tl,"MotorIA") as motor:
            self.assertEqual(mod.respuesta_inteligente("synthetic")[1],"NINGUNO")
            motor.assert_not_called()
