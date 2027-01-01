"""Actual public product imports in one synthetic production-shaped filesystem.
No provider, private user data, model or external child; no installation.
"""
import os,sys,stat,hashlib,json,tempfile,shutil,subprocess
from pathlib import Path
from unittest.mock import patch
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect,inspect_production,Held
stage=Path(sys.argv[1]).resolve();authority=Path(sys.argv[2]).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=authority.read_bytes();assert sha(raw)=='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
mp=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==mp
with tempfile.TemporaryDirectory(prefix='luna-owner-layout-qa.') as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna'
 for p in (home,prefix,root):p.mkdir(mode=0o700)
 for n,h in mp.items():shutil.copyfile(stage/n,root/n);(root/n).chmod(0o600)
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);os.chdir(root)
 # Both legacy and future services use common HOME and root in production; no
 # persisted owner state in fixtures. Supply only synthetic existing data.
 for p in (home/'.config',home/'.config/luna',home/'.luna-local',home/'.luna-ingresos',home/'.luna_fotos_privadas'):p.mkdir(mode=0o700)
 mode=home/'.luna-local/modo';mode.write_text('hibrido\n');mode.chmod(0o600)
 config=home/'.config/luna/autoconfiguracion.json';config.write_text('{"synthetic":true}');config.chmod(0o600)
 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation')
  if event=='open' and isinstance(args[0],(str,bytes,Path)) and os.fsdecode(args[0]).rsplit('/',1)[-1] in ('.env','api_key'):raise AssertionError('credential content access')
 sys.addaudithook(deny)
 layout=_inspect(home,prefix);assert layout.check()
 try:inspect_production()
 except Held:pass
 else:raise AssertionError('host promoted')
 sys.path.insert(0,str(root))
 import telegram_luna as tg,gestor_keys_luna as keys,luna_cerebro_local as brain,luna_ingresos_integracion as income,luna_recuperacion_datos as rec,luna_autoconfiguracion as conf,luna_auto_updater as old,luna_reparador_integral as repair,luna_canal_observador as channel
 for m in (tg,keys,brain,income,rec,conf,old,repair,channel):assert Path(m.__file__).parent==root
 observed={'telegram_root':tg.ROOT,'key_root':keys.ROOT,'key_home':keys.HOME_DIR,'key_private':keys.PRIVATE_DIR,'income':income.db_path(),'photo':tg.FOTOS_PRIVADAS,'brain':brain.carpeta(),'autoconf':conf.ruta_estado(),'legacy_env':Path(old.ENV_PATH),'repair':repair.BASE}
 assert observed=={'telegram_root':root,'key_root':root,'key_home':home,'key_private':home/'.config/luna','income':home/'.luna-ingresos/mercado.sqlite3','photo':home/'.luna_fotos_privadas','brain':home/'.luna-local','autoconf':config,'legacy_env':root/'.env','repair':root}
 assert rec._income_enabled(root) and not rec._income_enabled(home)
 assert brain.modo()=='hibrido' and mode.read_text()=='hibrido\n' and conf.evidencia_sonda()=={'texto':'bloqueada','vision':'bloqueada'}
 assert config.read_text()=='{"synthetic":true}' and not (root/'.env').exists()
 # Actual photo archive writes/dedup in same external existing HOME, not root.
 # Minimal synthetic PNG magic only: this product stores bytes, not OCR.
 fixture=b'\x89PNG\r\n\x1a\nLUNA-SYNTHETIC-LAYOUT'
 photos=tg.FotosPrivadas(tg.FOTOS_PRIVADAS);assert photos.guardar(fixture) and not photos.guardar(fixture) and photos.cantidad()==1
 photo=home/'.luna_fotos_privadas'/(sha(fixture)+'.png');assert photo.read_bytes()==fixture and stat.S_IMODE(photo.stat().st_mode)==0o600
 assert layout.check() and not (root/'.luna_fotos_privadas').exists() and not (root/'.luna-local').exists()
 print('OWNER_SHAPED_ACTUAL_SHARED_HOME_ROOT_PATHS_PASS',len(observed),'PHOTO_DEDUP_PRESERVED_MODE')
 # Refuse wrong HOME, directory replacement, private-dir symlink, group write.
 with patch.dict(os.environ,{'HOME':str(root)}):
  try:layout.check()
  except Held:pass
  else:raise AssertionError('wrong HOME admitted')
 photos_dir=home/'.luna_fotos_privadas';saved=home/'.photo-saved';photos_dir.rename(saved);photos_dir.symlink_to(saved,target_is_directory=True)
 try:layout.check()
 except (Held,OSError):pass
 else:raise AssertionError('photo symlink admitted')
 photos_dir.unlink();saved.rename(photos_dir);assert photo.read_bytes()==fixture
 config_dir=home/'.config';saved_cfg=home/'.config-saved';config_dir.rename(saved_cfg);config_dir.symlink_to(saved_cfg,target_is_directory=True)
 try:layout.check()
 except (Held,OSError):pass
 else:raise AssertionError('config ancestor symlink admitted')
 config_dir.unlink();saved_cfg.rename(config_dir);assert config.read_text()=='{"synthetic":true}'
 base.chmod(0o771)
 try:layout.check()
 except Held:pass
 else:raise AssertionError('generic group-writable parent admitted')
 base.chmod(0o700);assert layout.check()
 prefix.chmod(0o777)
 try:layout.check()
 except Held:pass
 else:raise AssertionError('writable prefix')
 prefix.chmod(0o700);assert layout.check()
 saved_root=home/'.saved-luna';root.rename(saved_root);root.mkdir(mode=0o700)
 try:layout.check()
 except Held:pass
 else:raise AssertionError('root replacement admitted')
 root.rmdir();saved_root.rename(root);assert layout.check()
 assert {q.name:sha(q.read_bytes()) for q in root.glob('*.py')}==mp
 print('OWNER_SHAPED_METADATA_ONLY_SIX_NEGATIVES_MAP_UNCHANGED_PASS')
