"""Real host/Bionic custody test; all opaque bytes in this fixture synthetic."""
import os,sys,stat,signal,subprocess,tempfile,fcntl,tarfile,json,hashlib
from pathlib import Path
here=Path(__file__).parent.resolve();host=len(sys.argv)==2 and sys.argv[1]=='--host'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
if host:
 assert sys.platform=='linux';ws=here.parent;helpers=ws/'p1-date-rollover-held/final-output';lab=here;oldpath=ws/'p1-cumulative-automation/exact43';extraspath=ws/'p1-cumulative-automation/luna-termux-official/composed/public-extra';env0=dict(os.environ)
else:
 assert sys.platform=='android' and os.getuid()>=10000;helpers=here;lab=here.parent;oldpath=lab/'exact43';extraspath=lab/'composed/public-extra';env0=dict(os.environ)
 assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
sys.path[:0]=[str(here),str(helpers)]
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_stage_qa as a
import adaptive_actual_descriptor_qa as d
import owner_joint_transaction as j
old,new,_,_=a.maps_and_delta((helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes());assert len(old)==112 and len(new)==206 and j.sha(g.json_bytes(new))==j.wx.SOURCE

def put(p,b):p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=lab) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';release=home/'.luna-release'
 for p in (home,prefix,root,release):p.mkdir(mode=0o700)
 key=os.urandom(32);put(release/'authority.key',key);put(root/'.luna_synthetic_fixture_ONLY',b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n')
 for n in j.ALL_LOCKS:put(root/n,b'')
 known={};opaque={};opaque_content={}
 for n,h in old.items():
  b=(oldpath/n).read_bytes();assert j.sha(b)==h
  if n in d.VARIANTS:b+=b'\n';assert j.sha(b) in d.VARIANTS[n]
  put(root/n,b);put(root/g.SEALS[0]/n,b);known[n]=j.sha(b)
 for n in ('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh'):
  b=(extraspath/n).read_bytes();assert j.sha(b) in d.EXTRAS[n];put(root/n,b);put(root/g.SEALS[0]/n,b);known[n]=j.sha(b)
 for idx,n in enumerate([f'opaque_extra_{i}.py' for i in range(7)]+['opaque_legacy.sh']):
  b=f'# synthetic private-looking canary {idx}\nraise RuntimeError("never execute")\n'.encode() if n.endswith('.py') else b'#!/bin/sh\nexit 99\n'
  put(root/n,b);put(root/g.SEALS[0]/n,b);opaque[n]=j.sha(b);opaque_content[root/n]=b;opaque_content[root/g.SEALS[0]/n]=b
 nested={}
 for i in range(73):
  n=f'legacy_archive/part_{i%4}/opaque_nested_{i}.txt';b=f'SYNTHETIC_OPAQUE_CONTENT_{i:03d}'.encode();put(root/g.SEALS[0]/n,b);nested[n]=j.sha(b);opaque_content[root/g.SEALS[0]/n]=b
 full={**known,**opaque,**nested};assert len(full)==196 and len(known)==115
 put(root/g.SEALS[0]/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'QA_OPAQUE_196','files':full}))
 prior={};prior_all={}
 if host:
  for n in old:
   b=(oldpath/n).read_bytes();put(root/g.SEALS[1]/n,b);prior[n]=j.sha(b)
 else:
  z=lab/'old42.tgz';assert j.sha(z.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
  with tarfile.open(z) as ar:
   for e in ar.getmembers():
    assert e.isfile() and '/' not in e.name;b=ar.extractfile(e).read();put(root/g.SEALS[1]/e.name,b);prior[e.name]=j.sha(b)
  assert len(prior)==109
 for i in range(9):
  n=f'legacy_archive/opaque_previous_{i}.md';b=f'SYNTHETIC_PREVIOUS_{i}'.encode();put(root/g.SEALS[1]/n,b);prior_all[n]=j.sha(b);opaque_content[root/g.SEALS[1]/n]=b
 put(root/g.SEALS[1]/'manifest.json',g.json_bytes({'version':'8.0.43' if host else '8.0.42','creado':'QA_OPAQUE_PREVIOUS','files':{**prior,**prior_all}}))
 gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 env=env0 if host else {'PATH':str(lab/'runtime/bin')+':/data/data/com.termux/files/usr/bin:/system/bin','LD_LIBRARY_PATH':str(lab/'runtime/lib')+':/data/data/com.termux/files/usr/lib','LANG':'C.UTF-8'}
 env={**env,'HOME':str(home),'PREFIX':str(prefix)}
 collision=next(iter(sorted(set(new)-set(old))));cfg=j.canon({'old':old,'new':new,'known':known,'prev':prior,'collision':collision});python=Path(sys.executable).resolve(strict=True)
 original_inodes={n:(root/n).stat().st_ino for n in g.SEALS};opaque_inodes={p:p.stat().st_ino for p in opaque_content};v=release/'opaque-vault-held'
 def run(mode,expected=0):
  r=subprocess.run([str(python),'-I','-S','-B',str(here/'native_opaque_child.py'),str(helpers),str(home),str(prefix),str(gate),str(fd),mode],input=cfg,env=env,capture_output=True,timeout=140,pass_fds=(fd,))
  assert r.returncode==expected,(mode,r.returncode,r.stdout[-2000:],r.stderr[-4000:]);assert b'OPAQUE_OPEN_FORBIDDEN' not in r.stderr
  return r.stdout.decode()
 def negative(mode,want):
  out=run(mode);assert 'OPAQUE_NEGATIVE_HELD' in out and want in out,out
 # New source transaction only: the separate custody and stage gate is
 # already tested independently. The following fixture has identical shape.
 out=run('prepare');assert 'OPAQUE_CUSTODY_PREPARED' in out and '"top_opaque": 8' in out
 out=run('stage');assert 'OPAQUE_KNOWN_STAGE_ACTUAL_206_TWO_LF_PRESERVED_THREE_KNOWN_EXTRAS_OMITTED_PASS' in out
 old_inodes={n:(root/n).stat().st_ino for n in known};old_bytes={n:(root/n).read_bytes() for n in known};old_manifests={n:(root/n/'manifest.json').read_bytes() for n in g.SEALS}
 out=run('source-prepare');assert 'OPAQUE_SOURCE_PREPARED' in out
 tx=release/'opaque-source-held';mark=root/'.luna_opaque_source_HELD_QA.json';good=mark.read_bytes();mark.write_bytes(b'{}');negative('source-negative','admission marker');mark.write_bytes(good)
 run('source-crash',-signal.SIGKILL)
 out=run('source-classify');assert 'OPAQUE_SOURCE_STATES 1 ' in out and '".luna_last_good": "vault"' in out and '".luna_last_good.previous": "vault"' in out and out.strip().endswith('stage'),out
 assert gate.read_bytes()==b'CLOSED\n' and all((v/n).stat().st_ino==i for n,i in original_inodes.items())
 print('OPAQUE_SOURCE_NATIVE_REAL_SIGKILL_FIRST_KNOWN_EXCHANGE_MIXED_CLASSIFIED_PASS',flush=True)
 out=run('source-rollback');assert 'OPAQUE_SOURCE_STATES 0 ' in out and out.strip().endswith('stage')
 assert all((root/n).stat().st_ino==i and (root/n).read_bytes()==old_bytes[n] for n,i in old_inodes.items())
 assert all((root/n).stat().st_ino==i and (root/n/'manifest.json').read_bytes()==old_manifests[n] for n,i in original_inodes.items())
 assert all(p.stat().st_ino==opaque_inodes[p] and p.read_bytes()==b for p,b in opaque_content.items())
 print('OPAQUE_SOURCE_NATIVE_MIXED_ROLLBACK_OLD_INODES_AND_UNKNOWN_BYTES_PASS',flush=True)
 out=run('source-apply');assert out.strip().endswith('live') and ' 0 {' in out,out
 stage=json.loads((release/'known-stage.json').read_bytes());expected=stage['managed_new'];assert len(expected)==206
 assert all(j.sha((root/n).read_bytes())==h for n,h in expected.items()) and all(j.sha((root/n).read_bytes())==h for n,h in stage['preserved_known'].items())
 assert len([p for p in root.iterdir() if p.suffix in ('.py','.sh')])==217
 assert all((v/n).stat().st_ino==i for n,i in original_inodes.items()) and not (root/g.SEALS[1]).exists()
 assert g.tree_snapshot(root/g.SEALS[0],want_version='8.0.44',expected_hashes=expected)['files'].keys()==set(expected)|{'manifest.json'}
 assert all((root/n).stat().st_ino==opaque_inodes[root/n] and (root/n).read_bytes()==opaque_content[root/n] for n in opaque)
 print('OPAQUE_SOURCE_NATIVE_FULL_KNOWN_206_PLUS_11_PRESERVED_NEW_SEAL_PASS',flush=True)
 out=run('source-inert');assert 'OPAQUE_SOURCE_NATIVE_ACTUAL_MANAGED_IMPORT_CALC87_20_UNKNOWN_BLOCKED_PASS' in out;print(out.strip(),flush=True)
 out=run('source-rollback');assert 'OPAQUE_SOURCE_STATES 0 ' in out and out.strip().endswith('stage')
 assert all((root/n).stat().st_ino==i and (root/n).read_bytes()==old_bytes[n] for n,i in old_inodes.items())
 assert all((root/n).stat().st_ino==i and (root/n/'manifest.json').read_bytes()==old_manifests[n] for n,i in original_inodes.items())
 assert all(p.stat().st_ino==opaque_inodes[p] and p.read_bytes()==b for p,b in opaque_content.items()) and gate.read_bytes()==b'CLOSED\n'
 assert set(p.name for p in root.iterdir() if p.suffix in ('.py','.sh'))==set(full)-set(nested)
 print('OPAQUE_SOURCE_NATIVE_FULL_ROLLBACK_ALL_ORIGINAL_INODES_NO_OPAQUE_OPENS_PASS',flush=True)
 # No key or owner data; the altered canary is part of synthetic negative.
 p=root/'opaque_extra_0.py';st=p.stat();b=p.read_bytes();p.write_bytes(b[::-1]);os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns));negative('source-negative','opaque metadata changed')
 print('OPAQUE_SOURCE_NATIVE_OPAQUE_METADATA_TAMPER_REFUSED_PASS',flush=True)
 os.close(fd)
