"""Objetivos persistentes, autorización explícita y autonomía de lectura limitada."""
import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from luna_recursos import mantenimiento_disponible,resumen as recursos
from luna_herramientas_v10 import proteger_secretos
from luna_cognicion import PlanesLocales
from luna_experiencia import Experiencia,clasificar
from luna_curiosidad import Curiosidad
from luna_metacognicion import Metacognicion
from luna_decisiones import Decisiones
from luna_verificador import verificar_calculo, verificar_resultado_decimal

MAX_OBJETIVOS=50
MAX_PASOS=8
SIMPLES={"calcular","razonar","verificar","memoria"}
LECTURAS={"recursos","metacognicion","decisiones","experiencias"}
CON_ARGUMENTO=SIMPLES|{"investigar","conocimiento"}
PRIORIDADES={"alta":0,"normal":1,"baja":2}
HORIZONTES={"corto","largo"}

class Objetivos:
    def __init__(self,raiz):
        self.raiz=Path(raiz)
        self.ruta=self.raiz/"objetivos_luna.sqlite3"

    def _db(self):
        fd=os.open(self.ruta,os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        try:os.fchmod(fd,0o600)
        finally:os.close(fd)
        db=sqlite3.connect(self.ruta,timeout=.15)
        try:
            db.execute("CREATE TABLE IF NOT EXISTS objetivos (id INTEGER PRIMARY KEY,titulo TEXT,prioridad INTEGER,horizonte TEXT,estado TEXT,fecha INTEGER)")
            db.execute("CREATE TABLE IF NOT EXISTS pasos (objetivo INTEGER,orden INTEGER,herramienta TEXT,entrada TEXT,estado TEXT DEFAULT 'pendiente',resultado TEXT,proxima INTEGER DEFAULT 0,intentos INTEGER DEFAULT 0,inicio INTEGER DEFAULT 0, PRIMARY KEY(objetivo,orden))")
            db.execute("CREATE TABLE IF NOT EXISTS control (id INTEGER PRIMARY KEY CHECK(id=1), pausa INTEGER)")
            db.execute("INSERT OR IGNORE INTO control VALUES(1,0)")
            db.commit()
            return db
        except Exception:
            db.close();raise

    @staticmethod
    def _id(valor):
        if not re.fullmatch(r"[1-9][0-9]{0,8}",valor.strip()):raise ValueError("Indica el número del objetivo.")
        return int(valor)

    def crear(self,texto):
        if not texto.strip() or len(texto)>2600 or proteger_secretos(texto)!=texto:
            raise ValueError("Escribe un objetivo sin secretos, de hasta 2600 caracteres.")
        partes=[x.strip() for x in texto.split("|")]
        prioridad=1;horizonte="corto"
        if len(partes)>1 and partes[0] and all(x in PRIORIDADES or x in HORIZONTES for x in partes[0].lower().split()):
            for x in partes.pop(0).lower().split():
                if x in PRIORIDADES:prioridad=PRIORIDADES[x]
                else:horizonte=x
        titulo=partes[0]
        if len(partes)==1:
            m=re.fullmatch(r"investigar\s+(.+)",titulo,re.I)
            calc=re.fullmatch(r"calcular\s+(.+)",titulo,re.I)
            if m:partes.append("investigar "+m[1]);horizonte="largo"
            elif calc:partes.append("calcular "+calc[1]);partes.append("verificar_resultado")
            elif titulo.casefold() in {"diagnóstico","diagnostico","revisar luna","mejorar rendimiento","revisar rendimiento"}:
                partes.extend(["recursos","experiencias","metacognicion","decisiones"])
            else:raise ValueError("Usa /objetivo investigar SQLite, /objetivo diagnóstico o /objetivo título | calcular 25*18 | verificar 25*18=450.")
        if not 1<=len(titulo)<=120 or not 1<=len(partes)-1<=MAX_PASOS:
            raise ValueError("Título de hasta 120 caracteres; entre 1 y 8 pasos.")
        pasos=[]
        for parte in partes[1:]:
            trozos=parte.split(maxsplit=1)
            if not trozos:raise ValueError("Paso vacío.")
            h=trozos[0].lower();a=trozos[1].strip() if len(trozos)==2 else ""
            if h in CON_ARGUMENTO and a and len(a)<=300:
                if h=="investigar" and (a.isdecimal() or a.casefold() in {"pausa","pausar","reanudar"} or not 4<=len(a)<=160 or re.search(r"@|https?://|\b\d{7,}\b|\b(?:contraseña|password|token|api.?key|secreto|direccion exacta|dirección exacta)\b",a,re.I)):
                    raise ValueError("La investigación solo admite un tema público sin claves ni datos personales.")
            elif h in LECTURAS and not a:pass
            elif h=="verificar_resultado" and not a and pasos and pasos[-1][0]=="calcular":pass
            else:raise ValueError("Paso no permitido. Usa calcular, razonar, verificar, memoria, investigar, conocimiento, recursos, metacognicion, decisiones o experiencias.")
            pasos.append((h,a))
        with closing(self._db()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM objetivos").fetchone()[0]>=MAX_OBJETIVOS:raise ValueError("Límite de objetivos; conservé los anteriores.")
            id_=db.execute("INSERT INTO objetivos(titulo,prioridad,horizonte,estado,fecha) VALUES (?,?,?,'borrador',?)",(titulo,prioridad,horizonte,int(time.time()))).lastrowid
            db.executemany("INSERT INTO pasos(objetivo,orden,herramienta,entrada) VALUES (?,?,?,?)",[(id_,i,h,a) for i,(h,a) in enumerate(pasos,1)])
        return f"Objetivo #{id_} en borrador ({horizonte}, {len(pasos)} pasos). Nada ejecutado. Solo cálculo, lectura y búsqueda pública autorizable; sin compras ni cambios externos. Autoriza con /autorizar_objetivo {id_}.\n"+self.estado(str(id_))

    def control(self,accion,valor=""):
        if accion in {"pausa_global","reanudar_global"}:
            with closing(self._db()) as db,db:
                db.execute("UPDATE control SET pausa=? WHERE id=1",(int(accion=="pausa_global"),))
            return "Autonomía pausada para nuevos pasos." if accion=="pausa_global" else "Autonomía reanudada, sujeta a RAM y permisos."
        id_=self._id(valor)
        permitidos={"autorizar":({"borrador"},"activo"),"pausar":({"activo"},"pausado"),"reanudar":({"pausado"},"activo"),"cancelar":({"borrador","activo","pausado","bloqueado"},"cancelado")}
        estados,nuevo=permitidos[accion]
        with closing(self._db()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            f=db.execute("SELECT estado FROM objetivos WHERE id=?",(id_,)).fetchone()
            if not f or f[0] not in estados:return "No se puede cambiar ese objetivo desde su estado actual. No se borró nada."
            if accion=="reanudar":
                estados_pasos={r[0] for r in db.execute("SELECT estado FROM pasos WHERE objetivo=?",(id_,))}
                if "bloqueado" in estados_pasos:nuevo="bloqueado"
                elif estados_pasos=={"completado"}:nuevo="completado"
            db.execute("UPDATE objetivos SET estado=? WHERE id=?",(nuevo,id_))
        return f"Objetivo #{id_}: {nuevo}. Los resultados anteriores se conservan."

    def _ejecutar(self,h,a,previo):
        """Devuelve estado, resultado, retardo de reintento; sin herramientas arbitrarias."""
        if h in SIMPLES:
            e=Experiencia(self.raiz);inicio=time.monotonic();he="plan_"+h
            if e.conocido(he,a):
                e.registrar(he,"evitado",inicio)
                return "bloqueado","Entrada con fallo conocido. Crea un objetivo corregido.",0
            try:r=PlanesLocales(self.raiz)._ejecutar_paso(h,a)
            except (ValueError,ArithmeticError,SyntaxError,OSError) as exc:
                determinista=h in {"calcular","verificar","razonar"} and isinstance(exc,(ValueError,ArithmeticError,SyntaxError))
                e.registrar(he,"error",inicio,fallo=a if determinista and h in {"calcular","verificar"} else None)
                return ("bloqueado" if determinista else "esperando",proteger_secretos(str(exc))[:220],3600)
            estado=clasificar(r)
            e.registrar(he,estado,inicio,fallo=a if estado=="contradiccion" else None)
            # Una meta no se declara cumplida si no encontró información o si
            # la deducción no pudo demostrar el objetivo solicitado.
            if estado=="contradiccion":return "bloqueado",r,0
            if estado in {"error","sin_resultado"} or r.startswith("No se puede deducir"):
                return "esperando",r,3600
            return "completado",r,0
        if h=="verificar_resultado":
            if not previo or previo[0]!="calcular" or not str(previo[2]).startswith("Resultado local: "):
                return "bloqueado","No hay cálculo anterior verificable.",0
            inicio=time.monotonic()
            r=verificar_resultado_decimal(previo[1],previo[2].removeprefix("Resultado local: "),len(previo)==4 and previo[3] is True)
            Experiencia(self.raiz).registrar("plan_verificar",clasificar(r),inicio)
            return ("completado" if r.startswith("Correcto.") else "bloqueado"),r,0
        if h in {"investigar","conocimiento"}:
            c=Curiosidad(self.raiz)
            r=c.conocimiento(a,silencioso=True)
            if r:return "completado",r,0
            if h=="investigar":
                aviso=c.agregar(a)
                if aviso.startswith(("Indica","Cola llena")):return "bloqueado",aviso,0
                return "esperando",aviso+" Falta evidencia documental; objetivo no concluido.",3600
            return "esperando","Todavía no hay conocimiento documentado de ese tema.",3600
        if h=="recursos":return "completado",recursos(),0
        if h=="experiencias":return "completado",Experiencia(self.raiz).resumen(),0
        if h=="metacognicion":return "completado",Metacognicion(self.raiz).resumen(),0
        if h=="decisiones":return "completado",Decisiones(self.raiz).resumen(),0
        return "bloqueado","Herramienta no autorizada.",0

    def avanzar(self,valor=None):
        ahora=int(time.time())
        permitido,motivo=mantenimiento_disponible()
        if not permitido:return "Objetivos aplazados: "+motivo+"."
        id_manual=self._id(valor) if valor is not None else None
        try:
            with closing(self._db()) as db,db:
                db.execute("BEGIN IMMEDIATE")
                if db.execute("SELECT pausa FROM control WHERE id=1").fetchone()[0]:return "Autonomía pausada."
                # Un trabajador como máximo. Reanudación de pasos interrumpidos,
                # seguros por ser lecturas/cálculos o inserción idempotente en cola.
                db.execute("UPDATE pasos SET estado='esperando',proxima=? WHERE estado='en_curso' AND inicio<?",(ahora,ahora-300))
                if db.execute("SELECT 1 FROM pasos WHERE estado='en_curso'").fetchone():return "Otro paso está en ejecución."
                sql="""SELECT o.id,p.orden,p.herramienta,p.entrada,p.intentos
                    FROM objetivos o JOIN pasos p ON o.id=p.objetivo
                    WHERE o.estado='activo' AND p.estado IN ('pendiente','esperando') AND p.proxima<=?
                    AND NOT EXISTS(SELECT 1 FROM pasos a WHERE a.objetivo=o.id AND a.orden<p.orden AND a.estado!='completado')"""
                args=[ahora]
                if id_manual is not None:sql+=" AND o.id=?";args.append(id_manual)
                f=db.execute(sql+" ORDER BY o.prioridad,p.proxima,o.id,p.orden LIMIT 1",args).fetchone()
                if not f:return "No hay pasos autorizados y disponibles en este momento."
                id_,orden,h,a,n=f
                previo=db.execute("SELECT herramienta,entrada,resultado FROM pasos WHERE objetivo=? AND orden=? AND estado='completado'",(id_,orden-1)).fetchone()
                if h=="verificar_resultado" and previo:
                    terminal=not db.execute("SELECT 1 FROM pasos WHERE objetivo=? AND orden>? LIMIT 1",(id_,orden)).fetchone()
                    previo=(*previo,terminal)
                db.execute("UPDATE pasos SET estado='en_curso',inicio=?,intentos=intentos+1 WHERE objetivo=? AND orden=?",(ahora,id_,orden))
            try:estado,r,retardo=self._ejecutar(h,a,previo)
            except (OSError,ValueError,sqlite3.Error,ArithmeticError,SyntaxError):
                estado,r,retardo="esperando","No se pudo completar el paso. Se conserva para reintentar.",3600
            r=proteger_secretos(str(r))[:2800]
            if estado=="completado" and (r.startswith(("No pude leer","No se pudo leer")) or (r.startswith(("Registro de","Memoria de experiencia")) and "no disponible" in r)):
                estado,retardo="esperando",3600
            with closing(self._db()) as db,db:
                db.execute("BEGIN IMMEDIATE")
                cambiado=db.execute("UPDATE pasos SET estado=?,resultado=?,proxima=? WHERE objetivo=? AND orden=? AND estado='en_curso' AND intentos=?",(estado,r,ahora+retardo,id_,orden,n+1)).rowcount
                if not cambiado:return "Paso interrumpido o reclamado; no se alteraron los resultados actuales."
                if estado=="bloqueado":db.execute("UPDATE objetivos SET estado='bloqueado' WHERE id=? AND estado='activo'",(id_,))
                elif not db.execute("SELECT 1 FROM pasos WHERE objetivo=? AND estado!='completado'",(id_,)).fetchone():
                    db.execute("UPDATE objetivos SET estado='completado' WHERE id=? AND estado='activo'",(id_,))
            return f"Objetivo #{id_}, paso {orden}: {estado}. "+r
        except (OSError,sqlite3.Error):return "Objetivos aplazados: almacenamiento ocupado o no disponible."

    def estado(self,valor):
        id_=self._id(valor)
        with closing(self._db()) as db:
            f=db.execute("SELECT titulo,horizonte,estado FROM objetivos WHERE id=?",(id_,)).fetchone()
            if not f:raise ValueError("No existe ese objetivo.")
            filas=db.execute("SELECT orden,herramienta,entrada,estado,resultado,intentos FROM pasos WHERE objetivo=? ORDER BY orden",(id_,)).fetchall()
        lineas=[f"Objetivo #{id_}: {f[0]} ({f[1]}) — {f[2]}; {sum(x[3]=='completado' for x in filas)}/{len(filas)} pasos."]
        for i,h,a,e,r,n in filas:lineas.append(f"{i}. {h} {a} — {e}; intentos {n}"+("\n"+r[:500] if r else ""))
        return "\n".join(lineas)

    def resumen(self):
        from luna_estado_local import reply
        return reply(self.raiz,"objetivo")
