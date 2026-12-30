"""HELD: bind the existing local PDF reader to a verified managed service.
No production signing, no ambient parser import, no physical runtime claim.
"""
import hashlib,json,types,sys
from pathlib import Path
import adaptive_lifecycle_seal_qa as g

MAP_PIN='9ccca4428622219baaf9e21731516478a1e083dfca4806dfb785f3a0b541e0d7'
PARENT_PIN='3ec61dd4e63748b21e5cd0eba31e0d8c7ec51207374d4f9a092e35b5a61588e0'
CHILD_PIN='521a4a9620da902fb061b8e4e9baa3caf7382c6985efbd5c5be483424dcc87d5'
PACKAGE_PIN='7aeed05622583093831b3e52004132b99c4141db1ad63810add83f2aed5f8146'
sha=lambda b:hashlib.sha256(b).hexdigest()
class ReaderHeld(ValueError):pass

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
        if len(expected)!=206 or policy.managed!=expected:raise ReaderHeld('product authority mismatch')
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
