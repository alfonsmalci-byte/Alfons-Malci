"""Read existing local work records, not an execution or authorization engine."""
from __future__ import annotations
from contextlib import contextmanager,closing
from pathlib import Path
import os,re,sqlite3,stat,unicodedata
from luna_evidencia_chat import memory_safe,unsafe_presentation
from luna_herramientas_v10 import proteger_secretos
from luna_experiencia import clasificar

LIMIT=15
UNAVAILABLE="No pude comprobar el registro local (ocupado, inseguro o incompatible). No cambié datos ni ejecuté trabajos."
_FOOTER="Solo estado registrado localmente; no prueba de ejecución externa ni autorización."
_FILES={"plan":"herramientas_luna.sqlite3","tarea":"herramientas_luna.sqlite3","objetivo":"objetivos_luna.sqlite3"}
_ID=r"[1-9][0-9]{0,8}"
_HEAD=re.compile(r"^(/(?:planes|estado_plan|objetivos|estado_objetivo|tareas|autonomia))(?=@|\s|$)",re.I)
_PLURAL={"planes":"plan","objetivos":"objetivo","tareas":"tarea"}
_SINGULAR={"plan":"plan","objetivo":"objetivo","tarea":"tarea"}
_STATES={"borrador","activo","pausado","bloqueado","cancelado","completado"}
_STEP_STATES={"pendiente","esperando","en_curso","bloqueado","completado"}
_PLAN_TOOLS={"calcular","razonar","verificar","memoria"}
_OBJ_TOOLS=_PLAN_TOOLS|{"investigar","conocimiento","recursos","metacognicion","decisiones","experiencias","verificar_resultado"}
class StateError(ValueError):pass

def intent(text):
    """Bounded, exact question/command grammar; no inference from prose."""
    if not isinstance(text,str) or not text.strip():return None
    t=text.strip()
    m=_HEAD.match(t)
    if m:
        cmd=m[1].lower();parts=t.split(maxsplit=1);arg=parts[1].strip() if len(parts)==2 else ""
        if cmd=="/autonomia":
            if arg in {"pausa","reanudar"}:return None
            return ("objetivo",None if not arg else 0,cmd)
        if cmd in ("/planes","/objetivos","/tareas"):
            return (_PLURAL[cmd[1:]],None if not arg else 0,cmd)
        kind=cmd.split("_")[1]
        return (kind,int(arg) if re.fullmatch(_ID,arg) else 0,cmd)
    if len(t)>240:return None
    t="".join(c for c in unicodedata.normalize("NFD",t.casefold()) if unicodedata.category(c)!="Mn")
    t=re.sub(r"[ \t]+"," ",t.strip("¿? "))
    m=re.fullmatch(r"(?:como van|cuales son|que) (?:mis |tus |los |las )?(planes|objetivos|tareas)(?: (?:pendientes|guardados|guardadas))?",t)
    if not m:m=re.fullmatch(r"que (planes|objetivos|tareas) (?:tengo|tienes)(?: pendientes)?",t)
    if m:return (_PLURAL[m[1]],None,None)
    m=re.fullmatch(r"(?:que queda por hacer (?:del|de la)|como va (?:el|la|mi)|cual es el estado (?:del|de la)|estado (?:del|de la)) (plan|objetivo|tarea) #?([0-9]{1,30})",t)
    if m:return (_SINGULAR[m[1]],int(m[2]) if re.fullmatch(_ID,m[2]) else 0,None)
    m=re.fullmatch(r"que queda por hacer (?:de mis|de los|de las) (planes|objetivos|tareas)",t)
    if m:return (_PLURAL[m[1]],None,None)
    return None

def _ident(s):return s.st_dev,s.st_ino
def _sidecars(p):
    for suffix in ("-wal","-shm","-journal"):
        try:Path(str(p)+suffix).lstat()
        except FileNotFoundError:continue
        raise StateError("sidecar")
def _file_ok(s):
    return stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o077 and 100<=s.st_size<=64*1024*1024

@contextmanager
def _snapshot(root,kind):
    root=Path(root).absolute()
    rs=root.lstat()
    if not stat.S_ISDIR(rs.st_mode) or rs.st_uid!=os.getuid() or rs.st_mode&0o022 or root.resolve(strict=True)!=root:
        raise StateError("root")
    p=root/_FILES[kind]
    _sidecars(p)
    try:ps=p.lstat()
    except FileNotFoundError:
        yield None;return
    if not _file_ok(ps):raise StateError("file")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        fs=os.fstat(fd);header=os.read(fd,100)
        if _ident(fs)!=_ident(ps) or not _file_ok(fs) or header[:16]!=b"SQLite format 3\0" or header[18:20]!=b"\1\1":
            # WAL mode may need to create shared-memory sidecars for a reader.
            # Do not open it here, nor a database needing journal recovery.
            raise StateError("header")
    finally:os.close(fd)
    with closing(sqlite3.connect(p.as_uri()+"?mode=ro&cache=private",uri=True,timeout=.15)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        if db.execute("PRAGMA query_only").fetchone()!=(1,) or db.execute("PRAGMA trusted_schema").fetchone()!=(0,):
            raise StateError("sqlite protection")
        budget=[0]
        def progress():
            budget[0]+=1
            return int(budget[0]>250)
        db.set_progress_handler(progress,1000)
        db.execute("BEGIN")
        _sidecars(p)
        if _ident(p.lstat())!=_ident(ps) or _ident(root.lstat())!=_ident(rs):raise StateError("replaced")
        yield db
        if _ident(p.lstat())!=_ident(ps) or _ident(root.lstat())!=_ident(rs):raise StateError("replaced")
        _sidecars(p)
        db.rollback()

# SQLite length(TEXT) stops at the first NUL. Bound transfer in bytes
# before testing text length, reject NUL and non-TEXT storage classes.
# Only fixed column names and limits defined here are interpolated.
def _text_col(name,limit,*,result=False):
    return (f"CASE WHEN typeof({name})='text' AND length(CAST({name} AS BLOB))<={4*limit} "
            f"AND instr({name},char(0))=0 AND length({name})<={limit} THEN {name}"+
            (f" WHEN {name} IS NOT NULL THEN ''" if result else "")+" END")

def _int_col(name):
    return f"CASE WHEN typeof({name})='integer' THEN {name} END"

# Exact known schemas; no views, virtual tables or unbounded SQL input.
def _table(db,name,columns):
    row=db.execute("SELECT "+_text_col("type",16)+","+_text_col("sql",4096)+" FROM sqlite_master WHERE name=?",(name,)).fetchone()
    if row is None:return False
    if row[0]!="table" or not isinstance(row[1],str) or not re.match(r"CREATE\s+TABLE\s+",row[1],re.I):
        raise StateError("schema")
    if tuple(x[1] for x in db.execute("SELECT cid,"+_text_col("name",64)+" FROM pragma_table_info(?) LIMIT ?",(name,len(columns)+1)))!=columns:raise StateError("schema")
    return True

def _display(text):
    if not isinstance(text,str) or not memory_safe(text,proteger_secretos) or unsafe_presentation(text,allow_linebreak=True):
        return "[texto sensible o no comprobable omitido]"
    text=" ".join(text.split())
    return text if len(text)<=100 else text[:97]+"…"

def _id_ok(x):return type(x) is int and 1<=x<=999999999
def _records(db,table,idcol,num,select,order):
    if num is not None:return db.execute("SELECT "+select+" FROM "+table+" WHERE "+idcol+"=?",(num,)).fetchall()
    return db.execute("SELECT "+select+" FROM "+table+" ORDER BY "+order+" LIMIT "+str(LIMIT+1)).fetchall()

def _plan_step(h,r):
    if r is None:return "sin registro"
    if not isinstance(r,str) or not r.strip():return "no interpretable"
    if h=="memoria":
        return "sin evidencia" if r=="No encontré recuerdos coincidentes." else "lectura registrada"
    cls=clasificar(r)
    if h=="verificar" and cls=="contradiccion":return "contradicción"
    if cls=="error":return "error registrado"
    if cls=="sin_resultado" or r.startswith("No se puede deducir"):return "sin evidencia"
    if h=="verificar" and r.startswith("Correcto. Comprobación exacta:"):return "resultado registrado"
    if h=="calcular" and re.fullmatch(r"Resultado local: [+-]?[0-9]+(?:\.[0-9]+)?",r):return "resultado registrado"
    if h=="razonar" and r.startswith(("Cálculo local: ","Resultado exacto: ","Infinitas soluciones:","Sin solución:","Demostrado: ")):
        return "resultado registrado"
    return "no interpretable"

def _plan_lines(db,num):
    a=_table(db,"planes_locales",("id","titulo","fecha"));b=_table(db,"pasos_locales",("plan_id","orden","herramienta","entrada","resultado"))
    if not a and not b:return ["No hay planes guardados en la base local."]
    if not a or not b:raise StateError("schema")
    rows=_records(db,"planes_locales","id",num,",".join((_int_col("id"),_text_col("titulo",120))),"id DESC")
    lines=[]
    for i,title in rows[:LIMIT]:
        steps=db.execute("SELECT "+",".join((_int_col("orden"),_text_col("herramienta",32),_text_col("entrada",300),_text_col("resultado",1600,result=True)))+" FROM pasos_locales WHERE plan_id=? ORDER BY orden LIMIT 7",(i,)).fetchall()
        if not _id_ok(i) or not 1<=len(steps)<=6 or [x[0] for x in steps]!=list(range(1,len(steps)+1)) or any(x[1] not in _PLAN_TOOLS for x in steps):raise StateError("steps")
        labels=[_plan_step(h,r) for _,h,_,r in steps]
        n=sum(x in {"resultado registrado","lectura registrada"} for x in labels)
        others=[f"{labels.count(x)} {x}" for x in ("contradicción","sin evidencia","error registrado","no interpretable","sin registro") if x in labels]
        lines.append(f"Plan {i}: {_display(title)} — {n}/{len(steps)} con resultado local registrado"+("; "+", ".join(others) if others else "")+".")
        if num is not None:
            for (o,h,arg,result),label in zip(steps,labels):
                lines.append(f"Paso {o} ({h} {_display(arg)}): {label}."+(" Resultado guardado: "+_display(result) if result is not None else ""))
        if "contradicción" in labels:lines.append(f"Contradicción registrada en paso {labels.index('contradicción')+1}; no afirmo plan completado.")
    if not rows:return ["No existe ese plan en el registro local." if num else "No hay planes guardados en la base local."]
    if len(rows)>LIMIT:lines.append("Hay más planes guardados; muestro los 15 más recientes.")
    lines.append("Sin registro no distingue pendiente de intento interrumpido.")
    return lines

def _objective_step(h,e,r):
    if e!="completado":return e
    if not isinstance(r,str) or not r.strip():return "incoherente"
    if h=="verificar_resultado" and r.startswith("Correcto. Aproximación decimal verificada a 28 cifras significativas: ") and r.endswith("No son una igualdad exacta."):
        return "completado"
    if h in _PLAN_TOOLS or h=="verificar_resultado":
        label=_plan_step("verificar" if h=="verificar_resultado" else h,r)
        return "completado" if label in ("resultado registrado","lectura registrada") else "incoherente"
    if clasificar(r)!="ok" or r.startswith(("No se pudo","Todavía no hay","No se puede deducir")) or "no disponible" in r[:500]:
        return "incoherente"
    return "completado"

def _objective_lines(db,num):
    a=_table(db,"objetivos",("id","titulo","prioridad","horizonte","estado","fecha"))
    b=_table(db,"pasos",("objetivo","orden","herramienta","entrada","estado","resultado","proxima","intentos","inicio"))
    c=_table(db,"control",("id","pausa"))
    if not any((a,b,c)):return ["Aún no hay objetivos guardados en la base local."]
    if not all((a,b,c)):raise StateError("schema")
    pause=db.execute("SELECT "+_int_col("pausa")+" FROM control WHERE id=1").fetchone()
    if pause not in ((0,),(1,)):raise StateError("control")
    rows=_records(db,"objetivos","id",num,",".join((_int_col("id"),_text_col("titulo",120),_text_col("estado",32))),"prioridad,id DESC")
    lines=["Motor de objetivos: pausa registrada." if pause==(1,) else "Motor de objetivos: pausa no registrada (no comprueba que esté funcionando)."]
    for i,title,state in rows[:LIMIT]:
        steps=db.execute("SELECT "+",".join((_int_col("orden"),_text_col("herramienta",32),_text_col("entrada",300),_text_col("estado",32),_text_col("resultado",2800,result=True)))+" FROM pasos WHERE objetivo=? ORDER BY orden LIMIT 9",(i,)).fetchall()
        if not _id_ok(i) or state not in _STATES or not 1<=len(steps)<=8 or [x[0] for x in steps]!=list(range(1,len(steps)+1)) or any(h not in _OBJ_TOOLS or e not in _STEP_STATES for _,h,_,e,_ in steps):raise StateError("steps")
        labels=[_objective_step(h,e,r) for _,h,_,e,r in steps]
        n=labels.count("completado")
        other=[f"{labels.count(x)} {x.replace('_',' ')}" for x in ("pendiente","esperando","en_curso","bloqueado","incoherente") if x in labels]
        lines.append(f"Objetivo {i}: {_display(title)} — estado guardado {state}; {n}/{len(steps)} marcados completados con resultado"+("; "+", ".join(other) if other else "")+".")
        if n<len(steps) and state=="completado":lines.append("Estado incoherente; no afirmo objetivo completado.")
        if num is not None:
            for (o,h,arg,_,result),label in zip(steps,labels):
                lines.append(f"Paso {o} ({h} {_display(arg)}): {label.replace('_',' ')}."+(" Resultado guardado: "+_display(result) if result is not None else ""))
    if not rows:lines.append("No existe ese objetivo en el registro local." if num else "Aún no hay objetivos guardados en la base local.")
    if len(rows)>LIMIT:lines.append("Hay más objetivos guardados; muestro hasta 15 por prioridad.")
    if any("en curso" in x for x in lines):lines.append("En curso es una marca guardada, no prueba de un proceso vivo.")
    return lines

def _task_lines(db,num):
    if not _table(db,"tareas",("id","texto","hecha","fecha")):return ["No hay tareas guardadas en la base local."]
    if num is None:
        stats=db.execute("SELECT COUNT(*),SUM(hecha=0),SUM(hecha=1) FROM tareas").fetchone()
        total,pending,done=stats;pending=pending or 0;done=done or 0
        if total>1000 or total!=pending+done:raise StateError("tasks")
        rows=db.execute("SELECT "+",".join((_int_col("id"),_text_col("texto",500),_int_col("hecha")))+" FROM tareas WHERE hecha=0 ORDER BY id LIMIT ?",(LIMIT+1,)).fetchall()
        lines=[f"Tareas locales: {pending} pendientes, {done} marcadas hechas. No son avisos programados."]
        if not pending:lines.append("No hay tareas pendientes.")
    else:
        rows=db.execute("SELECT "+",".join((_int_col("id"),_text_col("texto",500),_int_col("hecha")))+" FROM tareas WHERE id=?",(num,)).fetchall()
        lines=[] if rows else ["No existe esa tarea en el registro local."]
    for i,title,state in rows[:LIMIT]:
        if not _id_ok(i) or type(state) is not int or state not in (0,1):raise StateError("task")
        lines.append(f"Tarea {i}: {_display(title)} — {'marcada hecha' if state else 'pendiente'}.")
    if len(rows)>LIMIT:lines.append("Hay más tareas pendientes; muestro las primeras 15.")
    return lines

def reply(root,kind,num=None):
    if kind not in _FILES or (num is not None and not _id_ok(num)):return "Indica un número válido para consultar el registro, sin ejecutar nada."
    try:
        with _snapshot(root,kind) as db:
            if db is None:lines=[{"plan":"No hay planes guardados","objetivo":"Aún no hay objetivos guardados","tarea":"No hay tareas guardadas"}[kind]+" en esta base local: aún no existe el archivo."]
            else:lines={"plan":_plan_lines,"objetivo":_objective_lines,"tarea":_task_lines}[kind](db,num)
        # Keep the qualification intact even when many records contain long titles.
        out="\n".join(lines)
        if len(out)>3200:out=out[:3100]+"\n[Vista acotada; consulta un número concreto.]"
        return out+"\n"+_FOOTER
    except (OSError,sqlite3.Error,StateError,UnicodeError,TypeError,ValueError):
        return UNAVAILABLE
