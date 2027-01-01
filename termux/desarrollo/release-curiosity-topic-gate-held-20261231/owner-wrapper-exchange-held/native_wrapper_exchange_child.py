"""Fresh destructive-crash/normal-recovery test child, synthetic fixture only."""
import os,signal,sys
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_wrapper_exchange import transition
assert sys.platform=='android' and len(sys.argv)==9
home,prefix,runsv,python,gate=map(Path,sys.argv[1:6]);fd=int(sys.argv[6]);release_pin,descriptor_pin=sys.argv[7:9]
assert home.parent.name.startswith('luna-runsv-bank-native-held.') and home.name=='home'
key=sys.stdin.buffer.read(33);assert len(key)==32
import hashlib
keypin=hashlib.sha256(key).hexdigest();layout=_inspect(home,prefix);original=(here/'boot-original.sh').read_bytes()
mode=os.environ.get('LUNA_QA_WRAPPER_TARGET')
if mode=='crash-first':
 def after(n):os.kill(os.getpid(),signal.SIGKILL)
 transition(layout,runsv,python,gate,fd,original,key,keypin,release_pin,descriptor_pin,'new',after)
 raise AssertionError('crash not reached')
elif mode in ('old','new'):
 r=transition(layout,runsv,python,gate,fd,original,key,keypin,release_pin,descriptor_pin,mode)
 print('NATIVE_WRAPPER_CHILD_TRANSITION_'+mode.upper(),len(r),flush=True)
else:raise AssertionError('test target not recognized')
