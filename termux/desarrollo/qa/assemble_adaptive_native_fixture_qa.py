#!/usr/bin/env python3
"""Build exact public source-derived synthetic native fixture; no install.
Require canonical source maps and delta hashes, then derive distinct raw
LF-preserved stage and fixture using already verified QA-only stage helper.
"""
import ast,difflib,fcntl,hashlib,json,os,sys
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==5
old,new,inputs,dest=map(Path,sys.argv[1:])
assert dest.is_dir() and not any(dest.iterdir())
sys.path.insert(0,str(inputs.resolve()))
import adaptive_managed_stage_qa as a
h=lambda b:hashlib.sha256(b).hexdigest()
raw=lambda root:{p.name:p.read_bytes() for p in sorted(root.glob("*.py"))}
o=raw(old);n=raw(new)
before={k:h(v) for k,v in o.items()};after={k:h(v) for k,v in n.items()}
assert len(before)==112 and len(after)==204
maps=(json.dumps({"old":before,"new":after},sort_keys=True,indent=2)+"\n").encode()
assert h(maps)=="344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716"
norm=lambda s:s.rstrip("\n")+"\n"
sha=lambda s:h(norm(s).encode())
changes={}
for p in sorted(new.glob("*.py")):
    x=old/p.name;b=norm(p.read_text())
    if x.exists():
        q=norm(x.read_text())
        if q==b:continue
        assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
        left,right=q.splitlines(keepends=True),b.splitlines(keepends=True)
        edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
        changes[p.name]={"base":sha(q),"final":sha(b),"ediciones":edits}
    else:changes[p.name]={"base":None,"final":sha(b),"nuevo":b}
package=("BASES = "+repr({sha((old/"sabiduria_luna.py").read_text()):changes})+"\n").encode()
assert len(changes)==149 and h(package)=="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
dfile=inputs/"descriptor.json"
assert h(dfile.read_bytes())=="91507f1ab8d1587dfc2501e08149778a5be99be857f41c4c23730acf773b19e0"
d=json.loads(dfile.read_bytes());f=d["fixture"]
assert d["state"]=="HELD_SYNTHETIC_NOT_OWNER_ACTUAL_NOT_RELEASE"
changed={k for k in before if before[k]!=f["managed_actual_old"][k]}
assert changed=={"gestor_keys_luna.py","inventario_luna.py","luna_master_system.py","nube_luna.py","viajes_luna.py"}
variants={k:{f["managed_actual_old"][k]} for k in changed}
v=dict(o)
for k in changed:
    v[k]=o[k].rstrip(b"\n")+(b"\n\n" if k=="luna_master_system.py" else b"\n")
assert {k:h(b) for k,b in v.items()}==f["managed_actual_old"]
pub={}
for k,x in f["preserved_top"].items():
    if k=="test_fixture_side_effect.py":b=b"from pathlib import Path\nPath('/tmp/LUNA_MUST_NOT_EXECUTE').write_text('BAD')\n"
    elif k=="fixture_only.sh":b=b"#!/bin/sh\nexit 0\n"
    else:
        p=inputs/"extras"/k;assert p.is_file() and not p.is_symlink();b=p.read_bytes()
    assert h(b)==x;pub[k]=b
assert sum(k.endswith(".py") for k in pub)==8 and sum(k.endswith(".sh") for k in pub)==3
nested={**{f'legacy/p{i}.py':b'pass\n' for i in range(46)},**{f'legacy/s{i}.sh':b'exit 0\n' for i in range(21)},**{f'legacy/n{i}.md':b'SYNTHETIC_PROTECTED' for i in range(6)}}
root=dest/"seed";root.mkdir(mode=0o700);stage=dest/"stage";stage.mkdir(mode=0o700)
def put(p,b):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
merged={**v,**pub,**nested}
assert len(merged)==196
for k,b in merged.items():put(root/k,b);put(root/".luna_last_good"/k,b)
put(root/".luna_last_good"/"manifest.json",json.dumps({"version":"8.0.43","creado":"QA_SYNTHETIC_20261228","files":{k:h(b) for k,b in merged.items()}},sort_keys=True).encode())
for k,b in o.items():put(root/".luna_last_good.previous"/k,b)
put(root/".luna_last_good.previous"/"manifest.json",json.dumps({"version":"8.0.42","creado":"QA_SYNTHETIC_20261228","files":before},sort_keys=True).encode())
for k in (".luna_canal.lock",".luna_automejora.lock"):put(root/k,b"")
put(root/".env",b"SYNTHETIC_PRIVATE");put(root/"memory.sqlite",b"SYNTHETIC_DB")
rfd=a.safe_open_dir(root);sfd=a.safe_open_dir(stage);locks=[]
try:
    for k in (".luna_canal.lock",".luna_automejora.lock"):
        fd=os.open(k,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=rfd);locks.append(fd);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    rec=a.collect_under_lock(rfd,before,after,variants,f["preserved_top"])
    result=a.build_managed_stage(rfd,sfd,rec,maps,package,variants,f["preserved_top"])
finally:
    for fd in reversed(locks):os.close(fd)
    os.close(rfd);os.close(sfd)
assert dict(result.managed_new)==f["managed_new"] and result.staged_digest==f["managed_new_sha256"]
assert dict(result.managed_old)==f["managed_actual_old"] and dict(result.preserved_top)==f["preserved_top"]
assert len(result.changed_names)==149 and len(dict(result.full_old))==123 and len(dict(result.full_new))==215
assert {k:h(b) for k,b in raw(stage).items()}==f["managed_new"]
print("EXACT_PUBLIC_DERIVATION_112_204_DELTA149_AND_SYNTHETIC_ADAPTATION_PASS",result.staged_digest,flush=True)
