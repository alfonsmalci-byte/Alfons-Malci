"""One focused output-parity/empty-cache guard on exact prior synthetic seed.
No probe source edits, broad privacy rerun, phone data or native emulator.
"""
import hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
B=Path(__file__).resolve().parent
assert len(sys.argv)==3
seed=Path(sys.argv[1]).resolve(strict=True);cache=Path(sys.argv[2])
assert cache.is_absolute() and cache.resolve(strict=True)==cache and cache.is_dir() and not cache.is_symlink() and (cache.stat().st_mode&0o777)==0o700 and cache.stat().st_uid==os.getuid() and not list(cache.iterdir())
probe=B/'probe.py';assert hashlib.sha256(probe.read_bytes()).hexdigest()=='17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879'
pub=(B/'public-test-puente.py').read_bytes();assert hashlib.sha256(pub).hexdigest()=='b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3'
name='luna_actualizar.sh';shell=b'#!/bin/sh\n# PRIVATE_SYNTHETIC_SECRET_MARKER\nfalse\n';digest=hashlib.sha256(shell).hexdigest()
child=r'''
import sys,runpy,os
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and 'site' not in sys.modules
expected=sys.argv[3]
if expected=='-':assert sys.pycache_prefix is None
else:assert sys.pycache_prefix==expected and not os.listdir(expected)
probe=runpy.run_path(sys.argv[1],run_name='focused_cache_probe')
assert 'site' not in sys.modules
print('\n'.join(probe['examine'](probe['Path'](sys.argv[2]))))
if expected!='-':assert not os.listdir(expected)
'''
with tempfile.TemporaryDirectory(prefix='luna-cache-positive-') as tmp:
    root=Path(tmp)/'luna';shutil.copytree(seed,root);seal=root/'.luna_last_good';manifest=seal/'manifest.json';data=json.loads(manifest.read_bytes())
    for old,new,raw in [('test_fixture_side_effect.py','test_puente_luna.py',pub),('fixture_only.sh',name,shell)]:
        for path in (root,seal):
            f=path/old;mode=stat.S_IMODE(f.stat().st_mode);f.unlink();(path/new).write_bytes(raw);(path/new).chmod(mode)
        data['files'].pop(old);data['files'][new]=hashlib.sha256(raw).hexdigest()
    manifest.write_text(json.dumps(data,sort_keys=True));manifest.chmod(0o600)
    opts=[sys.executable,'-I','-S','-B']
    base=subprocess.run(opts+['-c',child,str(probe),str(root),'-'],capture_output=True,timeout=30)
    isolated=subprocess.run(opts+['-X','pycache_prefix='+str(cache),'-c',child,str(probe),str(root),str(cache)],capture_output=True,timeout=30)
    assert base.returncode==isolated.returncode==0 and not base.stderr and not isolated.stderr,(base.returncode,isolated.returncode)
    assert base.stdout==isolated.stdout and b'PRIVATE_SYNTHETIC_SECRET_MARKER' not in isolated.stdout
    assert ('CANDIDATO_SH='+name+':'+digest).encode() in isolated.stdout and b'TOP=123' in isolated.stdout and b'NO_CERTIFICA_SELLO_RECURSIVO' in isolated.stdout
    print('EXACT_PIN_CURRENT_POSITIVE_OUTPUT_PARITY_PYCACHE_PREFIX_PASS')
assert not list(cache.iterdir()) and cache.stat().st_mode&0o777==0o700
assert hashlib.sha256(probe.read_bytes()).hexdigest()=='17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879'
print('PRIVATE_ABSOLUTE_CACHE_EMPTY_AND_PROBE_HASH_UNCHANGED_PASS')
