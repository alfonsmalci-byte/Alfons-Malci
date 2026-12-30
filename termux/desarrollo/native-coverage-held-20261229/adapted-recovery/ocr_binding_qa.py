"""HELD laboratory OCR authority; exact signed stage only, never production signer."""
import json,types,sys,hashlib
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
from pdf_binding_qa import known,MAP_PIN,PACKAGE_PIN,verify_product_map
PARENT_PIN='247d807066d8c9478d7bd7e9fc6e897ee8624296391f609654545a90abe5356d'
CHILD_PIN='4c462b3d7b9f6a28f8d95a89dab18512cf206a3c6ca20089e2dad637467278be'
BINARY_PIN='034a2966553d8cac443c2b417b22dcc70f26103a9f264535c6477aeac37adb32'
MODELS_PIN='a9eab791c90f9305739ebda20985e995305c4869616dc9c2621d2768d2fa8380'

def bind_ocr(policy,policy_path,policy_pin,authority,models,work,native_lib):
    policy_path,authority,models,work,native_lib=map(Path,(policy_path,authority,models,work,native_lib))
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):raise ValueError('OCR flags')
    for p in (authority,models,work,native_lib):
        if p.resolve(strict=True)!=p or p==policy.root or policy.root in p.parents:raise ValueError('OCR isolated scope')
    if policy_path.resolve(strict=True)!=policy_path or policy.root not in policy_path.parents:raise ValueError('OCR policy scope')
    binary=native_lib.parent/'bin/tesseract'
    def admitted():
        receipt=json.loads(known(policy_path,policy_pin,g.MAX_MANIFEST),object_pairs_hook=g.unique_pairs)
        if receipt.get('package')!=PACKAGE_PIN or policy.pin!=policy_pin or receipt.get('managed_new')!=policy.managed:raise ValueError('OCR policy authority')
        expected=json.loads(known(authority/'product-map.json',MAP_PIN,65536),object_pairs_hook=g.unique_pairs)
        verify_product_map(policy,expected);policy.ready()
        parent=known(authority/'ocr_runtime_qa.py',PARENT_PIN,16384)
        child=known(authority/'ocr_exec_qa.py',CHILD_PIN,16384)
        known(binary,BINARY_PIN,4*1024*1024);known(authority/'model-pins.json',MODELS_PIN,8192)
        return parent,child
    parent,child=admitted()
    module=types.ModuleType('_pinned_ocr_parent');exec(compile(parent,'<pinned OCR parent>','exec'),module.__dict__)
    def check():
        if admitted()!=(parent,child):raise ValueError('OCR reader changed')
    return module.Runtime(binary,BINARY_PIN,models,authority/'model-pins.json',authority/'ocr_exec_qa.py',work,native_lib=native_lib,admission=check)
