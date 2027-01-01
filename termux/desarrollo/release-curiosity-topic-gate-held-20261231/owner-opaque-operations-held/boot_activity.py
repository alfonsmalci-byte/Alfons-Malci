"""Read-only admission of completion for the known direct Termux:Boot hook.

Official BootReceiver enumerates boot files and BootJobService later passes
the absolute script path to TermuxService. The exact known hook is a shell
script; after exchange a previously opened old inode can still run. Inspect
only known process metadata (no environment, credentials, signals or logs).
Not proof against arbitrary manual same-UID commands or an unknown hook.
"""
from pathlib import Path
import os,stat,time
from boot_admission import inspect
from owner_runsv_proof_held import closed_gate,command,start
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def relevant(layout,shell,sv,old_inode=None):
 hook=layout.home/'.termux/boot/00-luna-telegram';role=layout.prefix/'var/service/luna-telegram'
 shell=Path(shell).resolve(strict=True);sv=Path(sv).resolve(strict=True)
 active=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   name=(p/'comm').read_text().rstrip('\n');pid=int(p.name)
   # Direct exec of the exact shebang script has its basename as comm.
   if name==hook.name[:15]:
    a=start(pid);require(os.path.samefile(p/'exe',shell),'boot executable differs')
    args=command(pid);require(str(hook) in args and start(pid)==a,'boot identity not verified')
    active.append(pid);continue
   # Known sv may be tail-exec'ed by a shell. Only examine args for this
   # exact service-control executable, never unrelated commands.
   if name==sv.name[:15] and os.path.samefile(p/'exe',sv):
    a=start(pid);args=command(pid)
    if any(v in (role.name,str(role)) for v in args[1:]) and any(v in ('u','up','once','start','restart','force-restart','try-restart') for v in args[1:]):
     require(start(pid)==a,'service-control identity changed');active.append(pid)
    continue
   # A manually invoked exact shell may still have the displaced inode
   # open. Inspect fd metadata only; never read its shell argv or stdin.
   if old_inode is not None and name in (shell.name[:15],'sh','bash','dash') and os.path.samefile(p/'exe',shell):
    a=start(pid)
    for fd in (p/'fd').iterdir():
     try:s=fd.stat()
     except (FileNotFoundError,ProcessLookupError):continue
     if (s.st_dev,s.st_ino)==old_inode:
      require(start(pid)==a,'old boot descriptor changed');active.append(pid);break
  except (FileNotFoundError,ProcessLookupError):continue
 return tuple(sorted(set(active)))
def assert_quiet(layout,original,shell,sv,gate,fd,*,old_inode=None):
 closed_gate(layout,gate,fd);b=inspect(layout,original)
 require(b.phase in ('absent','guarded-v2'),'boot guard not committed')
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 require(not relevant(layout,shell,sv,old_inode),'old boot or enable command still executing')
 time.sleep(.25)
 require(not relevant(layout,shell,sv,old_inode),'boot command appeared')
 require(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot and inspect(layout,original)==b,'boot scope changed')
 closed_gate(layout,gate,fd)
 return True
