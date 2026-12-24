"""Adapter del consumidor Telegram existente; nunca crea un segundo bot."""
import sqlite3
import threading
from pathlib import Path
import re
import luna_ingresos as core

COMMANDS = frozenset({"/ingresos","/ingresos_buscar","/ingresos_pausar","/ingresos_reanudar","/ingresos_resultado"})

def db_path():
    return Path.home()/".luna-ingresos"/"mercado.sqlite3"

def pause(db, value):
    with db:
        db.execute("INSERT OR REPLACE INTO meta VALUES('paused',?)",("1" if value else "0",))

def new_alert(db):
    """Conserva recibos antes de notificar: evita duplicados tras reinicio.
    Una pérdida de envío puede omitir un aviso; /ingresos conserva todos los datos.
    """
    with db:
        db.execute("BEGIN IMMEDIATE")
        meta=dict(db.execute("SELECT k,v FROM meta"))
        if meta.get("paused")=="1" or meta.get("status")!="Lectura correcta" or "success" not in meta:
            return ""
        rows=db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC",(int(meta["success"]),)).fetchall()
        # Filtro preliminar de región, no acredita elegibilidad o cualificación.
        eligible=[r for r in rows if re.search(r"\b(europe|emea|worldwide|italy|italia|albania|anywhere|global)\b",r[2],re.I)]
        if not eligible:
            return ""
        chosen=eligible[:3]
        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)",[(r[0],) for r in eligible])
    return "Luna Ingresos: nuevas coincidencias por región (no verificadas):\n"+"\n".join(f"- {title} | {region} | Remotive: {url}" for _,title,region,url in chosen)+"\nConsulta /ingresos para ver el análisis. No se ha contactado ni gastado nada."

class IncomeWorker:
    def __init__(self, telegram, owner, path=None, loader=core.fetch, interval=900):
        self.telegram=telegram
        self.owner=owner
        self.path=path or db_path()
        self.loader=loader
        self.interval=max(120,interval)
        self.stop_event=threading.Event()
        self.wake=threading.Event()
        self.thread=None

    def once(self):
        chat_id=self.owner.chat_id
        if not isinstance(chat_id,int):
            return
        db=core.db_open(self.path)
        try:
            core.scan(db,self.loader)
            msg=new_alert(db)
            if msg and not self.stop_event.is_set() and self.owner.chat_id==chat_id:
                self.telegram.enviar(chat_id,msg)
        finally:
            db.close()

    def loop(self):
        while not self.stop_event.is_set():
            try:
                self.once()
            except Exception:
                # Aislar fallo, no registrar contenido privado ni matar Telegram.
                pass
            self.wake.wait(self.interval)
            self.wake.clear()

    def start(self):
        if self.thread is None:
            self.thread=threading.Thread(target=self.loop,name="luna-ingresos",daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.wake.set()
        if self.thread is not None:
            self.thread.join(timeout=2)

def command(cmd,arg,chat_id,message_id,worker=None,path=None):
    """Llamar exclusivamente después del control de propietario de Aplicacion."""
    if cmd not in COMMANDS:
        return None
    db=core.db_open(path or db_path())
    try:
        if cmd=="/ingresos":
            state=dict(db.execute("SELECT k,v FROM meta"))
            return ("Búsqueda automática: "+("pausada" if state.get("paused")=="1" else "activada cuando el servicio Telegram esté activo")+"\n"+core.report(db))
        if cmd=="/ingresos_pausar":
            pause(db,True)
            return "Investigación automática pausada. Los datos se conservan; una consulta ya iniciada puede continuar."
        if cmd=="/ingresos_reanudar":
            pause(db,False)
            if worker: worker.wake.set()
            return "Reanudada; se respeta la ventana de 8 horas."
        if cmd=="/ingresos_buscar":
            if worker: worker.wake.set()
            return "Consulta solicitada al supervisor; si está pausada o aún no toca no se hace otra petición. Usa /ingresos."
        if cmd=="/ingresos_resultado":
            if type(chat_id) is not int or type(message_id) is not int or message_id<0:
                return "No pude comprobar el identificador de registro."
            try:
                track,received,cost,minutes=[x.strip() for x in arg.split("|")]
                saved=core.record(db,track,core.cents(received),core.cents(cost),int(minutes),"resultado declarado",f"{chat_id}:{message_id}")
                return "Resultado registrado para el aprendizaje. No se ha movido dinero." if saved else "Ese resultado ya se registró."
            except (ValueError,TypeError,core.argparse.ArgumentTypeError):
                return "Usa /ingresos_resultado actividad | ingresos EUR | costes EUR | minutos. Actividades: "+", ".join(core.TRACKS)+". Registra solo resultados reales."
    finally:
        db.close()
