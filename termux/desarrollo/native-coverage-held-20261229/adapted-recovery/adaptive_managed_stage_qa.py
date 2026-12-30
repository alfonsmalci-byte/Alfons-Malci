#!/usr/bin/env python3
"""QA-only managed .43→.44 staging adapter: no installer, no live writes.

Caller must hold the original channel/maintenance locks and satisfy full legacy
seal/snapshot guards. This helper produces exact code receipts and a separate
private managed stage. It never imports or executes live code or extra files,
never changes the live tree, and refuses preexisting new-path collisions.
No production acceptance follows from a host-only test.
"""
from __future__ import annotations
import ast, hashlib, json, os, re, stat, sys
from contextlib import contextmanager
from dataclasses import dataclass

OLD_PIN="81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614"
NEW_PIN_MAP="1e5053868bc823bbf53c5be2d11ca56ee114b0b340070afd2924ab58d12b15f3"
DELTA_PIN="3915de6b164a70216f24fd24fba8d6b8dc2faf3de5090c26bd78b593bf1bf358"
PY=re.compile(r"[A-Za-z][A-Za-z0-9_]*\.py\Z")
CODE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\.(?:py|sh)\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
LIMIT=2*1024*1024
TOTAL=32*1024*1024
VARIANT_NAMES=frozenset(("gestor_keys_luna.py","inventario_luna.py","luna_master_system.py","nube_luna.py","viajes_luna.py"))
PRIVATE=re.compile(r"(?:^|[_\-.])(?:env|secret|secrets|clave|claves|key|keys|token|tokens|password|contrase[nñ]a|credencial|credentials|privado|private)(?:$|[_\-.])", re.I)
DEPS=frozenset("sitecustomize usercustomize __main__ __init__ requests urllib3 certifi charset_normalizer idna httpx httpcore h11 aiohttp PIL numpy cv2 cryptography pypdf bs4 lxml tesserocr dotenv flask fastapi uvicorn gradio llama_cpp setuptools pip opuslib soundfile yaml toml psutil netifaces".lower().split())
class Held(RuntimeError):
    """Fixed diagnostic category. Never include a private filename/path."""
def sha(raw:bytes)->str:return hashlib.sha256(raw).hexdigest()
def digest(mapping):return sha(json.dumps(mapping,sort_keys=True,separators=(",",":")).encode())
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink)
def owned_dir(s):return stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode&0o022
def owned_file(s):return stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022
def safe_open_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NONBLOCK)
    if not owned_dir(os.fstat(fd)):
        os.close(fd);raise Held("DIRECTORIO_NO_VALIDO")
    return fd
def names(fd):
    found=set()
    with os.scandir(fd) as entries:
        for i,e in enumerate(entries):
            if i>=4096:raise Held("DEMASIADAS_ENTRADAS")
            found.add(e.name)
    return found
def code_names(fd):
    result={n for n in names(fd) if not n.startswith(".") and n.endswith((".py",".sh"))}
    if not 0<len(result)<=600:raise Held("NUMERO_FUENTES_NO_VALIDO")
    return result
def read(fd,name,budget):
    try:
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(f,"rb") as stream:
            a=os.fstat(stream.fileno())
            if not owned_file(a) or not 0<=a.st_size<=LIMIT:raise Held("FUENTE_NO_VALIDA")
            budget[0]+=a.st_size
            if budget[0]>TOTAL:raise Held("LIMITE_CODIGO")
            raw=stream.read(a.st_size+1)
            if len(raw)!=a.st_size or identity(a)!=identity(os.fstat(stream.fileno())) or identity(a)!=identity(os.stat(name,dir_fd=fd,follow_symlinks=False)):raise Held("FUENTE_CAMBIO")
            return raw,identity(a)
    except OSError as exc:raise Held("FUENTE_NO_LEIDA") from exc
def safe_extra(name):
    if not CODE.fullmatch(name) or PRIVATE.search(name):return False
    if name.endswith(".py"):
        stem=name[:-3].lower()
        if stem in {n.lower() for n in sys.stdlib_module_names}|DEPS:return False
    return True
def valid_map(m,pattern):
    return isinstance(m,dict) and 0<len(m)<=600 and all(isinstance(n,str) and pattern.fullmatch(n) and isinstance(h,str) and HEX.fullmatch(h) for n,h in m.items())
def exact_lf(raw,expected):
    """Allow only explicitly catalogued terminal LF variants, then prove exact
    canonical archived bytes. No CRLF, arbitrary normalization or guessed patch.
    """
    base=raw.rstrip(b"\n")
    for k in range(4):
        b=base+b"\n"*k
        if sha(b)==expected:return b
    raise Held("VARIANTE_NO_EQUIVALENTE")
def maps_and_delta(raw_maps,raw_delta):
    if sha(raw_maps)!=NEW_PIN_MAP or sha(raw_delta)!=DELTA_PIN:raise Held("PAQUETE_DISTINTO")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise Held("MAPA_DUPLICADO")
            out[k]=v
        return out
    m=json.loads(raw_maps,object_pairs_hook=unique)
    if set(m)!={"old","new"} or not valid_map(m["old"],PY) or not valid_map(m["new"],PY):raise Held("MAPA_INVALIDO")
    old,new=m["old"],m["new"]
    if len(old)!=112 or len(new)!=205 or not set(old)<=set(new) or digest(old)!=OLD_PIN:raise Held("MAPA_INESPERADO")
    tree=ast.parse(raw_delta.decode("utf8"))
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.Assign) or len(tree.body[0].targets)!=1 or not isinstance(tree.body[0].targets[0],ast.Name) or tree.body[0].targets[0].id!="BASES":raise Held("DELTA_NO_LITERAL")
    for node in ast.walk(tree):
        if isinstance(node,ast.Dict):
            seen=set()
            for k in node.keys:
                if not isinstance(k,ast.Constant) or not isinstance(k.value,str) or k.value in seen:raise Held("DELTA_DUPLICADO")
                seen.add(k.value)
    bases=ast.literal_eval(tree.body[0].value)
    if not isinstance(bases,dict) or len(bases)!=1:raise Held("DELTA_BASE_INVALIDA")
    base,delta=next(iter(bases.items()))
    if not HEX.fullmatch(base) or not isinstance(delta,dict) or set(delta)!={n for n,h in new.items() if old.get(n)!=h}:raise Held("DELTA_ALCANCE")
    return old,new,base,delta
@dataclass(frozen=True)
class BaseReceipt:
    """Immutable sorted tuples. No credential, contents or owner paths."""
    managed_actual_old: tuple
    preserved_top: tuple
    top_stats: tuple
    full_top: tuple
    expected_old: tuple
    expected_new: tuple

def collect_under_lock(rootfd,old,new,accepted_variants,supported_extras):
    """Caller owns original locks; transaction rechecks before write.
    supported_extras is a reviewed name→one exact public hash map, not all
    catalog possibilities. Unknown extras, even syntactically valid, HOLD.
    """
    if not owned_dir(os.fstat(rootfd)):raise Held("DIRECTORIO_NO_VALIDO")
    if len(old)!=112 or len(new)!=205 or not set(old)<=set(new) or not valid_map(old,PY) or not valid_map(new,PY) or digest(old)!=OLD_PIN:raise Held("MAPA_INVALIDO")
    if not isinstance(accepted_variants,dict) or not set(accepted_variants)<=VARIANT_NAMES:raise Held("VARIANTES_INVALIDAS")
    if not all(isinstance(hset,(set,frozenset,tuple,list)) and hset and all(isinstance(h,str) and HEX.fullmatch(h) for h in hset) for hset in accepted_variants.values()):raise Held("VARIANTES_INVALIDAS")
    if not isinstance(supported_extras,dict) or not all(isinstance(n,str) and safe_extra(n) and isinstance(h,str) and HEX.fullmatch(h) for n,h in supported_extras.items()):raise Held("EXTRAS_NO_APROBADOS")
    initial=names(rootfd)
    if ".luna_transaccion_actualizacion.json" in initial:raise Held("TRANSACCION_PENDIENTE")
    top=code_names(rootfd)
    if not set(old)<=top:raise Held("FALTAN_FUENTES_PUBLICAS")
    extra=top-set(old)
    if extra & (set(new)-set(old)):raise Held("COLISION_DESTINO")
    if extra!=set(supported_extras) or extra & set(new):raise Held("EXTRAS_NO_APROBADOS")
    if not all(safe_extra(n) for n in extra):raise Held("SOMBRA_O_RUTA_NO_SEGURA")
    budget=[0];old_actual={};preserve={};ids={}
    for n in sorted(top):
        raw,ident=read(rootfd,n,budget);h=sha(raw);ids[n]=ident
        if n in old:
            if h!=old[n]:
                if n not in accepted_variants or h not in accepted_variants[n]:raise Held("PUBLICO_DISTINTO")
                # Even explicit accepted hashes cannot disguise a semantic variant.
                exact_lf(raw,old[n])
            old_actual[n]=h
        else:
            if h!=supported_extras[n]:raise Held("EXTRA_PUBLICO_DISTINTO")
            preserve[n]=h
    if code_names(rootfd)!=top or ".luna_transaccion_actualizacion.json" in names(rootfd):raise Held("ARBOLES_CAMBIARON")
    for n,ident in ids.items():
        try:
            if identity(os.stat(n,dir_fd=rootfd,follow_symlinks=False))!=ident:raise Held("FUENTE_CAMBIO")
        except OSError as exc:raise Held("FUENTE_CAMBIO") from exc
    return BaseReceipt(tuple(sorted(old_actual.items())),tuple(sorted(preserve.items())),tuple(sorted(ids.items())),tuple(sorted({**old_actual,**preserve}.items())),tuple(sorted(old.items())),tuple(sorted(new.items())))

def normalize(text):return text.rstrip("\n")+"\n"
def text_sha(t):return sha(normalize(t).encode("utf-8"))
def apply_delta_canonical(old_bytes,old,new,base,delta):
    if {n:sha(b) for n,b in old_bytes.items()}!=old:raise Held("BASE_CANONICA_DISTINTA")
    if text_sha(old_bytes["sabiduria_luna.py"].decode("utf8"))!=base:raise Held("BASE_DELTA_DISTINTA")
    out=dict(old_bytes)
    for n,desc in delta.items():
        if not isinstance(desc,dict) or not HEX.fullmatch(desc.get("final","")):raise Held("DESCRIPTOR_INVALIDO")
        if n in {"luna_actualizador_motor.py","luna_canal_entrega.py"}:raise Held("PROTEGIDO_EN_DELTA")
        if n not in old:
            if set(desc)!={"base","final","nuevo"} or desc["base"] is not None or not isinstance(desc["nuevo"],str):raise Held("ALTA_INVALIDA")
            final=desc["nuevo"]  # exact UTF-8 bytes; both final hashes still checked
        else:
            if set(desc)!={"base","final","ediciones"} or not HEX.fullmatch(desc["base"]) or not isinstance(desc["ediciones"],list):raise Held("PATCH_INVALIDO")
            text=normalize(old_bytes[n].decode("utf8"))
            if text_sha(text)!=desc["base"]:raise Held("PATCH_BASE_DISTINTA")
            lines=text.splitlines(keepends=True)
            # Original motor reverses ordered, non-overlapping line edits.
            # Validate original ranges against the original length first.
            prior=0
            for edit in desc["ediciones"]:
                if not isinstance(edit,(tuple,list)) or len(edit)!=3:raise Held("EDICION_INVALIDA")
                i,j,t=edit
                if type(i) is not int or type(j) is not int or not isinstance(t,str) or not (prior<=i<=j<=len(lines)):raise Held("EDICION_RANGO")
                prior=j
            for i,j,t in reversed(desc["ediciones"]):lines[i:j]=t.splitlines(keepends=True)
            final="".join(lines)
        raw=final.encode("utf8")
        if len(raw)>LIMIT or text_sha(final)!=desc["final"] or sha(raw)!=new[n]:raise Held("PATCH_FINAL_DISTINTO")
        compile(raw,n,"exec") # parse/compile known source only; never execute
        out[n]=raw
    if {n:sha(b) for n,b in out.items()}!=new:raise Held("MAPA_DESTINO_DISTINTO")
    return out

@dataclass(frozen=True)
class StageReceipt:
    managed_old: tuple
    managed_new: tuple
    preserved_top: tuple
    full_old: tuple
    full_new: tuple
    changed_names: tuple
    staged_digest: str

def verify_receipt(rootfd,receipt,old,new,accepted_variants,supported_extras):
    """Rehash exact old top and verify identities; no mutation."""
    actual=collect_under_lock(rootfd,old,new,accepted_variants,supported_extras)
    if actual!=receipt:raise Held("BASE_CAMBIO")
    return actual
def atomic_exclusive_write(fd,n,raw):
    f=os.open(n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
    with os.fdopen(f,"wb") as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
def build_managed_stage(rootfd,stagefd,receipt,raw_maps,raw_delta,accepted_variants,supported_extras):
    """Never place or execute extras in stage. The caller creates a private,
    empty disposable stage on an independent path; no writes to rootfd.
    """
    old,new,base,delta=maps_and_delta(raw_maps,raw_delta)
    rs=os.fstat(rootfd);ss=os.fstat(stagefd)
    if not owned_dir(ss) or ss.st_mode&0o077 or (rs.st_dev,rs.st_ino)==(ss.st_dev,ss.st_ino) or names(stagefd):raise Held("STAGE_NO_VACIO_PRIVADO")
    verify_receipt(rootfd,receipt,old,new,accepted_variants,supported_extras)
    actual_map=dict(receipt.managed_actual_old);actual_bytes={};canonical={};budget=[0];ids=dict(receipt.top_stats)
    for n in sorted(old):
        raw,ident=read(rootfd,n,budget)
        if ident!=ids[n] or sha(raw)!=actual_map[n]:raise Held("BASE_CAMBIO")
        actual_bytes[n]=raw
        canonical[n]=raw if sha(raw)==old[n] else exact_lf(raw,old[n])
    staged=apply_delta_canonical(canonical,old,new,base,delta)
    # Unchanged public code is preserved byte for byte, even if a proven
    # trailing-LF variant differs from the old QA archive. No unnecessary edit.
    for n in old:
        if n not in delta:staged[n]=actual_bytes[n]
    # New/changed files remain the exact already-tested public candidate.
    for n in staged:
        if n in delta and sha(staged[n])!=new[n]:raise Held("MAPA_DESTINO_DISTINTO")
        compile(staged[n],n,"exec")
    wanted={n:sha(b) for n,b in staged.items()}
    for n,b in sorted(staged.items()):atomic_exclusive_write(stagefd,n,b)
    os.fsync(stagefd)
    if names(stagefd)!=set(wanted):raise Held("STAGE_CONTIENE_EXTRAS")
    check={};written_budget=[0]
    for n in sorted(wanted):check[n]=sha(read(stagefd,n,written_budget)[0])
    if check!=wanted:raise Held("STAGE_CAMBIO")
    verify_receipt(rootfd,receipt,old,new,accepted_variants,supported_extras)
    preserve=dict(receipt.preserved_top)
    changed=tuple(sorted(n for n,v in wanted.items() if actual_map.get(n)!=v))
    return StageReceipt(receipt.managed_actual_old,tuple(sorted(wanted.items())),receipt.preserved_top,receipt.full_top,tuple(sorted({**wanted,**preserve}.items())),changed,digest(wanted))
if __name__=="__main__":
    print("QA_ONLY_NOT_AN_INSTALLER");raise SystemExit(2)
