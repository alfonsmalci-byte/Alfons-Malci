"""Read-only local voice dependency preflight; never installs or fetches packages.
QA candidate only. Uses one existing signed Termux main index and local dpkg
status under shared advisory locks; solver operates in a disposable snapshot.
No package names/versions or private status text returned to the caller.
"""
import contextlib, datetime, email.utils, fcntl, gzip, hashlib, io, json
import os, re, resource, stat, subprocess, tempfile
from pathlib import Path

KEY_SHA = "21c385d5a30107453bd60582d64e2f6e5f5ce11e340ac05e57f943f9c0235420"
KEY_FPR = "CC72CF8BA7DBFA0182877D045A897D96E57CF20C"
PREFIX = Path("/data/data/com.termux/files/usr")
BASE = "https://packages.termux.dev/apt/termux-main/"
STEM = "packages.termux.dev_apt_termux-main_dists_stable_"
NAME = r"[a-z0-9][a-z0-9+.-]*"
LIMIT = 32_000_000

class Held(Exception): pass
def require(cond, reason):
    if not cond: raise Held(reason)

def read_regular(root, path, limit=LIMIT):
    p = Path(path)
    require(p.parent.resolve() == p.parent and p.is_relative_to(root), "RUTA_NO_SEGURA")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(f.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size <= limit, "ENTRADA_NO_SEGURA")
        value = f.read(limit+1)
        after = os.fstat(f.fileno())
        require(len(value)==before.st_size and after.st_mtime_ns==before.st_mtime_ns and after.st_ctime_ns==before.st_ctime_ns and len(value)<=limit,"ENTRADA_CAMBIO")
    return value

def sha(b): return hashlib.sha256(b).hexdigest()

def limit_output():
    resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

def run(args, scratch, extra=None, timeout=30):
    env={"PATH":"/usr/bin:/bin", "LC_ALL":"C", "HOME":str(scratch), "TMPDIR":str(scratch)}
    if extra: env.update(extra)
    with tempfile.TemporaryFile(dir=scratch) as out, tempfile.TemporaryFile(dir=scratch) as err:
        proc=subprocess.run([str(x) for x in args],stdin=subprocess.DEVNULL, stdout=out,stderr=err,
            env=env,cwd=scratch,timeout=timeout,preexec_fn=limit_output)
        out.seek(0); err.seek(0)
        return proc.returncode,out.read(LIMIT+1),err.read(LIMIT+1)

def paragraphs(raw):
    result=[]
    for paragraph in raw.decode("utf-8").split("\n\n"):
        one={}
        for line in paragraph.splitlines():
            if line.startswith((" ","\t")): continue
            k,sep,v=line.partition(":")
            if not sep or k in one: raise Held("METADATOS_AMBIGUOS")
            one[k]=v.strip()
        if one: result.append(one)
    return result

def release_checks(text, arch, now):
    rows=text.splitlines()
    require(rows.count("Suite: stable")==1,"INDICE_NO_ESTABLE")
    vals=[x.removeprefix("Date: ") for x in rows if x.startswith("Date: ")]
    require(len(vals)==1,"FECHA_INDICE_INVALIDA")
    date=email.utils.parsedate_to_datetime(vals[0])
    require(date.tzinfo is not None and datetime.timedelta(minutes=-5)<=now-date<=datetime.timedelta(days=7),"INDICE_CADUCADO")
    valid=[x.removeprefix("Valid-Until: ") for x in rows if x.startswith("Valid-Until: ")]
    require(len(valid)<=1 and (not valid or email.utils.parsedate_to_datetime(valid[0])>=now),"INDICE_CADUCADO")
    require(rows.count("SHA256:")==1,"HASH_INDICE_AUSENTE")
    at=rows.index("SHA256:")+1; found={}
    for line in rows[at:]:
        if not line.startswith(" "): break
        f=line.split()
        require(len(f)==3 and re.fullmatch(r"[a-f0-9]{64}",f[0]) and f[1].isdigit(),"HASH_INDICE_INVALIDO")
        require(f[2] not in found,"HASH_INDICE_DUPLICADO")
        found[f[2]]=(f[0],int(f[1]))
    name=f"main/binary-{arch}/Packages"
    require(name in found,"HASH_INDICE_DESCOMPRIMIDO_AUSENTE")
    return found[name]

def installed_status(raw, arch):
    installed={}
    for p in paragraphs(raw):
        if not p.get("Package"): raise Held("ESTADO_INCOMPLETO")
        if p.get("Status")=="deinstall ok config-files": continue
        require(p.get("Status")=="install ok installed","ESTADO_DPKG_NO_LIMPIO")
        n=p["Package"];v=p.get("Version")
        require(re.fullmatch(NAME,n) and v and p.get("Architecture") in (arch,"all") and n not in installed,"ESTADO_AMBIGUO")
        installed[n]=v
    return installed

def index_records(raw, arch):
    records={}
    for p in paragraphs(raw):
        n=p.get("Package");v=p.get("Version")
        require(n and re.fullmatch(NAME,n) and v and p.get("Architecture") in (arch,"all"),"INDICE_INVALIDO")
        require((n,v) not in records,"INDICE_DUPLICADO")
        filename=p.get("Filename","")
        require(filename.startswith("pool/main/") and filename.endswith(".deb") and all(part not in ("",".","..") and re.fullmatch(r"[A-Za-z0-9._+~:-]+",part) for part in filename.split("/")),"RUTA_PAQUETE_NO_SEGURA")
        size=p.get("Size","")
        require(size.isdigit() and 0<int(size)<=35_000_000 and re.fullmatch(r"[a-f0-9]{64}",p.get("SHA256","")),"PAQUETE_SIN_HASH")
        records[n,v]=(int(size),p["Architecture"])
    return records

def parse_plan(out, installed, records, wanted):
    actions={}; configured=set()
    for line in out.decode("utf-8").splitlines():
        # apt-get simulation action records, with explicit rejection of unknown
        # operation forms; do not infer safety from the header summary alone.
        if not re.match(r"^(Inst|Conf|Remv|Purg)\b",line): continue
        require(not line.startswith(("Remv","Purg")),"ELIMINACION_NO_AUTORIZADA")
        m=re.fullmatch(r"(Inst|Conf) ("+NAME+r") \((\S+) [^()\r\n]+\[(?:[a-z0-9_-]+)\]\)",line)
        require(m is not None,"PLAN_AMBIGUO_O_ACTUALIZACION")
        op,n,v=m.groups()
        require(n not in installed and (n,v) in records,"ACTUALIZACION_O_PAQUETE_NO_FIRMADO")
        if op=="Inst":
            require(n not in actions,"PLAN_DUPLICADO"); actions[n]=v
        else:
            require(actions.get(n)==v and n not in configured,"PLAN_AMBIGUO")
            configured.add(n)
    require(set(actions)==configured,"PLAN_INCOMPLETO")
    require(all(n in actions or n in installed for n in wanted),"DEPENDENCIA_NO_RESUELTA")
    # Require the canonical C-locale summary with exactly these counts; do not
    # permit a second contradictory summary or held broken installations.
    sums=re.findall(r"^(\d+) upgraded, (\d+) newly installed, (\d+) to remove and (\d+) not upgraded\.$",out.decode("utf-8"),re.M)
    require(len(sums)==1 and tuple(map(int,sums[0][:3]))==(0,len(actions),0),"RESUMEN_PLAN_AMBIGUO")
    require(len(actions)<=85,"PLAN_DEMASIADO_GRANDE")
    total=sum(records[n,v][0] for n,v in actions.items())
    require(total<=128*1024*1024,"PLAN_DEMASIADO_GRANDE")
    return {"estado":"PLAN_NUEVO_SIN_CAMBIOS_BASE" if actions else "PAQUETES_YA_REGISTRADOS_SIN_ACREDITAR_VOZ","nuevos":len(actions),"bytes_paquetes":total,"instalado":False,"autorizacion":False,"alcance":"SNAPSHOT_MAIN_AISLADO_NO_GARANTIA_DISPOSITIVO"}

def local_policy_snapshot(root, arch):
    """Plain single-source main only. Custom pins, repositories, options,
    foreign ABI or holds require separate review, never execute config."""
    etc=root/"etc/apt"; snapshot={}
    source=root/"etc/apt/sources.list"
    def remember(p):
        if not os.path.lexists(p): return b""
        b=read_regular(root,p,500000); snapshot[p]=b; return b
    def active(raw):
        return [ln.strip() for ln in raw.decode("utf-8").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    lines=active(remember(source))
    for directory,patterns in ((etc/"sources.list.d",(".list",".sources")),(etc/"preferences.d",None),(etc/"apt.conf.d",None)):
        if not os.path.lexists(directory): continue
        require(directory.resolve()==directory and directory.is_dir(),"CONFIG_APT_NO_SEGURA")
        entries=sorted(directory.iterdir())
        require(len(entries)<=128,"CONFIG_APT_AMBIGUA")
        for p in entries:
            if patterns is not None and not p.name.endswith(patterns): continue
            b=remember(p)
            if directory.name=="sources.list.d":
                require(not p.name.endswith(".sources") or not active(b),"FUENTES_PERSONALIZADAS")
                lines.extend(active(b))
            else:
                require(not active(b),"PREFERENCIAS_O_CONFIG_PERSONALIZADA")
    require(not active(remember(etc/"preferences")) and not active(remember(etc/"apt.conf")),"PREFERENCIAS_O_CONFIG_PERSONALIZADA")
    require(len(lines)==1 and re.fullmatch(r"deb\s+(?:\[arch="+arch+r"\]\s+)?https://packages\.termux\.dev/apt/termux-main/?\s+stable\s+main",lines[0]),"FUENTES_PERSONALIZADAS")
    dpkg_arch=remember(root/"var/lib/dpkg/arch")
    require(not dpkg_arch or dpkg_arch.decode().split()==[arch],"ABI_FORANEA")
    return snapshot

def verify_plan(root, arch, keyfile, *, scratch_parent, apt, gpgv, helper, file_method, file_method_sha, key_sha=KEY_SHA, key_fpr=KEY_FPR, enforce_policy=False):
    """Local only. Test harness injects its synthetic origin/signing key.
    Production caller fixes prefix/paths and pins; no install action is exposed."""
    root=Path(root); require(root.resolve()==root,"RUTA_NO_SEGURA")
    lists=root/"var/lib/apt/lists"; status=root/"var/lib/dpkg/status"
    paths=[root/"var/lib/dpkg/lock",root/"var/lib/dpkg/lock-frontend",lists/"lock",root/"var/cache/apt/archives/lock"]
    with contextlib.ExitStack() as stack:
        for p in paths:
            require(p.parent.resolve()==p.parent,"RUTA_NO_SEGURA")
            fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            stack.callback(os.close,fd)
            require(stat.S_ISREG(os.fstat(fd).st_mode),"LOCK_NO_SEGURO")
            # Shared POSIX lock detects a concurrent apt/dpkg exclusive owner
            # and prevents acquisition while the snapshot is being examined.
            try: fcntl.lockf(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except OSError: raise Held("GESTOR_PAQUETES_OCUPADO")
        rel=lists/(STEM+"InRelease")
        indexbase=lists/(STEM+f"main_binary-{arch}_Packages")
        choices=[p for p in (indexbase,Path(str(indexbase)+".lz4"),Path(str(indexbase)+".gz"),Path(str(indexbase)+".xz")) if os.path.lexists(p)]
        require(len(choices)==1,"INDICE_AUSENTE_O_AMBIGUO")
        index=choices[0]
        snaps={p:read_regular(root,p,200000 if p==rel else LIMIT) for p in (rel,index,status)}
        key=read_regular(root,Path(keyfile),100000);require(sha(key)==key_sha,"CLAVE_NO_FIJADA")
        initial_installed=installed_status(snaps[status],arch)
        policies=local_policy_snapshot(root,arch) if enforce_policy else {}
        ext=root/"var/lib/apt/extended_states"
        extended=read_regular(root,ext) if os.path.lexists(ext) else None
        if extended is not None:
            for row in paragraphs(extended):
                require(row.get("Package") and re.fullmatch(NAME,row["Package"]) and row.get("Architecture") in (arch,"all") and row.get("Auto-Installed") in ("0","1"),"ESTADO_AUTO_APT_AMBIGUO")
        with tempfile.TemporaryDirectory(prefix="luna-voice-apt-",dir=scratch_parent) as tmp:
            t=Path(tmp); localkey=t/"pinned.gpg";localkey.write_bytes(key)
            release=t/"InRelease";release.write_bytes(snaps[rel])
            code,sig,_=run([gpgv,"--keyring",localkey,"--status-fd","1","--output",t/"Release",release],t)
            require(code==0 and any(line.startswith("[GNUPG:] VALIDSIG "+key_fpr+" ") and line.split()[-1]==key_fpr for line in sig.decode().splitlines()),"FIRMA_INDICE_NO_VALIDA")
            digest,size=release_checks((t/"Release").read_text(),arch,datetime.datetime.now(datetime.timezone.utc))
            require(0<size<=LIMIT,"INDICE_DEMASIADO_GRANDE")
            if index==indexbase: raw=snaps[index]
            else:
                compressed=t/index.name;compressed.write_bytes(snaps[index])
                code,raw,_=run([helper,"cat-file",compressed],t)
                require(code==0,"INDICE_NO_DESCOMPRIMIBLE")
            require(len(raw)==size and sha(raw)==digest,"HASH_INDICE_NO_COINCIDE")
            records=index_records(raw,arch)
            for d in ("lists","cache","etc","etc/parts","etc/sources","etc/trusted","etc/preferences.d","methods","cache/archives","lists/partial","state"): (t/d).mkdir(parents=True,exist_ok=True)
            # The signed index is copied unchanged to a file-only scratch
            # origin. Only the locally installed official apt file method
            # verified by the caller is copied; HTTPS is not a source here.
            repo=t/"repo"; distro=repo/"dists/stable"; packages=distro/f"main/binary-{arch}"
            packages.mkdir(parents=True)
            (distro/"InRelease").write_bytes(snaps[rel]); (packages/"Packages").write_bytes(raw)
            stem=str(repo).replace("/","_")+"_dists_stable_"
            (t/"lists"/(stem+"InRelease")).write_bytes(snaps[rel])
            (t/"lists"/(stem+f"main_binary-{arch}_Packages")).write_bytes(raw)
            method=Path(file_method)
            require(method.is_absolute() and method.resolve()==method and method.name=="file","METODO_LOCAL_NO_VERIFICADO")
            mb=read_regular(method.parent,method,2_000_000)
            require(sha(mb)==file_method_sha and mb.startswith(b"\x7fELF") and os.access(method,os.X_OK),"METODO_LOCAL_NO_VERIFICADO")
            localmethod=t/"methods/file";localmethod.write_bytes(mb);localmethod.chmod(0o500)
            (t/"state/status").write_bytes(snaps[status])
            if extended is not None:(t/"state/extended_states").write_bytes(extended)
            (t/"etc/sources.list").write_text(f"deb [arch={arch} signed-by={localkey}] file:{repo} stable main\n")
            config=t/"apt.conf"
            config.write_text(f'''Dir "{t}";
Dir::State "state";
Dir::State::status "{t}/state/status";
Dir::State::lists "{t}/lists";
Dir::Cache "{t}/cache";
Dir::Cache::archives "{t}/cache/archives";
Dir::Etc "{t}/etc";
Dir::Etc::main "-";
Dir::Etc::parts "{t}/etc/parts";
Dir::Etc::sourcelist "{t}/etc/sources.list";
Dir::Etc::sourceparts "{t}/etc/sources";
Dir::Etc::trusted "{localkey}";
Dir::Etc::trustedparts "{t}/etc/trusted";
Dir::Bin::Methods "{t}/methods";
Dir::Bin::dpkg "{t}/methods/no-dpkg";
APT::Architecture "{arch}";
APT::Architectures {{ "{arch}"; }};
APT::Get::AllowUnauthenticated "false";
Acquire::AllowInsecureRepositories "false";
Acquire::AllowDowngradeToInsecureRepositories "false";
Acquire::Languages "none";
APT::Install-Recommends "false";
APT::Install-Suggests "false";
Debug::NoLocking "true";
''')
            wanted=("espeak","opus-tools")
            # --no-download checks archive availability even during -s; this is
            # an intentionally empty archive snapshot. Use only the verified
            # official file method and nonexistent dpkg within scratch.
            # No real install, retry, update, or missing-archive fallback.
            code,out,err=run([apt,"--simulate","--no-install-recommends","install",*wanted],t,{"APT_CONFIG":str(config),"PATH":str(Path(apt).parent)})
            require(code==0 and not err.strip(),"SOLVER_NO_SEGURO")
            result=parse_plan(out,initial_installed,records,wanted)
            require((t/"state/status").read_bytes()==snaps[status],"SOLVER_MODIFICO_ESTADO")
            require(not any(t.rglob("*.deb")) and list((t/"methods").iterdir())==[localmethod] and sha(localmethod.read_bytes())==file_method_sha,"SOLVER_ACTIVO_O_METODO_CAMBIO")
            require((distro/"InRelease").read_bytes()==snaps[rel] and (packages/"Packages").read_bytes()==raw,"INDICE_CAMBIO")
        for p,b in snaps.items():
            require(read_regular(root,p,200000 if p==rel else LIMIT)==b,"ESTADO_CAMBIO_DURANTE_PLAN")
        require(read_regular(root,Path(keyfile),100000)==key,"CLAVE_CAMBIO")
        require((read_regular(root,ext) if os.path.lexists(ext) else None)==extended,"ESTADO_AUTO_CAMBIO")
        if enforce_policy: require(local_policy_snapshot(root,arch)==policies,"CONFIG_APT_CAMBIO")
        return result

def preflight(keyfile):
    """Fixed production entry for future installer. No path chosen from network."""
    root=PREFIX; bin=root/"bin"; helper=root/"lib/apt/apt-helper"
    try:
        # Basic executable/language probe, not playback or model proof.
        with tempfile.TemporaryDirectory(prefix="luna-voice-probe-",dir=root/"tmp") as tmp:
            t=Path(tmp)
            env={"PATH":str(bin)}
            a=bin/"espeak";o=bin/"opusenc"
            if a.is_file() and a.resolve().is_relative_to(bin) and o.is_file() and o.resolve().is_relative_to(bin):
                c,v,_=run([a,"--voices=es"],t,env);q,_,_=run([o,"--version"],t,env)
                if c==0 and q==0 and re.search(rb"(?m)^\s*\d+\s+es(?:[-_][A-Za-z]+)?\s+",v):
                    return {"estado":"MOTORES_ESPAÑOL_DETECTADOS_NO_REPRODUCIDOS","instalado":False,"autorizacion":False}
            c,arch,_=run([bin/"dpkg","--print-architecture"],t,env)
            arch=arch.decode().strip()
            require(c==0 and arch in ("aarch64","x86_64"),"ABI_NO_ADMITIDA")
        # No method path from repository input. A native acceptance gate is
        # required before this QA preflight may be integrated. Locally verify
        # package ownership/integrity; this is not remote package attestation.
        method=root/"lib/apt/methods/file"
        with tempfile.TemporaryDirectory(prefix="luna-voice-method-",dir=root/"tmp") as tmp:
            t=Path(tmp); env={"PATH":str(bin)}
            c,out,err=run([bin/"dpkg-query","-S",method],t,env)
            require(c==0 and not err.strip() and out.decode().strip()=="apt: "+str(method),"METODO_LOCAL_NO_VERIFICADO")
            c,out,err=run([bin/"dpkg","--verify","apt"],t,env)
            require(c==0 and not out.strip() and not err.strip(),"METODO_APT_NO_VERIFICADO")
            methodsha=sha(read_regular(root,method,2_000_000))
        return verify_plan(root,arch,keyfile,scratch_parent=root/"tmp",apt=bin/"apt-get",gpgv=bin/"gpgv",helper=helper,file_method=method,file_method_sha=methodsha,enforce_policy=True)
    except Held as e:
        return {"estado":"BLOQUEADO","motivo":str(e),"instalado":False,"autorizacion":False}
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError):
        return {"estado":"BLOQUEADO","motivo":"PRECHECK_LOCAL_NO_DISPONIBLE","instalado":False,"autorizacion":False}
