"""QA-only conservative grammar for a pre-existing runit run script.
No shell is executed by the validator; nothing is rewritten. Unknown
legacy run scripts must be inspected, not silently replaced.
"""
from pathlib import Path
import os, re, shlex, stat, hashlib
from runit_identity_qa import SCRIPTS, FLAGS, read_regular

def validate(data, name, root, prefix, python):
    if not data.endswith(b"\n") or any(b<32 and b not in (9,10) or b==127 for b in data):
        raise RuntimeError("fin de línea de servicio no reconocido")
    parts = data.decode("ascii", "strict").split("\n")
    root, prefix, python = map(Path,(root,prefix,python))
    if not parts or parts[0] != "#!"+str(prefix/"bin/sh"):
        raise RuntimeError("intérprete de servicio no reconocido")
    # Keep the byte grammar smaller than shell syntax. No variable
    # expansion, backticks, escaping, globs, pipeline, function, source,
    # environment assignments, heredoc, substitution, or extra commands.
    # Known literal logging only. One optional exact cd before the exec.
    body=[x.strip() for x in parts[1:] if x.strip()]
    if body and body[0]=="exec 2>&1":
        body.pop(0)
    if body and body[0].startswith("cd "):
        cd=body.pop(0)
        if cd.endswith(" || exit 1"):
            cd=cd[:-10].rstrip()
        if not re.fullmatch(r"[A-Za-z0-9_./'\x22 -]+",cd) or shlex.split(cd)!=["cd",str(root)]:
            raise RuntimeError("directorio de servicio no reconocido")
    if len(body)!=1:raise RuntimeError("órdenes adicionales de servicio no reconocidas")
    cmd=body[0]
    for suffix in (" >/dev/null 2>&1"," 2>&1"):
        if cmd.endswith(suffix):
            cmd=cmd[:-len(suffix)]
            break
    if not re.fullmatch(r"[A-Za-z0-9_./'\x22 -]+",cmd):
        raise RuntimeError("sintaxis de servicio no reconocida")
    args=shlex.split(cmd)
    if len(args)<3 or args[0]!="exec":
        raise RuntimeError("exec de servicio no reconocido")
    executable=Path(args[1])
    if not executable.is_absolute() or executable.parent!=prefix/"bin" or executable.resolve(strict=True)!=python.resolve(strict=True):
        raise RuntimeError("Python de servicio no reconocido")
    i=2
    while i<len(args) and args[i] in FLAGS:i+=1
    script, opts=SCRIPTS[name]
    if i>=len(args) or args[i]!=str(root/script):
        raise RuntimeError("script de servicio no reconocido")
    permitted={opts}
    if name=="luna-automejora":
        permitted.update({("--daemon","--no-notify"),("--no-notify","--daemon")})
    if tuple(args[i+1:]) not in permitted:
        raise RuntimeError("argumentos de servicio no reconocidos")
    return hashlib.sha256(data).hexdigest()

def validate_dir(path,name,root,prefix,python):
    path=Path(path)
    if any(os.path.lexists(path/n) for n in ("finish","check")):
        raise RuntimeError("hooks de servicio no comprobados")
    run=path/"run"
    s=run.lstat()
    if not stat.S_ISREG(s.st_mode) or not s.st_mode&stat.S_IXUSR:
        raise RuntimeError("run no ejecutable")
    return validate(read_regular(run,65536),name,root,prefix,python)
