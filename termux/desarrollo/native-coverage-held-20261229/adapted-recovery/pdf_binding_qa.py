"""HELD: bind the existing local PDF reader to a verified managed service.
No production signing, no ambient parser import, no physical runtime claim.
"""
import hashlib,json,types,sys
from pathlib import Path
import adaptive_lifecycle_seal_qa as g

MAP_PIN='85a10511768fbabe3511806c668463a962622ca935150e0057a3f2f46646883c'
PARENT_PIN='3ec61dd4e63748b21e5cd0eba31e0d8c7ec51207374d4f9a092e35b5a61588e0'
CHILD_PIN='521a4a9620da902fb061b8e4e9baa3caf7382c6985efbd5c5be483424dcc87d5'
PACKAGE_PIN='bda0b3ec1f1193cbfd697124a0d448893ab8aab0a4f6030ba6af80223e2759c3'
sha=lambda b:hashlib.sha256(b).hexdigest()
class ReaderHeld(ValueError):pass
# Only these two unchanged members have the existing adaptive catalog's
# exact terminal-LF alternative bytes in the current package. Changed
# product modules (including every loader/reader) remain byte-exact.
VARIANT_PINS={
 'inventario_luna.py':{'7bb336138c3bb3b1c412e9f4e6be67a9b314972d797d12b9f41c6d75b903ec20','db2b1fccfc07f21d45c11efd296da36a3103044520036350a0fec02315371456','fbbca012d221fb55756b46ee2f9b12d69599a374eef06b9fd8de7e27ae74621d'},
 'nube_luna.py':{'110f48a9d24af7b295ec576828e32cdec4f77c1000b3e3791eff0f8e7fb8ab9e','8363407191a8cf8d6633894a03924266829f3e51daf31221eba6e03b0a14de4f','b71651190ff169a950d7757c0ba9216f92f6cdd78ebbbb9839b0866e5b0ab2a1'}}
def verify_product_map(policy,expected):
    if len(expected)!=206 or set(policy.managed)!=set(expected):raise ReaderHeld('product authority scope')
    for n,h in policy.managed.items():
        if h==expected[n]:continue
        if h not in VARIANT_PINS.get(n,()):raise ReaderHeld('product authority mismatch')
        raw,_=policy.read_managed(policy.root,n)
        if not any(sha(raw.rstrip(b'\n')+b'\n'*k)==expected[n] for k in range(4)):
            raise ReaderHeld('product variant not equivalent')

def known(path,pin,limit):
    with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,limit)
    if sha(raw)!=pin:raise ReaderHeld('reader authority mismatch')
    return raw

def bind(policy,policy_path,policy_pin,authority,package,work,*,runtime_env=None):
    authority=Path(authority);work=Path(work);package=Path(package)
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):raise ReaderHeld('launcher flags')
    for p in (authority,work,package):
        if p.resolve(strict=True)!=p or p==policy.root or policy.root in p.parents:raise ReaderHeld('isolated scope')
    policy_path=Path(policy_path)
    if policy_path.resolve(strict=True)!=policy_path or policy.root not in policy_path.parents:raise ReaderHeld("policy scope")
    def admitted():
        receipt=json.loads(known(policy_path,policy_pin,g.MAX_MANIFEST),object_pairs_hook=g.unique_pairs)
        if receipt.get("package")!=PACKAGE_PIN or policy.pin!=policy_pin or receipt.get("managed_new")!=policy.managed:raise ReaderHeld("policy receipt mismatch")
        expected=json.loads(known(authority/'product-map.json',MAP_PIN,65536),object_pairs_hook=g.unique_pairs)
        verify_product_map(policy,expected)
        policy.ready()
        parent=known(authority/'pdf_parent_qa.py',PARENT_PIN,16384)
        entry=known(authority/'pdf_child_qa.py',CHILD_PIN,16384)
        return parent,entry
    parent,entry=admitted()
    # Execute only exact bytes already read via descriptor; never import from
    # mutable authority directory or an ambient pypdf installation.
    module=types.ModuleType('_pinned_pdf_parent')
    exec(compile(parent,'<pinned PDF parent>','exec'),module.__dict__)
    def extract(data):
        try:
            if admitted()!=(parent,entry):raise ReaderHeld('reader changed')
            doc=module.reader(data,package,entry.decode('utf-8'),work,runtime_env=runtime_env)
            if admitted()!=(parent,entry):raise ReaderHeld('reader changed')
            return doc['texto']
        except (ValueError,OSError,g.Held,RuntimeError):
            raise ReaderHeld('managed PDF extraction refused') from None
    return extract
