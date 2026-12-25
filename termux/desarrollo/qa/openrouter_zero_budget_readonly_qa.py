#!/usr/bin/env python3
"""Read-only, redacted OpenRouter key budget audit. No generation or changes.
Does NOT establish absence of workspace BYOK keys or approve a provider.
"""
import json,os,re,ssl,stat,sys
from pathlib import Path
from urllib import request,error

ENDPOINT="https://openrouter.ai/api/v1/key"
LIMIT=64*1024
KEY_RE=re.compile(r"sk-or-v1-[A-Za-z0-9_-]{20,200}\Z")

def read_luna_key(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o077:
            raise ValueError("configuration not private")
        if not 1<=st.st_size<=256*1024:raise ValueError("configuration size")
        exact=f.read(st.st_size+1)
        if len(exact)!=st.st_size:raise ValueError("configuration changed")
    matches=[]
    for raw in exact.decode("utf-8","strict").splitlines():
        # Read only one explicitly declared field; no interpolation, eval or shell.
        if not re.match(r"^\s*(?:export[ \t]+)?OPENROUTER_API_KEY\s*=",raw):continue
        value=raw.split("=",1)[1].strip()
        if len(value)>=2 and value[0] in ("'",'"') and value[-1]==value[0]:
            value=value[1:-1]
        if not KEY_RE.fullmatch(value):raise ValueError("key format")
        matches.append(value)
    if len(matches)!=1:raise ValueError("key missing or duplicate")
    # Refuse ambiguity if the shell has a different credential.
    if "OPENROUTER_API_KEY" in os.environ and os.environ["OPENROUTER_API_KEY"]!=matches[0]:
        raise ValueError("shell differs")
    return matches[0]

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):
        return None

def reject_duplicates(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key")
        out[k]=v
    return out

def metadata(key):
    if not KEY_RE.fullmatch(key):raise ValueError("key format")
    opener=request.build_opener(request.ProxyHandler({}),NoRedirect(),
        request.HTTPSHandler(context=ssl.create_default_context()))
    req=request.Request(ENDPOINT,headers={"Authorization":"Bearer "+key,
        "Accept":"application/json","User-Agent":"LunaBudgetReadOnly/1"},method="GET")
    with opener.open(req,timeout=12) as res:
        if res.geturl()!=ENDPOINT or res.status!=200:raise ValueError("wrong endpoint")
        raw=res.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("response size")
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=reject_duplicates,
        parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite numeric")))

def zero(value):
    return type(value) in (int,float) and value==0
def integer(value):
    return type(value) is int and value>=0
def key_budget_zero(item):
    return (isinstance(item,dict) and item.get("scope")=="key_limit"
        and zero(item.get("limit_usd")) and zero(item.get("remaining_usd"))
        and item.get("reset_interval","missing") is None
        and item.get("resets_at","missing") is None
        and item.get("include_byok") is True)

def classify(obj):
    d=obj.get("data") if isinstance(obj,dict) else None
    if not isinstance(d,dict) or d.get("is_management_key") is not False:
        raise ValueError("not ordinary key metadata")
    budgets=d.get("budgets")
    effective=d.get("effective_budget")
    free=d.get("free_model_daily_requests")
    lifetime=(zero(d.get("limit")) and zero(d.get("limit_remaining"))
        and d.get("limit_reset","missing") is None
        and d.get("include_byok_in_limit") is True
        and isinstance(budgets,list) and any(key_budget_zero(i) for i in budgets)
        and isinstance(effective,dict) and zero(effective.get("remaining_usd")))
    if not isinstance(free,dict):
        remaining="NO_COMPROBADA"
    elif all(integer(free.get(k)) for k in ("used","limit","remaining")) and free["remaining"]<=free["limit"]:
        remaining="DISPONIBLE" if free["remaining"]>0 else "AGOTADA"
    else:
        remaining="NO_COMPROBADA"
    return {
        "LIMITE_CERO_PERMANENTE":"COMPROBADO" if lifetime else "NO_COMPROBADO",
        "CUPO_MODELOS_GRATIS":remaining,
        "BYOK_CONFIG":"NO_VERIFICABLE_CON_ESTA_CLAVE",
        "COMPLEMENTOS_CONFIG":"NO_VERIFICABLE_CON_ESTA_CLAVE",
        "GENERACION_REALIZADA":"NO",
        "AUTORIZACION_COSTE":"NO_COMPROBADA"
    }

def main():
    if not sys.flags.isolated or len(sys.argv)!=1:
        print("LUNA_COSTE: MODO_NO_RECONOCIDO");return 2
    home=Path.home().resolve(strict=True)
    root=home/"luna"
    if root.is_symlink() or not root.is_dir():
        print("LUNA_COSTE: CONFIG_NO_COMPROBADA");return 1
    try:
        try:key=read_luna_key(root/".env")
        except (OSError,ValueError,UnicodeError):
            print("LUNA_COSTE: CLAVE_NO_COMPROBADA");return 1
        try:report=classify(metadata(key))
        except (OSError,ValueError,UnicodeError,error.URLError,RecursionError,OverflowError,TypeError):
            print("LUNA_COSTE: METADATOS_NO_COMPROBADOS");return 1
        print("LUNA_COSTE: "+json.dumps(report,ensure_ascii=True,separators=(",",":")))
        return 0
    finally:
        # Never output the key, body, labels, IDs or request contents.
        pass
if __name__=="__main__":
    raise SystemExit(main())
