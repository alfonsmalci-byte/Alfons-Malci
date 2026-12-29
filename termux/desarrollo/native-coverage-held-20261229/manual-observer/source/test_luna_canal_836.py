import hashlib,json,tempfile,unittest,os,fcntl
from pathlib import Path
from unittest.mock import Mock,patch
import luna_canal_observador as canal
import luna_actualizador_motor as motor

RAW=b"paquete de prueba"
HASH=hashlib.sha256(RAW).hexdigest()
ITEM={"desde":"8.0.36","version":"8.0.37","commit":"a"*40,"sha256":HASH}
def catalogo(*items):return json.dumps({"schema":1,"canal":"luna-termux-1","versiones":list(items)}).encode()

class CanalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.version("8.0.36")
        self.aviso=Mock(return_value=True)
        self.recursos=lambda:(True,"ok")
    def version(self,v):(self.root/"sabiduria_luna.py").write_text(f'NUCLEO_VERSION = "{v}"\n')
    def revisar(self,leer,instalar):
        return canal.revisar(self.root,leer,instalar,self.aviso,self.recursos)
    def test_sucesiva(self):
        self.assertEqual(canal.seleccionar(catalogo(ITEM),"8.0.36"),ITEM)
        self.assertIsNone(canal.seleccionar(catalogo(ITEM),"8.0.37"))
        self.assertIsNone(canal.seleccionar(catalogo(ITEM),"8.0.35"))
    def test_rechaza_salto_o_duplicado(self):
        for raw in (catalogo(dict(ITEM,version="8.0.38")),catalogo(ITEM,ITEM),catalogo(dict(ITEM,commit="../main"))):
            with self.assertRaises(ValueError):canal.seleccionar(raw,"8.0.36")
    def _estado(self,d):
        p=self.root/canal.ESTADO;p.write_text(json.dumps(d));p.chmod(0o600);return p
    def test_catalogo_solo_observacion_sin_paquete_instalacion_ni_aviso(self):
        leer=Mock(side_effect=[catalogo(ITEM),AssertionError("no descargar paquete")])
        instalar=Mock(side_effect=AssertionError("no instalar"))
        self.assertEqual(self.revisar(leer,instalar),"disponible_sin_verificar")
        leer.assert_called_once_with(canal.CATALOGO,131072)
        instalar.assert_not_called();self.aviso.assert_not_called()
        self.assertEqual(canal.version_local(self.root),"8.0.36")
        r=canal.estado(self.root);self.assertEqual(r["version"],"8.0.36")
        self.assertIn("no descargado ni verificado",r["detalle"])
        self.assertIn("reservada al propietario",canal.resumen(self.root))
    def test_no_interpreta_callback_inyectado_como_autorizacion(self):
        leer=Mock(return_value=catalogo(ITEM));instalar=Mock()
        self.assertEqual(self.revisar(leer,instalar),"disponible_sin_verificar")
        self.assertEqual(self.revisar(leer,instalar),"disponible_sin_verificar")
        instalar.assert_not_called();self.aviso.assert_not_called()
        self.assertEqual(leer.call_count,2);self.assertEqual(canal.version_local(self.root),"8.0.36")
    def test_rechazo_anterior_y_aviso_historico_preservados(self):
        old={"bloqueado":HASH,"aviso_pendiente":"aviso histórico no reenviar","extra":{"propietario":True}}
        self._estado(old)
        leer=Mock(return_value=catalogo(ITEM));instalar=Mock()
        self.assertEqual(self.revisar(leer,instalar),"bloqueado")
        leer.assert_called_once();instalar.assert_not_called();self.aviso.assert_not_called()
        r=canal.estado(self.root);self.assertEqual({k:r[k] for k in old},old)
    def test_estado_opaco_no_sustituido_ni_leido_via_enlace(self):
        p=self.root/canal.ESTADO
        leer=Mock();instalar=Mock()
        for raw in (b'{',b'{"x":1,"x":2}',b'{"x":NaN}',b'[]',b'{"x":"'+b'x'*canal.MAX_ESTADO+b'"}'):
            p.write_bytes(raw);p.chmod(0o600);before=p.stat()
            self.assertEqual(self.revisar(leer,instalar),"estado_no_verificado")
            self.assertEqual(p.read_bytes(),raw);self.assertEqual(p.stat().st_ino,before.st_ino)
        # Shared mode, symlink, hardlink, FIFO: refuse before catalogue or replacement.
        p.write_bytes(b'{}');p.chmod(0o644)
        self.assertEqual(self.revisar(leer,instalar),"estado_no_verificado")
        p.unlink();target=self.root/"private-fixture";target.write_bytes(b'{"private":"not read"}');target.chmod(0o600)
        p.symlink_to(target);self.assertEqual(self.revisar(leer,instalar),"estado_no_verificado")
        self.assertEqual(canal.estado(self.root)["estado"],"estado_no_verificado");self.assertTrue(p.is_symlink())
        p.unlink();os.link(target,p);self.assertEqual(self.revisar(leer,instalar),"estado_no_verificado")
        p.unlink();os.mkfifo(p,0o600);self.assertEqual(self.revisar(leer,instalar),"estado_no_verificado")
        self.assertEqual(target.read_bytes(),b'{"private":"not read"}')
        leer.assert_not_called();instalar.assert_not_called();self.aviso.assert_not_called()
    def test_cambio_estado_o_version_durante_catalogo_no_sobrescribe(self):
        p=self._estado({"extra":"anterior"})
        def cambiar_estado(*a):
            p.write_text('{"extra":"actual"}');return catalogo(ITEM)
        self.assertEqual(self.revisar(cambiar_estado,Mock()),"estado_no_verificado")
        self.assertEqual(p.read_text(),'{"extra":"actual"}')
        def cambiar_version(*a):
            self.version("8.0.37");return catalogo(ITEM)
        self.assertEqual(self.revisar(cambiar_version,Mock()),"estado_no_verificado")
        self.assertEqual(p.read_text(),'{"extra":"actual"}')
    def test_contenido_lock_no_verificado(self):
        p=self.root/".luna_canal.lock";target=self.root/"lock-fixture";target.write_text("preservar")
        p.symlink_to(target);leer=Mock();instalar=Mock()
        self.assertEqual(self.revisar(leer,instalar),"lock_no_verificado")
        self.assertEqual(target.read_text(),"preservar")
        p.unlink();p.touch(mode=0o600)
        with p.open("rb+") as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.revisar(leer,instalar),"ocupado")
        leer.assert_not_called();instalar.assert_not_called();self.aviso.assert_not_called()
    def test_resultado_historico_no_confirma_instalacion_actual(self):
        old={"estado":"instalada","detalle":"8.0.35 → 8.0.36","version":"8.0.36"}
        p=self._estado(old);before=p.read_bytes()
        self.assertEqual(canal.estado(self.root)["estado"],"revision_pendiente")
        self.assertIn("Estado: revision_pendiente",canal.resumen(self.root))
        self.assertEqual(p.read_bytes(),before)
    def test_pausa(self):
        (self.root/".luna_pausar_actualizaciones").touch()
        leer=Mock();instalar=Mock()
        self.assertEqual(self.revisar(leer,instalar),"pausado")
        leer.assert_not_called();instalar.assert_not_called()
    def test_sin_recursos(self):
        self.recursos=lambda:(False,"RAM")
        leer=Mock();instalar=Mock()
        self.assertEqual(self.revisar(leer,instalar),"aplazado")
        leer.assert_not_called()
    def test_reintenta_sin_red(self):
        self.assertEqual(self.revisar(Mock(side_effect=OSError()),Mock()),"error")
        self.assertEqual(self.revisar(Mock(return_value=catalogo()),Mock()),"actual")
    def test_diario_heredado_pendiente_intacto_incluso_en_pausa(self):
        (self.root/".luna_pausar_actualizaciones").touch()
        journal=self.root/canal.DIARIO;journal.write_text("registro opaco")
        p=self._estado({"extra":"conservar"});before=p.read_bytes()
        leer=Mock();instalar=Mock()
        with patch("luna_canal_entrega.recuperar_pendiente",side_effect=AssertionError("no recuperacion heredada")) as recuperar:
            self.assertEqual(self.revisar(leer,instalar),"recuperacion_pendiente")
            recuperar.assert_not_called()
        self.assertEqual(journal.read_text(),"registro opaco")
        self.assertEqual(p.read_bytes(),before)
        self.assertIn("recuperación pendiente; no verificada",canal.resumen(self.root))
        self.assertEqual(canal.estado(self.root)["estado"],"recuperacion_pendiente")
        journal.unlink();journal.symlink_to(self.root/"missing")
        self.assertEqual(self.revisar(leer,instalar),"recuperacion_pendiente")
        self.assertTrue(journal.is_symlink())
        leer.assert_not_called();instalar.assert_not_called();self.aviso.assert_not_called()
    def test_diario_aparece_durante_consulta_no_publica_estado(self):
        p=self._estado({"extra":"conservar"});before=p.read_bytes()
        journal=self.root/canal.DIARIO
        def leer(*a):journal.write_bytes(b'opaque');return catalogo(ITEM)
        instalar=Mock();self.assertEqual(self.revisar(leer,instalar),"recuperacion_pendiente")
        self.assertEqual(p.read_bytes(),before);self.assertEqual(journal.read_bytes(),b'opaque')
        instalar.assert_not_called();self.aviso.assert_not_called()
    def test_no_ejecuta_instalador_remoto(self):
        (self.root/"telegram_luna.py").write_text("pass\n")
        old=(self.root/"sabiduria_luna.py").read_text()
        new=old.replace("8.0.36","8.0.37")
        packet={"base":motor.huella(old),"final":motor.huella(new),"ediciones":[(0,1,new)]}
        bases={motor.huella(old):{"sabiduria_luna.py":packet}}
        fake='raise AssertionError("no ejecutar")\nBASES = '+repr(bases)
        with patch.object(motor,"probar") as probar:
            motor.aplicar(self.root,fake,"8.0.37",verificar=True)
        probar.assert_called_once()
        self.assertEqual(canal.version_local(self.root),"8.0.36")
    def test_traversal(self):
        old=(self.root/"sabiduria_luna.py").read_text()
        with patch.object(motor,"BASES",{motor.huella(old):{"../.env":{}}}):
            with self.assertRaises(RuntimeError):motor.preparar(self.root)
    def test_recuperacion_preserva_datos(self):
        backup=Path(self.tmp.name)/"luna-respaldo-auto-test";backup.mkdir()
        (backup/"sabiduria_luna.py").write_text('NUCLEO_VERSION = "8.0.36"\n')
        self.version("8.0.37")
        (self.root/".env").write_text("INTOCABLE")
        with patch.object(motor.Path,"home",return_value=self.root),patch.object(motor,"detener"),patch.object(motor,"iniciar"):
            motor.restaurar(self.root,{"backup":str(backup),"archivos":["sabiduria_luna.py"]})
        self.assertEqual(canal.version_local(self.root),"8.0.36")
        self.assertEqual((self.root/".env").read_text(),"INTOCABLE")
