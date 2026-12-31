"""Host QA of the exact stage_package function. No PDF parser or owner data.
Run with baseline and patched pdf_parent_qa.py as arguments. The only test
substitution is the manifest pin, for a newly created synthetic 62-file tree.
"""
import hashlib,json,os,stat,sys,tempfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
class Held(ValueError):pass

def unique(pairs):
 r={}
 for k,v in pairs:
  if k in r:raise Held('duplicate response')
  r[k]=v
 return r

def exact_stage(path,expected):
 s=Path(path).read_text()
 stage=s[s.index('def stage_package('):s.index('\ndef reader(')]
 assert sha(stage.encode())==expected
 return stage

old=exact_stage(sys.argv[1],'2d5c1cee6a89fa1bd5335884c35bead29993709ce95986d25b264a0e2315aede')
new=exact_stage(sys.argv[2],'53f2771a98b1b052a61726bebbce0f16303ac4e5137f30929709d6c2be3eb3e2')
PIN='9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1'
with tempfile.TemporaryDirectory() as d:
 root=Path(d);package=root/'source';package.mkdir(mode=0o700)
 wanted={}
 for i in range(62):
  name=f'pypdf/sub{i%4}/f{i}.py';p=package/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  data=f'# fixture {i}\n'.encode();p.write_bytes(data);p.chmod(0o600);wanted[name]=sha(data)
 raw=json.dumps(wanted,sort_keys=True).encode();(package/'manifest.json').write_bytes(raw)
 funcs=[]
 for stage in (old,new):
  assert stage.count(PIN)==1
  ns=dict(globals());exec(compile(stage.replace(PIN,sha(raw)),'<synthetic pinned stage>','exec'),ns);funcs.append(ns['stage_package'])
 for name,fn in zip(('old','new'),funcs):
  dst=root/(name+'-valid');fn(package,dst)
  assert all((dst/k).read_bytes()==(package/k).read_bytes() for k in wanted)
 old,new=funcs
 (package/'unlisted').mkdir();(package/'unlisted'/'nested').mkdir()
 old(package,root/'old-unknown');print('BASELINE_ACCEPTS_UNLISTED_EMPTY_DIRS')
 def reject(dst):
  try:new(package,dst)
  except Held:assert not dst.exists()
  else:raise AssertionError('unexpected acceptance')
 reject(root/'new-unknown');print('CANDIDATE_REJECTS_BEFORE_STAGING')
 (package/'unlisted'/'nested').rmdir();(package/'unlisted').rmdir()
 for i,typ in enumerate(['extra_file','extra_symlink','missing_file','directory_for_file','unexpected_fifo','nested_empty']):
  p=package/'pypdf/sub0/f0.py';extra=package/'pypdf/sub0/extra'
  if typ=='extra_file':extra.write_bytes(b'fixture')
  elif typ=='extra_symlink':extra.symlink_to(p)
  elif typ=='missing_file':p.rename(root/'saved')
  elif typ=='directory_for_file':p.rename(root/'saved');p.mkdir()
  elif typ=='unexpected_fifo':os.mkfifo(extra)
  elif typ=='nested_empty':extra.mkdir()
  reject(root/f'bad{i}');print('PASS',typ)
  if typ=='missing_file':(root/'saved').rename(p)
  elif typ=='directory_for_file':p.rmdir();(root/'saved').rename(p)
  elif typ=='nested_empty':extra.rmdir()
  else:extra.unlink()
 new(package,root/'final');print('FINAL_VALID_PASS')
