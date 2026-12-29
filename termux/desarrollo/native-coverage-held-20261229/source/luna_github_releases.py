"""Bounded public GitHub release lookup; never forwards the question or history."""
from __future__ import annotations
import json,re,unicodedata
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from luna_navegacion import _peticion,indicios_secreto,NavegacionError

class ReleaseError(ValueError):
    pass

OWNER=r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?"
REPO=r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?"
PAIR=re.compile(rf"({OWNER})/({REPO})")
URL=re.compile(rf"https://github\.com/({OWNER})/({REPO})/?")
RAW=re.compile(rf"(?<![\w./:@-])({OWNER})/({REPO})(?![\w./:@-])")
TAG=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
MAX_JSON=512*1024

def normal(text):
    return "".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))

def release_intent(text):
    if not isinstance(text,str) or len(text)>4096:return False
    n=normal(text)
    return bool(re.search(r"\bgithub\b",n) and re.search(r"\b(?:ultima version estable|version estable mas reciente|ultimo lanzamiento estable|ultimo release estable)\b",n))

def typed_url_entity(message):
    """Allow exactly one literal canonical URL entity for this route only."""
    entities=message.get("entities")
    text=message.get("text")
    if not isinstance(text,str) or not isinstance(entities,list) or len(entities)!=1:return False
    e=entities[0]
    if not isinstance(e,dict) or set(e)!={"type","offset","length"} or e["type"]!="url" or type(e["offset"]) is not int or type(e["length"]) is not int or e["offset"]<0 or e["length"]<=0:return False
    try:
        encoded=text.encode("utf-16-le");start=2*e["offset"];end=start+2*e["length"]
        if end>len(encoded):return False
        value=encoded[start:end].decode("utf-16-le")
    except UnicodeError:return False
    return bool(URL.fullmatch(value)) and len(re.findall(r"https?://[^\s<>]+",text,re.I))==1

def parse_repo(text):
    if len(text)>500:raise ReleaseError("Concreta la solicitud pública de GitHub en 500 caracteres. No consulté Internet.")
    if indicios_secreto(text):raise ReleaseError("No consulté GitHub: la solicitud contiene indicios de una credencial.")
    n=normal(text)
    if text.lstrip().startswith(("\x27","‘","’","\x22","“","”","«","»","\x60")):
        raise ReleaseError("No consulté GitHub: la solicitud empieza con una cita de texto, no una consulta pública inequívoca.")
    n_cita=re.sub(r"\b(?:cita|citar)\s+las\s+fuentes(?:\s+oficiales)?(?=\s*[.!?]?\s*$)","",n,count=1)
    if re.search(r"\b(?:traduce|traducir|traduccion|transcribe|transcribir|repite|repetir|cita|citar)\b",n_cita):
        raise ReleaseError("No consulté GitHub: la solicitud trata la pregunta como texto, no como una consulta pública inequívoca.")
    if re.search(r"\b(?:no\s+(?:consultes|busques|uses|abras|accedas|navegues)(?:\s+(?:en|a|por))?\s+(?:github|internet|la web|web)|sin\s+(?:consultar|buscar|usar|abrir|acceder|navegar)(?:\s+(?:en|a|por))?\s+(?:github|internet|la web|web)|(?:sin|no\s+(?:hagas|realices))\s+busquedas?(?:\s+publicas?)?|sin\s+(?:internet|acceso a internet))\b",n):
        raise ReleaseError("No consulté GitHub porque pediste que no lo hiciera.")
    urls=re.findall(r"https?://[^\s<>]+",text,re.I)
    if urls:
        # Canonical HTTPS repository only, without query, fragment, subpath or userinfo.
        if len(urls)!=1:raise ReleaseError("Indica un solo repositorio público exacto de GitHub (propietario/proyecto). No consulté Internet.")
        match=URL.fullmatch(urls[0])
        if not match:raise ReleaseError("Indica la URL pública exacta del repositorio de GitHub, sin parámetros ni rutas adicionales. No consulté Internet.")
        rest=text.replace(urls[0],"",1)
        if RAW.search(rest):raise ReleaseError("Indica un solo repositorio público exacto de GitHub. No consulté Internet.")
    else:
        matches=list(RAW.finditer(text))
        if not matches:raise ReleaseError("No consulté Internet. Escribe la pregunta completa con el repositorio público exacto de GitHub:\nEn GitHub, ¿cuál es la última versión estable de propietario/proyecto?\nSustituye propietario/proyecto por el nombre exacto de tu repositorio.")
        if len(matches)!=1:raise ReleaseError("Indica un solo repositorio público exacto de GitHub (propietario/proyecto). No consulté Internet.")
        match=matches[0]
        # RAW matches must identify a complete repository token, never a partial
        # query, fragment, encoded path, assignment or continuation.
        before=text[match.start()-1] if match.start() else ""
        after=text[match.end():]
        # Whole ASCII identity, with only explicit canonical prose delimiters.
        # Do not normalise identity or accept arbitrary Unicode boundary characters.
        space=" \t\r\n\u00a0\u202f"
        left=space+",;!¿¡([{«‹‘“'"+chr(34)+chr(96)
        right=space+",;!?)]}»›’”'"+chr(34)+chr(96)
        closes=")]}»›’”'"+chr(34)+chr(96)
        if ((before and before not in left)
                or (after and after[0] not in right)
                or (after.startswith("?") and len(after)>1 and after[1] not in space+closes)):
            raise ReleaseError("Indica el repositorio público exacto de GitHub, sin parámetros ni fragmentos. No consulté Internet.")
    owner,repo=match.groups()
    if repo.lower().endswith(".git") or ".." in repo or not PAIR.fullmatch(owner+"/"+repo):
        raise ReleaseError("Indica el repositorio público exacto de GitHub. No consulté Internet.")
    return owner,repo

def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ReleaseError("Datos oficiales ambiguos.")
        out[k]=v
    return out

def _constant(_):
    raise ReleaseError("Datos oficiales no válidos.")

def _utc(text):
    if not isinstance(text,str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",text):
        raise ReleaseError("Fecha oficial no válida.")
    try:return datetime.strptime(text,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:raise ReleaseError("Fecha oficial no válida.") from None

def _fetch(url,clock):
    try:status,headers,raw=_peticion(url)
    except (NavegacionError,OSError,ValueError):
        raise ReleaseError("No pude obtener la fuente oficial.") from None
    if type(status) is not int or status!=200 or not isinstance(headers,dict) or not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_JSON:
        raise ReleaseError("No pude verificar una respuesta oficial actual.")
    ctype=headers.get("content-type","")
    if not isinstance(ctype,str) or ctype.split(";",1)[0].strip().lower() not in ("application/json","application/vnd.github+json"):
        raise ReleaseError("La fuente no devolvió datos JSON oficiales.")
    encoding=headers.get("content-encoding","identity")
    if not isinstance(encoding,str) or encoding.lower() not in ("","identity"):
        raise ReleaseError("Codificación no admitida.")
    try:
        observed=clock()
        if observed.tzinfo is None or observed.utcoffset()!=timedelta(0):raise ValueError()
        date=parsedate_to_datetime(headers["date"])
        if not date.tzinfo or date.utcoffset()!=timedelta(0) or abs((observed-date).total_seconds())>300:raise ValueError()
        age=headers.get("age","0")
        if not isinstance(age,str) or not re.fullmatch(r"\d{1,8}",age) or int(age)>60:raise ValueError()
    except (KeyError,ValueError,TypeError,OverflowError,AttributeError):
        raise ReleaseError("No pude comprobar que los datos oficiales sean actuales.") from None
    try:value=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique,parse_constant=_constant)
    except (UnicodeError,ValueError,RecursionError):raise ReleaseError("Datos oficiales no válidos.") from None
    return value,observed

def _release(row,owner,repo,observed):
    if not isinstance(row,dict):raise ReleaseError("Datos de lanzamiento ambiguos.")
    rid=row.get("id");tag=row.get("tag_name")
    draft=row.get("draft");pre=row.get("prerelease")
    if type(rid) is not int or rid<=0 or not isinstance(tag,str) or not TAG.fullmatch(tag) or ".." in tag or type(draft) is not bool or type(pre) is not bool or draft:
        raise ReleaseError("Datos de lanzamiento no válidos.")
    created,published=_utc(row.get("created_at")),_utc(row.get("published_at"))
    if published<created or published>observed+timedelta(seconds=60):raise ReleaseError("Fecha oficial incoherente.")
    expected_api=f"https://api.github.com/repos/{owner}/{repo}/releases/{rid}"
    expected_web=f"https://github.com/{owner}/{repo}/releases/tag/{tag}"
    api,html=row.get("url"),row.get("html_url")
    # Only case-insensitive repository name, not a different tag or route.
    api_prefix=f"https://api.github.com/repos/{owner}/{repo}/releases/"
    web_prefix=f"https://github.com/{owner}/{repo}/releases/tag/"
    if not isinstance(api,str) or not isinstance(html,str) or api[:len(api_prefix)].casefold()!=api_prefix.casefold() or api[len(api_prefix):]!=str(rid) or html[:len(web_prefix)].casefold()!=web_prefix.casefold() or html[len(web_prefix):]!=tag:
        raise ReleaseError("El lanzamiento no corresponde al repositorio solicitado.")
    # Construct canonical sources; never emit arbitrary API-provided content.
    return (rid,tag,pre,created,published,expected_web,expected_api)

def resolve(owner,repo,clock=lambda:datetime.now(timezone.utc)):
    if not isinstance(owner,str) or not isinstance(repo,str) or not PAIR.fullmatch(owner+"/"+repo) or ".." in repo or repo.lower().endswith(".git"):raise ReleaseError("Repositorio no válido.")
    base=f"https://api.github.com/repos/{owner}/{repo}/releases"
    a,t1=_fetch(base+"/latest",clock)
    stable=_release(a,owner,repo,t1)
    if stable[2]:raise ReleaseError("La fuente latest devolvió un prelanzamiento.")
    b,t2=_fetch(base+"?per_page=1",clock)
    if t2<t1 or (t2-t1).total_seconds()>60 or not isinstance(b,list) or len(b)!=1:
        raise ReleaseError("No pude comprobar una lista oficial coherente.")
    first=_release(b[0],owner,repo,t2)
    if first[0]==stable[0] or first[1]==stable[1]:
        if first!=stable:raise ReleaseError("Identidad de lanzamiento contradictoria.")
        comparison="La primera entrada de la lista oficial es la misma versión estable."
    elif not first[2]:
        raise ReleaseError("La primera entrada no es un prelanzamiento y difiere de latest; no puedo explicar esa diferencia con certeza.")
    else:
        comparison=f"La primera entrada de la lista es {first[1]}, marcada por GitHub como pre-release (prelanzamiento), no como versión estable."
    return (f"La última versión estable de {owner}/{repo} en GitHub es {stable[1]} (publicada {stable[4].strftime('%Y-%m-%d %H:%M:%S UTC')}).\n"
            f"{comparison}\n"
            f"Fuentes oficiales:\n{stable[5]}\n{first[5]}\nhttps://github.com/{owner}/{repo}/releases\n"
            f"{base}/latest\n{base}?per_page=1\n"
            f"Consulta comprobada: {t2.strftime('%Y-%m-%d %H:%M:%S UTC')}. Respuesta oficial recibida con cabeceras HTTP recientes; no descarta retrasos de caché. Solo GitHub; no descargué archivos ni usé un modelo.")
