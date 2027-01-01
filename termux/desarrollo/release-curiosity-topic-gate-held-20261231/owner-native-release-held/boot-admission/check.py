import os,sys,json,tempfile
from pathlib import Path
from unittest.mock import patch
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_boot_guard import variants,ORIGINAL_SHA
from boot_admission import inspect,Held
raw=(here/'boot-original.sh').read_bytes();old,prior,new=variants(raw)
with tempfile.TemporaryDirectory(prefix='luna-boot-admission.') as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna'
 for p in (home,prefix,root):p.mkdir(mode=0o700)
 with patch.dict(os.environ,{'HOME':str(home),'PREFIX':str(prefix)}):
  l=_inspect(home,prefix);assert inspect(l,raw).phase=='absent'
  boot=home/'.termux/boot';boot.mkdir(mode=0o700,parents=True)
  assert inspect(l,raw).phase=='absent'
  f=boot/'00-luna-telegram';f.write_bytes(old);f.chmod(0o700)
  assert inspect(l,raw).phase=='legacy'
  f.write_bytes(prior)
  try:inspect(l,raw)
  except (Held,ValueError):pass
  else:raise AssertionError('guarded without backup')
  backup=home/'.luna_boot_guard_qa';backup.mkdir(mode=0o700)
  b=backup/'original.sh';b.write_bytes(old);b.chmod(0o600)
  m=backup/'manifest.json';m.write_text(json.dumps({'sha256':ORIGINAL_SHA,'mode':0o700}));m.chmod(0o600)
  p=inspect(l,raw);assert p.phase=='guarded-v1' and p.backup
  f.write_bytes(new);assert inspect(l,raw).phase=='guarded-v2'
  # Unknown boot hook name is detected before ANY hook content open.
  unknown=boot/'other';unknown.write_text('# synthetic unknown');unknown.chmod(0o700)
  op=os.open;opened=[]
  def watch(path,*args,**kw):opened.append(os.fspath(path));return op(path,*args,**kw)
  with patch.object(os,'open',side_effect=watch):
   try:inspect(l,raw)
   except Held:pass
   else:raise AssertionError('unknown hook accepted')
  assert 'other' not in opened and '00-luna-telegram' not in opened
  unknown.unlink();before=f.read_bytes();assert before==new
  m.write_text('{"sha256":"bad","mode":448}')
  try:inspect(l,raw)
  except Held:pass
  else:raise AssertionError('bad backup accepted')
  assert f.read_bytes()==before
  print('BOOT_ADMISSION_ACTUAL_OLD_V1_V2_BACKUP_READONLY_PASS')
