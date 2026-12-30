"""HELD QA only: immutable managed maintenance policy and exact-source adapter.
No live install, network, automatic package change, or implicit baseline trust.
A trusted installer must bind this policy hash to the verified installed map,
protect the separate launcher and serialize it with the existing lifecycle.
Same-UID noncooperating adversaries remain outside this prototype's scope.
"""
from __future__ import annotations
import ast
import datetime
import hashlib
import importlib.abc
import importlib.util
import json
import os
import stat
import sys
import tempfile
import textwrap
from pathlib import Path
from contextlib import contextmanager
import adaptive_lifecycle_seal_qa as g

JOURNALS=(g.JOURNAL,".luna_transaccion_actualizacion.json",".luna_manual_lifecycle_qa.json")
ACTIVE,PREVIOUS=g.SEALS
AUTO_SHA="e838c7d62d9ce077f5ebe1643faeedf02b71379c57210fc9328fb5e7c596ad5a"
HELD="Política de código gestionado no comprobable; no se ejecutó ni se modificó código."
class PolicyHeld(g.Held):pass

def make_policy(managed_new,preserved_top,package_sha,previous,modes):
    _,managed,extras=g.check_policy(managed_new,managed_new,preserved_top)
    if not isinstance(package_sha,str) or not g.DIGEST.fullmatch(package_sha):
        raise PolicyHeld("package pin")
    if not isinstance(modes,dict) or set(modes)!=set(managed)|set(extras) or any(type(v) is not int or not 0<=v<=0o777 or v&0o022 for v in modes.values()):
        raise PolicyHeld("code mode pins")
    return {"schema":1,"package":package_sha,"managed_new":managed,"preserved_top":extras,
            "previous":previous,"modes":dict(modes)}

def policy_pin(raw):return g.sha(g.json_bytes(raw))

def save_policy(path,raw):
    path=Path(path);wire=g.json_bytes(raw)
    if len(wire)>g.MAX_MANIFEST:raise PolicyHeld("policy bound")
    with g.directory(path.parent) as fd:g.write_private_new(fd,path.name,wire)
    return g.sha(wire)

class ManagedPolicy:
    def __init__(self,root,raw,expected_pin,package_sha):
        if not isinstance(raw,dict) or set(raw)!={"schema","package","managed_new","preserved_top","previous","modes"} or raw.get("schema")!=1 or raw.get("package")!=package_sha or policy_pin(raw)!=expected_pin:
            raise PolicyHeld("policy identity")
        expected=make_policy(raw["managed_new"],raw["preserved_top"],package_sha,raw["previous"],raw["modes"])
        if expected!=raw:raise PolicyHeld("policy shape")
        self.root=Path(root).resolve(strict=True)
        self.pin=expected_pin
        self.managed=expected["managed_new"];self.preserved=expected["preserved_top"]
        self.previous=expected["previous"];self.modes=expected["modes"]
        self.modules={Path(n).stem:n for n in self.managed if n.endswith(".py")}
        self.extra_modules={Path(n).stem for n in self.preserved if n.endswith(".py")}
    @classmethod
    def load(cls,root,path,expected_pin,package_sha):
        path=Path(path)
        with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,g.MAX_MANIFEST)
        if mode!=0o600 or g.sha(raw)!=expected_pin:raise PolicyHeld("policy bytes or mode")
        value=json.loads(raw,object_pairs_hook=g.unique_pairs)
        if g.json_bytes(value)!=raw:raise PolicyHeld("policy canonical bytes")
        return cls(root,value,expected_pin,package_sha)
    def pending(self):
        if any(os.path.lexists(self.root/n) for n in JOURNALS):
            raise PolicyHeld("pending transition")
    def shadow_guard(self):
        # Never added the live root to sys.path in verified launcher. Reject
        # top-level importable foreign binaries/bytecode and shadow dirs even
        # if a later caller were to add the root; no recursive data traversal.
        forbidden=set(sys.stdlib_module_names)|set(self.modules)|{"sitecustomize","usercustomize","conftest"}
        with g.directory(self.root) as fd:
            names=os.listdir(fd)
            if len(names)>2048:raise PolicyHeld("root bound")
            for n in names:
                if n.endswith((".pyc",".pyo",".so",".pyd")):raise PolicyHeld("foreign module binary")
                if n in forbidden:
                    st=os.stat(n,dir_fd=fd,follow_symlinks=False)
                    if stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
                        raise PolicyHeld("shadow directory")
    def observe(self):
        self.pending();self.shadow_guard()
        try:actual=g.top_snapshot(self.root,allowed=set(self.managed)|set(self.preserved))
        except g.Held as e:raise PolicyHeld(str(e)) from e
        hashes={n:v["sha256"] for n,v in actual.items()}
        if set(hashes)-set(self.managed)-set(self.preserved):raise PolicyHeld("unknown executable")
        if any(hashes.get(n)!=h or actual.get(n,{}).get("mode")!=self.modes[n] for n,h in self.preserved.items()):
            raise PolicyHeld("preserved executable changed")
        missing=tuple(sorted(set(self.managed)-set(hashes)))
        altered=tuple(sorted(n for n,h in self.managed.items() if n in hashes and (hashes[n]!=h or actual[n]["mode"]!=self.modes[n])))
        return actual,missing,altered
    def exact(self):
        actual,missing,altered=self.observe()
        if missing or altered:raise PolicyHeld("managed bytes differ")
        return actual
    def seal(self):
        path=self.root/ACTIVE
        if not os.path.lexists(path):raise PolicyHeld("managed seal missing")
        receipt=g.tree_snapshot(path,want_version="8.0.44",expected_hashes=self.managed)
        if receipt["dirs"] or set(receipt["files"])!=set(self.managed)|{"manifest.json"} or any(receipt["files"][n]["sha256"]!=h or receipt["files"][n]["mode"]!=self.modes[n] for n,h in self.managed.items()):
            raise PolicyHeld("managed seal not pinned")
        g.same_tree(self.root/PREVIOUS,self.previous)
        return receipt
    def ready(self):
        self.exact();self.seal();return True
    def fingerprint(self):
        self.ready()
        # Namespace prevents an old recursive cache receipt being accepted.
        # Original luna_optimizacion hashed only interpreter path/version and
        # code; the verified policy digest binds both managed+preserved maps.
        return g.sha(g.json_bytes({"schema":"managed-qa-v1","policy":self.pin,"python":sys.version,"executable":sys.executable}))
    def read_managed(self,source,n):
        if n not in self.managed:raise PolicyHeld("not managed")
        with g.directory(source) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
        if g.sha(raw)!=self.managed[n] or mode!=self.modes[n]:raise PolicyHeld("managed file pin or mode")
        return raw,mode
    @contextmanager
    def stage(self,source):
        source=Path(source)
        base=Path(tempfile.gettempdir()).resolve(strict=True)
        if base==self.root or self.root in base.parents:raise PolicyHeld("stage in live root")
        with tempfile.TemporaryDirectory(prefix="luna-managed-qa-",dir=base) as tmp:
            stage=Path(tmp).resolve()
            with g.directory(stage) as fd:
                for n in sorted(self.managed):
                    raw,mode=self.read_managed(source,n)
                    g.write_private_new(fd,n,raw,mode)
            if g.top_hashes(stage,allowed=self.managed)!=self.managed or set(os.listdir(stage))!=set(self.managed):
                raise PolicyHeld("stage not curated")
            yield stage
            # The actual original verifier can create pycache/fixture data in
            # this disposable temp; managed code bytes must not change.
            if g.top_hashes(stage,allowed=self.managed)!=self.managed:raise PolicyHeld("stage code changed")
    def verify(self,verifier,*,con_pruebas=True):
        self.ready()
        with self.stage(self.root) as stage:
            ok,detail=verifier(stage,con_pruebas)
            if ok is not True:raise PolicyHeld("managed QA failed")
            if g.top_hashes(stage,allowed=self.managed)!=self.managed:raise PolicyHeld("stage changed")
            self.ready()
            return True,detail
    def seal_if_absent(self,verifier,checkpoint=lambda _:None):
        self.exact();g.same_tree(self.root/PREVIOUS,self.previous)
        if os.path.lexists(self.root/ACTIVE):
            self.seal();return True,"sello gestionado exacto conservado"
        # Never replace a foreign or incomplete active seal. Build only from
        # exact curated copy after the original managed verifier succeeds.
        with self.stage(self.root) as stage:
            ok,_=verifier(stage,True)
            if ok is not True or g.top_hashes(stage,allowed=self.managed)!=self.managed:raise PolicyHeld("managed QA failed")
            self.exact();g.same_tree(self.root/PREVIOUS,self.previous)
            if os.path.lexists(self.root/ACTIVE):raise PolicyHeld("seal appeared")
            base=stage.parent
            with tempfile.TemporaryDirectory(prefix="luna-new-managed-seal-",dir=base) as tmp:
                source=Path(tmp).resolve()
                with g.directory(source) as fd:
                    for n in sorted(self.managed):
                        raw,mode=self.read_managed(stage,n);g.write_private_new(fd,n,raw,mode)
                    manifest={"version":"8.0.44","creado":datetime.datetime.now(datetime.timezone.utc).isoformat(),"files":self.managed}
                    g.write_private_new(fd,"manifest.json",g.json_bytes(manifest))
                receipt=g.tree_snapshot(source,want_version="8.0.44",expected_hashes=self.managed)
                self.exact();g.same_tree(self.root/PREVIOUS,self.previous)
                # Source and private staging are outside the live root; only
                # no-replace atomic publication into the absent seal path.
                g.stage_tree(source,self.root/ACTIVE,receipt,checkpoint,stage_parent=source.parent)
            self.ready()
        return True,"sello gestionado creado desde copia verificada"
    def restore_missing(self,verifier,checkpoint=lambda _:None):
        """Only absent known managed paths may be restored from exact seal.
        Modified paths may be intentional owner edits: no overwrite or moving.
        Per-file atomic no-replace; interrupted partial progress remains a
        subset of exact target files, next safe call may finish remaining."""
        now,missing,altered=self.observe()
        if altered:raise PolicyHeld("modified managed path not overwritten")
        receipt=self.seal()
        if not missing:return True,"código gestionado exacto; sin restauración"
        with self.stage(self.root/ACTIVE) as stage:
            ok,_=verifier(stage,True)
            if ok is not True or g.top_hashes(stage,allowed=self.managed)!=self.managed:raise PolicyHeld("managed QA failed")
            if self.observe()!=(now,missing,altered) or self.seal()!=receipt:
                raise PolicyHeld("state changed before repair")
            # Move only missing expected files; keep source stage intact for
            # final validation by copying into a second bounded publication dir.
            with tempfile.TemporaryDirectory(prefix="luna-managed-publish-",dir=stage.parent) as tmp:
                publish=Path(tmp).resolve()
                with g.directory(publish) as src,g.directory(self.root) as dst:
                    for n in missing:
                        raw,mode=self.read_managed(stage,n);g.write_private_new(src,n,raw,mode)
                    remaining=set(missing)
                    for n in missing:
                        latest,absent,changed=self.observe()
                        if set(absent)!=remaining or changed or self.seal()!=receipt:
                            raise PolicyHeld("state changed during repair")
                        checkpoint("before:"+n)
                        if os.path.lexists(self.root/n):raise PolicyHeld("destination appeared")
                        g.move_noreplace(src,n,dst,n)
                        remaining.remove(n)
                        checkpoint("after:"+n)
            self.ready()
        return True,"archivos gestionados faltantes restaurados sin sobrescribir"

    def open_maintenance(self):
        # Existing lock only; no O_CREAT. Existing motor must never nest lock
        # acquisition through this method during a transaction.
        self.pending();name=g.LOCKS[1]
        with g.directory(self.root) as fd:
            f=os.open(name,os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
            try:
                s=os.fstat(f);g.owner_regular(s,128)
                if g.ident(os.stat(name,dir_fd=fd,follow_symlinks=False))!=g.ident(s):
                    raise PolicyHeld("maintenance lock replaced")
                return os.fdopen(f,"r+",encoding="utf-8")
            except BaseException:os.close(f);raise
    def check_maintenance(self,stream):
        with g.directory(self.root) as fd:
            if g.ident(os.fstat(stream.fileno()))!=g.ident(os.stat(g.LOCKS[1],dir_fd=fd,follow_symlinks=False)):
                raise PolicyHeld("maintenance lock replaced")

class VerifiedFinder(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    """Flat managed module imports only, without adding live root to sys.path.
    Explicit managed source bytes are rechecked prior to exec; preserved names
    cannot be imported from live root. No pyc or namespace-package fallback.
    This is a startup prototype, not a sandbox for a malicious approved module."""
    def __init__(self,policy):
        self.policy=policy;self.loaded=[]
    def check_path(self):
        if any(not p or self.policy.root==Path(p).resolve() or self.policy.root in Path(p).resolve().parents for p in sys.path):
            raise PolicyHeld("live root on sys.path")
    def find_spec(self,fullname,path=None,target=None):
        self.check_path()
        name=fullname.split(".",1)[0]
        if name in self.policy.extra_modules:raise ImportError("preserved module is inert")
        if fullname not in self.policy.modules:return None
        n=self.policy.modules[fullname]
        spec=importlib.util.spec_from_loader(fullname,self,origin=str(self.policy.root/n),is_package=False)
        spec.has_location=True
        return spec
    def create_module(self,spec):return None
    def exec_module(self,mod):
        n=self.policy.modules.get(mod.__name__)
        if n is None:raise ImportError("not managed")
        self.check_path()
        raw,_=self.policy.read_managed(self.policy.root,n)
        mod.__file__=str(self.policy.root/n)
        exec(compile(raw,mod.__file__,"exec"),mod.__dict__)
        self.loaded.append(n)
        self.check_path()

@contextmanager
def verified_imports(policy):
    if not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:raise PolicyHeld("requires -I -S -B")
    policy.ready()
    if any(n in sys.modules for n in policy.modules):raise PolicyHeld("managed module preloaded")
    finder=VerifiedFinder(policy);finder.check_path();sys.meta_path.insert(0,finder)
    try:yield finder
    finally:
        if finder in sys.meta_path:sys.meta_path.remove(finder)

def adapted_system(module,policy):
    """Exact 1bf508... source class, installer-local adapter only.
    Preserve original private diagnostics/actions after verified steady state;
    original full verifier executes only in curated managed temp.
    """
    raw,_=policy.read_managed(policy.root,"automejora_luna.py")
    if g.sha(raw)!=AUTO_SHA or module.__file__!=str(policy.root/"automejora_luna.py"):
        raise PolicyHeld("automejora source")
    base=module.SistemaAutomejora
    tree=ast.parse(raw)
    cls=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=="SistemaAutomejora")
    node=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=="ciclo")
    original=textwrap.dedent("".join(raw.decode("utf-8").splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
    changed=original
    def replace(a,b,count=1):
        nonlocal changed
        if changed.count(a)!=count:raise PolicyHeld("exact cycle anchor")
        changed=changed.replace(a,b)
    replace('    self.root.mkdir(parents=True, exist_ok=True)\n    bloqueo = self.lock_file.open("a+", encoding="utf-8")',
            '    bloqueo = self._managed_open_lock()')
    replace('    inicio = time.monotonic()\n    try:\n        if self.state_file.is_file():',
            '    inicio = time.monotonic()\n    try:\n        if not self._managed_cycle_entry(bloqueo):\n            return {"ok":False,"held":"política gestionada no comprobable"}\n        if self.state_file.is_file():')
    replace('huella_verificacion(self.root,self.ejecutor)','self._managed_fingerprint()',4)
    replace('        if verificado:\n            objetivo,investigacion=integracion.ciclo_autorizado()',
            '        if verificado and not self._managed_ready():\n            return {"ok":False,"held":"política cambió antes de acción local"}\n        if verificado:\n            objetivo,investigacion=integracion.ciclo_autorizado()')
    namespace=dict(base.ciclo.__globals__);exec(compile(changed,"<exact-managed-cycle-QA>","exec"),namespace)
    managed_cycle=namespace["ciclo"]
    class ManagedSystem(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            if self.root!=policy.root:raise PolicyHeld("system root")
        def _managed_open_lock(self):return policy.open_maintenance()
        def _managed_cycle_entry(self,bloqueo):
            try:
                policy.check_maintenance(bloqueo);policy.exact()
                if not os.path.lexists(self.root/ACTIVE):
                    policy.seal_if_absent(lambda stage,tests:base.verificar_directorio(self,stage,con_pruebas=tests))
                policy.ready()
                return True
            except (g.Held,OSError,ValueError,TypeError):return False
        def _managed_fingerprint(self):return policy.fingerprint()
        def _managed_ready(self):
            try:return policy.ready()
            except (g.Held,OSError,ValueError,TypeError):return False
        def ciclo(self,*args,**kwargs):
            try:return managed_cycle(self,*args,**kwargs)
            except (g.Held,OSError,ValueError,TypeError):
                return {"ok":False,"held":"política gestionada no comprobable"}
        def verificar_directorio(self,root,con_pruebas=True):
            if Path(root).resolve()!=self.root:return False,HELD
            try:return policy.verify(lambda stage,tests:base.verificar_directorio(self,stage,con_pruebas=tests),con_pruebas=con_pruebas)
            except (g.Held,OSError,ValueError,TypeError):return False,HELD
        def sellar_version_buena(self):
            try:return policy.seal_if_absent(lambda stage,tests:base.verificar_directorio(self,stage,con_pruebas=tests))
            except (g.Held,OSError,ValueError,TypeError):return False,HELD
        def restaurar_codigo(self):
            try:return policy.restore_missing(lambda stage,tests:base.verificar_directorio(self,stage,con_pruebas=tests))
            except (g.Held,OSError,ValueError,TypeError):return False,HELD
        def _archivos_codigo(self):
            policy.exact()
            return [(n,self.root/n) for n in sorted(policy.managed)]
        def _estado_codigo_actual(self):
            policy.exact();return dict(policy.managed)
        def _baseline_valida(self):
            try:policy.seal();return True
            except (g.Held,OSError,ValueError,TypeError):return False
        def _baseline_contiene(self,n):return n in policy.managed and self._baseline_valida()
        def _cuarentenar_codigo(self,n):return False,HELD
        def _observar_evolucion(self,hay_error_runtime):
            if not self._managed_ready():return HELD
            self.estado.pop("candidato_codigo_huella",None);self.estado.pop("candidato_codigo_ciclos",None)
            return "sin cambios gestionados; no se promocionan archivos ajenos"
        def inspeccionar(self,*,codigo=True):
            if not self._managed_ready():
                return [module.Hallazgo("codigo_gestionado_held","critico",HELD)]
            # Existing private tail runs only after seal authority checked.
            # Original code traversal/compilation is deliberately skipped;
            # full verifier separately operates on managed-only stage.
            return base.inspeccionar(self,codigo=False)
        def reparar(self,hallazgos):
            if not self._managed_ready():return []
            return base.reparar(self,hallazgos)
        def _reiniciar_servicio(self):
            if not self._managed_ready():return False,HELD
            return base._reiniciar_servicio(self)
    return ManagedSystem
