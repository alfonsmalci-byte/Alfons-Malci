"""HELD read-only process reference guard; no opaque file content/env read.
Only categorical failure, no command lines or private paths are returned.
Cooperative same-UID check, not a sandbox against malicious running code.
"""
import os,stat
from pathlib import Path
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
def start(p):
 raw=(p/'stat').read_bytes();require(len(raw)<=8192,'process stat bound')
 a=raw.rsplit(b')',1)[1].split();require(len(a)>19,'process stat invalid');return a[0],a[19]
def references(p,root,opaque):
 # Read bounded NUL tokens locally; compare only exact path tokens, never
 # decode, retain or return an unrelated argument (it could be sensitive).
 absolute={os.fsencode(str(root/n)) for n in opaque};relative={os.fsencode(n) for n in opaque}|{b'./'+os.fsencode(n) for n in opaque}
 cwd=Path(os.readlink(p/'cwd'));inside=cwd==root or root in cwd.parents
 touched=inside;buf=b'';total=0
 with (p/'cmdline').open('rb',buffering=0) as f:
  while True:
   data=f.read(4096)
   if not data:break
   total+=len(data);require(total<=128*1024,'process argv bound');fields=(buf+data).split(b'\0');buf=fields.pop()
   for token in fields:
    if token in absolute or (inside and token in relative):touched=True
 require(not buf,'process argv framing');return touched

def quiet(root,opaque,allowed=()):
 root=Path(root);require(root.resolve(strict=True)==root and root.parent.name=='home' and root.parent.parent.name.startswith('luna-runsv-bank-native-held.'),'synthetic process scope')
 opaque=set(opaque);require(all('/' not in n and n.endswith(('.py','.sh')) for n in opaque),'opaque names scope')
 allowed=set(allowed);require(all(type(p) is int and p>0 for p in allowed),'known process IDs')
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   first=p.stat()
   if first.st_uid!=os.getuid() or int(p.name) in allowed:continue
   a=start(p)
   if a[0]==b'Z':continue
   hit=references(p,root,opaque);b=start(p);last=p.stat()
   # State R/S/D can legitimately change during a single proc scan. It is
   # the start tick and proc inode/UID that identify the observed process.
   require(a[1]==b[1] and (first.st_dev,first.st_ino,first.st_uid)==(last.st_dev,last.st_ino,last.st_uid),'owner process changed during scan')
   require(not hit,'unadmitted process references Luna root or opaque source')
  except (FileNotFoundError,ProcessLookupError):continue
  except PermissionError:raise Held('owner process metadata unavailable') from None
 return True
