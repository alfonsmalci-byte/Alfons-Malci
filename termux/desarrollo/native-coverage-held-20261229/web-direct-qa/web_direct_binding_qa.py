"""HELD laboratory direct web authority; no fixture selection, no fallback."""
import hashlib,json,types,sys
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
from pdf_binding_qa import known,MAP_PIN,PACKAGE_PIN,verify_product_map
PARENT_PIN='ad8c88dffc822262c19bc90d7ab80765a254a31a22a5a8dd663d062e14c0e690'
CHILD_PIN='9faefaefbe21b6cffb061786883808dc12302a52b0cf35492d3448796350397a'

def bind_web(policy,policy_path,policy_pin,authority,work,web_error,*,runtime_env=None):
    policy_path=Path(policy_path);authority=Path(authority);work=Path(work)
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):raise ValueError('launcher flags')
    if hasattr(sys,'getandroidapilevel') and runtime_env is None:raise ValueError('native authority pending')
    for p in (authority,work):
        if p.resolve(strict=True)!=p or p==policy.root or policy.root in p.parents:raise ValueError('isolated scope')
    if policy_path.resolve(strict=True)!=policy_path or policy.root not in policy_path.parents:raise ValueError('policy scope')
    def admitted():
        receipt=json.loads(known(policy_path,policy_pin,g.MAX_MANIFEST),object_pairs_hook=g.unique_pairs)
        expected=json.loads(known(authority/'product-map.json',MAP_PIN,65536),object_pairs_hook=g.unique_pairs)
        if receipt.get('package')!=PACKAGE_PIN or policy.pin!=policy_pin or receipt.get('managed_new')!=policy.managed:raise ValueError('policy authority')
        verify_product_map(policy,expected)
        policy.ready()
        parent=known(authority/'web_direct_parent_qa.py',PARENT_PIN,16384)
        child=known(authority/'web_direct_child_qa.py',CHILD_PIN,16384)
        ca=known(authority/'trusted-ca.pem','e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12',256*1024)
        if runtime_env is not None:
            runtime_ca=Path(runtime_env['PREFIX'])/'etc/tls/cert.pem'
            if runtime_ca.resolve(strict=True)!=runtime_ca or known(runtime_ca,'e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12',256*1024)!=ca:raise ValueError('native CA authority')
        return parent,child,ca
    parent,child,ca=admitted()
    mod=types.ModuleType('_pinned_web_parent')
    exec(compile(parent,'<pinned public reader parent>','exec'),mod.__dict__)
    def read(url,theme):
        try:
            if admitted()!=(parent,child,ca):raise ValueError('reader changed')
            with mod.stage_sources(lambda n:policy.read_managed(policy.root,n)[0],work,ca) as (stage,pin):
                text=mod.presentation(mod.bounded(stage,pin,child.decode('utf-8'),{'url':url,'tema':theme},8,runtime_env=runtime_env))
            if admitted()!=(parent,child,ca):raise ValueError('reader changed')
            return text
        except (ValueError,OSError,g.Held,RuntimeError):
            raise web_error('Lectura pública no completada dentro del margen o no comprobada.') from None
    return read
