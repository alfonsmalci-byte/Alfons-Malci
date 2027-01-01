"""Fresh isolated preflight entry, synthetic local OCR only; no owner data."""
import os,sys,stat,hashlib,types,json
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==4
here=Path(__file__).parent.resolve(strict=True)
p=here/'adaptive_ocr_preflight_qa.py'
f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
try:
 s=os.fstat(f);require=lambda ok: None if ok else (_ for _ in ()).throw(ValueError('preflight identity'))
 require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and 0<s.st_size<=131072)
 with os.fdopen(f,'rb',closefd=False) as r:raw=r.read(131073)
 end=os.fstat(f);last=p.lstat()
 require(len(raw)==s.st_size and hashlib.sha256(raw).hexdigest()=='60abe614b4c622f2c7ab7b66461315414211aae1c13260a51ae5abdbd80e7a44' and (s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_ctime_ns,end.st_mtime_ns)==(last.st_dev,last.st_ino,last.st_size,last.st_ctime_ns,last.st_mtime_ns))
finally:os.close(f)
# Only fixed Tesseract execution by absolute verified arg, no networks or
# credentials. The helper also checks the exact stage and real binary path.
stage,model,binary=map(Path,sys.argv[1:4])
for path in (stage,model,binary):require(path.is_absolute() and path.resolve(strict=True)==path)
def allowed_child(exe,argv,env):
 if exe!=str(binary) or not isinstance(argv,(list,tuple)) or argv[0]!=str(binary) or env is None or any(k not in {'HOME','TMPDIR','LANG','LC_ALL','PATH','PREFIX','LD_LIBRARY_PATH','TESSDATA_PREFIX','OMP_THREAD_LIMIT','OMP_NUM_THREADS'} for k in env):raise ValueError('external child')
def audit(event,args):
 if event.startswith(('socket.','os.exec','os.spawn','os.system')):raise ValueError('external operation')
 if event=='subprocess.Popen':
  exe,argv,cwd,env=args;allowed_child(exe,argv,env)
 elif event=='os.posix_spawn':
  # CPython may implement the preceding Popen using posix_spawn.
  # Reapply the same explicit executable and environment boundary.
  exe,argv,env=args;allowed_child(exe,argv,env)
 if event=='open' and isinstance(args[0],(str,bytes,Path)) and os.fsdecode(args[0]).rsplit('/',1)[-1] in ('.env','api_key','.telegram_owner'):raise ValueError('private content')
sys.addaudithook(audit)
mod=types.ModuleType('ocr_preflight_held_helper');mod.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),mod.__dict__)
expected={'luna_ocr.py':'322182dfaf8411d949a57874477b5a95cc42994ec77795801b9220228f68bd36','luna_recursos.py':'f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9','luna_auditoria_capacidades.py':'53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b'}
value=mod.run(stage,model,binary,expected)
print(json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':')))
