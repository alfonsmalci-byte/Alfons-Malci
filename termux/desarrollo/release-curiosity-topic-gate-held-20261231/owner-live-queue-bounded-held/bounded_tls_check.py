"""Actual HTTPS subprocess and deadline test. Only disposable loopback.

The test-only source snapshot appends a precise socket remapping to the
otherwise exact queue helper. The production helper has no remapping.
"""
import json,ssl,socket,subprocess,tempfile,threading,sys,time,os
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import owner_queue_observe_held as q
import owner_queue_bounded_held as b
with tempfile.TemporaryDirectory(prefix='luna-queue-bounded-lab-') as name:
 root=Path(name);key=root/'key.pem';cert=root/'cert.pem';helper=root/'loopback-only.py'
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=api.telegram.org','-addext','subjectAltName=DNS:api.telegram.org','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
 calls=[];mode=['ok'];token='71:'+'s'*35;private_value='SYNTHETIC_PRIVATE_RESPONSE_NOT_FOR_PARENT'
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
   assert self.path.startswith('/bot'+token+'/')
   method=self.path.rsplit('/',1)[1]
   assert body==q.ALLOWED[method] and all(type(v) is int for v in body.values())
   calls.append(method)
   if mode[0]=='stall':
    # Slow header trickle: no per-socket inactivity timeout, but whole
    # child deadline must interrupt before complete header is delivered.
    try:
     for v in b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n':
      self.connection.sendall(bytes([v]));time.sleep(.12)
    except (OSError,ssl.SSLError):pass
    return
   if mode[0]=='redirect':
    self.send_response(302);self.send_header('Location','https://example.invalid/forbidden');self.end_headers();return
   if mode[0]=='nonempty' and method=='getUpdates':result=[{'synthetic':private_value}]
   elif mode[0]=='webhook' and method=='getWebhookInfo':result={'url':'https://example.invalid/'+private_value,'pending_update_count':0}
   else:result={'getMe':{'id':71,'is_bot':True,'username':private_value},'getWebhookInfo':{'url':'','pending_update_count':0},'getUpdates':[]}[method]
   data=json.dumps({'ok':True,'result':result}).encode()
   self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key);server.socket=ctx.wrap_socket(server.socket,server_side=True)
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 s=(Path(__file__).parent/'owner_queue_observe_held.py').read_bytes()+f"""
# Test-only loopback redirect, not production authority.
import socket
_real=socket.create_connection
def loopback_only(address,*a,**kw):
 assert address==('api.telegram.org',443),'attempt beyond lab endpoint'
 return _real(('127.0.0.1',{server.server_port}),*a,**kw)
socket.create_connection=loopback_only
""".encode()
 helper.write_bytes(s);helper.chmod(0o600);sourcepin=b.sha(s);pem=cert.read_bytes();capin=b.sha(pem);python=Path(sys.executable).resolve()
 original=subprocess.Popen;children=[]
 def watched(*args,**kw):
  assert token not in repr(args) and token not in repr(kw.get('env'))
  p=original(*args,**kw);children.append(p);return p
 subprocess.Popen=watched
 try:
  transport=b.BoundedTransport(token,cert,capin,helper,sourcepin,root,python)
  proof=q.observe(transport,71,123,lambda:True)
  assert proof.empty and calls==['getMe','getWebhookInfo','getUpdates','getWebhookInfo']
  assert len(children)==4 and all(p.poll()==0 for p in children)
  # Optional exact reviewed public product stage: exercise real dynamic
  # receipt preparation over synthetic on-disk state and TLS child transport.
  if len(sys.argv)==2:
   import owner_live_identity_held as ident
   stage=Path(sys.argv[1]).resolve();live=root/'synthetic-owner';live.mkdir(mode=0o700)
   def put(n,raw):
    p=live/n;p.write_bytes(raw);p.chmod(0o600)
   private_history=b'{"86420":[{"role":"user","content":"SYNTHETIC_PRIVATE_HISTORY_ONLY"}]}'
   data={'.telegram_owner':b'86420','memoria_telegram_offset.json':b'123','memoria_telegram.json':private_history,'.env':('export TELEGRAM_TOKEN="'+token+'"\nGROQ_API_KEY=SYNTHETIC_OTHER_KEY_NOT_READ_OUT\n').encode()}
   for n,raw in data.items():put(n,raw)
   bindings={n:'a'*64 for n in ('source','custody','stage','release')};key_bytes=b'j'*32
   def factory(secret):
    assert secret==token
    return b.BoundedTransport(secret,cert,capin,helper,sourcepin,root,python)
   calls.clear();before={n:(live/n).stat().st_ino for n in data}
   bundle=ident.prepare(live,stage,key_bytes,bindings,lambda:True,lambda:True,factory)
   assert calls==['getMe','getWebhookInfo','getUpdates','getWebhookInfo']
   anchor=json.loads(bundle.anchor);receipt=json.loads(bundle.receipt)
   assert (anchor['bot'],anchor['snapshot']['owner'],anchor['cursor'])==(71,86420,123) and receipt['bot']==71 and receipt['cursor']==123 and receipt['cola_vacia'] is True
   assert token.encode() not in bundle.anchor+bundle.receipt and b'SYNTHETIC_OTHER_KEY_NOT_READ_OUT' not in bundle.anchor+bundle.receipt and b'SYNTHETIC_PRIVATE_HISTORY_ONLY' not in bundle.anchor+bundle.receipt
   assert ident.validate(bundle,live,stage,key_bytes,bindings,lambda:True)
   assert all((live/n).read_bytes()==raw and (live/n).stat().st_ino==before[n] for n,raw in data.items())
   prior=len(children)
   for check in (
     lambda:ident.prepare(live,stage,key_bytes,bindings,lambda:True,lambda:False,factory),
     lambda:ident.validate(bundle,live,stage,key_bytes,{**bindings,'stage':'b'*64},lambda:True),
     lambda:ident.validate(ident.Prepared(bundle.anchor,b'x'*32,bundle.receipt),live,stage,key_bytes,bindings,lambda:True)):
    try:check()
    except (ValueError,RuntimeError):pass
    else:raise AssertionError('private identity negative accepted')
   assert len(children)==prior
   (live/'memoria_telegram.json').chmod(0o644)
   try:ident.validate(bundle,live,stage,key_bytes,bindings,lambda:True)
   except (ValueError,RuntimeError):pass
   else:raise AssertionError('unsafe private mode admitted')
   assert all((live/n).read_bytes()==raw and (live/n).stat().st_ino==before[n] for n,raw in data.items())
   print('OWNER_DYNAMIC_IDENTITY_REAL_TLS_PREPARED_71_123_PRIVATE_SOURCE_INODES_PRESERVED_PASS')

  calls.clear();mode[0]='nonempty'
  result=transport('getUpdates',{'limit':1,'timeout':0});assert result==[{}] and private_value not in repr(result)
  calls.clear();mode[0]='webhook'
  result=transport('getWebhookInfo',{});assert result=={'url':'NONEMPTY','pending_update_count':0} and private_value not in repr(result)
  calls.clear();mode[0]='redirect'
  try:transport('getMe',{})
  except b.Held:pass
  else:raise AssertionError('redirect accepted')
  assert calls==['getMe']
  calls.clear();mode[0]='stall';start=time.monotonic();prior=len(children)
  try:b.child_process(python,root,s,sourcepin,pem,capin,'getMe',token.encode(),deadline=.8)
  except b.Held as e:assert str(e)=='Telegram observation deadline exceeded; child reaped'
  else:raise AssertionError('slow child accepted')
  elapsed=time.monotonic()-start
  assert calls==['getMe'] and len(children)==prior+1 and children[-1].poll()==-9 and elapsed<2
  print('OWNER_QUEUE_REAL_TLS_CHILD_DEADLINE_REAP_NO_OFFSET_PRIVATE_OUTPUT_REDACTED_PASS',round(elapsed*1000))
  prior=len(children);helper.write_bytes(s+b'\n')
  try:transport('getMe',{})
  except b.Held:pass
  else:raise AssertionError('helper tamper accepted')
  assert len(children)==prior
  print('OWNER_QUEUE_AUTHORITY_CHANGE_REFUSED_BEFORE_CHILD_PASS')
 finally:
  subprocess.Popen=original;server.shutdown();server.server_close();thread.join(timeout=3)
