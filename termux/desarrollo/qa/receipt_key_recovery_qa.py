"""QA-only recovery capsule for separate unresponded-entry key.
Operator supplies a high-entropy passphrase outside chat; prototypes use fake values.
No key exposed or real backup made. Fixed Scrypt cost, AES-GCM authenticated.
The capsule alone cannot recover if the passphrase is lost.
"""
import base64,hashlib,hmac,json,os
from failed_ingress_encrypted_qa import FIELD,ReceiptError,_read_key,_key_id,_decrypt,_parent,_crypto,_b64,_un64
import luna_historial_guard as guard

MAX_CAPSULE=4096
N=65536
R=8
P=1

def _derive(passphrase,salt):
    if not isinstance(passphrase,bytes) or not 16<=len(passphrase)<=256:
        raise ReceiptError("Usa una frase de recuperación larga, sin compartirla.")
    try:
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        return Scrypt(salt=salt,length=32,n=N,r=R,p=P).derive(passphrase)
    except (ImportError,OSError,RuntimeError,ValueError) as exc:raise ReceiptError("Derivación de llave no disponible.") from exc

def _aad(kid):return b"luna-key-recovery-qa:v1:scrypt-65536-8-1:"+kid.encode("ascii")

def make_capsule(vault,passphrase):
    aes,_=_crypto()
    with vault.recuerdos._bloqueo():
        d=vault.recuerdos._datos()
        if FIELD not in d:raise ReceiptError("No hay entradas cifradas para respaldar.")
        key=_read_key(vault.key);_decrypt(d[FIELD],key)
        kid=_key_id(key);salt=os.urandom(16);nonce=os.urandom(12)
        derived=_derive(passphrase,salt)
        obj={"schema":1,"kdf":"scrypt-65536-8-1","key_id":kid,"salt":_b64(salt),
             "nonce":_b64(nonce),"ciphertext":_b64(aes(derived).encrypt(nonce,key,_aad(kid)))}
        raw=json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
        # Verify the exact generated capsule against key and stored envelope.
        if not hmac.compare_digest(_open(raw,passphrase),key):
            raise ReceiptError("No confirmé la recuperación; no exportaré una copia.")
        return raw

def _open(raw,passphrase):
    aes,InvalidTag=_crypto()
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_CAPSULE:raise ReceiptError("Cápsula fuera de límite.")
    try:
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=guard._pairs,parse_constant=guard._nonfinite)
        if not isinstance(obj,dict) or set(obj)!={"schema","kdf","key_id","salt","nonce","ciphertext"} or type(obj["schema"]) is not int or obj["schema"]!=1 or obj["kdf"]!="scrypt-65536-8-1":
            raise ReceiptError("Formato de copia desconocido.")
        kid=obj["key_id"]
        if not isinstance(kid,str) or len(kid)!=64 or any(c not in "0123456789abcdef" for c in kid):
            raise ReceiptError("Identidad de copia no comprobable.")
        salt,nonce,cipher=(_un64(obj[k]) for k in ("salt","nonce","ciphertext"))
        if len(salt)!=16 or len(nonce)!=12 or len(cipher)!=48:raise ReceiptError("Formato de copia no comprobable.")
        key=aes(_derive(passphrase,salt)).decrypt(nonce,cipher,_aad(kid))
        if len(key)!=32 or not hmac.compare_digest(_key_id(key),kid):raise ReceiptError("Copia no comprobable.")
        return key
    except (InvalidTag,UnicodeError,ValueError,TypeError,guard.HistorialError) as exc:
        raise ReceiptError("No pude autenticar la cápsula; no cambié ninguna llave.") from exc

def _rename_noreplace(src,dest):
    # No hard-link fallback (some Android filesystems disallow it), no ordinary
    # rename/replace fallback (could overwrite a concurrently-created key).
    import ctypes
    try:fn=ctypes.CDLL(None,use_errno=True).renameat2
    except (AttributeError,OSError) as exc:raise ReceiptError("Recuperación atómica no disponible.") from exc
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(src),-100,os.fsencode(dest),1)!=0:
        code=ctypes.get_errno()
        raise OSError(code,os.strerror(code))

def restore_missing_key(vault,raw,passphrase):
    # The capsule is not evidence that the vault belongs to this user.
    # Caller must be a locally authorized recovery flow. No auto activation.
    key=_open(raw,passphrase)
    with vault.recuerdos._bloqueo():
        d=vault.recuerdos._datos()
        if FIELD not in d:raise ReceiptError("No existe el sobre cifrado que se quiere recuperar.")
        _decrypt(d[FIELD],key) # verify against actual preserved ciphertext
        _parent(vault.key.parent)
        # Exact no-overwrite check; even malformed existing keys are retained.
        try:
            existing=guard.read(vault.key,limit=32,private=True)
        except (OSError,guard.HistorialError) as exc:raise ReceiptError("Llave existente no comprobable; no la sustituiré.") from exc
        if existing is not None:
            if hmac.compare_digest(existing,key):return False
            raise ReceiptError("Ya existe otra llave; no la sustituiré.")
        # Atomic absent-only publish; no use of create fallback for existing envelope.
        # Caller holds cooperative lock. The atomic no-replace primitive
        # additionally refuses a concurrently created destination.
        import tempfile
        fd,tmp=tempfile.mkstemp(prefix=".luna-recovery-",dir=vault.key.parent)
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(key);stream.flush();os.fchmod(stream.fileno(),0o600);os.fsync(stream.fileno())
            _rename_noreplace(tmp,vault.key)
            guard._sync_dir(vault.key.parent)
            if guard.read(vault.key,limit=32,private=True)!=key:raise ReceiptError("No confirmé recuperación de llave.")
            _decrypt(d[FIELD],_read_key(vault.key))
            return True
        except (OSError,guard.HistorialError) as exc:raise ReceiptError("No confirmé recuperación; conservé archivos existentes.") from exc
        finally:
            if os.path.lexists(tmp):os.unlink(tmp)
