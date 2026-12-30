"""Actual gestor CLI in a disposable HOME. No external operation or credentials."""
import sys,os,hashlib,time,json
from pathlib import Path
from contextlib import nullcontext
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root=Path(sys.argv[1]);mode,source,pin=sys.argv[2:5]
assert mode in ('late','sleep','resume') and source in ('old','new')
home=Path.home();assert home.name.startswith('luna-key-home-') and root.name.startswith('luna-old-normal-home.') and home!=root
assert not (root/'.env').exists()
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external forbidden')
sys.addaudithook(deny)
if source=='old':
    assert hashlib.sha256((root/'gestor_keys_luna.py').read_bytes()).hexdigest()==pin
    sys.path.insert(0,str(root));ctx=nullcontext()
else:
    sys.path.insert(0,str(Path(__file__).parent))
    import adaptive_managed_maintenance_qa as mp
    import adaptive_code_transaction_qa as code
    import adaptive_identity_profile_qa as ap
    policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,pin,code.PACKAGE_PIN)
    assert ap.verify_managed_policy(policy)
    ctx=mp.verified_imports(policy)
with ctx as finder:
    import gestor_keys_luna as k
    assert Path(k.__file__).parent==root
    if source=='new':assert 'gestor_keys_luna.py' in finder.loaded
    assert k.STATE_FILE==home/'.config/luna/estado_keys.json' and not k.ENV_FILE.exists()
    # Optional synthetic owner email; real CLI, no remote work.
    if mode=='sleep':
        k.main(['correo','fixture@example.invalid'])
    # The service catches ordinary exceptions. Observe the actual returned
    # cycle so an old existing state cannot masquerade as a successful run.
    successes=[]
    actual_vigilar=k.vigilar
    def observed_vigilar(*args,**kwargs):
        result=actual_vigilar(*args,**kwargs)
        assert set(result)==set(k.ORDEN) and all(v.estado=='no_configurada' for v in result.values())
        successes.append(1)
        return result
    k.vigilar=observed_vigilar
    class EndCycle(BaseException):pass
    def pause(seconds):
        assert seconds==21600 and successes==[1]
        if mode=='sleep':
            print('WATCHER_SLEEP_STATE_WRITTEN',flush=True)
            assert sys.stdin.readline()=='release\n'
        raise EndCycle
    k.time.sleep=pause
    if mode=='late':
        # Admitted process with exact code loaded before its actual CLI entry.
        print('WATCHER_PREADMITTED_BEFORE_CYCLE',flush=True)
        assert sys.stdin.readline()=='release\n'
    try:k.main(['servicio'])
    except EndCycle:pass
    else:raise AssertionError('service did not take real sleep boundary')
    assert all(v['estado']=='no_configurada' for v in json.loads(k.STATE_FILE.read_bytes()).values())
    print('ACTUAL_WATCHER_CYCLE_CLOSED_NO_KEYS_NO_NETWORK',source,mode,flush=True)
