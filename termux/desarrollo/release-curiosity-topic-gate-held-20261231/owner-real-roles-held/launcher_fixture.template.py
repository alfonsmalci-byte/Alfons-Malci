"""Actual Telegram role fixture, three read-only roles; no external transport."""
import hashlib,os,sys,time
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==3 and sys.argv[1]=='--role'
role=sys.argv[2];home=Path.home();prefix=Path(os.environ['PREFIX'])
assert home.parent.name.startswith('luna-runsv-bank-native-held.')
helpers=Path(__HELPERS__)
assert hashlib.sha256((helpers/'owner_steady_commit.py').read_bytes()).hexdigest()==__HELPER_SHA__
sys.path.insert(0,str(helpers))
from owner_runtime_layout import _inspect
import owner_steady_commit as s
layout=_inspect(home,prefix);release=home/'.luna-release';gate=layout.root/'admission';key=(release/'authority.key').read_bytes()
assert len(key)==32 and hashlib.sha256(key).hexdigest()==__KEYPIN__
runsv=helpers.parent/'runtime/bin/runsv';python=Path(sys.executable).resolve(strict=True);original=(helpers/'boot-original.sh').read_bytes()
with s.lease(layout,runsv,python,gate,original,key,__KEYPIN__,__RELEASEPIN__,role) as (policy,check):
 assert policy.ready() and check()
 print('OWNER_STEADY_ACTUAL_ROLE_LEASE '+role,flush=True)
 if role=='telegram':
  import owner_telegram_fixture as t
  t.run(policy,check,release)
 elif role in ('channel','keys'):
  import owner_channel_keys_fixture as k
  k.run(policy,check,release,role)
 elif role=='maintenance':
  import owner_maintenance_fixture as m
  m.run(policy,check,release)
 end=time.monotonic()+80;marker=release/('qa-'+role+'-release')
 while not marker.exists():
  if time.monotonic()>end:raise ValueError('fixture release timeout')
  time.sleep(.05)
 assert marker.read_bytes()==b'RELEASE\n' and check()
 print('OWNER_STEADY_ACTUAL_ROLE_REAP_READY '+role,flush=True)
