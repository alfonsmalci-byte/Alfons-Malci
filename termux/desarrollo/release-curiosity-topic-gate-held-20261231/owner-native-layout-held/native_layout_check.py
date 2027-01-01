"""Actual signed Termux emulator path boundary, separate from runtime admission.

The lab is disposable x86 Android 15, with exact public product, no data/key,
no network. Production ARM gate must refuse this harness.
"""
import os,sys,stat,hashlib,json,shutil,struct,zlib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert hasattr(sys,'getandroidapilevel') and os.getuid()>=10000
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect,inspect_production,android_api,Held,HOME,PREFIX
build,running=android_api();assert running==35
print('OWNER_NATIVE_ANDROID_BUILD_RUNTIME_API',build,running,flush=True)
stage=Path(sys.argv[1]).resolve();authority=Path(sys.argv[2]).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=authority.read_bytes();assert sha(raw)=='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
mp=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==mp
assert Path.home()==HOME and os.environ['PREFIX']==str(PREFIX)
root=HOME/'luna';assert not os.path.lexists(root)
assert all(not os.path.lexists(HOME/n) for n in ('.config/luna','.luna-local','.luna-ingresos','.luna_fotos_privadas'))
print('OWNER_NATIVE_LAYOUT_MODES',*[oct(stat.S_IMODE(p.lstat().st_mode)) for p in (HOME.parent,HOME,PREFIX)],'APP_UID_GID_MATCH',HOME.parent.lstat().st_gid==os.getuid()==os.getgid(),flush=True)
root.mkdir(mode=0o700)
for n,h in mp.items():shutil.copyfile(stage/n,root/n);(root/n).chmod(0o600)
def deny(event,args):
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation')
 if event=='open' and isinstance(args[0],(str,bytes,Path)) and os.fsdecode(args[0]).rsplit('/',1)[-1] in ('.env','api_key'):raise AssertionError('credential content access')
sys.addaudithook(deny)
layout=_inspect(HOME,PREFIX);assert layout.check()
try:inspect_production()
except Held:print('OWNER_NATIVE_X86_PRODUCTION_GATE_REFUSED',flush=True)
else:raise AssertionError('emulator promoted')
sys.path.insert(0,str(root))
import telegram_luna as tg,gestor_keys_luna as keys,luna_cerebro_local as brain,luna_ingresos_integracion as income,luna_recuperacion_datos as rec,luna_autoconfiguracion as conf,luna_auto_updater as old,luna_reparador_integral as repair,luna_canal_observador as channel
for m in (tg,keys,brain,income,rec,conf,old,repair,channel):assert Path(m.__file__).parent==root
observed=(tg.ROOT,keys.ROOT,keys.HOME_DIR,keys.PRIVATE_DIR,income.db_path(),tg.FOTOS_PRIVADAS,brain.carpeta(),conf.ruta_estado(),Path(old.ENV_PATH),repair.BASE)
assert observed==(root,root,HOME,HOME/'.config/luna',HOME/'.luna-ingresos/mercado.sqlite3',HOME/'.luna_fotos_privadas',HOME/'.luna-local',HOME/'.config/luna/autoconfiguracion.json',root/'.env',root)
assert rec._income_enabled(root) and not rec._income_enabled(HOME)
# All new state below is synthetic in freshly installed emulator.
for p in (HOME/'.config/luna',HOME/'.luna-local',HOME/'.luna-ingresos',HOME/'.luna_fotos_privadas'):p.mkdir(mode=0o700,parents=True,exist_ok=False)
mode=HOME/'.luna-local/modo';mode.write_text('hibrido\n');mode.chmod(0o600)
config=HOME/'.config/luna/autoconfiguracion.json';config.write_text('{"synthetic":true}');config.chmod(0o600)
assert layout.check() and brain.modo()=='hibrido' and conf.evidencia_sonda()=={'texto':'bloqueada','vision':'bloqueada'}
def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\x00\x11\x77\x33'))+chunk(b'IEND',b'')
photos=tg.FotosPrivadas(tg.FOTOS_PRIVADAS)
assert photos.guardar(png) and not photos.guardar(png) and photos.cantidad()==1
photo=HOME/'.luna_fotos_privadas'/(sha(png)+'.png')
assert photo.read_bytes()==png and stat.S_IMODE(photo.stat().st_mode)==0o600
assert mode.read_text()=='hibrido\n' and config.read_text()=='{"synthetic":true}' and not (root/'.env').exists()
assert not (root/'.luna_fotos_privadas').exists() and not (root/'.luna-local').exists() and layout.check()
assert {q.name:sha(q.read_bytes()) for q in root.glob('*.py')}==mp
print('OWNER_NATIVE_SHARED_HOME_TEN_REAL_PATHS_PHOTO_DEDUP_PRESERVED_PASS',flush=True)
