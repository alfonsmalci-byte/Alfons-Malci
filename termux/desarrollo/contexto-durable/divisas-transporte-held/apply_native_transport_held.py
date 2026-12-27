"""Apply exactly the 3 product/test file changes after the durable204 reconstruction.
QA-only source staging, no install or real provider."""
import hashlib,json,subprocess,sys
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==4
lab=Path(sys.argv[1]).resolve(strict=True)
base_path=Path(sys.argv[2]).resolve(strict=True)
final_path=Path(sys.argv[3]).resolve(strict=True)
assert Path.home().resolve(strict=True)==lab/"home"
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert h(base_path)=="d07303d7d26e95d2388803a7be7fff9da50ef239ddae8208539f6c63621a5292"
assert h(final_path)=="396b044d3d92edfe4c3a509538857ff1df52c6acc788477fc8dfd3876758a8ea"
base,final=(json.loads(p.read_bytes()) for p in (base_path,final_path))
assert base["old"]==final["old"] and base["public_assets"]==final["public_assets"]
flatten=lambda m,key:{**m[key]["product"],**m[key]["test_fixture"]}
old=flatten(base,"old");before=flatten(base,"new");after=flatten(final,"new")
code=lambda p:{x.name:h(x) for x in sorted(p.glob("*.py"))}
src=lab/"quietQA"
assert len(old)==112 and len(before)==len(after)==204 and set(before)==set(after)
assert code(lab/"exact43")==old and code(src)==before
assert {k for k in before if before[k]!=after[k]}=={"luna_cerebro_socket.py","luna_divisas.py","test_luna_divisas_entrada_qa.py"}
for patch,name,phash,pin in (
 ("held-socket.patch","luna_cerebro_socket.py","a9660bf93c1b79c491354d4ce558ec0a5d6cef78b7e2e404b67543c04aeae30b","e192bf1a77485dd9977dc4383a822268c50bed748994f73102ce15c14a9c445b"),
 ("held-lek.patch","luna_divisas.py","27c1406a1a34228e295b3a17e14f211833b5435d9f7a560ae6cde1e377b7f6ea","f87c256a55548a3e0d87eb50634985cf68fc54aa574a2310f31b857186b53037"),
 ("held-transport.patch","luna_divisas.py","d6cdbe89f735ae1230bc20dc00433ba262b09007ee0b0de2d9ebf45e0c4a6ffc","e3d3730a187bb3861274b8554e78f4a8469c73ac71096344207761309065e125"),
 ("held-fixture.patch","test_luna_divisas_entrada_qa.py","184f08b1b210c390f9e1cc5a161ca0380bdd47116faa28042c62749636b35b40","56118f27942c5cd39dae1322d3dca459963368b30790391d4e1c4f90c67e2366"),
):
 p=lab/patch
 assert h(p)==phash and h(src/name)==before[name]
 subprocess.run(["patch","-p1","--fuzz=0","--batch","--forward","-i",str(p)],cwd=src,check=True)
 assert h(src/name)==pin
 before[name]=pin
 assert code(src)==before
assert before==after and code(lab/"exact43")==old
print("FINAL_TRANSPORT_MANUAL_SOURCE_112_204_EXACT_PRE_POST_PASS",flush=True)
