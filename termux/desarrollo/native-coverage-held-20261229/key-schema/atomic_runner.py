"""Synthetic owner-only isolated test; no credentials, provider calls or live service."""
import sys,os,stat,subprocess,tempfile,hashlib,json,threading,concurrent.futures,contextlib,io,time
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def fail_closed(f):
    try:f()
    except OSError:return
    raise AssertionError('unsafe operation accepted')
def deny(event,args):
    if event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system','subprocess.')):
        raise AssertionError('external forbidden')
if len(sys.argv)>1:
    source,mode=sys.argv[1:3]
    sys.path.insert(0,str(here/source));sys.addaudithook(deny)
    import gestor_keys_luna as g
    assert Path(g.__file__).parent==here/source
    state=g.STATE_FILE; home=Path.home(); assert home.name.startswith('luna-key-')
    r=lambda i:{n:g.Resultado(n,'no_configurada',str(i),False) for n in g.ORDEN}
    if mode=='iterate':
        with contextlib.redirect_stdout(io.StringIO()):
            for i in range(25):
                assert g.main(['correo',f'fixture{sys.argv[3]}-{i}@example.invalid'])==0
                g.vigilar(notificar=False)
        print('25_ACTUAL_WATCHER_AND_EMAIL_ITERATIONS')
    elif mode=='candidate':
        assert not state.exists() and g._cargar_estado()=={} and g.cargar_correo()==''
        # First actual CLI cycle; no real keys, no notices; use real service loop.
        class OneCycle(BaseException):pass
        def sleepy(n):assert n==21600;raise OneCycle
        real_sleep=g.time.sleep;g.time.sleep=sleepy
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                try:g.main(['servicio'])
                except OneCycle:pass
                else:raise AssertionError('no cycle')
        finally:g.time.sleep=real_sleep
        assert state.exists() and stat.S_IMODE(state.stat().st_mode)==0o600
        assert all(v['estado']=='no_configurada' for v in g._cargar_estado().values())
        # Both writers ignore the legacy fixed names without deleting them.
        sentinel=home/'centinela';sentinel.write_text('INTACTO');sentinel.chmod(0o640)
        for t in (state,g.ACCOUNT_FILE):
            t.with_suffix('.tmp').symlink_to(sentinel)
        g._guardar_estado(r(2));g.main(['correo','fixture@example.invalid'])
        assert g._cargar_estado()==json.loads(state.read_bytes()) and g.cargar_correo()=='fixture@example.invalid'
        assert sentinel.read_text()=='INTACTO' and stat.S_IMODE(sentinel.stat().st_mode)==0o640
        assert all(t.with_suffix('.tmp').is_symlink() for t in (state,g.ACCOUNT_FILE))
        print('REAL_CLI_AND_FIXED_TEMP_PRESERVATION')
        # Unknown existing destination types: no follow, chmod or removal.
        controls=home/'controls';controls.mkdir(mode=0o700)
        for kind in ('symlink','dangling','hardlink','fifo','directory','mode'):
            t=controls/kind
            if kind=='symlink':t.symlink_to(sentinel)
            elif kind=='dangling':t.symlink_to(home/'absent')
            elif kind=='hardlink':
                if not hasattr(os,'link'):
                    assert not t.exists()
                    print('HARDLINK_FIXTURE_UNAVAILABLE_PLATFORM_HELD PYTHON_NO_LINK')
                    continue
                try:os.link(sentinel,t)
                except OSError as e:
                    import errno
                    if e.errno not in (errno.EACCES,errno.EPERM,errno.EOPNOTSUPP):raise
                    assert not t.exists()
                    print('HARDLINK_FIXTURE_UNAVAILABLE_PLATFORM_HELD',e.errno)
                    continue
                print('HARDLINK_FIXTURE_CREATED')
            elif kind=='fifo':os.mkfifo(t,0o600)
            elif kind=='directory':t.mkdir(mode=0o700)
            else:t.write_text('{}');t.chmod(0o644)
            before=t.lstat()
            # For symlink reads fail safely rather than fallback to follows.
            fail_closed(lambda:g._guardar_estado(r(3),t));fail_closed(lambda:g._cargar_estado(t))
            after=t.lstat()
            assert (before.st_ino,before.st_mode,before.st_size)==(after.st_ino,after.st_mode,after.st_size)
        assert sentinel.read_text()=='INTACTO'
        print('UNSAFE_AVAILABLE_DESTINATIONS_PRESERVED')
        # Real default route must not follow symlinked .config or luna.
        cfg=home/'.config'; saved=home/'config-saved'; cfg.rename(saved)
        outside=home/'outside';outside.mkdir(mode=0o700);cfg.symlink_to(outside,target_is_directory=True)
        fail_closed(lambda:g._guardar_estado(r(4)));fail_closed(lambda:g._cargar_estado())
        assert not list(outside.iterdir())
        cfg.unlink();saved.rename(cfg)
        luna=cfg/'luna';moved=cfg/'luna-saved';luna.rename(moved);luna.symlink_to(outside,target_is_directory=True)
        fail_closed(lambda:g.main(['correo','bad@example.invalid']));fail_closed(lambda:g.cargar_correo())
        assert not list(outside.iterdir())
        luna.unlink();moved.rename(luna)
        print('BOTH_PRIVATE_COMPONENTS_NO_FOLLOW')
        saved_home=os.environ['HOME'];os.environ['HOME']=str(outside)
        try:
            fail_closed(lambda:g.main(['correo','bad@example.invalid']));fail_closed(lambda:g.cargar_correo())
        finally:os.environ['HOME']=saved_home
        assert not list(outside.iterdir())
        print('HOME_REDIRECTION_REFUSED')
        # A renamed directory must not be silently treated as the current one.
        real_sync=os.fsync;called=[]
        def move_during_sync(fd):
            real_sync(fd)
            if stat.S_ISREG(os.fstat(fd).st_mode) and not called:
                called.append(1);luna.rename(moved);luna.mkdir(mode=0o700)
        prior=state.read_bytes();os.fsync=move_during_sync
        try:fail_closed(lambda:g._guardar_estado(r(88)))
        finally:os.fsync=real_sync
        assert called and not list(luna.iterdir()) and (moved/state.name).read_bytes()==prior
        assert not list(moved.glob('.estado_keys.json.*.tmp'))
        luna.rmdir();moved.rename(luna)
        print('DIRECTORY_REPLACEMENT_REFUSED_BEFORE_COMMIT')
        # Fault before replacement: old bytes intact and temp cleaned.
        before=state.read_bytes();real=os.replace
        def reject(*a,**kw):raise OSError('synthetic replace fault')
        os.replace=reject
        try:fail_closed(lambda:g._guardar_estado(r(9)))
        finally:os.replace=real
        assert state.read_bytes()==before and not list(state.parent.glob('.estado_keys.json.*.tmp'))
        print('PRE_REPLACE_FAILURE_OLD_BYTES_PRESERVED')
        import fcntl
        lock=os.open(state.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start=time.monotonic()
        try:
            try:g._guardar_estado(r(22))
            except TimeoutError:pass
            else:raise AssertionError('busy directory wrote')
            assert 1.9<=time.monotonic()-start<=3.0
            assert state.read_bytes()==before
        finally:os.close(lock)
        print('INODE_LOCK_BUSY_BOUNDED_NO_WRITE')
        # Confirm candidate already denies Brave validation, never invokes opener.
        calls=[]
        result=g.validar_clave(g.PROVEEDORES['brave'],'synthetic-not-a-key',abridor=lambda *a,**kw:calls.append(1))
        assert result.estado=='coste_no_verificado' and not result.utilizable and not calls
        print('CANDIDATE_BRAVE_COST_GUARD_ALREADY_PRESENT')
    else:raise AssertionError(mode)
    raise SystemExit(0)

assert sha(here/'qa-src/gestor_keys_luna.py')=='8e902439ba3f15a69f469e8a70c15c75b52887dd5d87855d90c29c1ca38e852f'
def cmd(source,mode,home,*extra):
    return [sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),source,mode,*extra],{'HOME':str(home),'TMPDIR':str(home),'PATH':os.environ['PATH'],'LANG':'C.UTF-8','PREFIX':os.environ['PREFIX'],'LD_LIBRARY_PATH':os.environ['LD_LIBRARY_PATH'],'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX']}
def run(source,mode,home,*extra):
    args,env=cmd(source,mode,home,*extra); z=subprocess.run(args,env=env,capture_output=True,timeout=45)
    assert z.returncode==0,(mode,z.stderr.decode()[-1500:]);print(z.stdout.decode().strip())
with tempfile.TemporaryDirectory(prefix='luna-key-') as td:run('qa-src','candidate',Path(td))
# Four independent processes, concurrent same state and email; no user data.
with tempfile.TemporaryDirectory(prefix='luna-key-') as td:
    home=Path(td); children=[]
    for i in range(4):
        args,env=cmd('qa-src','iterate',home,str(i))
        children.append(subprocess.Popen(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE))
    results=[]
    for p in children:
        out,err=p.communicate(timeout=60)
        results.append((p.returncode,out,err))
    for code,out,err in results:
        assert code==0,(code,err.decode()[-1000:]);assert b'25_ACTUAL_WATCHER_AND_EMAIL_ITERATIONS' in out
    d=home/'.config/luna';assert {p.name for p in d.iterdir()}=={'estado_keys.json','cuenta.json'}
    assert all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in d.iterdir())
    assert all(v['estado']=='no_configurada' for v in json.loads((d/'estado_keys.json').read_bytes()).values())
    assert json.loads((d/'cuenta.json').read_bytes())['correo'].endswith('@example.invalid')
    print('100_WATCHER_CYCLES_AND_100_EMAIL_WRITES_4_PROCESSES_NO_TEMP_OR_FAILURE')
