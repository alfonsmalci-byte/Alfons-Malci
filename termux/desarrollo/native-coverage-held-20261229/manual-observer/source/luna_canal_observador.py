"""Revision-only channel entry. The existing updater trust root remains unchanged.

Use from the admitted managed launcher after full source/rollback verification.
No install, legacy recovery, service activation, or notification is authorized here.
"""
from __future__ import annotations
import fcntl
import json
import os
import sys
import stat
import time
from pathlib import Path
# Reuse exact protected catalog protocol/atomic writer rather than creating another channel.
from luna_canal_entrega import CATALOGO,ORIGEN,ESTADO,INTERVALO,version_local,seleccionar,descargar,escribir_atomico
from luna_recursos import mantenimiento_disponible

MAX_ESTADO=1024*1024
DIARIO=".luna_transaccion_actualizacion.json"

def estado(raiz):
    raiz=Path(raiz)
    if _diario_pendiente(raiz):
        return {"estado":"recuperacion_pendiente","detalle":"recuperación no verificada; diario conservado"}
    try:d,_=_estado_observado(raiz)
    except (OSError,ValueError,TypeError):
        return {"estado":"estado_no_verificado","detalle":"estado conservado sin sustituir"}
    return _observacion(raiz,d)

def _observacion(raiz,d):
    if _diario_pendiente(raiz):
        return {**d,"estado":"recuperacion_pendiente","detalle":"recuperación no verificada; diario conservado"}
    if d.get("estado")=="instalada":
        # A legacy receipt is history, not evidence that the present system is healthy.
        return {**d,"estado":"revision_pendiente","detalle":"resultado histórico; instalación no comprobada en esta revisión"}
    return d

def _diario_pendiente(raiz):
    # A dangling link is also an unresolved transaction, never "absent".
    return os.path.lexists(raiz/DIARIO)

def _huella_estadistica(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def _sin_duplicados(pares):
    d={}
    for k,v in pares:
        if k in d:raise ValueError("estado con claves duplicadas")
        d[k]=v
    return d

def _constante_invalida(_):
    raise ValueError("constante no JSON")

def _estado_observado(raiz):
    """Read only a bounded, private regular state; do not silently replace unknown data."""
    ruta=raiz/ESTADO
    try:fd=os.open(ruta,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    except FileNotFoundError:
        if os.path.lexists(ruta):raise ValueError("estado no verificable")
        return {},None
    with os.fdopen(fd,"rb") as f:
        inicial=os.fstat(f.fileno())
        if not stat.S_ISREG(inicial.st_mode) or inicial.st_nlink!=1 or inicial.st_uid!=os.getuid() or inicial.st_mode&0o077 or inicial.st_size>MAX_ESTADO:
            raise ValueError("estado no privado o no regular")
        raw=f.read(MAX_ESTADO+1);final=os.fstat(f.fileno())
    token=_huella_estadistica(inicial)
    if len(raw)!=inicial.st_size or token!=_huella_estadistica(final) or token!=_huella_estadistica(ruta.lstat()):
        raise ValueError("estado cambiante")
    d=json.loads(raw,object_pairs_hook=_sin_duplicados,parse_constant=_constante_invalida)
    if not isinstance(d,dict):raise ValueError("estado no reconocido")
    return d,token

def resumen(raiz):
    raiz=Path(raiz)
    try:d,_=_estado_observado(raiz);estado_visible=_observacion(raiz,d).get("estado","esperando primera revisión")
    except (OSError,ValueError,TypeError):
        d={};estado_visible="estado no verificado; no se ha sustituido"
    if _diario_pendiente(raiz):estado_visible="recuperación pendiente; no verificada"
    elif os.path.lexists(raiz/".luna_pausar_actualizaciones"):estado_visible="pausado"
    return ("Canal de revisión Luna Termux (cada 15 min si hay recursos).\n"
            f"Estado: {estado_visible}.\n"
            f"Versión: {d.get('version','sin revisar')}; última revisión UTC: {d.get('utc','sin fecha')}.\n"
            f"Último resultado registrado: {d.get('detalle','sin resultado')}.\n"
            "Instalación reservada al propietario; el catálogo por sí solo no autentica un paquete. "
            "No se descargan ni aplican paquetes desde esta revisión.")

def revisar(raiz,leer=descargar,instalar=None,avisar=None,recursos=mantenimiento_disponible):
    """Observe the channel only. Manual, fully verified installation is a separate transaction.

    The legacy callback parameters remain for compatibility, but this entry point
    never invokes them: neither an injected function nor a catalog is authority
    to install, recover an unauthenticated old journal, or send an old notice.
    """
    raiz=Path(raiz)
    ruta_lock=raiz/".luna_canal.lock"
    try:fd=os.open(ruta_lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,0o600)
    except OSError:return "lock_no_verificado"
    with os.fdopen(fd,"rb+") as lock:
        st=os.fstat(lock.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.getuid() or st.st_mode&0o022:
            return "lock_no_verificado"
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return "ocupado"
        live=ruta_lock.lstat()
        if (st.st_dev,st.st_ino)!=(live.st_dev,live.st_ino):return "lock_no_verificado"
        if _diario_pendiente(raiz):return "recuperacion_pendiente"
        try:previo,token=_estado_observado(raiz)
        except (OSError,ValueError,TypeError):return "estado_no_verificado"
        bloqueado=previo.get("bloqueado","")
        local="desconocida"; detalle=""; resultado="error"
        try:
            local=version_local(raiz)
            if os.path.lexists(raiz/".luna_pausar_actualizaciones"):
                resultado,detalle="pausado","pausa local activa"
            elif not recursos()[0]:
                resultado,detalle="aplazado","recursos insuficientes"
            else:
                e=seleccionar(leer(CATALOGO,131072),local)
                if e is None:
                    resultado,detalle="actual","no hay versión sucesiva publicada"
                elif bloqueado==e["sha256"]:
                    resultado,detalle="bloqueado","paquete rechazado antes; espera una corrección publicada"
                else:
                    resultado="disponible_sin_verificar"
                    detalle="Entrada "+e["version"]+" en catálogo; paquete no descargado ni verificado; instalación reservada al propietario"
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as exc:
            resultado,detalle="error",type(exc).__name__+"; se volverá a revisar"
        # Revalidate before publishing local observation, not a proof of
        # producer closure. A legacy journal is held for authenticated recovery.
        if _diario_pendiente(raiz):return "recuperacion_pendiente"
        try:
            _,actual=_estado_observado(raiz)
            live=ruta_lock.lstat()
            if token!=actual or (st.st_dev,st.st_ino)!=(live.st_dev,live.st_ino):
                return "estado_no_verificado"
            if local!="desconocida" and version_local(raiz)!=local:
                return "estado_no_verificado"
        except (OSError,ValueError,TypeError):return "estado_no_verificado"
        # Keep all other historical fields, including any unsent notice.
        nuevo=dict(previo)
        nuevo.update(estado=resultado,detalle=detalle,version=local,utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()))
        nuevo.setdefault("bloqueado","")
        nuevo.setdefault("aviso_pendiente","")
        raw=json.dumps(nuevo,ensure_ascii=False).encode()
        if len(raw)>MAX_ESTADO:return "estado_no_verificado"
        escribir_atomico(raiz/ESTADO,raw,0o600)
        return resultado

def main():
    raiz=Path(__file__).resolve().parent
    if "--estado" in sys.argv:print(resumen(raiz));return
    while True:
        try:revisar(raiz)
        except Exception as exc:print("Revisión aplazada: "+type(exc).__name__,flush=True)
        if "--daemon" not in sys.argv:return
        time.sleep(INTERVALO)
if __name__=="__main__":main()

