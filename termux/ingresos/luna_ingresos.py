#!/usr/bin/env python3
"""Luna Termux: investigación de oportunidades, sin acciones financieras."""
import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import time
import urllib.request
from urllib.parse import urlsplit
from decimal import Decimal, InvalidOperation
from pathlib import Path

API = "https://remotive.com/api/remote-jobs?limit=100"
INTERVAL = 8 * 3600
MAX_BYTES = 3 * 1024 * 1024
TRACKS = {
    "traduccion": (r"translat|locali[sz]ation|interpreter|linguist|multilingual", "Ofrecer traducción y revisión albanés, italiano, español y rumano; primero muestra y presupuesto."),
    "atencion": (r"customer (support|service|success)|help desk|support agent", "Buscar atención al cliente multilingüe; comprobar idiomas, horario y elegibilidad."),
    "web": (r"wordpress|website|web developer|no.code|web design", "Preparar una demostración web propia; ofrecer presupuesto tras acordar alcance."),
    "administracion": (r"virtual assistant|data entry|administrative|operations assistant", "Proponer asistencia administrativa y verificar manejo autorizado de datos."),
}
WARNING = "Oferta no verificada: comprobar empresa, requisitos, ubicación, condiciones y derecho a trabajar. No pagar anticipos ni entregar documentos sensibles."

def clean(value, size=240):
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(value or "")).strip()[:size]

def public_link(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.hostname == "remotive.com" and not u.username and not u.password and u.port in (None, 443) and u.path.startswith("/remote-jobs/")
    except (ValueError, TypeError):
        return False

def db_open(path):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(path, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, region TEXT, salary TEXT, publication TEXT, track TEXT, observed INTEGER);
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS notified(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, track TEXT NOT NULL, received INTEGER NOT NULL, cost INTEGER NOT NULL, minutes INTEGER NOT NULL, note TEXT, created INTEGER NOT NULL);
    """)
    os.chmod(path, 0o600)
    return db

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Redirección no autorizada")

def fetch():
    req = urllib.request.Request(API, headers={"User-Agent": "Luna-Ingresos/0.1 personal research", "Accept": "application/json"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=20) as res:
        data = res.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Respuesta demasiado grande")
    payload = json.loads(data)
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise ValueError("Formato de fuente no válido")
    return payload["jobs"]

def classify(job):
    if not isinstance(job, dict) or not public_link(job.get("url")):
        return None
    ident, title = clean(job.get("id"), 80), clean(job.get("title"))
    if not ident or not title:
        return None
    # Solo metadatos: no se ejecuta ni interpreta como instrucciones el texto de ofertas.
    corpus = title + " " + clean(job.get("category"))
    tracks = [key for key, (pattern, _) in TRACKS.items() if re.search(pattern, corpus, re.I)]
    if not tracks:
        return None
    return (ident, title, clean(job.get("company_name")), job["url"], clean(job.get("candidate_required_location")), clean(job.get("salary")), clean(job.get("publication_date")), tracks[0])

def scan(db, loader=fetch, now=None):
    now = int(time.time() if now is None else now)
    # Reserva persistente de la ventana incluso si la red falla: evita peticiones duplicadas.
    with db:
        db.execute("BEGIN IMMEDIATE")
        paused = db.execute("SELECT v FROM meta WHERE k='paused'").fetchone()
        if paused and paused[0]=="1":
            return "Búsqueda pausada por el propietario."
        row = db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()
        if row and now - int(row[0]) < INTERVAL:
            return "Consulta omitida: próxima ventana cada 8 horas; usa report."
        db.execute("INSERT OR REPLACE INTO meta VALUES('attempt',?)", (str(now),))
    try:
        rows = [r for job in loader() if (r := classify(job))]
        rows = list({r[0]:r for r in rows}.values())
    except Exception as exc:
        with db:
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Error de fuente: " + type(exc).__name__,))
        return "Consulta fallida; se conservan resultados anteriores, sin inventar datos."
    with db:
        db.executemany("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)", [(*r, now) for r in rows])
        db.execute("INSERT OR REPLACE INTO meta VALUES('success',?)", (str(now),))
        db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Lectura correcta",))
    return f"Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons."

def cents(raw):
    try:
        d = Decimal(raw)
        if not d.is_finite() or d < 0 or d > 1000000 or d*100 != (d*100).to_integral_value():
            raise ValueError
        return int(d*100)
    except (InvalidOperation, ValueError, OverflowError):
        raise argparse.ArgumentTypeError("Importe EUR positivo o cero, hasta dos decimales")

def record(db, track, received, cost, minutes, note, receipt=None):
    if track not in TRACKS or not all(type(v) is int and v >= 0 for v in (received,cost,minutes)):
        raise ValueError("Resultado inválido")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if receipt is not None:
            if not isinstance(receipt,str) or not re.fullmatch(r"-?\d+:\d+",receipt):
                raise ValueError("Recibo inválido")
            if db.execute("INSERT OR IGNORE INTO receipts VALUES(?)",(receipt,)).rowcount == 0:
                return False
        db.execute("INSERT INTO results(track,received,cost,minutes,note,created) VALUES(?,?,?,?,?,?)",
                   (track, received, cost, minutes, clean(note), int(time.time())))
    return True

def report(db):
    meta = dict(db.execute("SELECT k,v FROM meta"))
    lines = ["LUNA INGRESOS — investigación privada y presupuesto cero", "Fuente: Remotive (publicación retrasada 24 h). " + meta.get("status", "Sin consulta todavía.")]
    if "success" in meta:
        ts = dt.datetime.fromtimestamp(int(meta["success"]), dt.timezone.utc)
        lines.append("Última lectura correcta UTC: " + ts.isoformat())
        for track, (pattern, action) in TRACKS.items():
            items = db.execute("SELECT title,company,url,region,salary,publication FROM jobs WHERE observed=? AND track=? ORDER BY publication DESC LIMIT 3",(int(meta["success"]),track)).fetchall()
            count = db.execute("SELECT COUNT(*) FROM jobs WHERE observed=? AND track=?",(int(meta["success"]),track)).fetchone()[0]
            lines.append(f"\n{track}: {count} coincidencias en muestra, no tamaño del mercado. {action}")
            for title, company, url, region, salary, pub in items:
                lines.append(f"- {title} — {company} | zona: {region or 'sin dato'} | salario anunciado: {salary or 'sin dato'} | {pub or 'fecha desconocida'} | Remotive: {url}")
    else:
        lines.extend(f"- {track}: {action}" for track, (_,action) in TRACKS.items())
    lines.append("\nResultados registrados por el propietario (no verificados bancariamente):")
    rows = db.execute("SELECT track,COUNT(*),SUM(received),SUM(cost),SUM(minutes) FROM results GROUP BY track ORDER BY SUM(received)-SUM(cost) DESC").fetchall()
    for track, n, income, cost, mins in rows:
        net = income-cost
        rate = f"{net*60/mins/100:.2f} EUR/h" if mins else "sin dato de tiempo"
        lines.append(f"- {track}: {n} registros, ingresos {income/100:.2f} EUR, costes {cost/100:.2f} EUR, margen antes de impuestos {net/100:.2f} EUR, {rate}")
    if not rows:
        lines.append("Sin ingresos comprobados. Probar un servicio pequeño antes de contratar nube.")
    trained=[(track,(income-cost)*60/mins/100,n) for track,n,income,cost,mins in rows if n>=3 and mins>0]
    if trained:
        best=max(trained,key=lambda x:x[1])
        lines.append(f"Prioridad aprendida de registros: {best[0]} ({best[1]:.2f} EUR/h; {best[2]} registros). Es un dato histórico, no una predicción. Revisar alternativas sin gasto.")
    else:
        lines.append("Aprendizaje: faltan al menos 3 resultados por actividad con tiempo registrado; no se presume rentabilidad.")
    lines.append(WARNING + " Toda candidatura, contacto, contratación o gasto requiere decisión del propietario.")
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(Path.home()/".luna-ingresos"/"mercado.sqlite3"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    sub.add_parser("report")
    p = sub.add_parser("record")
    p.add_argument("track", choices=TRACKS)
    p.add_argument("--received", required=True, type=cents)
    p.add_argument("--cost", required=True, type=cents)
    p.add_argument("--minutes", type=int, required=True)
    p.add_argument("--note", default="")
    args = parser.parse_args()
    db = db_open(args.db)
    try:
        if args.cmd == "scan":
            print(scan(db))
            print(report(db))
        elif args.cmd == "report":
            print(report(db))
        else:
            record(db,args.track,args.received,args.cost,args.minutes,args.note)
            print("Resultado anotado; no se ha movido dinero.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
