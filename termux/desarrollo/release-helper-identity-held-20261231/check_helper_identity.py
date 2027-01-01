"""Directed local QA: prove preloads cannot stand in for authenticated code."""
import importlib.util,sys,pathlib,tempfile,shutil,hashlib,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==4
mode,check,comp=sys.argv[1:];comp=Path(comp).resolve(strict=True)
assert mode in {'baseline','candidate'}
here=Path(__file__).parent.resolve()
helper=here/('baseline.py' if mode=='baseline' else 'managed_audit_launch_qa.py')
pin={'baseline':'d9e6d941d0ada2fd6511d8faaab9a1682c6bf340686f4691bcaaee4c64d79835','candidate':'3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'}[mode]
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(helper.read_bytes())==pin
spec=importlib.util.spec_from_file_location('launch',helper);launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
def deny(e,args):
 if e.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError(e)
sys.addaudithook(deny)
def held(f):
 try:f()
 except launch.Held:return
 raise AssertionError('not held')
with tempfile.TemporaryDirectory(prefix='luna-helper-identity-') as name:
 root=Path(name)
 names=list(launch.HELPERS)
 assert len(names)==2
 for n in names:
  dest=root/(n+'.py')
  raw=(comp/dest.name).read_bytes();assert sha(raw)==launch.HELPERS[n]
  dest.write_bytes(raw);dest.chmod(0o600)
 if check in ('same','different','none'):
  # Use actual helper bytes on disk; fake in-memory module supplies no actual functions.
  n=names[0];fake=types.ModuleType(n);fake.__file__=str(root/(n+'.py')) if check=='same' else str(root/'elsewhere.py')
  sys.modules[n]=None if check=='none' else fake
  if mode=='baseline':
   # First helper has no dependencies; second would fail on fake missing JOURNAL,
   # hence call with only the first exact helper to show the admission itself.
   assert check=='same';launch.HELPERS={n:launch.HELPERS[n]}
   assert launch.load_helpers(root)[0] is fake
   print('BASELINE_SAME_FILE_OBJECT_ACCEPTED')
  else:
   held(lambda:launch.load_helpers(root))
   assert names[1] not in sys.modules and sys.modules[n] is (None if check=='none' else fake)
   print('REJECT_UNOWNED_PRELOAD_'+check.upper())
 elif check=='reuse':
  a=launch.load_helpers(root);b=launch.load_helpers(root)
  assert all(x is y for x,y in zip(a,b)) and a[1].g is a[0]
  assert callable(a[0].directory) and callable(a[1].ManagedPolicy)
  print('ACTUAL_TWO_HELPERS_CLEAN_REUSE_IDENTITY_PASS')
 elif check in ('replace','remove','file'):
  a=launch.load_helpers(root)
  n=names[1]
  if check=='replace':
   fake=types.ModuleType(n);fake.__file__=str(root/(n+'.py'));sys.modules[n]=fake
  elif check=='remove':del sys.modules[n]
  else:(root/(n+'.py')).write_bytes((root/(n+'.py')).read_bytes()+b'\n')
  held(lambda:launch.load_helpers(root))
  print('REJECT_REUSE_'+check.upper())
 elif check=='badsecond':
  n=names[1];p=root/(n+'.py');p.write_bytes(p.read_bytes()+b'\n')
  held(lambda:launch.load_helpers(root))
  assert all(n not in sys.modules for n in names)
  print('SECOND_PIN_BAD_NO_FIRST_HELPER_INITIALIZED')
 elif check=='partial':
  n0,n1=names
  a=b'VALUE=87\n';b=b'raise RuntimeError("controlled initialization failure")\n'
  for n,data in [(n0,a),(n1,b)]:
   (root/(n+'.py')).write_bytes(data);launch.HELPERS[n]=sha(data)
  try:launch.load_helpers(root)
  except RuntimeError as e:assert str(e)=='controlled initialization failure'
  else:raise AssertionError('missing failure')
  assert all(n not in sys.modules for n in names) and launch._loaded_helpers is None
  held(lambda:launch.load_helpers(root))
  print('PARTIAL_INITIALIZATION_CLEANED_AND_FRESH_LAUNCH_REQUIRED')
 else:raise AssertionError(check)
