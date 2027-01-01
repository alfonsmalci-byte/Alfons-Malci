"""Actual HTTPS handshake and JSON request/redirect contrast, loopback only.
No Telegram DNS, token or account; generated lab CA and synthetic token.
"""
import json,ssl,socket,subprocess,tempfile,threading,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import owner_queue_observe_held as q
with tempfile.TemporaryDirectory(prefix='luna-queue-tls-lab-') as name:
 root=Path(name);key=root/'key.pem';cert=root/'cert.pem'
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=api.telegram.org','-addext','subjectAltName=DNS:api.telegram.org','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
 calls=[];mode=['ok'];token='71:'+'s'*35
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
   assert self.path.startswith('/bot'+token+'/')
   method=self.path.rsplit('/',1)[1]
   assert body==q.ALLOWED[method] and all(type(v) is int for v in body.values())
   calls.append(method)
   if mode[0]=='redirect':
    self.send_response(302);self.send_header('Location','https://example.invalid/forbidden');self.end_headers();return
   if mode[0]=='nonempty' and method=='getUpdates':result=[{'synthetic':'NOT_PRINTED'}]
   else:result={'getMe':{'id':71,'is_bot':True},'getWebhookInfo':{'url':'','pending_update_count':0},'getUpdates':[]}[method]
   data=json.dumps({'ok':True,'result':result}).encode()
   self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key);server.socket=ctx.wrap_socket(server.socket,server_side=True)
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 original=socket.create_connection
 def local(address,*a,**kw):
  assert address==('api.telegram.org',443),'attempt beyond lab endpoint'
  return original(('127.0.0.1',server.server_port),*a,**kw)
 socket.create_connection=local
 try:
  transport=q.Transport(token,cert)
  proof=q.observe(transport,71,123,lambda:True)
  assert proof.empty and calls==['getMe','getWebhookInfo','getUpdates','getWebhookInfo']
  calls.clear();mode[0]='nonempty'
  try:q.observe(transport,71,123,lambda:True)
  except q.Held:pass
  else:raise AssertionError('nonempty accepted')
  assert calls==['getMe','getWebhookInfo','getUpdates']
  calls.clear();mode[0]='redirect'
  try:q.observe(transport,71,123,lambda:True)
  except q.Held:pass
  else:raise AssertionError('redirect accepted')
  assert calls==['getMe']
  print('OWNER_QUEUE_REAL_TLS_LOOPBACK_EMPTY_NONEMPTY_REDIRECT_NO_OFFSET_PASS')
 finally:
  socket.create_connection=original;server.shutdown();server.server_close();thread.join(timeout=3)
