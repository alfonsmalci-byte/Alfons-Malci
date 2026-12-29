"""Private metadata-only receipt/cursor guard for a single flock consumer.

Acknowledge-on-next-poll and sendMessage lack an atomic cross-system
transaction. Prefer no replay of unknown effects: reserve the numeric
cursor durably before invoking a handler; if interrupted, report an
uncertain result rather than running it again. No message bodies,
provider keys or replies are persisted here. Do not restore older
receipt/cursor from backups automatically.
"""
from pathlib import Path
import os,json,re,stat,tempfile,time,hashlib
ARCHIVO="estado_entrega_telegram.json"
MAX_ID=2**63-2
LIMIT=32768
MAX_PENDING=200
# Telegram retains updates for at most 24 h; the next ID may be random
# after at least a week. Use a conservative eight-day server message-date
# gap if no acknowledged empty queue is available.
GAP=8*86400
ACK_WINDOW=180

class EntregaError(RuntimeError):pass
class EpocaNoComprobable(EntregaError):pass

def _unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise EntregaError("clave repetida en registro de entrega")
        result[key]=value
    return result

def _int(v,*,allow_none=False):
    if allow_none and v is None:return True
    return type(v) is int and 0<=v<=MAX_ID+1

def _read(path):
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:return None
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or s.st_mode&0o077 or s.st_size>LIMIT:
            raise EntregaError("registro privado de entrega no comprobable")
        with os.fdopen(os.dup(fd),"rb") as f:b=f.read(LIMIT+1)
        p=path.lstat()
        if len(b)!=s.st_size or (p.st_dev,p.st_ino)!=(s.st_dev,s.st_ino):
            raise EntregaError("registro de entrega cambió")
        return b
    finally:os.close(fd)

def _sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def _atomic(path,data,expected):
    if len(data)>LIMIT or _read(path)!=expected:raise EntregaError("registro de entrega cambió")
    fd,tmp=tempfile.mkstemp(prefix=".luna-entrega-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fchmod(f.fileno(),0o600);os.fsync(f.fileno())
        if _read(path)!=expected:raise EntregaError("registro de entrega cambió")
        os.replace(tmp,path);_sync_dir(path.parent)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)

def _offset(raw):
    if raw is None:return None
    try:s=raw.decode("ascii").strip()
    except UnicodeError:raise EntregaError("cursor de Telegram no válido") from None
    if not re.fullmatch(r"[0-9]{1,19}",s) or not _int(int(s)):raise EntregaError("cursor de Telegram no válido")
    return int(s)

def _owner(v):
    return v is None or (type(v) is int and 0<v<=MAX_ID)

def _fresh_v1():
    return {"schema":1,"cursor":None,"active":None,"incidencias":0,"ultima":None}

def _validate_v1(d):
    if not isinstance(d,dict) or set(d)!={"schema","cursor","active","incidencias","ultima"} or type(d["schema"]) is not int or d["schema"]!=1:
        raise EntregaError("registro de entrega no válido")
    if not _int(d["cursor"],allow_none=True) or not _int(d["incidencias"]):raise EntregaError("cursor o incidencia no válido")
    active=d["active"];last=d["ultima"]
    if active is not None:
        if not isinstance(active,dict) or set(active)!={"id","owner"} or not _int(active["id"]) or active["id"]>MAX_ID or not _owner(active["owner"]) or d["cursor"]!=active["id"]+1:
            raise EntregaError("reserva de entrega no válida")
    if last is not None:
        if (not isinstance(last,dict) or set(last)!={"id","owner","at","aviso_intentado"} or not _int(last["id"]) or last["id"]>MAX_ID or not _owner(last["owner"]) or not _int(last["at"]) or type(last["aviso_intentado"]) is not bool or not d["incidencias"]):
            raise EntregaError("incidencia de entrega no válida")
        if d["cursor"] is None or last["id"]>=d["cursor"] or last["aviso_intentado"]!=(last["owner"] is None):
            raise EntregaError("aviso de entrega no válido")
    if active is not None and last is not None and last["id"]>=active["id"]:
        raise EntregaError("incidencia y reserva activa incoherentes")
    if bool(d["incidencias"])!=(last is not None):raise EntregaError("contador de entrega no válido")
    return d

def _fecha(value):
    # Telegram's message.date is the sending Unix timestamp, not a local
    # device clock or forwarded-message origin date.
    return type(value) is int and 946684800<=value<=4102444800

def identidad(actualizacion):
    """Fingerprint only server identity fields, never message text."""
    m=actualizacion.get("message")
    if not isinstance(m,dict):return None,None
    chat=m.get("chat")
    cid=chat.get("id") if isinstance(chat,dict) else None
    mid=m.get("message_id");date=m.get("date")
    if (type(cid) is not int or not -MAX_ID<=cid<=MAX_ID or cid==0
            or type(mid) is not int or not 0<mid<=MAX_ID or not _fecha(date)):
        return None,None
    fixed=[actualizacion["update_id"],cid,mid,date]
    return hashlib.sha256(json.dumps(fixed,separators=(",",":")).encode()).hexdigest(),date

def _fresh():
    return dict(_fresh_v1(),schema=2,epoca=0,bot=None,cola_vacia=False,
                fecha=None,pendientes=[],reiniciando=None)

def _migrate(d):
    _validate_v1(d)
    n=_fresh()
    for key in ("cursor","active","incidencias","ultima"):n[key]=d[key]
    if n["ultima"] is not None:n["ultima"]=dict(n["ultima"],epoca=0)
    if n["active"] is not None:
        n["pendientes"]=[{"id":n["active"]["id"],"firma":None}]
    return n

def _firma(v):
    return v is None or (isinstance(v,str) and re.fullmatch(r"[a-f0-9]{64}",v) is not None)

def _validate(d):
    if (not isinstance(d,dict) or set(d)!=set(_fresh()) or type(d["schema"]) is not int
            or d["schema"]!=2 or not _int(d["epoca"]) or not _owner(d["bot"])
            or type(d["cola_vacia"]) is not bool
            or (d["fecha"] is not None and not _fecha(d["fecha"]))):
        raise EntregaError("registro de época no válido")
    base={k:d[k] for k in _fresh_v1()};base["schema"]=1
    last=d["ultima"]
    if last is not None:
        if (not isinstance(last,dict) or set(last)!={"id","owner","at","aviso_intentado","epoca"}
                or not _int(last["epoca"]) or last["epoca"]>d["epoca"]):
            raise EntregaError("época de incidencia no válida")
        base["ultima"]={k:v for k,v in last.items() if k!="epoca"}
        if last["epoca"]<d["epoca"]:
            # Validate an old incident without imposing this epoch's ordering.
            check=dict(base,cursor=MAX_ID+1,active=None)
            _validate_v1(check)
            base["ultima"]=None;base["incidencias"]=0
    _validate_v1(base)
    pending=d["pendientes"]
    if not isinstance(pending,list) or len(pending)>MAX_PENDING:
        raise EntregaError("cola de reservas no válida")
    ids=set()
    for p in pending:
        if (not isinstance(p,dict) or set(p)!={"id","firma"} or not _int(p["id"])
                or p["id"]>MAX_ID or d["cursor"] is None or p["id"]>=d["cursor"]
                or p["id"] in ids or not _firma(p["firma"])):
            raise EntregaError("reserva de sondeo no válida")
        ids.add(p["id"])
    if d["active"] is not None and d["active"]["id"] not in ids:
        raise EntregaError("reserva activa sin recibo")
    if d["cola_vacia"] and (pending or d["active"] is not None):
        raise EntregaError("prueba de cola vacía incoherente")
    old=d["reiniciando"]
    if old is not None and (not _int(old) or d["cursor"] is None or old<=d["cursor"]
                            or pending or d["active"] is not None or not d["epoca"]
                            or d["cola_vacia"] or d["fecha"] is not None):
        raise EntregaError("transición de época no válida")
    return d

class RegistroEntrega:
    def __init__(self,root,offset_name="memoria_telegram_offset.json",bot_id=None,*,propietario_id=None):
        self.root=Path(root)
        self.path=self.root/ARCHIVO;self.offset_path=self.root/offset_name
        self.raw=_read(self.path);self.offset_raw=_read(self.offset_path)
        try:
            raw=_fresh() if self.raw is None else json.loads(self.raw,object_pairs_hook=_unique_pairs)
            self.d=_migrate(raw) if isinstance(raw,dict) and raw.get("schema")==1 else _validate(raw)
        except (ValueError,TypeError,KeyError,UnicodeError) as e:
            raise EntregaError("registro de entrega no válido") from e
        if bot_id is not None and (not _owner(bot_id) or self.d["bot"] not in (None,bot_id)):
            raise EntregaError("identidad del bot distinta; no se cambia el cursor")
        offset=_offset(self.offset_raw);cursor=self.d["cursor"]
        if propietario_id is not None:
            # Only the existing service path uses this gate. A legacy
            # installation needs a separately authenticated migration.
            if (not _owner(propietario_id) or not _owner(bot_id) or bot_id is None
                    or self.raw is None or not isinstance(raw,dict) or raw.get("schema")!=2
                    or self.d["bot"]!=bot_id):
                raise EntregaError("identidad y registro existentes no comprobables")
            for witness in (self.d["active"], self.d["ultima"]):
                if witness is not None and witness["owner"] not in (None,propietario_id):
                    raise EntregaError("propietario del recibo no coincide")
            reset=self.d["reiniciando"];active=self.d["active"]
            if reset is not None:
                coherent=offset in (reset,cursor)
            elif active is not None:
                # The durable receipt may precede the corresponding cursor
                # write. Require an actual earlier cursor for recovery.
                coherent=offset is not None and offset<=cursor
            else:
                coherent=offset==cursor and (cursor is None or self.offset_raw is not None)
            if not coherent:
                raise EntregaError("cursor existente y recibo no coinciden")
        self.offset=cursor
        # A reset is journaled before lowering the legacy cursor. Recover
        # only its exact two endpoints; no generic max() across epochs.
        old=self.d["reiniciando"]
        if old is not None:
            if offset not in (old,cursor,None):
                raise EntregaError("transición de época y cursor no coinciden")
            if offset!=cursor:self._write_offset()
            self.d["reiniciando"]=None;self._save()
            offset=cursor
        active=self.d["active"]
        if self.d["epoca"] and offset is not None and offset!=cursor and not (
                active is not None and offset<cursor):
            raise EntregaError("desacuerdo de cursor tras cambio de época; no se reescribe")
        if active is not None:
            # Both durable reservation and epoch validation already succeeded.
            # Repair the legacy offset before clearing the active witness;
            # another death at either write then remains recoverable.
            # Never lower a greater legacy offset (epoch 0 compatibility).
            if offset is None or offset<cursor:
                self._write_offset()
                offset=cursor
            self.finalizar(False)
        self.offset=max((v for v in (offset,cursor) if v is not None),default=None)
        if self.offset!=cursor:
            # An old build may have advanced the legacy cursor. Invalidate
            # any empty-queue proof or chronology from before that change.
            self.d.update(cursor=self.offset,cola_vacia=False,fecha=None,pendientes=[])
            self._save()
        if self.offset!=offset:self._write_offset()
        if bot_id is not None and self.d["bot"] is None:
            self.d["bot"]=bot_id;self._save()
        elif self.raw is not None and raw.get("schema")==1:self._save()
    def _save(self):
        _validate(self.d)
        data=json.dumps(self.d,sort_keys=True,separators=(",",":")).encode()
        _atomic(self.path,data,self.raw);self.raw=data
    def _write_offset(self):
        if self.offset is None:raise EntregaError("cursor no reservado")
        data=str(self.offset).encode()
        _atomic(self.offset_path,data,self.offset_raw);self.offset_raw=data
    def _reset(self,uid):
        old=self.offset
        if old is None or not _int(uid) or uid>=old or self.d["active"] is not None or self.d["epoca"]>=MAX_ID:
            raise EntregaError("cambio de época no comprobable")
        self.offset=uid
        self.d.update(cursor=uid,epoca=self.d["epoca"]+1,cola_vacia=False,
                      fecha=None,pendientes=[],reiniciando=old)
        self._save();self._write_offset()
        self.d["reiniciando"]=None;self._save()
    def confirmar_sondeo(self,offset,lote):
        """Only after a valid response to the actual request. No offsets
        are sent just from persisted state; a fresh observed batch is required."""
        if self.d["active"] is not None:raise EntregaError("reserva activa")
        if offset is not None and (not _int(offset) or self.offset is None or offset>self.offset):
            raise EntregaError("confirmación de cursor no válida")
        pending=self.d["pendientes"]
        nuevo=[] if not lote else (pending if offset is None else [p for p in pending if p["id"]>=offset])
        cambios={"pendientes":nuevo,"cola_vacia":not lote}
        # A nonempty response must leave the *previous* empty proof for the
        # classifier. Reserve() consumes it before the first effect.
        if lote:cambios.pop("cola_vacia")
        if any(self.d[k]!=v for k,v in cambios.items()):
            self.d.update(cambios);self._save()
    def planificar(self,lote):
        ids=[a["update_id"] for a in lote]
        if (len(ids)>100 or any(type(i) is not int or not 0<=i<=MAX_ID for i in ids)
                or ids!=sorted(set(ids))):
            raise EntregaError("lote de entrega no válido")
        if not lote:return []
        pending={p["id"]:p["firma"] for p in self.d["pendientes"]}
        nuevos=[];inciertos=[];duplicados=0
        for a in lote:
            i=a["update_id"]
            if self.offset is None or i>=self.offset:nuevos.append(a);continue
            f,_=identidad(a)
            if f is not None and pending.get(i)==f:duplicados+=1
            else:inciertos.append(a)
        if inciertos:
            fechas=[identidad(a)[1] for a in lote]
            last=self.d["fecha"]
            lejano=(last is not None and all(f is not None for f in fechas)
                     and min(fechas)-last>=GAP and not duplicados)
            if not self.d["cola_vacia"] and not lejano:
                # Unknown lower IDs may be a fresh epoch OR old updates
                # from before migration. Never acknowledge or replay either.
                raise EpocaNoComprobable("Telegram devolvió IDs antiguos sin prueba de nueva época; cola conservada")
            self._reset(ids[0]);nuevos=lote
        if len(self.d["pendientes"])+len(nuevos)>MAX_PENDING:
            raise EpocaNoComprobable("Demasiadas reservas sin confirmación; cola conservada")
        return nuevos
    def reservar(self,uid,owner,firma=None,fecha=None):
        if (self.d["active"] is not None or not _int(uid) or uid>MAX_ID or not _owner(owner)
                or not _firma(firma) or (fecha is not None and not _fecha(fecha))
                or (self.offset is not None and uid<self.offset) or len(self.d["pendientes"])>=MAX_PENDING):
            raise EntregaError("actualización fuera de orden")
        self.d["active"]={"id":uid,"owner":owner}
        self.offset=uid+1;self.d["cursor"]=self.offset
        self.d["pendientes"].append({"id":uid,"firma":firma})
        anterior=self.d["fecha"]
        self.d["cola_vacia"]=False
        self.d["fecha"]=(max(anterior,fecha) if anterior is not None and fecha is not None else fecha)
        self._save();self._write_offset()
        return self.offset
    def finalizar(self,ok):
        active=self.d["active"]
        if active is None or type(ok) is not bool:raise EntregaError("reserva de entrega ausente")
        if not ok:
            self.d["incidencias"]=min(MAX_ID,self.d["incidencias"]+1)
            owner=active["owner"]
            self.d["ultima"]={"id":active["id"],"owner":owner,"at":int(time.time()),"aviso_intentado":owner is None,"epoca":self.d["epoca"]}
        self.d["active"]=None
        self._save()
        self._context_finalized=(active["id"],active["owner"],self.d["epoca"]) if ok else None
    # Optional one-turn typed continuation. Separate file keeps receipt schema
    # v2 readable by the previous version and never contains message bodies.
    def _context_key(self):
        return (self.d["bot"],self.d["epoca"],self.offset,self.d["incidencias"],self.d["fecha"])

    def _context_clock(self):
        boot=reloj_presente()
        wall=time.time()
        if boot is None or boot<0 or wall<0:return None
        return [int(boot*1000),int(wall*1000)]

    @staticmethod
    def _context_fact(fact):
        if not isinstance(fact,(tuple,list)) or not all(type(v) is str for v in fact):
            return None
        def num(v):
            return re.fullmatch(r"[0-9][0-9., ]{0,31}",v) is not None
        if (len(fact)==3 and fact[0]=="speed" and re.fullmatch(r"[+]?[0-9]{1,12}(?:[.,][0-9]{1,6})?",fact[1]) and fact[2] in ("mph","km/h")):
            return tuple(fact)
        if (len(fact)==5 and fact[0]=="budget" and num(fact[1]) and
                re.fullmatch(r"[0-9]{1,9}",fact[2]) and fact[3] in
                ("unidades","productos","artículos","cajas","botellas","piezas","paquetes") and num(fact[4])):
            return tuple(fact)
        return None

    def olvidar_contexto_local(self):
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            if raw is not None and raw!=b"null":_atomic(path,b"null",raw)
            return True
        except (OSError,EntregaError):
            return False

    def tomar_contexto_local(self,owner,fecha):
        """Consume once before another reservation; fail closed on invalid state."""
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            if raw in (None,b"null"):return None
            # A context is unusable even if a later handler fails. Never
            # restore the previous context, or overwrite suspicious files.
            _atomic(path,b"null",raw)
            data=json.loads(raw,object_pairs_hook=_unique_pairs)
            if (not isinstance(data,dict) or set(data)!={"schema","key","owner","clock","fact","firma"}
                    or data["schema"]!=1 or type(data["schema"]) is not int
                    or data["key"]!=list(self._context_key()) or not isinstance(data["key"],list)
                    or not all(type(v) is int for v in data["key"])
                    or not isinstance(data["firma"],str) or not _firma(data["firma"]) or not _owner(owner)
                    or owner is None or type(data["owner"]) is not int or data["owner"]!=owner
                    or self.d["active"] is not None or not _fecha(fecha)
                    or not _fecha(self.d["fecha"]) or not 0<=fecha-self.d["fecha"]<=600):
                return None
            pending=[x for x in self.d["pendientes"] if x["id"]==self.offset-1]
            if pending and pending[0]["firma"]!=data["firma"]:return None
            c=data["clock"];now=self._context_clock()
            if (now is None or not isinstance(c,list) or len(c)!=2
                    or not all(type(v) is int and v>=0 for v in c)):return None
            db,dw=now[0]-c[0],now[1]-c[1]
            if not (0<=db<=600000 and 0<=dw<=600000 and abs(db-dw)<=10000):return None
            return self._context_fact(data["fact"])
        except (OSError,EntregaError,ValueError,TypeError,KeyError,OverflowError):
            return None

    def guardar_contexto_local(self,owner,uid,fecha,firma,fact):
        """Only called after the actual ACK and successful durable finalizer."""
        f=self._context_fact(fact);clock=self._context_clock()
        finalized=self.__dict__.pop("_context_finalized",None)
        if (finalized!=(uid,owner,self.d["epoca"]) or f is None or clock is None or not _owner(owner) or owner is None
                or type(self.d["bot"]) is not int or self.d["active"] is not None
                or self.offset!=uid+1 or self.d["cursor"]!=uid+1
                or not _fecha(fecha) or self.d["fecha"]!=fecha
                or not isinstance(firma,str) or not _firma(firma)
                or not any(p["id"]==uid and p["firma"]==firma for p in self.d["pendientes"])):return False
        path=self.root/".luna_contexto_local_ack.json"
        try:
            raw=_read(path)
            # Previous turn must have been consumed. If consumption was
            # blocked, do not overwrite it or publish a new contextual fact.
            if raw not in (None,b"null"):return False
            data={"schema":1,"key":list(self._context_key()),"owner":owner,"clock":clock,"fact":list(f),"firma":firma}
            _atomic(path,json.dumps(data,sort_keys=True,separators=(",",":")).encode(),raw)
            return True
        except (OSError,EntregaError,ValueError,TypeError,OverflowError):
            return False

    def tomar_aviso(self,actual):
        last=self.d["ultima"]
        if last is None or last["aviso_intentado"]:return False
        same=_owner(actual) and actual is not None and last["owner"]==actual
        last["aviso_intentado"]=True;last["owner"]=None;self._save()
        return same
    def resumen(self):
        n=self.d["incidencias"]
        return (f"⚠️ Entregas con resultado no confirmado desde activar el registro: {n}. "
                "No se repiten automáticamente acciones." if n else "Entrega: sin incidencias registradas desde activar el registro.")

def reloj_presente():
    # CLOCK_BOOTTIME, unlike CLOCK_MONOTONIC, counts device suspension.
    # No wall time or unsafe fallback; without it probe without offset.
    try:return time.clock_gettime(time.CLOCK_BOOTTIME)
    except (AttributeError,OSError):return None

class CicloSondeo:
    """A positive offset may only follow a freshly observed nonempty batch.
    Clear on each attempt, so restart, timeout or prolonged suspension always
    starts with a non-acknowledging probe (offset absent)."""
    def __init__(self,reloj=reloj_presente):
        self.reloj=reloj;self._pendiente=None;self._visto=None;self._inicio=None
    def tomar(self):
        value=self._pendiente;seen=self._visto;now=self.reloj()
        self._pendiente=None;self._visto=None;self._inicio=now
        if (value is not None and seen is not None and now is not None
                and 0<=now-seen<=ACK_WINDOW):return value
        return None
    def observar(self,lote):
        self._pendiente=None;now=self.reloj();inicio=self._inicio;self._inicio=None
        self._visto=None
        if inicio is None or now is None or not 0<=now-inicio<=ACK_WINDOW:
            # The phone may have suspended while the HTTP request was in
            # flight: do not use even an empty or successful stale reply.
            raise EpocaNoComprobable("Sondeo antiguo o reloj no comprobable; cola conservada")
        self._visto=inicio
        if lote:self._pendiente=lote[-1]["update_id"]+1
    def cancelar(self):
        self._pendiente=None;self._visto=None;self._inicio=None
