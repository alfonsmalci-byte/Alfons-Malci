"""HELD QA only: authenticate normal worker closure before first import."""
import hashlib,os,stat,sys,types
from pathlib import Path

PINS={'adaptive_lifecycle_seal_qa': 'a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce', 'adaptive_managed_maintenance_qa': '476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d', 'adaptive_managed_stage_qa': 'dd9a83047a128a62e730aa44786b654454352170601a45e20b1c8550d36f82c7', 'adaptive_ocr_preflight_qa': 'fb5df7bc4747478ba9a804ef5752553b5e7a48d7a613c0b39dab747a39fd8f32', 'adaptive_actual_descriptor_qa': '479e711fc6a8df3ddc60a2a1aef9b0ca66bf9589579a74e7e4e9355caa1f2e0b', 'adaptive_code_transaction_qa': '72d518155f22a2cf21f7b7b9b47a398ba7055e5c587f2f14870f05e3f50be04c', 'adaptive_identity_profile_qa': 'd3c068a92ac579a76ffdd5b6cebd082ae0173bdc6610b8a25952fd98eeb9099c', 'pdf_binding_qa': '93637d2fde34f6913d87c083eab5983f3bb8d7d67cd23c3c23d1c4912daaff7a', 'ocr_binding_qa': '7d3dc8a7e56a471068c264b2ef05a609ec67fb21a929b399b2144f000d656732', 'adaptive_managed_workers_qa': 'f940e3f6cce04b0e0f3106a758c5759241de851e276acdf1a7c1e0cd7d2cb551', 'managed_audit_launch_qa': '3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'}

def sha(data):return hashlib.sha256(data).hexdigest()

class Held(ValueError):pass

def require(condition,detail="Ruta gestionada HELD"):
    if not condition:raise Held(detail)

def read_pinned(path,pin):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=path.lstat()
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=524288 and (st.st_dev,st.st_ino)==(z.st_dev,z.st_ino),'helper identity')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(524289)
  end=os.fstat(fd)
  require(len(raw)==st.st_size and sha(raw)==pin and (st.st_mtime_ns,st.st_ctime_ns,st.st_size)==(end.st_mtime_ns,end.st_ctime_ns,end.st_size),'helper pin')
  return raw
 finally:os.close(fd)

_loaded_helpers=None
_loading_helpers=False
_loader_failed=False
def load_helpers(base):
 global _loaded_helpers,_loading_helpers,_loader_failed
 require(not _loading_helpers and not _loader_failed,'helper loader unavailable')
 require(Path(base).resolve(strict=True)==base,'helper directory')
 # Read and authenticate every helper before compiling the first, including
 # on legitimate reuse. Never accept a partially loaded or shadowed set.
 snapshots={}
 for k,pin in PINS.items():
  path=base/(k+'.py')
  snapshots[k]=(path,pin,read_pinned(path,pin))
 if _loaded_helpers is not None:
  require(set(_loaded_helpers)==set(snapshots),'helper registry scope')
  for k,(path,pin,raw) in snapshots.items():
   mod,oldpath,oldpin=_loaded_helpers[k]
   require(oldpath==path and oldpin==pin and sys.modules.get(k) is mod
           and getattr(mod,'__file__',None)==str(path),'helper object identity')
  return tuple(_loaded_helpers[k][0] for k in PINS)
 require(not any(k in sys.modules for k in snapshots),'unowned helper preload')
 created={}
 _loading_helpers=True
 try:
  for k,(path,pin,raw) in snapshots.items():
   require(k not in sys.modules,'helper appeared during initialization')
   mod=types.ModuleType(k);mod.__file__=str(path)
   created[k]=(mod,path,pin);sys.modules[k]=mod
   exec(compile(raw,str(path),'exec'),mod.__dict__)
   require(all(sys.modules.get(name) is entry[0] and
               getattr(entry[0],'__file__',None)==str(entry[1])
               for name,entry in created.items()),'helper replaced during initialization')
  require(set(created)==set(snapshots),'incomplete helper load')
  _loaded_helpers=created
  return tuple(created[k][0] for k in PINS)
 except BaseException:
  # No partially authenticated set survives our failed initialization; A
  # fresh launcher is required if any approved module raises during exec.
  _loader_failed=True
  for k,(mod,path,pin) in reversed(tuple(created.items())):
   if sys.modules.get(k) is mod:del sys.modules[k]
  raise
 finally:_loading_helpers=False

def shared_pair(base):
    mods=load_helpers(base)
    return mods[0],mods[1]

def bind_launchers(base):
    mods=load_helpers(base)
    worker,audit=mods[-2:]
    expected={name:PINS[name] for name in tuple(PINS)[:2]}
    require(worker.PINS==audit.HELPERS==expected,'launcher helper closure')
    # Only the authenticated parent calls this. Each isolated child retains
    # its original exact two-helper registry and snapshot launcher.
    worker.load_helpers=shared_pair
    audit.load_helpers=shared_pair
    require(worker.load_helpers(base)==audit.load_helpers(base)==tuple(mods[:2]),'shared closure identity')
    return mods
