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
    if db.in_transaction:raise ValueError('Transacción externa; pausa no guardada.')
    with db:
        db.execute("INSERT OR REPLACE INTO meta VALUES('paused',?)",("1" if value else "0",))

def _reserve_alert(db):
    """Conserva recibos antes de notificar: evita duplicados tras reinicio.
    Una pérdida de envío puede omitir un aviso; /ingresos conserva todos los datos.
    """
    if db.in_transaction:return "",None
    with db:
        db.execute("BEGIN IMMEDIATE")
        meta=dict(db.execute("SELECT k,v FROM meta"))
        if meta.get("paused") not in (None,"0") or not core.confirmed_attempt(meta):
            return "",None
        if meta.get("alert_scan")==meta["success"]:
            return "",None
        rows=db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC,id ASC",(int(meta["success"]),)).fetchall()
        # Filtro preliminar de región, no acredita elegibilidad o cualificación.
        eligible=[r for r in rows if core.public_link(r[3]) and isinstance(r[2],str) and not core.UNSAFE.search(r[2]) and " ".join(r[2].casefold().split()) in {"worldwide","anywhere","global"}]
        if not eligible:
            return "",None
        chosen=eligible[:3]
        # Only reserve IDs included in this attempt; not a delivery receipt.
        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)",[(r[0],) for r in chosen])
        db.execute("INSERT OR REPLACE INTO meta VALUES('alert_scan',?)",(meta["success"],))
    return ("Luna Ingresos: etiqueta mundial declarada (requisitos pendientes de verificar):\n"+"\n".join(f"- {core.clean(title)} | {core.clean(region)} | Remotive: {url}" for _,title,region,url in chosen)+"\nConsulta /ingresos para ver el análisis. No se ha contactado ni gastado nada.",meta["success"])

def new_alert(db):
    return _reserve_alert(db)[0]


def _alert_current(db, scan):
    # Recheck just before transport. No lock is held during an external send;
    # after this boundary cancellation cannot retract an in-flight message.
    meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('paused','attempt','success','status','alert_scan')"))
    return (scan is not None and meta.get("paused") in (None,"0") and core.confirmed_attempt(meta)
            and meta.get("success")==scan and meta.get("alert_scan")==scan)


class IncomeWorker:
    def __init__(self, telegram, owner, path=None, loader=core.fetch, interval=900):
        self.telegram=telegram
        self.owner=owner
        self.path=path or db_path()
        self.loader=loader
        self.interval=max(120,interval)
        self.stop_event=threading.Event()
        self.wake=threading.Event()
        self.closed=threading.Event()
        self.thread=None

    def once(self):
        chat_id=self.owner.chat_id
        def active():
            current=self.owner.chat_id
            return not self.stop_event.is_set() and type(current) is int and current==chat_id
        if type(chat_id) is not int or not active():
            return
        db=core.db_open(self.path)
        try:
            if not active():return
            core.scan(db,self.loader)
            if not active():return
            msg, scan=_reserve_alert(db)
            if msg and active() and _alert_current(db,scan) and active():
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

    def _run_until_closed(self):
        try:
            self.loop()
        finally:
            self.closed.set()

    def start(self):
        if self.thread is None:
            self.thread=threading.Thread(target=self._run_until_closed,name="luna-ingresos",daemon=True)
            self.thread.start()

    def solicitar_detencion(self):
        self.stop_event.set()
        self.wake.set()

    def esperar_detencion(self):
        if self.thread is not None and self.thread.ident is not None:
            while not self.closed.is_set():
                try:
                    self.closed.wait(0.25)
                except KeyboardInterrupt:
                    continue
            self.thread.join()

    def stop(self):
        self.solicitar_detencion()
        if self.thread is not None and self.thread is not threading.current_thread():
            self.thread.join(timeout=2)

def command(cmd,arg,chat_id,message_id,worker=None,path=None):
    """Llamar exclusivamente después del control de propietario de Aplicacion."""
    if cmd not in COMMANDS:
        return None
    try:
        db=core.db_open(path or db_path())
        try:
            return _command_open(db,cmd,arg,chat_id,message_id,worker)
        finally:
            db.close()
    except (sqlite3.Error,OSError):
        # A failed open/transaction is not a recorded result, confirmed pause,
        # or scheduled scan. A commit/close error may leave the outcome unknown.
        return "No pude confirmar la operación de Ingresos por un problema de almacenamiento. Revisa /ingresos antes de repetirla."

def _command_open(db,cmd,arg,chat_id,message_id,worker):
    if cmd=="/ingresos":
        return core.report(db,include_status=True)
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
            ingresos,gastos,duracion=core.cents(received),core.cents(cost),int(minutes)
            saved=core.record(db,track,ingresos,gastos,duracion,"resultado declarado",f"{chat_id}:{message_id}")
            return f"Resultado registrado: ingresos {ingresos/100:.2f} EUR, costes {gastos/100:.2f} EUR, {duracion} min. No se ha movido dinero." if saved else "Ese resultado ya se registró."
        except core.ResultadoFueraLimites as exc:
            return str(exc)
        except (ValueError,TypeError,core.argparse.ArgumentTypeError):
            return "Usa /ingresos_resultado actividad | ingresos EUR | costes EUR | minutos. Actividades: "+", ".join(core.TRACKS)+". Sin separador de miles y hasta dos decimales. Registra solo resultados reales."
