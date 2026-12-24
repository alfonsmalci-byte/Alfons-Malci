"""QA prototype only. Existing Recuerdos v1 envelope, separate protected local key.
Never adds unresponded text to the provider-visible history, never authorizes action.
Not integrated, no dependency installation or user data. Key export/recovery and
physical Termux compatibility remain gates. Same-UID compromise is NOT prevented.
"""
from pathlib import Path
import base64,hashlib,hmac,json,os,stat
from memoria_avanzada_luna import Recuerdos,MemoriaError
import luna_historial_guard as guard
from luna_evidencia_chat import direct_owner_text,plain_evidence
from luna_herramientas_v10 import proteger_secretos

FIELD="ingresos_no_contestados_qa"
KEY=".luna-ingreso-qa.key"
MAX_PLAINTEXT=64*1024
MAX_RECORDS=128

class ReceiptError(ValueError):pass

def _crypto():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.exceptions import InvalidTag
    except (ImportError,OSError,RuntimeError) as exc:
        raise ReceiptError("Cifrado autenticado no disponible; no se guardó texto.") from exc
    return AESGCM,InvalidTag

def _b64(raw):return base64.b64encode(raw).decode("ascii")
def _un64(value):
    if not isinstance(value,str):raise ReceiptError("Formato cifrado no comprobable.")
    try:return base64.b64decode(value,validate=True)
    except (ValueError,TypeError) as exc:raise ReceiptError("Formato cifrado no comprobable.") from exc

def _parent(root):
    st=root.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:
        raise ReceiptError("Directorio privado no comprobable.")

def _read_key(path,*,create=False):
    _parent(path.parent)
    try:raw=guard.read(path,limit=32,private=True)
    except (OSError,guard.HistorialError) as exc:raise ReceiptError("Clave local no comprobable.") from exc
    if raw is not None:
        if len(raw)!=32:raise ReceiptError("Clave local no comprobable.")
        return raw
    if not create:raise ReceiptError("Falta la clave local; conservé el cifrado.")
    # Called only with existing Recuerdos lock and no existing envelope.
    raw=os.urandom(32)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw);stream.flush();os.fchmod(stream.fileno(),0o600);os.fsync(stream.fileno())
        guard._sync_dir(path.parent)
        if guard.read(path,limit=32,private=True)!=raw:raise ReceiptError("Clave local no comprobable.")
    except (OSError,guard.HistorialError) as exc:raise ReceiptError("No confirmé la clave local; no sustituiré una existente.") from exc
    return raw

def _key_id(key):return hashlib.sha256(key).hexdigest()
def _aad(kid):return b"luna:unanswered-direct-submissions:qa:v1:"+kid.encode("ascii")

def _validate(records):
    if not isinstance(records,list) or len(records)>MAX_RECORDS:raise ReceiptError("Límite o formato de entradas.")
    ids=set()
    for r in records:
        if not isinstance(r,dict) or set(r)!={"chat","message","text","kind","source"} or r["kind"]!="model_failed" or r["source"]!="direct_submission":
            raise ReceiptError("Registro no comprobable.")
        if type(r["chat"]) is not int or r["chat"]<=0 or type(r["message"]) is not int or r["message"]<=0:
            raise ReceiptError("Identidad del registro no comprobable.")
        key=(r["chat"],r["message"])
        if key in ids:raise ReceiptError("Identidad de registro repetida.")
        ids.add(key)
        t=r["text"]
        if not isinstance(t,str) or not t.strip() or len(t)>1800:
            raise ReceiptError("Texto no comprobable.")
    return records

def _encode(records):
    _validate(records)
    try:raw=json.dumps(records,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    except (UnicodeError,ValueError,TypeError) as exc:raise ReceiptError("Texto no comprobable.") from exc
    if len(raw)>MAX_PLAINTEXT:raise ReceiptError("Límite de entradas sin respuesta; originales conservados.")
    return raw

def _decrypt(env,key):
    cls,InvalidTag=_crypto()
    if not isinstance(env,dict) or set(env)!={"schema","key_id","nonce","ciphertext"} or type(env["schema"]) is not int or env["schema"]!=1:
        raise ReceiptError("Formato cifrado desconocido; conservado.")
    kid=_key_id(key)
    if not isinstance(env["key_id"],str) or not hmac.compare_digest(env["key_id"],kid):
        raise ReceiptError("Clave distinta; conservé las entradas cifradas.")
    nonce,cipher=_un64(env["nonce"]),_un64(env["ciphertext"])
    if len(nonce)!=12 or not 16<=len(cipher)<=MAX_PLAINTEXT+16:
        raise ReceiptError("Formato cifrado fuera de límite.")
    try:
        raw=cls(key).decrypt(nonce,cipher,_aad(kid))
        if len(raw)>MAX_PLAINTEXT:raise ReceiptError("Entradas fuera de límite.")
        return _validate(json.loads(raw.decode("utf-8"),object_pairs_hook=guard._pairs,parse_constant=guard._nonfinite))
    except (InvalidTag,UnicodeError,ValueError,guard.HistorialError) as exc:
        raise ReceiptError("No pude autenticar las entradas; no las sustituí.") from exc

def _encrypt(records,key):
    cls,_=_crypto();raw=_encode(records);kid=_key_id(key);nonce=os.urandom(12)
    return {"schema":1,"key_id":kid,"nonce":_b64(nonce),"ciphertext":_b64(cls(key).encrypt(nonce,raw,_aad(kid)))}

class UnansweredQa:
    def __init__(self,recuerdos):
        self.recuerdos=recuerdos;self.key=recuerdos.ruta.parent/KEY
    def save_failed_direct(self,message,chat_id,stored):
        # Caller must have observed a model failure; this interface is QA-only.
        # The same direct-submission gate is independently checked here.
        mid=message.get("message_id")
        if type(mid) is not int or mid<=0 or not direct_owner_text(message,chat_id,stored,proteger_secretos):
            raise ReceiptError("Entrada directa no comprobable; no guardada.")
        _crypto() # no key created before dependency is checked
        rec={"chat":chat_id,"message":mid,"text":stored,"kind":"model_failed","source":"direct_submission"}
        with self.recuerdos._bloqueo():
            data,original=self.recuerdos._datos(snapshot=True)
            existed=FIELD in data
            key=_read_key(self.key,create=not existed)
            records=_decrypt(data[FIELD],key) if existed else []
            for old in records:
                if (old["chat"],old["message"])==(chat_id,mid):
                    if old==rec:return False
                    raise ReceiptError("Identidad repetida con texto distinto; no cambié nada.")
            data[FIELD]=_encrypt(records+[rec],key)
            if not hmac.compare_digest(_read_key(self.key),key):
                raise ReceiptError("La clave cambió antes de publicar; conservé el original.")
            self.recuerdos._guardar(data,original)
            return True
    def read(self,chat_id):
        if type(chat_id) is not int or chat_id<=0:raise ReceiptError("Chat no comprobable.")
        with self.recuerdos._bloqueo():
            data=self.recuerdos._datos()
            if FIELD not in data:return []
            records=_decrypt(data[FIELD],_read_key(self.key))
            # Recheck presentation on read; a later privacy rule can hide
            # an older, still-authenticated record without deleting it.
            return [r for r in records if r["chat"]==chat_id and plain_evidence(r["text"],proteger_secretos)]
