"""Owner-local, read-only Telegram queue proof candidate (HELD).
Never acknowledge an update: no offset, allowed_updates or webhook changes.
No account call is made unless a future authenticated installer explicitly
supplies the owner's existing token locally and a still-closed gate guard.
No CLI, no output of token, bot ID, queue contents or owner data.
"""
import http.client,json,re,ssl,time
from pathlib import Path
from dataclasses import dataclass
HOST='api.telegram.org'
MAX_ID=2**63-2
LIMIT=16384
ALLOWED={'getMe':{},'getWebhookInfo':{},'getUpdates':{'limit':1,'timeout':0}}
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def pairs(values):
 d={}
 for k,v in values:
  require(k not in d,'duplicate response field');d[k]=v
 return d
def token_id(token):
 require(type(token) is str and re.fullmatch(r'[1-9][0-9]{0,18}:[A-Za-z0-9_-]{20,128}',token) is not None,'local Telegram identity unavailable')
 bot=int(token.split(':',1)[0]);require(bot<=MAX_ID,'local bot identity invalid');return bot
def read_reply(raw):
 require(type(raw) is bytes and 0<len(raw)<=LIMIT,'Telegram response unavailable')
 try:
  d=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Held('invalid response')))
 except (UnicodeError,ValueError,RecursionError):raise Held('invalid Telegram response') from None
 require(type(d) is dict and d.get('ok') is True and 'result' in d,'Telegram query not confirmed')
 return d['result']
class Transport:
 def __init__(self,token,cafile):
  self._token=token;self.bot=token_id(token);cafile=Path(cafile)
  require(cafile.is_absolute() and cafile.resolve(strict=True)==cafile and cafile.is_file(),'trusted CA unavailable')
  self._tls=ssl.create_default_context(cafile=str(cafile));require(self._tls.check_hostname and self._tls.verify_mode==ssl.CERT_REQUIRED,'TLS verification')
 @classmethod
 def from_pem(cls,token,raw):
  # The bounded launcher supplies a preverified immutable CA snapshot,
  # rather than permitting the HTTPS child to reopen an ambient cert path.
  require(type(raw) is bytes and 0<len(raw)<=2*1024*1024,'trusted CA snapshot unavailable')
  self=cls.__new__(cls);self._token=token;self.bot=token_id(token)
  try:
   self._tls=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);self._tls.load_verify_locations(cadata=raw.decode('ascii'))
  except (UnicodeError,ssl.SSLError,ValueError):raise Held('trusted CA snapshot invalid') from None
  require(self._tls.check_hostname and self._tls.verify_mode==ssl.CERT_REQUIRED,'TLS verification')
  return self
 def __call__(self,method,payload):
  require(method in ALLOWED and type(payload) is dict and payload==ALLOWED[method] and all(type(v) is int for v in payload.values()),'unapproved Telegram method')
  # Must be run in a separately bounded worker by the eventual installer.
  # No proxy, redirects, retries, getUpdates offset or side-effect endpoint.
  connection=http.client.HTTPSConnection(HOST,443,timeout=4,context=self._tls)
  try:
   connection.set_debuglevel(0);body=json.dumps(payload,separators=(',',':'),ensure_ascii=True).encode()
   connection.request('POST','/bot'+self._token+'/'+method,body,{'Content-Type':'application/json','Accept':'application/json','Connection':'close'})
   r=connection.getresponse();require(r.status==200,'Telegram identity/queue unconfirmed')
   require(r.getheader('Content-Encoding') in (None,'identity'),'unexpected response encoding')
   raw=r.read(LIMIT+1);return read_reply(raw)
  except (OSError,http.client.HTTPException,ValueError,ssl.SSLError):
   raise Held('Telegram identity/queue unconfirmed') from None
  finally:connection.close()

@dataclass(frozen=True)
class Proof:
 bot:int
 cursor:int
 empty:bool
 closed:bool
 elapsed_ms:int

def observe(transport,expected_bot,cursor,guard):
 """Local-only proof. A successful empty check binds the old cursor, not a
 promise that the server queue stays empty. New consumer's first poll must
 omit offset; the existing new receipt does so.
 """
 require(type(expected_bot) is int and 0<expected_bot<=MAX_ID and type(cursor) is int and 0<=cursor<=MAX_ID+1,'legacy numeric identity invalid')
 start=time.monotonic()
 def call(method):
  require(guard() is True,'closed gate or drained consumers not proven')
  result=transport(method,dict(ALLOWED[method]))
  require(guard() is True,'closed gate changed during observation')
  return result
 me=call('getMe')
 require(type(me) is dict and me.get('is_bot') is True and type(me.get('id')) is int and me['id']==expected_bot,'bot identity changed')
 def webhook():
  q=call('getWebhookInfo')
  require(type(q) is dict and q.get('url')=='' and type(q.get('pending_update_count')) is int and q['pending_update_count']==0,'webhook or pending queue held')
 webhook()
 updates=call('getUpdates')
 # Never inspect, hash, print or persist individual updates. A nonempty
 # response means the old delivery boundary is ambiguous and must be held.
 require(type(updates) is list and not updates,'queue not empty; no confirmation sent')
 webhook()
 require(guard() is True,'closed gate changed')
 return Proof(expected_bot,cursor,True,True,round((time.monotonic()-start)*1000))
