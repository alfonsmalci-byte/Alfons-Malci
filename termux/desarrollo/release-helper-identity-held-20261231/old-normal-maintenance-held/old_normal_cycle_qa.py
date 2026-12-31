"""HELD QA only: exact old maintenance cycle with curated source inspection.
No live installer, owner data, provider or rollback permission.
Caller owns an authenticated profile/recovery proof and disposable root.
"""
import ast,fcntl,hashlib,importlib,importlib.abc,importlib.util,json,os,stat,subprocess,sys,tempfile,textwrap,types
from pathlib import Path
AUTO='8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd'
class Held(RuntimeError):pass
def require(ok,detail):
    if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path,pin):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);z=path.lstat()
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and s.st_size<=2*1024*1024 and (s.st_dev,s.st_ino)==(z.st_dev,z.st_ino),'known source metadata')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(s.st_size+1)
        q=os.fstat(fd);v=path.lstat()
        require(len(raw)==s.st_size and sha(raw)==pin and (s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns)==(q.st_dev,q.st_ino,q.st_size,q.st_ctime_ns,q.st_mtime_ns)==(v.st_dev,v.st_ino,v.st_size,v.st_ctime_ns,v.st_mtime_ns),'known source changed')
        return raw
    finally:os.close(fd)
OLD_OPERATIONAL=frozenset(('automejora_luna', 'gestor_keys_luna', 'inventario_luna', 'luna', 'luna_actualizador_motor', 'luna_agente', 'luna_aprendizaje', 'luna_auditoria_capacidades', 'luna_auto_updater', 'luna_autoconfiguracion', 'luna_canal_entrega', 'luna_cerebro_local', 'luna_ciclos', 'luna_cognicion', 'luna_conocimiento', 'luna_continuacion', 'luna_control', 'luna_curiosidad', 'luna_decisiones', 'luna_divisas', 'luna_experiencia', 'luna_herramientas_v10', 'luna_ideas', 'luna_integracion', 'luna_master_system', 'luna_mejora_continua', 'luna_metacognicion', 'luna_navegacion', 'luna_objetivos', 'luna_ocr', 'luna_optimizacion', 'luna_prediccion', 'luna_recuperacion_datos', 'luna_recursos', 'luna_relaciones', 'luna_reparacion_segura', 'luna_reparador_integral', 'luna_resolver', 'luna_semantica', 'luna_sistema', 'luna_soluciones', 'luna_texto_web', 'luna_verificador', 'luna_voz_local', 'luna_web_avanzada', 'luna_web_real', 'memoria_avanzada_luna', 'nube_luna', 'poliglota_luna', 'sabiduria_luna', 'telegram_luna', 'viajes_luna'))
class OldFinder(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    def __init__(self,root,managed,extras):
        self.root=root;self.managed=managed;self.extra={Path(x).stem for x in extras if x.endswith('.py')};self.names={n[:-3]:n for n in managed};self.loaded=[]
        require(set(self.names)==OLD_OPERATIONAL|{n for n in self.names if n.startswith('test_')} and len(self.names)==112 and len(OLD_OPERATIONAL)==52,'old operational role ledger')
        require(not any(n in sys.modules for n in set(self.names)|self.extra),'old managed shadow preload')
    def find_spec(self,fullname,path=None,target=None):
        stem=fullname.split('.',1)[0]
        if stem in self.extra or (stem in self.names and stem not in OLD_OPERATIONAL):raise ImportError('inert or verification-only module')
        if stem in OLD_OPERATIONAL and fullname!=stem:raise ImportError('old managed modules are flat')
        if fullname in self.names:
            spec=importlib.util.spec_from_loader(fullname,self,origin=str(self.root/self.names[fullname]),is_package=False);spec.has_location=True;return spec
        return None
    def create_module(self,spec):return None
    def exec_module(self,mod):
        n=self.names[mod.__name__];raw=read(self.root/n,self.managed[n]);mod.__file__=str(self.root/n);exec(compile(raw,mod.__file__,'exec',dont_inherit=True),mod.__dict__);self.loaded.append(n)
def exact_function(raw,cls,method):
    tree=ast.parse(raw);c=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls);n=next(x for x in c.body if isinstance(x,ast.FunctionDef) and x.name==method)
    return textwrap.dedent(''.join(raw.decode().splitlines(keepends=True)[n.lineno-1:n.end_lineno]))
def bound_old(module,managed,extras,root,base,verify,pause=None):
    """Use genuine cycle and original verifier; scope only source enumeration.
    `verify` is the separately authenticated exact old map+seals proof.
    Never rewrite/archive old seals or activate old unknown writers.
    """
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated parent')
    require(len(managed)==112 and managed['automejora_luna.py']==AUTO and Path(module.__file__)==root/'automejora_luna.py','old exact source')
    raw=read(root/'automejora_luna.py',AUTO);original=module.SistemaAutomejora
    src=exact_function(raw,'SistemaAutomejora','ciclo')
    def replace(a,b,count=1):
        nonlocal src
        require(src.count(a)==count,'cycle anchor');src=src.replace(a,b)
    replace('    self.root.mkdir(parents=True, exist_ok=True)\n    bloqueo = self.lock_file.open("a+", encoding="utf-8")','    bloqueo = self._old_open_lock()')
    replace('    inicio = time.monotonic()\n    try:\n        if self.state_file.is_file():','    inicio = time.monotonic()\n    try:\n        self._old_admit(bloqueo)\n        if self.state_file.is_file():')
    replace('huella_verificacion(self.root,self.ejecutor)','self._old_fingerprint()',4)
    ns=dict(original.ciclo.__globals__);exec(compile(src,'<old-managed-cycle-QA>','exec'),ns);cycle=ns['ciclo']
    # Private/state checks are the exact old method starting after its broad
    # source/manifest scans. Source validation happens on the curated stage.
    text=exact_function(raw,'SistemaAutomejora','inspeccionar')
    anchor='    for nombre in PRIVATE_FILES:';require(text.count(anchor)==1,'inspection anchor')
    trimmed='def inspeccionar(self, *, codigo=True) -> list[Hallazgo]:\n    hallazgos: list[Hallazgo] = []\n'+text[text.index(anchor):]
    ni=dict(original.inspeccionar.__globals__);exec(compile(trimmed,'<old-private-inspection-QA>','exec'),ni);private=ni['inspeccionar']
    calls=[];prog=next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='programa' for x in n.targets) and isinstance(n.value,ast.Constant));require('unittest.defaultTestLoader.discover' in prog,'verifier')
    tmp=base/'maintenance-tmp';tmp.mkdir(mode=0o700);tempfile.tempdir=str(tmp)
    # Genuine prior runtime but no live service lookup/restart or provider.
    envpath=os.environ.get('PATH','');libs=os.environ.get('LD_LIBRARY_PATH');os.environ['PATH']='/system/bin' if Path('/system/bin').exists() else str(base/'empty-path');os.environ['TMPDIR']=str(tmp)
    approved=None
    def deny(event,args):
        if event=='subprocess.Popen':
            exe,argv,cwd,env=args;require(approved is not None and list(argv)==approved[0] and str(cwd)==approved[1],'unqualified external subprocess')
        elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise Held('external operation')
    sys.addaudithook(deny)
    def execute(args,**kw):
        nonlocal approved
        require(args==[sys.executable,'-c',prog],'exact old verifier command')
        stage=Path(kw['cwd']).resolve();require(stage.parent==tmp and stage.name.startswith('luna-pruebas-'),'old verifier temp scope')
        require({f.name:sha(f.read_bytes()) for f in stage.glob('*.py')}==managed and len(list(stage.iterdir()))==112,'curated 112 verifier scope')
        argv=[sys.executable,'-I','-S','-B','-c','import sys;sys.path.insert(0,'+repr(str(stage))+');'+prog]
        require(kw['env']['HOME']==kw['env']['TMPDIR']==str(stage) and not set(kw['env'])-{'HOME','TMPDIR','PYTHONDONTWRITEBYTECODE','LANG','LC_ALL','PATH','PREFIX'},'verifier env')
        kw['env']['PATH']=envpath
        if libs is not None:kw['env']['LD_LIBRARY_PATH']=libs
        if pause is not None:pause()
        approved=(argv,str(stage))
        try:
            r=subprocess.run(argv,**kw);calls.append(r.returncode)
            if r.returncode:print('OLD_MAINTENANCE_VERIFIER_DIAG',r.stderr[-1200:].replace('\n',' '),flush=True)
            else:print('OLD_MAINTENANCE_ACTUAL_VERIFIER',r.returncode,r.stderr[-130:].replace('\n',' '),flush=True)
            return r
        finally:approved=None
    class Bound(original):
        def __init__(self,*args,**kw):super().__init__(*args,**kw);require(self.root==root,'system root')
        def _old_open_lock(self):
            fd=os.open(self.lock_file,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK);s=os.fstat(fd);z=self.lock_file.lstat()
            try:require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid() and s.st_nlink==1 and (s.st_dev,s.st_ino)==(z.st_dev,z.st_ino),'old maintenance lock identity')
            except BaseException:os.close(fd);raise
            return os.fdopen(fd,'r+',encoding='utf-8')
        def _old_admit(self,stream):
            s=os.fstat(stream.fileno());z=self.lock_file.lstat();require((s.st_dev,s.st_ino)==(z.st_dev,z.st_ino) and verify(),'old scope/lock')
            f=os.open(self.lock_file,os.O_RDONLY|os.O_NOFOLLOW)
            try:
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:pass
                else:raise Held('missing actual lease')
            finally:os.close(f)
        def _old_fingerprint(self):
            require(verify(),'old map/receipt')
            return sha(json.dumps({'old':managed,'preserved':extras,'interpreter':sys.executable,'version':sys.version,'scope':'curated-old-112-v1'},sort_keys=True).encode())
        def _baseline_valida(self):return verify()
        def _cambios_frente_baseline(self):require(verify(),'old exact baseline');return []
        def sellar_version_buena(self):raise Held('old seal mutation forbidden by recovery scope')
        def restaurar_codigo(self):raise Held('old restoration is reserved to authenticated transaction')
        def _cuarentenar_codigo(self,*_):raise Held('old opaque code quarantine forbidden')
        def verificar_directorio(self,r,con_pruebas=True):
            require(Path(r)==root and verify(),'old verification root')
            with tempfile.TemporaryDirectory(prefix='luna-old-curated-',dir=tmp) as d:
                stage=Path(d)
                for n,h in sorted(managed.items()):
                    b=read(root/n,h);fd=os.open(stage/n,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
                    with os.fdopen(fd,'wb') as f:f.write(b)
                require({p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==managed,'old stage map')
                result=original.verificar_directorio(self,stage,con_pruebas=con_pruebas)
                require(verify(),'old source changed after verifier')
                return result
        def inspeccionar(self,*,codigo=True):
            require(verify(),'old inspection scope')
            if codigo:
                ok,detalle=self.verificar_directorio(root,con_pruebas=False)
                if not ok:return [module.Hallazgo('codigo_gestionado_held','critico','curated syntax verification failed')]
            return private(self,codigo=False)
        def ciclo(self,*a,**kw):return cycle(self,*a,**kw)
    return Bound,execute,calls
