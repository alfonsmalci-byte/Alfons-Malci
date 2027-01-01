"""Actual host synthetic source exchange + real loopback TLS + fresh SIGKILL.
No actual owner data, Android/Redmi or Telegram account. Args: exact public
helper/custody/bounded/old43/extra dirs, old42 archive, new|old phase.
"""
import os,sys,signal,subprocess,tempfile,fcntl,tarfile,json,hashlib,time,ssl,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve();helpers,custody,bounded,oldpath,extraspath,old42=map(lambda s:Path(s).resolve(),sys.argv[1:7]);phase=sys.argv[7];assert phase in ('new','old');native=sys.platform=='android'
sys.path[:0]=[str(here),str(custody),str(bounded),str(helpers)]
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_stage_qa as a
import adaptive_actual_descriptor_qa as d
import owner_joint_transaction as j
import owner_opaque_custody_held as v
import owner_opaque_managed_stage_held as st
import owner_opaque_source_transaction_held as src
from owner_runtime_layout import _inspect
import owner_live_identity_transaction_held as t
import owner_queue_bounded_held as bt
import owner_queue_observe_held as q
old,new,base_hash,delta=a.maps_and_delta((helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes())
vector={'gestor_keys_luna.py':1,'inventario_luna.py':1,'luna_master_system.py':2,'nube_luna.py':1,'viajes_luna.py':1}
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=helpers.parent if native else None) as name:
 base=Path(name);home=base/'home';prefix=base/'usr';root=home/'luna';release=home/'.luna-release'
 for p in (home,prefix,root,release):p.mkdir(mode=0o700)
 key=os.urandom(32);kp=j.sha(key);rp=j.sha(b'held synthetic dynamic release');put(release/'authority.key',key);put(root/'.luna_synthetic_fixture_ONLY',b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n')
 for n in j.ALL_LOCKS:put(root/n,b'')
 known={};opaque={};nested={};old_bytes={};active=root/g.SEALS[0];prev=root/g.SEALS[1]
 for n,h in old.items():
  b=(oldpath/n).read_bytes();assert j.sha(b)==h;old_bytes[n]=b
  if n in vector:b=b.rstrip(b'\n')+b'\n'*vector[n];assert j.sha(b) in d.VARIANTS[n]
  put(root/n,b);put(active/n,b);known[n]=j.sha(b)
 authority=release/'authority-stage';authority.mkdir(mode=0o700)
 for n,b in a.apply_delta_canonical(old_bytes,old,new,base_hash,delta).items():put(authority/n,b)
 for n in ('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh'):
  b=(extraspath/n).read_bytes();assert j.sha(b) in d.EXTRAS[n];put(root/n,b);put(active/n,b);known[n]=j.sha(b)
 for n in [f'opaque_extra_{i}.py' for i in range(7)]+['opaque_legacy.sh']:
  b=b'SYNTHETIC UNKNOWN NOT OPENED';put(root/n,b);put(active/n,b);opaque[n]=j.sha(b)
 for i in range(73):
  n=f'legacy_archive/part_{i%4}/opaque_nested_{i}.txt';b=b'SYNTHETIC NESTED NOT OPENED';put(active/n,b);nested[n]=j.sha(b)
 def seal(p,v,files):put(p/'manifest.json',g.json_bytes({'version':v,'creado':'synthetic dynamic vector','files':files}))
 seal(active,'8.0.43',{**known,**opaque,**nested});assert j.sha(old42.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
 prior={}
 with tarfile.open(old42) as ar:
  for e in ar.getmembers():
   assert e.isfile() and '/' not in e.name;b=ar.extractfile(e).read();put(prev/e.name,b);prior[e.name]=j.sha(b)
 priorplus={}
 for i in range(9):
  n=f'legacy_archive/opaque_previous_{i}.md';b=b'SYNTHETIC PREVIOUS NOT OPENED';put(prev/n,b);priorplus[n]=j.sha(b)
 seal(prev,'8.0.42',{**prior,**priorplus})
 secret='71:'+'s'*35;data={'.telegram_owner':b'86420','memoria_telegram_offset.json':b'123','memoria_telegram.json':b'{"86420":[{"role":"user","content":"SYNTHETIC_HISTORY"}]}','.env':('export TELEGRAM_TOKEN="'+secret+'"\nGROQ_API_KEY=SYNTHETIC_OTHER\n').encode()}
 for n,b in data.items():put(root/n,b)
 original_inodes={n:(root/n).stat().st_ino for n in known};opaque_inodes={n:(root/n).stat().st_ino for n in opaque};data_inodes={n:(root/n).stat().st_ino for n in data};seal_inodes={n:(root/n).stat().st_ino for n in g.SEALS}
 gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 initial=dict(os.environ);os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix);python=Path(sys.executable).resolve()
 tls=release/'tls-work';tls.mkdir(mode=0o700);cert=tls/'cert.pem';tlskey=tls/'key.pem';helper=tls/'test-loopback-only.py'
 if native:
  assert len(sys.argv)==10 and os.getuid()>=10000
  assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
  for dst,source in ((cert,sys.argv[8]),(tlskey,sys.argv[9])):put(dst,Path(source).read_bytes())
 else:
  assert len(sys.argv)==8
  subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=api.telegram.org','-addext','subjectAltName=DNS:api.telegram.org','-keyout',str(tlskey),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
 calls=[];queue_mode=['nonempty']
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));method=self.path.rsplit('/',1)[1]
   assert self.path.startswith('/bot'+secret+'/') and body==q.ALLOWED[method] and 'offset' not in body
   calls.append(method);r={'getMe':{'id':71,'is_bot':True},'getWebhookInfo':{'url':'','pending_update_count':0},'getUpdates':[{'synthetic':'NOT_EMITTED'}] if queue_mode[0]=='nonempty' else []}[method]
   raw=json.dumps({'ok':True,'result':r}).encode();self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,tlskey);server.socket=ctx.wrap_socket(server.socket,server_side=True)
 th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
 code=(bounded/'owner_queue_observe_held.py').read_bytes()+f"""
import socket
_real=socket.create_connection
def only_loopback(address,*a,**kw):
 assert address==('api.telegram.org',443)
 return _real(('127.0.0.1',{server.server_port}),*a,**kw)
socket.create_connection=only_loopback
""".encode();put(helper,code)
 def factory(x):
  assert x==secret;return bt.BoundedTransport(x,cert,bt.sha(cert.read_bytes()),helper,bt.sha(code),tls,python)
 witness=sup=log=None
 if native:
  from owner_runsv_proof_held import Observation,alive,status,marker
  from owner_wrapper_bank import ROLE
  runtime=helpers.parent/'runtime';runsvdir=runtime/'bin/runsvdir';runsv=runtime/'bin/runsv';services=prefix/'var/service';app=Path('/data/data/com.termux/files/usr')
  (prefix/'bin').mkdir();services.mkdir(mode=0o700,parents=True);(prefix/'bin/sh').symlink_to(app/'bin/sh');(prefix/'bin/python').symlink_to(python)
  for n,(script,opt,_) in ROLE.items():
   p=services/n;p.mkdir(mode=0o700);(p/'run').write_bytes(('#!'+str(prefix/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/'+script+'"'+''.join(' '+x for x in opt)+' 2>&1\n').encode());(p/'run').chmod(0o700);put(p/'down',b'')
  env={**os.environ,'PATH':str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib')}
  log=(base/'supervisor.log').open('wb');sup=subprocess.Popen([str(runsvdir),str(services)],cwd=base,env=env,stdout=log,stderr=subprocess.STDOUT)
  deadline=time.monotonic()+45
  while witness is None:
   try:witness=Observation(layout,runsv,python,j.sha(b'synthetic dynamic no launcher start'),gate_path=gate,gate_fd=fd)
   except (ValueError,RuntimeError,OSError):
    assert time.monotonic()<deadline and sup.poll() is None;time.sleep(.075)
  assert not witness.children and witness.check_drained()
 trap=[True]
 def no_opaque(event,args):
  if trap[0] and event=='open' and isinstance(args[0],(str,bytes)):
   n=os.path.basename(os.fsdecode(args[0]));assert not (n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md'))),'opaque open'
 sys.addaudithook(no_opaque)
 try:
  if witness is not None:
   import owner_live_inventory_held as inventory
   inventory_receipt=inventory.capture(root,old,new,witness.check_drained)
   count=inventory.counts(inventory_receipt,old)
   assert count['managed_known']==112 and count['public_extras_known']==3 and count['top_opaque_metadata_only']==8 and count['active_manifest_entries']==196 and inventory_receipt['known_live']==known
   print('DYNAMIC_NATIVE_REPORTED_VECTOR_ACTUAL_DRAINED_RUNSV_METADATA_INVENTORY_PASS',flush=True)
  with j.joined(root) as tok:
   args=(layout,gate,fd,tok,key,kp);assert len(v.prepare(*args,old,new,known,prior))==64;assert len(st.make(*args,(helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes())['managed_new'])==206
   assert len(src.prepare(*args,publish_marker=False))==64
   # Queue nonempty must leave only private source journal/slots; no live
   # pending marker, source exchange, identity receipt or identity journal.
   drained=witness.check_drained if witness is not None else lambda:True
   try:t.observe_before_marker(*args,releasepin=rp,consent=lambda:True,transport_factory=factory,old_drained=drained)
   except (ValueError,RuntimeError):pass
   else:raise AssertionError('nonempty queue admitted')
   assert calls==['getMe','getWebhookInfo','getUpdates'] and not (root/src.MARK).exists() and not (root/'estado_entrega_telegram.json').exists() and not (root/'.luna_manual_lifecycle_qa.json').exists()
   assert src.prepared_without_marker(*args)
   print('DYNAMIC_OWNER_NONEMPTY_QUEUE_HELD_BEFORE_SOURCE_MARKER_PASS',flush=True)
   queue_mode[0]='empty';calls.clear()
   prepared=t.observe_before_marker(*args,releasepin=rp,consent=lambda:True,transport_factory=factory,old_drained=drained)
   assert calls==['getMe','getWebhookInfo','getUpdates','getWebhookInfo'] and not (root/src.MARK).exists()
   assert src.publish_prepared_marker(*args)
   pin=t.create(*args,releasepin=rp,prepared=prepared,old_drained=drained)
   prepared,wire=t.read_bundle(layout,key,*t.legacy.source_phase(args,'old'),rp);receipt=json.loads(prepared.receipt)
   assert receipt['bot']==71 and receipt['cursor']==123 and receipt['cola_vacia'] is True
   assert src.apply(*args)
  def fresh(mode,expected):
   command=[str(python),'-I','-S','-B',str(here/'dynamic_tx_child.py'),str(helpers),str(custody),str(bounded),str(home),str(prefix),str(gate),str(fd),mode,rp,json.dumps(pin)]
   r=subprocess.run(command,env=dict(os.environ),pass_fds=(fd,),capture_output=True,timeout=140);assert r.returncode==expected,(mode,r.returncode,r.stdout[-1000:],r.stderr[-2000:]);return r.stdout.decode()
  fresh('apply-crash',-signal.SIGKILL);assert (root/'estado_entrega_telegram.json').read_bytes()==prepared.receipt and gate.read_bytes()==b'CLOSED\n'
  print('DYNAMIC_OWNER_ACTUAL_SOURCE_EXCHANGE_TLS_RECEIPT_SIGKILL_GATE_CLOSED_PASS',flush=True)
  if phase=='new':
   fresh('finish-crash',-signal.SIGKILL);assert 'DYNAMIC_IDENTITY_TERMINAL' in fresh('finish-new',0)
   with j.joined(root) as tok:
    args=(layout,gate,fd,tok,key,kp);r,c=t.legacy.source_phase(args,'new');guard=t.guard_for(args,'new',r,c)
    assert t.historical(layout,key,pin,r,c,rp,before_start=True,closed_guard=guard)
   assert all((root/n).read_bytes()==b and (root/n).stat().st_ino==data_inodes[n] for n,b in data.items())
   # Synthetic subsequent state mutation represents permissible runtime
   # progression; historical mode must not re-read mutable state.
   put(root/'memoria_telegram_offset.json',b'126')
   assert t.historical(layout,key,pin,r,c,rp)
   print('DYNAMIC_OWNER_ACTUAL_FRESH_TERMINAL_AND_HISTORICAL_MUTABLE_CURSOR_PASS',flush=True)
  else:
   with j.joined(root) as tok:assert src.rollback(layout,gate,fd,tok,key,kp)
   fresh('rollback-crash',-signal.SIGKILL);assert 'DYNAMIC_IDENTITY_TERMINAL' in fresh('finish-old',0)
   assert not (root/'estado_entrega_telegram.json').exists() and all((root/n).read_bytes()==b and (root/n).stat().st_ino==data_inodes[n] for n,b in data.items())
   assert all((root/n).stat().st_ino==i for n,i in original_inodes.items()) and all((root/n).stat().st_ino==i for n,i in seal_inodes.items())
   print('DYNAMIC_OWNER_ACTUAL_FRESH_ROLLBACK_OLD_IDENTITY_INODES_PASS',flush=True)
  assert all((root/n).stat().st_ino==i for n,i in opaque_inodes.items()) and gate.read_bytes()==b'CLOSED\n'
  if witness is not None:
   assert witness.check_drained() and all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
   sup.send_signal(signal.SIGHUP);assert sup.wait(timeout=12)==111
   deadline=time.monotonic()+15
   while any(alive(f) for f,a in witness.fds.values()):assert time.monotonic()<deadline;time.sleep(.025)
   assert all(not alive(f) for f,a in witness.fds.values())
   print('DYNAMIC_NATIVE_ACTUAL_FOUR_DRAINED_SUPERVISORS_EXITED_PASS',flush=True)
 finally:
  trap[0]=False
  if sup is not None and sup.poll() is None:
   sup.send_signal(signal.SIGHUP);sup.wait(timeout=12)
  if witness is not None:
   try:
    deadline=time.monotonic()+15
    while any(alive(f) for f,a in witness.fds.values()):assert time.monotonic()<deadline;time.sleep(.025)
   finally:witness.__exit__()
  if log is not None:log.close()
  server.shutdown();server.server_close();th.join(timeout=3);os.close(fd);os.environ.clear();os.environ.update(initial)
assert not base.exists()
print('DYNAMIC_IDENTITY_SYNTHETIC_TREE_CLEANUP_PASS',phase,flush=True)
