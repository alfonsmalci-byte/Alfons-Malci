"""QA-only conservative grammar for a pre-existing runit run script.
No shell is executed by the validator; nothing is rewritten. Unknown
legacy run scripts must be inspected, not silently replaced.
"""
from pathlib import Path
import os, re, shlex, stat, hashlib, time
from runit_identity_qa import SCRIPTS, FLAGS, read_regular, process_identity

def validate(data, name, root, prefix, python,*,verified_environment=False):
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
    # The published Termux installer expands exactly these three quoted
    # tokens. Only permit them when the existing runsv's HOME and PREFIX
    # are independently checked. No arbitrary variable expansion.
    if any("$" in line for line in body):
        if not verified_environment or root.name!="luna":
            raise RuntimeError("entorno heredado de servicio no comprobado")
        substitutions={
            '"$HOME/luna"':str(root),
            '"$HOME/luna/'+SCRIPTS[name][0]+'"':str(root/SCRIPTS[name][0]),
            '"$PREFIX/bin/python"':str(prefix/"bin/python"),
            '"$PREFIX/bin/python3"':str(prefix/"bin/python3"),
        }
        def known(line):
            for a,b in substitutions.items():
                # Match complete shell word only. e.g. x"$HOME/luna"
                # or closing quote followed by command are not accepted.
                line=re.sub(r"(?<!\S)"+re.escape(a)+r"(?!\S)",lambda _:shlex.quote(b),line)
            return line
        body=[known(line) for line in body]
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

def validate_dir(path,name,root,prefix,python,*,runsv=None):
    path=Path(path)
    if any(os.path.lexists(path/n) for n in ("finish","check")):
        raise RuntimeError("hooks de servicio no comprobados")
    run=path/"run"
    s=run.lstat()
    if not stat.S_ISREG(s.st_mode) or not s.st_mode&stat.S_IXUSR:
        raise RuntimeError("run no ejecutable")
    data=read_regular(run,65536)
    variables=b"$" in data
    env_ok=not variables or (runsv is not None and verify_runsv_environment(path,runsv,Path(root).parent,Path(prefix)))
    return validate(data,name,root,prefix,python,verified_environment=env_ok)

def verify_runsv_environment(service,runsv,home,prefix):
    """Only inspect the two necessary inherited values for the exact
    local supervisor. Do not retain, log or transmit other variables.
    Fail closed if /proc access or uniqueness is unavailable.
    """
    service=Path(service).resolve(strict=True)
    runsv=Path(runsv).resolve(strict=True)
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if not re.fullmatch(r"[a-f0-9-]{36}",boot):raise RuntimeError("arranque no reconocido")
    def scan():
        candidates=[]
        for p in Path("/proc").iterdir():
            if not p.name.isdecimal():continue
            try:
                if p.stat().st_uid!=os.getuid():continue
                # comm is cheap and non-secret. Do not attempt privileged
                # exe/cwd/environ reads for unrelated same-UID processes.
                if (p/"comm").read_text().rstrip("\n")!=runsv.name[:15]:continue
                if (p/"cwd").resolve(strict=True)!=service or (p/"exe").resolve(strict=True)!=runsv:continue
                candidates.append(p)
            except (FileNotFoundError,ProcessLookupError):continue
            except PermissionError:
                raise RuntimeError("supervisor propio no verificable") from None
        return candidates
    def fork_pair(candidates):
        # A runsv forked child can briefly still have the supervisor's
        # comm, cwd and executable before exec. Never accept while that
        # ambiguity exists. Only recognize an exact stable parent/child
        # relation between two own, matching, live processes.
        if len(candidates)!=2:return None
        tokens={};parents={}
        try:
            for p in candidates:
                pid=int(p.name)
                tokens[p]=process_identity(pid,boot)
                if p.stat().st_uid!=os.getuid() or (p/"comm").read_text().rstrip("\n")!=runsv.name[:15] or (p/"cwd").resolve(strict=True)!=service or (p/"exe").resolve(strict=True)!=runsv:return None
                status=(p/"status").read_text()
                values=re.findall(r"(?m)^PPid:\s+([0-9]+)$",status)
                if len(values)!=1:return None
                parents[p]=int(values[0])
                if process_identity(pid,boot)!=tokens[p]:return None
            links=[(parent,child) for parent in candidates for child in candidates if parent!=child and parents[child]==int(parent.name)]
            if len(links)!=1:return None
            parent,child=links[0]
            if any(process_identity(int(p.name),boot)!=tokens[p] for p in candidates):return None
            return parent,tokens[parent],child,tokens[child]
        except (FileNotFoundError,ProcessLookupError,PermissionError,RuntimeError,ValueError):return None
    candidates=scan()
    expected=None
    if len(candidates)!=1:
        pair=fork_pair(candidates)
        if pair is None:raise RuntimeError("supervisor no único")
        parent,token,child,child_token=pair
        deadline=time.monotonic()+.2
        # No up/down, no hook, no environment read and no acceptance
        # until an exact single supervisor is observed again. A foreign,
        # missing, changed or persistent pair is a closed failure.
        while True:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise RuntimeError("supervisor no único")
            time.sleep(min(.01,remaining))
            candidates=scan()
            if time.monotonic()>=deadline:raise RuntimeError("supervisor no único")
            if len(candidates)==1:
                if candidates[0]!=parent or process_identity(int(parent.name),boot)!=token:raise RuntimeError("supervisor no único")
                expected=(parent,token)
                break
            if fork_pair(candidates)!=pair:raise RuntimeError("supervisor no único")
    p=candidates[0];pid=int(p.name)
    before=process_identity(pid,boot)
    if expected is not None and (p,before)!=expected:raise RuntimeError("supervisor no único")
    required={b"HOME":os.fsencode(str(home)),b"PREFIX":os.fsencode(str(prefix))}
    found=set()
    # Read each NUL-delimited entry under a conservative cap. Extract
    # only exact names, forget other entries, never print the buffer.
    buf=b""
    total=0
    with (p/"environ").open("rb",buffering=0) as f:
        while True:
            data=f.read(4096)
            if not data:break
            total+=len(data)
            if total>128*1024:raise RuntimeError("entorno de supervisor demasiado grande")
            fields=(buf+data).split(b"\0");buf=fields.pop()
            for item in fields:
                name,sep,value=item.partition(b"=")
                if name in required:
                    if not sep or name in found or value!=required[name]:raise RuntimeError("entorno heredado no coincide")
                    found.add(name)
    if buf or found!=set(required) or process_identity(pid,boot)!=before:
        raise RuntimeError("entorno de supervisor no comprobado")
    return True
