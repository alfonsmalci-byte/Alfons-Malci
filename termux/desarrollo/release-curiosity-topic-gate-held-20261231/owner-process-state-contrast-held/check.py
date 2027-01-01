"""Actual same-PID S->R transition while scanning /proc; no owner data."""
import os,sys,subprocess,tempfile,time,importlib.util
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
def module(n):
 s=importlib.util.spec_from_file_location(n,here/(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run(mod,expected):
 with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.') as name:
  base=Path(name);root=base/'home'/'luna';root.mkdir(parents=True)
  code='import sys;print("READY",flush=True);sys.stdin.buffer.read(1);x=0\nwhile True:x+=1'
  proc=subprocess.Popen([sys.executable,'-I','-S','-B','-c',code],stdin=subprocess.PIPE,stdout=subprocess.PIPE,cwd=base)
  assert proc.stdout.readline()==b'READY\n'
  p=Path('/proc')/str(proc.pid);actual=mod.start
  end=time.monotonic()+3
  while actual(p)[0]!=b'S':assert time.monotonic()<end;time.sleep(.005)
  allowed=[]
  for x in Path('/proc').iterdir():
   if x.name.isdecimal() and x!=p:
    try:
     if x.stat().st_uid==os.getuid():allowed.append(int(x.name))
    except OSError:pass
  seen=[]
  def sync(path):
   x=actual(path)
   if path==p:
    seen.append(x)
    if len(seen)==1:
     assert x[0]==b'S'
     proc.stdin.write(b'X');proc.stdin.flush()
     end=time.monotonic()+3
     while actual(p)[0]!=b'R':assert time.monotonic()<end
   return x
  mod.start=sync
  try:
   try:ok=mod.quiet(root,['opaque_extra.py'],allowed)
   except mod.Held as e:ok=False;assert str(e)=='owner process changed during scan'
   assert ok==expected and len(seen)==2 and seen[0][0]==b'S' and seen[1][0]==b'R' and seen[0][1]==seen[1][1],seen
  finally:proc.kill();proc.wait(timeout=3);proc.stdin.close();proc.stdout.close();mod.start=actual
 print('ACTUAL_S_TO_R_SAME_STARTTIME',mod.__name__,'PASS' if expected else 'FALSE_HOLD_REPRODUCED')
run(module('baseline'),False);run(module('candidate'),True)
# Existing real rogue process still refused with candidate (same UID, opaque cwd).
m=module('candidate')
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.') as name:
 root=Path(name)/'home'/'luna';root.mkdir(parents=True)
 p=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(20)',str(root/'opaque_extra.py')],cwd=root)
 try:
  time.sleep(.1)
  try:m.quiet(root,['opaque_extra.py'])
  except m.Held as e:assert str(e)=='unadmitted process references Luna root or opaque source'
  else:raise AssertionError('rogue accepted')
 finally:p.kill();p.wait(timeout=3)
 print('ACTUAL_ROGUE_SAME_UID_OPAQUE_CWD_STILL_REFUSED')
