"""QA-only native age 1.4 PQ receipt and recovery proof. No app activation.
Uses same Recuerdos schema1 with a different explicit backend envelope; no
provider-visible plaintext chat. MAC prevents someone with just public
recipient from substituting ciphertext; same-UID compromise unsupported.
All key generation in disposable lab only. No secret in argv/logs.
"""
from pathlib import Path
import base64,ctypes,hashlib,hmac,json,os,re,stat,subprocess,tempfile
import luna_historial_guard as guard
from memoria_avanzada_luna import Recuerdos
from luna_evidencia_chat import direct_owner_text,plain_evidence
from luna_herramientas_v10 import proteger_secretos

FIELD="ingresos_no_contestados_age_qa"
KEY=".luna-ingreso-age-qa.key"
LIMIT=64*1024
MAX_RECORDS=128
CIPHER_LIMIT=LIMIT+16000

class AgeError(ValueError):pass

def b64(b):return base64.b64encode(b).decode("ascii")
def un64(v):
    if not isinstance(v,str):raise AgeError("Dato codificado no comprobable.")
    try:return base64.b64decode(v,validate=True)
    except (ValueError,TypeError) as exc:raise AgeError("Dato codificado no comprobable.") from exc

def private_dir(root):
    st=Path(root).lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:
        raise AgeError("Directorio privado no comprobable.")

def absent_publish(path,data):
    private_dir(path.parent)
    fd,tmp=tempfile.mkstemp(prefix=".luna-age-stage-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as s:
            s.write(data);s.flush();os.fchmod(s.fileno(),0o600);os.fsync(s.fileno())
        try:fn=ctypes.CDLL(None,use_errno=True).renameat2
        except (AttributeError,OSError) as exc:raise AgeError("Publicación sin reemplazo no disponible.") from exc
        fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint);fn.restype=ctypes.c_int
        if fn(-100,os.fsencode(tmp),-100,os.fsencode(path),1)!=0:raise AgeError("No confirmé publicación sin reemplazo.")
        guard._sync_dir(path.parent)
        if guard.read(path,limit=16384,private=True)!=data:raise AgeError("Archivo publicado no comprobable.")
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)

class NativeAge:
    def __init__(self,prefix,root):
        self.prefix=Path(prefix).resolve(strict=True);self.root=Path(root).resolve(strict=True)
        private_dir(self.root)
        self.bin={}
        for n in ("age","age-keygen"):
            p=self.prefix/"bin"/n
            st=p.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022 or not os.access(p,os.X_OK):
                raise AgeError("Binario local no comprobable.")
            self.bin[n]=str(p)
        self.env={"HOME":str(self.root),"TMPDIR":str(self.root),"PATH":str(self.prefix/"bin"),
                  "PREFIX":str(self.prefix),"LANG":"C.UTF-8"}
        if os.environ.get("LD_LIBRARY_PATH"):self.env["LD_LIBRARY_PATH"]=os.environ["LD_LIBRARY_PATH"]
    def run(self,name,args,data,limit):
        try:
            r=subprocess.run([self.bin[name],*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             env=self.env,cwd=self.root,timeout=12,check=False)
        except (OSError,subprocess.TimeoutExpired) as exc:raise AgeError("Cifrado nativo no disponible.") from exc
        if r.returncode!=0 or not 1<=len(r.stdout)<=limit:
            raise AgeError("El cifrado nativo no confirmó la operación.")
        return r.stdout
    def identity(self):
        raw=self.run("age-keygen",[],b"",8192)
        return raw,self.recipient(raw)
    def recipient(self,identity):
        if not isinstance(identity,bytes) or len(identity)>8192:raise AgeError("Identidad no comprobable.")
        lines=[l for l in identity.splitlines() if l.strip() and not l.startswith(b"#")]
        if len(lines)!=1 or not re.fullmatch(rb"AGE-SECRET-KEY-PQ-1[A-Z0-9]{40,120}",lines[0]):
            raise AgeError("Identidad PQ nativa requerida; no usaré llaves antiguas ni plugins.")
        pub=self.run("age-keygen",["-y"],identity,4096).strip().decode("ascii")
        if not self.valid_recipient(pub):raise AgeError("Receptor PQ no comprobable.")
        return pub
    @staticmethod
    def valid_recipient(pub):
        return isinstance(pub,str) and bool(re.fullmatch(r"age1pq1[a-z0-9]{1000,4000}",pub))
    def encrypt(self,pub,data):
        if not self.valid_recipient(pub) or not isinstance(data,bytes) or len(data)>LIMIT:
            raise AgeError("Receptor o contenido fuera de límite.")
        return self.run("age",["-r",pub],data,CIPHER_LIMIT)
    def decrypt(self,identity,cipher):
        self.recipient(identity)
        if not isinstance(cipher,bytes) or not 1<=len(cipher)<=CIPHER_LIMIT:raise AgeError("Cifrado fuera de límite.")
        # Only ciphertext touches a temporary file. The identity flows via stdin.
        fd,tmp=tempfile.mkstemp(prefix=".luna-age-cipher-",dir=self.root)
        try:
            with os.fdopen(fd,"wb") as s:s.write(cipher)
            return self.run("age",["-d","-i","-",tmp],identity,LIMIT)
        finally:os.unlink(tmp)

def pack_bundle(age):
    identity,pub=age.identity()
    return json.dumps({"schema":1,"identity":b64(identity),"recipient":pub,"mac":b64(os.urandom(32))},
                      sort_keys=True,separators=(",",":")).encode()
def bundle_parts(age,raw):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=16384:raise AgeError("Llave local fuera de límite.")
    try:
        d=json.loads(raw.decode("utf-8"),object_pairs_hook=guard._pairs)
        if not isinstance(d,dict) or set(d)!={"schema","identity","recipient","mac"} or type(d["schema"]) is not int or d["schema"]!=1:
            raise AgeError("Llave local no comprobable.")
        identity,mac=un64(d["identity"]),un64(d["mac"])
        pub=age.recipient(identity)
        if len(mac)!=32 or d["recipient"]!=pub:raise AgeError("Llave local no coincide.")
        kid=hashlib.sha256(pub.encode("ascii")+b"\x00"+mac).hexdigest()
        return identity,pub,mac,kid
    except (UnicodeError,ValueError,TypeError,guard.HistorialError) as e:
        raise AgeError("Llave local no comprobable.") from e

def _tag(mac,kid,cipher):return hmac.new(mac,b"luna-age-receipt:qa:v1:"+kid.encode()+b"\x00"+cipher,hashlib.sha256).hexdigest()

def validate(records):
    if not isinstance(records,list) or len(records)>MAX_RECORDS:raise AgeError("Registros fuera de límite.")
    seen=set()
    for r in records:
        if not isinstance(r,dict) or set(r)!={"chat","message","text","kind","source"} or r["kind"]!="model_failed" or r["source"]!="direct_submission":
            raise AgeError("Registro no comprobable.")
        if type(r["chat"]) is not int or r["chat"]<=0 or type(r["message"]) is not int or r["message"]<=0:
            raise AgeError("Identidad no comprobable.")
        pair=(r["chat"],r["message"])
        if pair in seen:raise AgeError("Registro duplicado.")
        seen.add(pair)
        if not isinstance(r["text"],str) or not r["text"].strip() or len(r["text"])>1800:
            raise AgeError("Texto fuera de límite.")
    return records

def seal(age,records,bundle):
    validate(records)
    try:raw=json.dumps(records,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    except (UnicodeError,ValueError,TypeError) as exc:raise AgeError("Texto no comprobable.") from exc
    _,pub,mac,kid=bundle_parts(age,bundle)
    cipher=age.encrypt(pub,raw)
    return {"schema":1,"backend":"age-pq-hmac-v1","key_id":kid,"cipher":b64(cipher),"tag":_tag(mac,kid,cipher)}
def unseal(age,env,bundle):
    if not isinstance(env,dict) or set(env)!={"schema","backend","key_id","cipher","tag"} or type(env["schema"]) is not int or env["schema"]!=1 or env["backend"]!="age-pq-hmac-v1":
        raise AgeError("Sobre desconocido; conservado.")
    identity,_,mac,kid=bundle_parts(age,bundle)
    if not isinstance(env["key_id"],str) or not hmac.compare_digest(env["key_id"],kid):
        raise AgeError("Llave distinta; conservé el cifrado.")
    cipher=un64(env["cipher"])
    if not 1<=len(cipher)<=CIPHER_LIMIT or not isinstance(env["tag"],str) or not hmac.compare_digest(env["tag"],_tag(mac,kid,cipher)):
        raise AgeError("No autentiqué el registro; no lo sustituiré.")
    raw=age.decrypt(identity,cipher)
    try:return validate(json.loads(raw.decode("utf-8"),object_pairs_hook=guard._pairs,parse_constant=guard._nonfinite))
    except (UnicodeError,ValueError,TypeError,guard.HistorialError) as exc:raise AgeError("Cifrado no comprobable.") from exc

class Proof:
    def __init__(self,recuerdos,age):
        self.r=recuerdos;self.age=age;self.key=recuerdos.ruta.parent/KEY
    def _key(self,create=False):
        private_dir(self.key.parent)
        try:raw=guard.read(self.key,limit=16384,private=True)
        except (OSError,guard.HistorialError) as exc:raise AgeError("Llave local no comprobable.") from exc
        if raw is None:
            if not create:raise AgeError("Llave ausente; no sustituiré el cifrado.")
            raw=pack_bundle(self.age);absent_publish(self.key,raw)
        bundle_parts(self.age,raw)
        return raw
    def save_failed(self,m,chat,t):
        mid=m.get("message_id")
        if type(mid) is not int or mid<=0 or not direct_owner_text(m,chat,t,proteger_secretos):
            raise AgeError("Entrada no comprobable.")
        rec={"chat":chat,"message":mid,"text":t,"kind":"model_failed","source":"direct_submission"}
        with self.r._bloqueo():
            data,original=self.r._datos(snapshot=True)
            existing=FIELD in data
            key=self._key(create=not existing)
            rows=unseal(self.age,data[FIELD],key) if existing else []
            for old in rows:
                if (old["chat"],old["message"])==(chat,mid):
                    if old==rec:return False
                    raise AgeError("Conflicto de identidad; no sustituiré nada.")
            data[FIELD]=seal(self.age,rows+[rec],key)
            if not hmac.compare_digest(self._key(),key):raise AgeError("Llave cambió; no confirmé guardado.")
            self.r._guardar(data,original);return True
    def read(self,chat):
        if type(chat) is not int or chat<=0:raise AgeError("Chat no comprobable.")
        with self.r._bloqueo():
            data=self.r._datos()
            if FIELD not in data:return []
            return [r for r in unseal(self.age,data[FIELD],self._key()) if r["chat"]==chat and plain_evidence(r["text"],proteger_secretos)]
    def capsule(self,recovery_pub):
        with self.r._bloqueo():
            data=self.r._datos();key=self._key()
            if FIELD not in data:raise AgeError("No hay sobre.")
            unseal(self.age,data[FIELD],key)
            _,pub,_,_=bundle_parts(self.age,key)
            if pub==recovery_pub:raise AgeError("Usa una identidad de recuperación distinta.")
            return self.age.encrypt(recovery_pub,key)
    def restore(self,capsule,recovery_identity):
        raw=self.age.decrypt(recovery_identity,capsule)
        with self.r._bloqueo():
            data=self.r._datos()
            if FIELD not in data:raise AgeError("Sobre cifrado ausente.")
            unseal(self.age,data[FIELD],raw)
            try:old=guard.read(self.key,limit=16384,private=True)
            except (OSError,guard.HistorialError) as exc:raise AgeError("Llave existente no comprobable; no la sustituiré.") from exc
            if old is not None:
                if hmac.compare_digest(raw,old):return False
                raise AgeError("Llave distinta; no la sustituiré.")
            absent_publish(self.key,raw)
            unseal(self.age,data[FIELD],self._key());return True
