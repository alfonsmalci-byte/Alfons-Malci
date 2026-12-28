#!/usr/bin/env python3
# QA-only: synthetic host fixture replay. Inputs are exact public repo bytes only.
# Never run on Termux/owner or as production installer; no network or private files.
import ast,base64,io,tarfile,hashlib,json,pathlib,tempfile,os,fcntl,shutil,contextlib
from pathlib import Path
import sys
if len(sys.argv)!=3:raise SystemExit("USO: replay.py INPUT_PUBLICO DIR_SINTETICO_NUEVO")
if os.environ.get("PREFIX","").startswith("/data/data/com.termux"):raise SystemExit("SOLO_HOST_QA")
inputs=Path(sys.argv[1]).absolute()
lab=Path(sys.argv[2]).absolute()
assert lab.parent.is_dir() and not lab.exists()
lab.mkdir(mode=0o700)
def pinned(path,name,sha):
    assert path.is_file() and not path.is_symlink()
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==sha,(name,"PIN")
    return raw
for name,sha in (("probe.py","eddb7cea599b7f4d6d689b6fe89eb30f26ed17dc5940bd5f5b62e729aa9c4612"),("adaptive_stage.py","6a0e9bfce664d65dddcb9cd393efc505e0a3aa5ec462dff3efab5e0609aa5d1f")):
    (lab/name).write_bytes(pinned(inputs/name,name,sha))
(lab/'42.b64').write_bytes((inputs/'42.b64').read_bytes())
ns={'__name__':'diag'};exec(compile((lab/'probe.py').read_bytes(),'probe','exec'),ns)
expected={**ns['PRODUCT'],**ns['FIXTURE']};assert ns['digest'](expected)=='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
b=base64.b64decode((lab/'42.b64').read_bytes(),validate=True)
assert hashlib.sha256(b).hexdigest()=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as f:
    files={x.name:f.extractfile(x).read() for x in f.getmembers() if x.isfile()}
assert len(files)==109
installer=pinned(inputs/'43-installer.py','43-installer.py','fbfee71efbcc6c60b33a67fc7d2d3b0ae9348bc227b6b84652ce4824b7732fc8').decode()
assert hashlib.sha256(installer.encode()).hexdigest()=='fbfee71efbcc6c60b33a67fc7d2d3b0ae9348bc227b6b84652ce4824b7732fc8'
def assignment(s,n):
    return next(ast.literal_eval(x.value) for x in ast.parse(s).body if isinstance(x,ast.Assign) and len(x.targets)==1 and getattr(x.targets[0],'id',None)==n)
pkg=assignment(installer,'PACKAGE')
assert hashlib.sha256(pkg.encode()).hexdigest()=='16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20'
def h(raw):return hashlib.sha256(raw).hexdigest()
def patch(pkg):
    out=dict(files);base=assignment(pkg,'BASES');norm=lambda t:t.rstrip('\n')+'\n'
    key=h(norm(out['sabiduria_luna.py'].decode()).encode())
    for name,v in base[key].items():
        if v['base'] is None:
            value=norm(v['nuevo'])
        else:
            old=norm(out[name].decode());assert h(old.encode())==v['base']
            lines=old.splitlines(keepends=True)
            for i,j,text in reversed(v['ediciones']):lines[i:j]=text.splitlines(keepends=True)
            value=''.join(lines)
        assert h(norm(value).encode())==v['final']
        out[name]=value.encode()
    return out
variant=patch(pkg);m={k:h(v) for k,v in variant.items()}
print('ACTUAL_SOURCE_RECONSTRUCTED',len(m),ns['digest'](m), 'mismatch', [k for k in m if m[k]!=expected.get(k)])
assert m==expected

public_extras={name:pinned(inputs/'extras'/name,name,sha) for name,sha in {"cerebro_local_luna.py":"ca2cbd3ba7e52a9c9f0532760ee81b1f5d85b81345aaee5247afc4fda1aa387e","comprobar_termux_luna.py":"72d56a285ef1afb3690ea3da8f02968783ade17cc10a21de9c36b0c7aa7f73fe","instalar_puente_luna8.py":"c9fc0bab3575c064d6d0e98b42cc4c6e597dd24e17c6d324e7953cf5a2ea093f","preparar_puente_android.py":"0f5b659853c0a48fac7abb6f0efe852b50addc56ca9b16142f6e3d3e1256e749","puente_luna.py":"d40c41f57c76617a65078f829c8856f35e5efbc1c28fb98eaccddab15a523c7f","test_comprobar_termux_luna.py":"b56cc35df47e5ccf2f6aad35e3c30a544074d797473a1adc1994c78cc07ecacc","test_instalar_puente_luna8.py":"10cbae41835fcfee54d963631c327ad878eccf379737a1f25407deaddb30c545","test_luna_oracle_launch.py":"93fb5bc34424f9ee163ab6974cabedc0b5c3b57613fba3db8914df169db0a044","desplegar_luna_oracle.sh":"915965854f7afad0e3248bbf64e3b352b1a54b21974996feea66e1f1d720e75c","instalar_servicio_termux.sh":"3e090cb3ae547719835723d1b7d9808a4df2c789302414a79ba3de96944fd7fa"}.items()}

assert len(public_extras)==10

import importlib.util,sys
spec=importlib.util.spec_from_file_location("adaptive_stage",lab/"adaptive_stage.py")
helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
frozen=pinned(inputs/'frozen-static.py','frozen-static.py','b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1')
assert h(frozen)=='b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1'
import zipfile
z=zipfile.ZipFile(io.BytesIO(base64.b64decode(assignment(frozen.decode(),'PAYLOAD'),validate=True)))
raw_maps=z.read('manual_1126_installed_maps.json');raw_delta=z.read('delta.literal')
old,new,_,delta=helper.maps_and_delta(raw_maps,raw_delta)
assert old==expected and len(new)==204 and len(delta)==149
variants={n:{k for k,label in vals.items() if label.startswith("BASE_")} for n,vals in ns["CATALOG"].items()}
v=dict(variant)
for n in variants:v[n]=v[n].rstrip(b"\n")+(b"\n\n" if n=="luna_master_system.py" else b"\n")
assert sum(h(v[n])!=old[n] for n in old)==5
# Public historical fixture extras: 7 Python +2 shell. One Python and one
# shell test fixture deliberately simulate an approved extra ONLY for the lab;
# these synthetic hashes are never accepted in the real provenance catalog.
pub=dict(public_extras)
pub.pop('test_luna_oracle_launch.py')
pub['test_fixture_side_effect.py']=b"from pathlib import Path\nPath('/tmp/LUNA_MUST_NOT_EXECUTE').write_text('BAD')\n"
pub['fixture_only.sh']=b"#!/bin/sh\nexit 0\n"
assert sum(n.endswith('.py') for n in pub)==8 and sum(n.endswith('.sh') for n in pub)==3
supported={n:h(b) for n,b in pub.items()}
nested={**{f'legacy/p{i}.py':b'pass\n' for i in range(46)},**{f'legacy/s{i}.sh':b'exit 0\n' for i in range(21)},**{f'legacy/n{i}.md':b'SYNTHETIC_PROTECTED' for i in range(6)}}
assert len({**v,**pub,**nested})==196
def put(root,name,raw):
 p=root/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o600)
def seed(name,source=v,extras=pub,seal_extras=nested):
 root=lab/name;root.mkdir(mode=0o700);files={**source,**extras,**seal_extras}
 for n,b in files.items():
  put(root,n,b);put(root,'.luna_last_good/'+n,b)
 put(root,'.luna_last_good/manifest.json',json.dumps({'version':'8.0.43','files':{n:h(b) for n,b in files.items()}}).encode())
 for n,b in variant.items():put(root,'.luna_last_good.previous/'+n,b)
 put(root,'.luna_last_good.previous/manifest.json',json.dumps({'version':'8.0.42','files':{n:h(b) for n,b in variant.items()}}).encode())
 for n in ('.luna_canal.lock','.luna_automejora.lock'):put(root,n,b'')
 put(root,'.env',b'SYNTHETIC_PRIVATE');put(root,'memory.sqlite',b'SYNTHETIC_DB')
 return root
def snapshot(root):
 return {str(p.relative_to(root)):(p.lstat().st_ino,p.lstat().st_mtime_ns,p.lstat().st_mode,h(p.read_bytes()) if p.is_file() and not p.is_symlink() else None) for p in root.rglob('*')}
@contextlib.contextmanager
def locked(root):
 d=helper.safe_open_dir(root)
 fds=[]
 try:
  for n in ('.luna_canal.lock','.luna_automejora.lock'):
   fd=os.open(n,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=d);fds.append(fd);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  yield d
 finally:
  for fd in reversed(fds):os.close(fd)
  os.close(d)
def stage_dir(label):
 p=lab/label;p.mkdir(mode=0o700);return p
def build(d,stage,receipt,allow=supported,var=variants,mp=raw_maps,dt=raw_delta):
 sfd=helper.safe_open_dir(stage)
 try:return helper.build_managed_stage(d,sfd,receipt,mp,dt,var,allow)
 finally:os.close(sfd)
passed=0
def expect_held(label,root,expected_reason,op,stage=None):
 global passed
 before=snapshot(root);stage_before=snapshot(stage) if stage is not None else None
 try:
  with locked(root) as d:op(d)
 except helper.Held as e:assert str(e)==expected_reason,(label,str(e),expected_reason)
 else:raise AssertionError(label+" did not hold")
 assert snapshot(root)==before,label
 if stage is not None:assert snapshot(stage)==stage_before,label
 passed+=1;print("HELD",label,expected_reason)
root=seed('positive-root');stage=stage_dir('positive-stage');before=snapshot(root)
with locked(root) as d:
 receipt=helper.collect_under_lock(d,old,new,variants,supported)
 assert len(dict(receipt.managed_actual_old))==112 and len(dict(receipt.preserved_top))==11 and len(dict(receipt.full_top))==123
 result=build(d,stage,receipt)
assert snapshot(root)==before
assert len(dict(result.managed_new))==204 and len(dict(result.full_new))==215 and len(dict(result.preserved_top))==11
assert set(os.listdir(stage))==set(new) and not set(pub)&set(os.listdir(stage))
assert (stage/'inventario_luna.py').read_bytes()==v['inventario_luna.py']
assert (stage/'nube_luna.py').read_bytes()==v['nube_luna.py']
assert {n for n,b in dict(result.managed_new).items() if b!=new[n]}=={'inventario_luna.py','nube_luna.py'}
assert len(result.changed_names)==149
assert not Path('/tmp/LUNA_MUST_NOT_EXECUTE').exists()
passed+=1;print("ADAPTIVE_STAGE_POSITIVE",len(old),len(new),len(result.changed_names),result.staged_digest,"unchanged_raw_preserved",h(v['inventario_luna.py']),h(v['nube_luna.py']))
# Unknown extra, collision (even identical), shadow, semantic difference,
# and code changes between capture/prepare preserve exact old tree.
expect_held('unapproved-extra',root,'EXTRAS_NO_APROBADOS',lambda d:helper.collect_under_lock(d,old,new,variants,{k:v for i,(k,v) in enumerate(supported.items()) if i}))
coll=next(iter(set(new)-set(old)))
for name,content in [('collision-identical',(stage/coll).read_bytes()),('collision-other',b'other')]:
 croot=seed(name,extras={**pub,coll:content})
 expect_held(name,croot,'COLISION_DESTINO',lambda d:helper.collect_under_lock(d,old,new,variants,{**supported,coll:h(content)}))
shadow=seed('shadow-root',extras={**pub,'socket.py':b'SYNTHETIC'})
expect_held('shadow-even-approved',shadow,'EXTRAS_NO_APROBADOS',lambda d:helper.collect_under_lock(d,old,new,variants,{**supported,'socket.py':h(b'SYNTHETIC')}))
semantic=seed('semantic-root',source={**v,'gestor_keys_luna.py':b'changed'})
expect_held('semantic-catalog-tamper',semantic,'VARIANTE_NO_EQUIVALENTE',lambda d:helper.collect_under_lock(d,old,new,{**variants,'gestor_keys_luna.py':variants['gestor_keys_luna.py']|{h(b'changed')}},supported))
changed=seed('changed-root');s2=stage_dir('changed-stage')
with locked(changed) as d:old_receipt=helper.collect_under_lock(d,old,new,variants,supported)
name=next(iter(pub));put(changed,name,b'changed')
expect_held('changed-extra-after-capture',changed,'EXTRA_PUBLICO_DISTINTO',lambda d:build(d,s2,old_receipt),s2)
changed2=seed('changed2-root');s3=stage_dir('changed2-stage')
with locked(changed2) as d:old_receipt2=helper.collect_under_lock(d,old,new,variants,supported)
put(changed2,'inventario_luna.py',variant['inventario_luna.py'])
expect_held('changed-base-recognized-after-capture',changed2,'BASE_CAMBIO',lambda d:build(d,s3,old_receipt2),s3)
nonempty=stage_dir('nonempty-stage');put(nonempty,'keep.txt',b'keep')
expect_held('stage-nonempty',root,'STAGE_NO_VACIO_PRIVADO',lambda d:build(d,nonempty,receipt),nonempty)
s4=stage_dir('bad-map-stage')
expect_held('map-pin',root,'PAQUETE_DISTINTO',lambda d:build(d,s4,receipt,mp=raw_maps+b' '),s4)
expect_held('delta-pin',root,'PAQUETE_DISTINTO',lambda d:build(d,s4,receipt,dt=raw_delta+b' '),s4)
unsafe=seed('unsafe-root');(unsafe/'luna.py').unlink();(unsafe/'luna.py').symlink_to(unsafe/'.env')
expect_held('known-symlink',unsafe,'FUENTE_NO_LEIDA',lambda d:helper.collect_under_lock(d,old,new,variants,supported))
print('ADAPTIVE_STAGE_HOST_ASSERTIONS_PASS',passed,'stage',stage)
