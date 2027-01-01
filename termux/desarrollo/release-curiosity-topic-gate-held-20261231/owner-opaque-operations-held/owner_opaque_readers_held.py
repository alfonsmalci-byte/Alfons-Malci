"""Existing pinned PDF/OCR engines bound to the exact opaque steady lease.
No synthetic legacy policy receipt, ambient parser or unreviewed content read.
"""
from pathlib import Path
import json,sys,types
import adaptive_lifecycle_seal_qa as g
import pdf_binding_qa as pdf
import ocr_binding_qa as ocr
from owner_opaque_steady_held import Policy,Held

def require(ok,s):
 if not ok:raise Held(s)

def scopes(policy,*paths):
 require(type(policy) is Policy and policy.ready(),'opaque reader lease')
 require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated reader flags')
 for p in paths:
  require(p.resolve(strict=True)==p and p!=policy.root and policy.root not in p.parents,'reader outside live root')

def common(policy,authority,pin):
 require(policy.pin==pin and policy.ready(),'opaque reader authority')
 expected=json.loads(pdf.known(authority/'product-map.json',pdf.MAP_PIN,65536),object_pairs_hook=g.unique_pairs)
 pdf.verify_product_map(policy,expected)
 require(policy.ready(),'opaque reader authority changed')

def bind_pdf(policy,authority,package,work,*,runtime_env=None,qa_diagnostic=None):
 authority,package,work=map(Path,(authority,package,work));scopes(policy,authority,package,work)
 pin=policy.pin
 def admission():
  common(policy,authority,pin)
  return pdf.known(authority/'pdf_parent_qa.py',pdf.PARENT_PIN,16384),pdf.known(authority/'pdf_child_qa.py',pdf.CHILD_PIN,16384)
 parent,entry=admission()
 module=types.ModuleType('_pinned_opaque_pdf_parent');exec(compile(parent,'<pinned PDF parent>','exec'),module.__dict__)
 def extract(data):
  try:
   require(admission()==(parent,entry),'reader changed')
   doc=module.reader(data,package,entry.decode('utf-8'),work,runtime_env=runtime_env)
   require(admission()==(parent,entry),'reader changed');return doc['texto']
  except (ValueError,OSError,g.Held,RuntimeError) as exc:
   if qa_diagnostic is not None:qa_diagnostic('PDF',exc)
   raise pdf.ReaderHeld('managed PDF extraction refused') from None
 return extract

def bind_ocr(policy,authority,models,work,native_lib):
 authority,models,work,native_lib=map(Path,(authority,models,work,native_lib));scopes(policy,authority,models,work,native_lib)
 pin=policy.pin;binary=native_lib.parent/'bin/tesseract'
 def admission():
  common(policy,authority,pin)
  parent=pdf.known(authority/'ocr_runtime_qa.py',ocr.PARENT_PIN,16384)
  child=pdf.known(authority/'ocr_exec_qa.py',ocr.CHILD_PIN,16384)
  pdf.known(binary,ocr.BINARY_PIN,4*1024*1024)
  pdf.known(authority/'model-pins.json',ocr.MODELS_PIN,8192)
  return parent,child
 parent,child=admission();module=types.ModuleType('_pinned_opaque_ocr_parent');exec(compile(parent,'<pinned OCR parent>','exec'),module.__dict__)
 def check():require(admission()==(parent,child),'OCR reader changed')
 return module.Runtime(binary,ocr.BINARY_PIN,models,authority/'model-pins.json',authority/'ocr_exec_qa.py',work,native_lib=native_lib,admission=check)
