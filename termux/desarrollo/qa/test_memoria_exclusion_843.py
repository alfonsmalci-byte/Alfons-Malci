"""Candidato QA exclusivamente para memoria_telegram.json sobre .43 compuesto.
No se publica en el canal. No se toca memoria real. Otros escritores y cursor
quedan fuera de esta autorización de sustitución.
"""
import ast
import json
import os
import pathlib
import tempfile
import threading
import unittest
from unittest.mock import patch

LOCK_HELPER = '''
# Protocolo común exclusivo para el historial local de Telegram.
def bloqueo_memoria_chat(ruta, espera=2.0):
    import contextlib, fcntl, os, stat, time
    from pathlib import Path
    @contextlib.contextmanager
    def tomar():
        ruta_lock=Path(ruta).with_name("."+Path(ruta).name+".escritura.lock")
        fd=os.open(ruta_lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,0o600)
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.getuid() or st.st_mode&0o077:
                raise ValueError("bloqueo de memoria inseguro")
            limite=time.monotonic()+espera
            while True:
                try:
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic()>=limite:
                        raise TimeoutError("memoria Telegram ocupada")
                    time.sleep(0.025)
            actual=ruta_lock.lstat()
            if (actual.st_dev,actual.st_ino)!=(st.st_dev,st.st_ino):
                raise ValueError("bloqueo de memoria sustituido")
            yield
        finally:
            os.close(fd)
    return tomar()

def validar_memoria_chat(raw):
    import json
    def pares(items):
        resultado={}
        for clave,valor in items:
            if clave in resultado:raise ValueError("clave duplicada en historial")
            resultado[clave]=valor
        return resultado
    datos=json.loads(raw,object_pairs_hook=pares)
    if not isinstance(datos,dict) or not all(isinstance(v,list) and all(isinstance(m,dict) for m in v) for v in datos.values()):
        raise ValueError("esquema de historial inválido")
    return datos
'''

NEW_CLASS = '''
class MemoriaChat:
    def __init__(self, ruta: Path = CHAT_MEMORY_FILE):
        self.ruta = ruta
        self.datos: dict[str, list[dict[str, str]]] = {}
        self._existia = False
        self._cargar()

    def _leer_actual(self):
        from luna_recuperacion_datos import _limitado
        from luna_reparacion_segura import validar_memoria_chat
        try:
            raw=_limitado(self.ruta,1_000_000)
        except FileNotFoundError:
            # Una desaparición conocida no equivale a historial vacío.
            if self._existia or any((self.ruta.parent/".luna_backups"/"automejora").glob("memoria-*/"+self.ruta.name)):
                raise ValueError("historial ausente; requiere recuperación")
            return {}
        datos=validar_memoria_chat(raw)
        self._existia=True
        return datos

    def _cargar(self) -> None:
        from luna_reparacion_segura import bloqueo_memoria_chat
        try:
            with bloqueo_memoria_chat(self.ruta):
                self.datos=self._leer_actual()
        except (OSError,ValueError,UnicodeError):
            # Conservar última lectura válida en RAM, nunca escribir sobre fallo.
            return

    def obtener(self, chat_id: int) -> list[dict[str, str]]:
        self._cargar()
        return list(self.datos.get(str(chat_id), []))

    def agregar(self, chat_id: int, usuario: str, asistente: str) -> None:
        from luna_reparacion_segura import bloqueo_memoria_chat
        with bloqueo_memoria_chat(self.ruta):
            datos=self._leer_actual()
            mensajes=datos.setdefault(str(chat_id),[])
            mensajes.extend([{"role":"user","content":usuario},{"role":"assistant","content":asistente}])
            mensajes[:]=mensajes[-MAX_HISTORY_MESSAGES:]
            while sum(len(str(m.get("content",""))) for m in mensajes)>MAX_HISTORY_CHARS:
                mensajes.pop(0)
            self._guardar(datos)
            self.datos=datos
            self._existia=True

    def borrar(self, chat_id: int) -> None:
        from luna_reparacion_segura import bloqueo_memoria_chat
        with bloqueo_memoria_chat(self.ruta):
            datos=self._leer_actual()
            datos.pop(str(chat_id),None)
            self._guardar(datos)
            self.datos=datos
            self._existia=True

    def _guardar(self, datos) -> None:
        import tempfile
        raw=json.dumps(datos,ensure_ascii=False,indent=2).encode("utf-8")
        if len(raw)>1_000_000:raise ValueError("historial supera límite local")
        fd,n=tempfile.mkstemp(prefix=".memoria_telegram-",dir=self.ruta.parent)
        temporal=Path(n)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(raw);f.flush();os.fsync(f.fileno())
            os.replace(temporal,self.ruta)
            dfd=os.open(self.ruta.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
        finally:temporal.unlink(missing_ok=True)
'''

WRAPPER = '''    def _restaurar_memoria(self, nombre: str) -> tuple[bool, str]:
        if nombre!="memoria_telegram.json":
            return self._restaurar_memoria_excluida(nombre,False)
        from luna_reparacion_segura import ruta_segura,bloqueo_memoria_chat
        try:
            ruta=ruta_segura(self.root,nombre)
            with bloqueo_memoria_chat(ruta):
                return self._restaurar_memoria_excluida(nombre,True)
        except (OSError,ValueError):
            return False,"historial ocupado o bloqueo inseguro; no se sustituyó"

    def _restaurar_memoria_excluida(self, nombre: str, exclusion_chat: bool) -> tuple[bool, str]:
'''

BEFORE = '''                    if anterior is not None:
                        # No hay compare-and-swap de archivos con os.replace.
                        # Conservar ambos originales hasta coordinar todos los escritores.
                        return False,"archivo activo inválido; copia sellada disponible, falta exclusión de escritores"
                    # Enlace exclusivo: jamás sustituir un archivo activo existente.
                    os.link(tmp,roto)
'''
AFTER = '''                    if anterior is not None:
                        if not exclusion_chat or nombre!="memoria_telegram.json":
                            return False,"archivo activo inválido; copia sellada disponible, falta exclusión de escritores"
                        qfd,_=tempfile.mkstemp(prefix="corrupto-"+nombre+"-",dir=base)
                        with os.fdopen(qfd,"wb") as f:
                            f.write(anterior);f.flush();os.fsync(f.fileno())
                        bfd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
                        try:os.fsync(bfd)
                        finally:os.close(bfd)
                        if _limitado(roto,MAX_JSON)!=anterior:
                            return False,"archivo activo cambió; no se sustituyó"
                        os.replace(tmp,roto)
                    else:
                        os.link(tmp,roto)
'''

def replace_once(source,old,new):
    if source.count(old)!=1:raise ValueError("ancla no única: "+old[:100])
    return source.replace(old,new,1)

def compose(root):
    root=pathlib.Path(root)
    p=root/"telegram_luna.py"; t=p.read_text(encoding="utf-8")
    nodes=[n for n in ast.parse(t).body if isinstance(n,ast.ClassDef) and n.name=="MemoriaChat"]
    if len(nodes)!=1:raise ValueError("MemoriaChat ambiguo")
    n=nodes[0]; old="".join(t.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
    if 'temporal = self.ruta.with_name(".memoria_telegram.tmp")' not in old:raise ValueError("base inesperada")
    t=replace_once(t,old,NEW_CLASS.lstrip("\n"))
    p2=root/"luna_reparacion_segura.py"; s=p2.read_text(encoding="utf-8")
    if "def bloqueo_memoria_chat(" in s:raise ValueError("protocolo ya presente")
    s=s+"\n"+LOCK_HELPER
    p3=root/"automejora_luna.py"; a=p3.read_text(encoding="utf-8")
    a=replace_once(a,"    def _restaurar_memoria(self, nombre: str) -> tuple[bool, str]:\n",WRAPPER)
    a=replace_once(a,BEFORE,AFTER)
    a=replace_once(a,"                try:json.loads(anterior)\n","                try:\n                    if exclusion_chat:\n                        from luna_reparacion_segura import validar_memoria_chat\n                        validar_memoria_chat(anterior)\n                    else:json.loads(anterior)\n")
    a=replace_once(a,"                json.loads(raw)\n","                if exclusion_chat:\n                    from luna_reparacion_segura import validar_memoria_chat\n                    validar_memoria_chat(raw)\n                    if len(raw)>1_000_000:raise ValueError('historial supera límite local')\n                else:json.loads(raw)\n")
    for f,body in ((p,t),(p2,s),(p3,a)):
        ast.parse(body)
        f.write_text(body,encoding="utf-8")

class QA(unittest.TestCase):
    def setUp(self):
        from telegram_luna import MemoriaChat
        self.cls=MemoriaChat
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name);self.p=self.root/"memoria_telegram.json"

    def test_two_instances_do_not_overwrite(self):
        a,b=self.cls(self.p),self.cls(self.p)
        a.agregar(1,"uno","respuesta uno")
        b.agregar(1,"dos","respuesta dos")
        self.assertEqual([x["content"] for x in a.obtener(1)],["uno","respuesta uno","dos","respuesta dos"])

    def test_parallel_writers(self):
        a,b=self.cls(self.p),self.cls(self.p)
        barrier=threading.Barrier(2);errors=[]
        def run(obj,msg):
            try:
                barrier.wait(timeout=2);obj.agregar(1,msg,"respuesta")
            except Exception as e:errors.append(e)
        x=threading.Thread(target=run,args=(a,"uno"));y=threading.Thread(target=run,args=(b,"dos"))
        x.start();y.start();x.join(5);y.join(5)
        self.assertFalse(x.is_alive() or y.is_alive());self.assertEqual(errors,[])
        self.assertEqual({m["content"] for m in a.obtener(1) if m["role"]=="user"},{"uno","dos"})

    def test_corruption_not_overwritten(self):
        a=self.cls(self.p);a.agregar(1,"uno","dos")
        for raw in (b'{roto',b'[]',b'{"1":42}',b'{"1":[],"1":[]}'):
            self.p.write_bytes(raw)
            with self.assertRaises((ValueError,OSError)):a.agregar(1,"nuevo","nuevo")
            self.assertEqual(self.p.read_bytes(),raw)

    def test_known_absence_not_reset(self):
        a=self.cls(self.p);a.agregar(1,"uno","dos");self.p.unlink()
        with self.assertRaises(ValueError):a.agregar(1,"nuevo","nuevo")
        self.assertFalse(self.p.exists())

    def test_reloaded_after_external_recovery(self):
        a=self.cls(self.p);a.agregar(1,"uno","dos")
        self.p.write_text('{"1":[{"role":"user","content":"recuperado"}]}')
        a.agregar(1,"nuevo","respuesta")
        self.assertEqual([x["content"] for x in a.obtener(1)],["recuperado","nuevo","respuesta"])

    def test_lock_contention_and_unsafe_link(self):
        from luna_reparacion_segura import bloqueo_memoria_chat
        with bloqueo_memoria_chat(self.p):
            with self.assertRaises(TimeoutError):
                with bloqueo_memoria_chat(self.p,espera=0.01):pass
        lock=self.root/("."+self.p.name+".escritura.lock")
        lock.unlink();target=self.root/"otro";target.write_text("intacto")
        lock.symlink_to(target)
        with self.assertRaises(OSError):
            with bloqueo_memoria_chat(self.p):pass
        self.assertEqual(target.read_text(),"intacto")

    def test_real_restoration_with_common_lock(self):
        from test_automejora_luna import _crear_raiz
        from automejora_luna import SistemaAutomejora
        from luna_recuperacion_datos import guardar_diario
        from luna_reparacion_segura import bloqueo_memoria_chat
        # Usar el constructor de fixture real para evitar suponer argumentos.
        import test_automejora_luna as testmod
        cls=next(c for c in vars(testmod).values() if isinstance(c,type) and hasattr(c,"test_memoria_corrupta_vuelve_a_copia_valida"))
        _crear_raiz(self.root)
        obj=cls("test_memoria_corrupta_vuelve_a_copia_valida")._sistema(self.root)
        self.assertIsInstance(obj,SistemaAutomejora)
        a=self.cls(self.p);a.agregar(1,"conservar","respuesta")
        obj.snapshot_memoria()
        self.p.write_bytes(b'{roto')
        with bloqueo_memoria_chat(self.p):
            self.assertFalse(obj._restaurar_memoria(self.p.name)[0])
        self.assertEqual(self.p.read_bytes(),b'{roto')
        self.assertTrue(obj._restaurar_memoria(self.p.name)[0])
        self.assertTrue(any(f.read_bytes()==b'{roto' for f in obj.backups.glob("corrupto-*")))
        a.agregar(1,"nuevo","respuesta")
        self.assertEqual([x["content"] for x in a.obtener(1)],["conservar","respuesta","nuevo","respuesta"])

if __name__=="__main__":
    import sys
    if len(sys.argv)==3 and sys.argv[1]=="compose":
        compose(sys.argv[2])
    else:
        unittest.main(verbosity=2)
