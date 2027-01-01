import os,sys,stat,tempfile,shlex,subprocess
from pathlib import Path
from unittest.mock import patch
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_wrapper_bank import *
with tempfile.TemporaryDirectory(prefix='luna-wrapper-bank-held.') as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna'
 for p in (home,prefix,root,prefix/'bin',prefix/'var/service'):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 python=prefix/'bin/python';python.symlink_to(sys.executable)
 with patch.dict(os.environ,{'HOME':str(home),'PREFIX':str(prefix)}):
  l=_inspect(home,prefix);d=prefix/'var/service'
  for name,(script,opts,role) in ROLE.items():
   s=d/name;s.mkdir(mode=0o700)
   # Two publicly known grammar patterns; other roles synthetic literals.
   if name=='luna-telegram':
    raw=('#!'+str(prefix/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/telegram_luna.py" 2>&1\n').encode()
    log=s/'log';log.mkdir(mode=0o700);(log/'run').write_bytes(legacy_log(l,name));(log/'run').chmod(0o700)
   else:raw=('#!'+str(prefix/'bin/sh')+'\nexec '+shlex.join([str(python),str(root/script),*opts])+' >/dev/null 2>&1\n').encode()
   (s/'run').write_bytes(raw);(s/'run').chmod(0o700)
  (d/'luna-automejora/down').write_bytes(b'');(d/'luna-automejora/down').chmod(0o600)
  authority={n:l.identities for n in ROLE}
  path=home/'.luna-release';path.mkdir(mode=0o700);launcher=path/'launcher.py';launcher.write_text('import sys\nprint("SYNTHETIC_LAUNCHER",sys.argv[2])\n');launcher.chmod(0o600);pin=sha(launcher.read_bytes())
  rows=inspect_bank(l,python,authority,pin);assert len(rows)==4 and rows[1].originally_disabled and sum(r.originally_disabled for r in rows)==1
  before={n:(d/n/'run').read_bytes() for n in ROLE}
  assert all(r.old_run_sha==sha(before[r.name]) and r.planned_run_sha==sha(render_run(l,r.name,pin)) for r in rows)
  for n in ROLE:assert subprocess.run(['/bin/sh','-n'],input=render_run(l,n,pin),capture_output=True).returncode==0
  # Real process through the shell wrapper, synthetic pinned launcher only.
  script=base/'candidate.sh';script.write_bytes(render_run(l,'luna-telegram',pin))
  env={'HOME':str(home),'PREFIX':str(prefix),'PATH':'/usr/bin:/bin'}
  def run():return subprocess.run(['/bin/sh',str(script)],env=env,capture_output=True,timeout=5)
  z=run();assert z.returncode==0 and z.stdout==b'SYNTHETIC_LAUNCHER telegram\n',z.stderr
  original=launcher.read_bytes()
  launcher.write_text('raise RuntimeError("unapproved launcher")')
  z=run();assert z.returncode==72 and not z.stdout
  launcher.write_bytes(original);bad=path/'alternate.py';launcher.rename(bad);launcher.symlink_to(bad)
  z=run();assert z.returncode!=0 and not z.stdout
  launcher.unlink();bad.rename(launcher);assert sha(launcher.read_bytes())==pin
  def held():
   try:inspect_bank(l,python,authority,pin)
   except (Held,OSError,UnicodeError,ValueError):pass
   else:raise AssertionError('unsafe bank accepted')
  u=d/'luna-unknown';u.mkdir();held();u.rmdir()
  c=d/'luna-keys/control';c.mkdir();(c/'u').write_text('not run');held();(c/'u').unlink();c.rmdir()
  f=d/'luna-actualizaciones/run';f.write_bytes(before['luna-actualizaciones']+b'echo unexpected\n');held();f.write_bytes(before['luna-actualizaciones'])
  log=d/'luna-telegram/log/run';oldlog=log.read_bytes();log.write_bytes(oldlog+b'echo unexpected\n');held();log.write_bytes(oldlog)
  wrong=dict(authority);wrong.pop('luna-keys')
  try:inspect_bank(l,python,wrong,pin)
  except Held:pass
  else:raise AssertionError('missing role authority')
  s=d/'luna-keys';m=d/'held-keys';s.rename(m);s.symlink_to(m,target_is_directory=True);held();s.unlink();m.rename(s)
  assert all((d/n/'run').read_bytes()==v for n,v in before.items())
  print('OWNER_WRAPPER_BANK_FOUR_EXACT_ROLES_SIX_NEGATIVES_PINNED_LAUNCHER_TWO_NEGATIVES',flush=True)
