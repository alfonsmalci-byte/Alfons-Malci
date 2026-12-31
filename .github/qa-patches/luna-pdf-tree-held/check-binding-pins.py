import hashlib,pathlib,tempfile,sys,shutil
base=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(base))
import adaptive_lifecycle_seal_qa as g
old={};new={}
exec(compile((base/'pdf_binding_qa.py').read_text(),'<baseline binding>','exec'),old)
exec(compile((base/'binding-candidate.py').read_text(),'<candidate binding>','exec'),new)
assert new['MAP_PIN']==old['MAP_PIN'] and new['PACKAGE_PIN']==old['PACKAGE_PIN']
with tempfile.TemporaryDirectory(prefix='pdf-bind-pins-',dir=base) as d:
 root=pathlib.Path(d)
 for name,src,pin in [('pdf_parent_qa.py','parent-candidate.py','PARENT_PIN'),('pdf_child_qa.py','child-candidate.py','CHILD_PIN')]:
  p=root/name;shutil.copyfile(base/src,p);p.chmod(0o600)
  assert new['known'](p,new[pin],16384)==(base/src).read_bytes()
  try:old['known'](p,old[pin],16384)
  except old['ReaderHeld']:pass
  else:raise AssertionError('old pin accepts new bytes')
  p.write_bytes(p.read_bytes()+b'\n')
  try:new['known'](p,new[pin],16384)
  except new['ReaderHeld']:pass
  else:raise AssertionError('modified bytes admitted')
  print('REAL_DESCRIPTOR_PIN_PASS',name)
print('PIN_BINDING_MAP_AND_PACKAGE_UNCHANGED')
