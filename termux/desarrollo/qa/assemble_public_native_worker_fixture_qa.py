#!/usr/bin/env python3
"""Build exact public source-derived synthetic native fixture; no install.
Require canonical source maps and delta hashes, then derive distinct raw
LF-preserved stage and fixture using already verified QA-only stage helper.
"""
import ast,difflib,fcntl,hashlib,json,os,sys,tarfile,io
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==5
old,new,inputs,dest=map(Path,sys.argv[1:])
assert dest.is_dir() and not any(dest.iterdir())
sys.path.insert(0,str(inputs.resolve()))
import adaptive_managed_stage_qa as a
import adaptive_actual_descriptor_qa as d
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

EXPECTED={"docs":{"AGENTS.md":"0f129777e065b3648814927ff2737e514a9cb0fa895990032078b695d0bff7c8","ARQUITECTURA.md":"2d069ffb56a3f316159b07390cee7b761ac7e632b53cd87f1b30944a2573274c","GESTOR_KEYS.md":"6b46af3191231a18de850b94177a68af6ce217b5a00753dfb0b7292f9e96da2b","README.md":"03c52449cb0ef5f9b4edc25b5977eb44e14a59639f922256dfec7ae7c7b420e3","RESUMEN_ARCHIVOS_LUNA.md":"825a214650b6b655931ec0a6afd87bd1325f69909cac9f59b655ca819fad4b88","RESUMEN_LUNA_COMPLETO.md":"819ef4ecf48f8789cbd2ccbde2a5b7ac49efd1cbc471646aae28e65ca9e64a21"},"extras":{"cerebro_local_luna.py":"ca2cbd3ba7e52a9c9f0532760ee81b1f5d85b81345aaee5247afc4fda1aa387e","comprobar_termux_luna.py":"72d56a285ef1afb3690ea3da8f02968783ade17cc10a21de9c36b0c7aa7f73fe","desplegar_luna_oracle.sh":"915965854f7afad0e3248bbf64e3b352b1a54b21974996feea66e1f1d720e75c","instalar_puente_luna8.py":"c9fc0bab3575c064d6d0e98b42cc4c6e597dd24e17c6d324e7953cf5a2ea093f","instalar_servicio_termux.sh":"3e090cb3ae547719835723d1b7d9808a4df2c789302414a79ba3de96944fd7fa","preparar_puente_android.py":"0f5b659853c0a48fac7abb6f0efe852b50addc56ca9b16142f6e3d3e1256e749","puente_luna.py":"d40c41f57c76617a65078f829c8856f35e5efbc1c28fb98eaccddab15a523c7f","test_comprobar_termux_luna.py":"b56cc35df47e5ccf2f6aad35e3c30a544074d797473a1adc1994c78cc07ecacc","test_instalar_puente_luna8.py":"10cbae41835fcfee54d963631c327ad878eccf379737a1f25407deaddb30c545","test_puente_luna.py":"b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3"}}
v=dict(o)
for k in d.VARIANTS:
    v[k]=o[k].rstrip(b"\n")+(b"\n\n" if k=="luna_master_system.py" else b"\n")
    assert h(v[k]) in d.VARIANTS[k] and h(v[k])!=before[k]
pub={}
for n,pin in EXPECTED["extras"].items():
    b=(inputs/"extras"/n).read_bytes();assert h(b)==pin and pin in d.EXTRAS[n];pub[n]=b
assert len(pub)==10 and sum(n.endswith(".py") for n in pub)==8 and sum(n.endswith(".sh") for n in pub)==2
docs={}
for n,pin in EXPECTED["docs"].items():
    b=(inputs/"docs"/n).read_bytes();assert h(b)==pin and pin in d.PUBLIC_DOCS[n];docs[n]=b
assert len(docs)==6
nested={}
for i,n in enumerate(sorted(v)[:49]):nested[f"legacy/code{i:02d}/{n}"]=v[n]
shells=sorted(n for n in pub if n.endswith(".sh"))
for i in range(19):
    n=shells[i%2];nested[f"legacy/shell{i:02d}/{n}"]=pub[n]
nested.update({f"legacy/docs/{n}":b for n,b in docs.items()})
merged={**v,**pub,**nested}
assert len(merged)==196
p=(inputs/"42.tgz").read_bytes()
assert h(p)=="b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124"
with tarfile.open(fileobj=io.BytesIO(p),mode="r:gz") as archive:
    assert len(archive.getmembers())==109
    prior={}
    for mem in archive.getmembers():
        assert mem.isfile() and "/" not in mem.name
        prior[mem.name]=archive.extractfile(mem).read()
root=dest/"seed";root.mkdir(mode=0o700);stage=dest/"stage";stage.mkdir(mode=0o700)
def put(p,b):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
for k,b in merged.items():put(root/k,b);put(root/".luna_last_good"/k,b)
put(root/".luna_last_good"/"manifest.json",d.g.json_bytes({"version":"8.0.43","creado":"QA_PUBLIC_FIXTURE","files":{k:h(b) for k,b in merged.items()}}))
for k,b in prior.items():put(root/".luna_last_good.previous"/k,b)
put(root/".luna_last_good.previous"/"manifest.json",d.g.json_bytes({"version":"8.0.42","creado":"QA_PUBLIC_FIXTURE","files":{k:h(b) for k,b in prior.items()}}))
for k in d.g.LOCKS:put(root/k,b"")
put(root/".env",b"# synthetic fixture, no credentials\n");put(root/".telegram_owner",b"10001");put(root/".luna_pausar_actualizaciones",b"QA existing pause")
put(root/"memoria_telegram_offset.json",b"499");put(root/"memoria_privada.json",b'{"qa":"keep-exact"}\n');put(root/"model.gguf",b"GGUF_SYNTHETIC_PROTECTED")
with d.g.fixture_locks(root) as token:
    rfd=token["fd"]
    selected=d.select_extras(rfd,before,after);assert selected==EXPECTED["extras"]
    base=a.collect_under_lock(rfd,before,after,d.VARIANTS,selected)
    seals,listed=d.seals_and_live(rfd,before,after,base);assert len(listed)==196 and len(seals[d.g.SEALS[1]]["files"])==110
    sfd=a.safe_open_dir(stage)
    try:result=a.build_managed_stage(rfd,sfd,base,maps,package,d.VARIANTS,selected)
    finally:os.close(sfd)
assert result.staged_digest=="1e7b0fbfda2469012fa51a4fc5e865c47b754e6bf9d82d67bbe0608265f54e06"
assert len(dict(result.full_old))==122 and len(dict(result.full_new))==214 and len(result.changed_names)==149
obj={"state":"HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE","fixture":{"managed_actual_old":dict(result.managed_old),"managed_new":dict(result.managed_new),"preserved_top":dict(result.preserved_top)}}
(dest/"fixture.json").write_bytes(d.g.json_bytes(obj))
print("NATIVE_WORKER_PUBLIC_FIXTURE_EXACT_112_204_10_EXTRAS_196_SEAL_PASS",result.staged_digest,flush=True)
