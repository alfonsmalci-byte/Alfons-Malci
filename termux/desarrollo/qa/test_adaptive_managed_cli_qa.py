"""Focused actual child-process CLI dispatch on exact synthetic fixture.
QA-only --child/config is the trusted fixture harness, NOT an exposed product
entry accepting user-controlled policy paths. Network namespace disconnected.
"""
import fcntl,hashlib,importlib,json,os,stat,subprocess,sys,types,socket
from pathlib import Path
from unittest.mock import patch
assert sys.flags.isolated and sys.dont_write_bytecode
BASE=Path(__file__).resolve().parent
PINS={
'adaptive_lifecycle_seal_qa':'70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2',
'adaptive_managed_maintenance_qa':'d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129',
'adaptive_direct_routes_qa':'a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037',
'adaptive_audit_reporting_hold_qa':'7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec',
'adaptive_managed_cli_qa':'5e8db7aaca1225a77c7ca9ba452e08de622538c1877a4eed4a0358a46685e658'}
def load_trusted(name,path,sha):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno());assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=512*1024
        raw=f.read(st.st_size+1);assert len(raw)==st.st_size and hashlib.sha256(raw).hexdigest()==sha
    mod=types.ModuleType(name);mod.__file__=str(path);sys.modules[name]=mod;exec(compile(raw,str(path),'exec'),mod.__dict__);return mod

def fail(*a,**k):raise AssertionError('unexpected network or subprocess')

def child(config,argv):
    # Synthetic test harness only; the actual adapter never reads argv for
    # a receipt, package, pin or root and cannot run directly.
    cfg=json.loads(Path(config).read_bytes());root=Path(cfg['root']);receipt=Path(cfg['receipt'])
    mods={n:load_trusted(n,BASE/(n+'.py'),h) for n,h in PINS.items()};p=mods['adaptive_managed_maintenance_qa'];cli=mods['adaptive_managed_cli_qa'];g=mods['adaptive_lifecycle_seal_qa']
    try:
        policy=p.ManagedPolicy.load(root,receipt,cfg['pin'],cfg['package'])
        if cfg.get('bad_path'):sys.path.insert(0,str(root))
        os.environ['LUNA_DIR']='/no/PRIVATE_WRONG_ROOT_SENTINEL'
        with patch.object(socket,'create_connection',fail),patch.object(socket,'getaddrinfo',fail),patch.object(socket.socket,'connect',fail),patch.object(subprocess,'Popen',fail):
            with p.verified_imports(policy):
                if cfg.get('tamper_after_load'):receipt.write_bytes(receipt.read_bytes()+b' ')
                return cli.dispatch(policy,receipt,cfg['pin'],cfg['package'],argv)
    except (OSError,ValueError,TypeError,g.Held,ImportError):print(cli.HELD);return 1

if len(sys.argv)>1 and sys.argv[1]=='--child':raise SystemExit(child(sys.argv[2],sys.argv[3:]))

PEER=Path(sys.argv.pop()).resolve(strict=True)
fixture=PEER/'test_adaptive_managed_maintenance_qa.py';raw=fixture.read_bytes();assert hashlib.sha256(raw).hexdigest()=='6e605ed4e85f1c0d68ed8b3dccdc63d3303c741c0e3f654b485811e6d2bbe529'
ns={'__file__':str(fixture),'__name__':'fixture_only'};exec(compile(raw,str(fixture),'exec'),ns)
f=ns['Fixture']();g=ns['g'];put=ns['put']
try:
    # History and previous owner wrapper are synthetic and must be preserved.
    wrapper=f.prefix/'bin'/'luna';wrapper_bytes=b'#!/bin/sh\n# PRIVATE_SYNTHETIC_OLD_BRIDGE\nexit 9\n';put(wrapper,wrapper_bytes,0o700)
    history=f.root/'estado_capacidades.json';history_bytes=json.dumps({'version':'8.0.44','estado':'terminada','casos':[{'nombre':'Cálculo y lógica','estado':'ok','detalle':'PRIVATE_HISTORY_SENTINEL'}]}).encode();put(history,history_bytes)
    config=f.base/'trusted-qa-config.json';cfg={'root':str(f.root),'receipt':str(f.file),'pin':f.pin,'package':ns['PACKAGE']}
    receipt_bytes=f.file.read_bytes();before=g.top_snapshot(f.root)
    def run(argv,expect=0,**changes):
        put(config,json.dumps({**cfg,**changes}).encode())
        r=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(config),*argv],cwd=f.root,capture_output=True,text=True,timeout=60)
        assert r.returncode==expect,(argv,r.returncode,r.stdout,r.stderr)
        assert 'PRIVATE_' not in r.stdout+r.stderr and str(f.root) not in r.stdout+r.stderr
        assert not r.stderr,r.stderr
        return r.stdout
    for args in ([],['estado']):
        s=run(args);assert '8.0.44' in s and '204 archivos' in s and 'Servicios, credenciales, datos y conectividad no comprobados' in s and 'Entrada histórica luna no comprobada' in s
    for args in (['version'],['--version']):assert 'versión del núcleo gestionado verificado' in run(args)
    assert 'Registro histórico sin revalidar: 1 de 1' in run(['capacidades']) and 'no acreditan el estado actual' in run(['capacidades'])
    assert 'Comandos gestionados' in run(['--help'])
    s=run(['probar','--sin-red']);assert '204/204 correctos' in s and '3/3 ok' in s and 'No ejecuté suite completa' in s
    print('ACTUAL_CLI_READONLY_LOCAL_TRIAL_PASS 204/204 3/3')
    for args in (['probar'],['diagnostico-real'],['iniciar'],['reiniciar'],['parar'],['claves'],['inventario'],['logs'],['logs','--seguir'],['reparar'],['luna_master_system.py'],['luna_reparador_integral.py'],['luna_control.py','estado'],['puente_luna.py'],['--root','/tmp'],['probar','--sin-red','--otra'],['estado','--otro'],['--receipt','fake']):
        assert 'Comando retenido' in run(args,2)
    # Direct adapter invocation cannot use any untrusted receipt/argv paths.
    direct=subprocess.run([sys.executable,'-I','-B',str(BASE/'adaptive_managed_cli_qa.py'),'estado'],cwd=f.root,capture_output=True,text=True,timeout=10)
    assert direct.returncode==2 and 'Entrada directa retenida' in direct.stdout and not direct.stderr
    print('ACTUAL_CLI_UNSAFE_AND_DIRECT_ENTRY_HELD_PASS 19')
    assert 'Operación retenida' in run(['estado'],1,pin='0'*64)
    assert 'Operación retenida' in run(['estado'],1,bad_path=True)
    assert 'Operación retenida' in run(['estado'],1,tamper_after_load=True);assert f.file.read_bytes()!=receipt_bytes;put(f.file,receipt_bytes)
    put(f.root/g.JOURNAL,b'PRIVATE_PENDING_SENTINEL');assert 'Operación retenida' in run(['estado'],1);(f.root/g.JOURNAL).unlink()
    put(f.root/'unknown.py',b'raise AssertionError("PRIVATE_UNKNOWN_EXTRA")\n');assert 'Operación retenida' in run(['probar','--sin-red'],1);(f.root/'unknown.py').unlink()
    with f.policy.open_maintenance() as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert 'Operación retenida' in run(['estado'],1)
    assert g.top_snapshot(f.root)==before and history.read_bytes()==history_bytes and wrapper.read_bytes()==wrapper_bytes
    f.unchanged_extra_private()
    print('ACTUAL_CLI_RECEIPT_PATH_PENDING_BUSY_AND_PRESERVATION_PASS 6')
finally:f.close()
