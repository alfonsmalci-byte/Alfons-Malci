import hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile
from pdf_fixture_qa import make_pdf,content
base=pathlib.Path(__file__).resolve().parent
raw=(base/'exact/manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='9a320f001f7c4220bdd8d73a1a5aac5075dfaf39051a3fd3582ba9e0a32ab9c1'
manifest=json.loads(raw);assert len(manifest)==62
assert all(hashlib.sha256((base/'exact'/n).read_bytes()).hexdigest()==v for n,v in manifest.items())
old_ns={};new_ns={}
exec(compile((base/'pdf_parent_qa.py').read_text(),'<baseline parent>','exec'),old_ns)
exec(compile((base/'parent-candidate.py').read_text(),'<candidate parent>','exec'),new_ns)
old=(base/'pdf_child_qa.py').read_text();new=(base/'child-candidate.py').read_text();pdf=make_pdf([content(b'PRICE 87 EUR')],False)
with tempfile.TemporaryDirectory(prefix='pdf-closure-actual-',dir=base) as d:
 root=pathlib.Path(d);source=root/'package';shutil.copytree(base/'exact',source);assert source.stat().st_mode&0o777==0o700
 # Real authenticated package, no manifest pin substitution.
 doc=new_ns['reader'](pdf,source,new,root);assert doc['texto']=='PRICE 87 EUR' and doc['paginas']==1 and not doc['parcial'];print('REAL_PINNED_PACKAGE_PARENT_AND_CHILD_ACCEPT',doc['rss_kib'])
 def direct(entry):
  p=subprocess.run([sys.executable,'-I','-S','-B','-c',entry,str(source)],input=pdf,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=root,env={'HOME':str(root),'TMPDIR':str(root),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},timeout=8)
  assert p.returncode==0 and not p.stderr,(p.returncode,len(p.stderr));return json.loads(p.stdout)
 extra=source/'pypdf/extra-dir';extra.mkdir(mode=0o700);(extra/'nested-empty').mkdir(mode=0o700)
 assert direct(old)['texto']=='PRICE 87 EUR';print('REAL_BASELINE_CHILD_ACCEPTS_EXTRA_DIRECTORY')
 rejected=direct(new);assert rejected['stage']=='source' and rejected['reason']=='package closure';print('REAL_CANDIDATE_CHILD_REFUSES_EXTRA_DIRECTORY')
 try:new_ns['stage_package'](source,root/'held')
 except new_ns['Held']:assert not (root/'held').exists();print('REAL_CANDIDATE_PARENT_REFUSES_BEFORE_STAGING')
 else:raise AssertionError('parent accepts')
 (extra/'nested-empty').rmdir();extra.rmdir()
 # Child source pin and parent entry pin must not be bypassed.
 try:new_ns['reader'](pdf,source,old,root)
 except new_ns['Held'] as e:assert str(e)=='entry identity';print('NEW_PARENT_REJECTS_OLD_CHILD_PIN')
 else:raise AssertionError('old child admitted')
 doc=new_ns['reader'](pdf,source,new,root);assert doc['texto']=='PRICE 87 EUR';print('REAL_PACKAGE_FINAL_RECOVERED')
