"""QA: stage pinned OCR model beside the existing Luna, without network.
Only a verified installer may call this after its authorization and lock.
Old code ignores the new immutable cache; rollback never removes user files.
"""
import io, os, shutil, stat, tempfile
from pathlib import Path
from provision_vision_qa import Pin, verified, transfer, publish_no_replace, sync_dir

MODEL=Pin("",4113088,"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2")
LICENSE=Pin("",11358,"cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")
FILES={"eng.traineddata":MODEL,"LICENSE.txt":LICENSE}
def check(root):
    try:
        s=root.lstat()
        return stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700 and all(verified(root/n,p,0o600) for n,p in FILES.items())
    except OSError:return False

def provision_ocr(root,model,license_text):
    root=Path(root)
    if root.is_symlink() or not root.is_dir() or root.stat().st_uid!=os.getuid():
        raise ValueError("existing trusted Luna required")
    root=root.resolve(strict=True)
    dst=root/"ocr-data"
    if os.path.lexists(dst):
        if check(dst):return "already_verified"
        raise RuntimeError("existing OCR data preserved; review required")
    if shutil.disk_usage(root).free<16*1024*1024:raise RuntimeError("insufficient free disk")
    stage=Path(tempfile.mkdtemp(prefix=".luna-ocr-stage-",dir=root))
    try:
        for name,raw in (("eng.traineddata",model),("LICENSE.txt",license_text)):
            p=FILES[name]
            if type(raw) is not bytes or len(raw)!=p.size:raise ValueError("invalid pinned asset")
            transfer(io.BytesIO(raw),stage/name,p,0o600)
        if not check(stage):raise RuntimeError("stage integrity")
        sync_dir(stage)
        try:publish_no_replace(stage,dst)
        except FileExistsError:
            if check(dst):return "already_verified"
            raise RuntimeError("existing OCR data preserved; review required")
        sync_dir(root)
        if not check(dst):raise RuntimeError("published asset integrity")
        return "prepared_verified"
    finally:
        if stage.exists():shutil.rmtree(stage)
