import email.message, importlib, io, json, socket, sys, threading, urllib.request, urllib.response
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import baseline, luna_divisas
NOW=1798123200
QUESTION='Cuantos euros son 5000 lek'
GOOD='5000 ALL ≈ 55,85344057 EUR'
ERR='No pude obtener una cotización reciente válida.'
orig_build=urllib.request.build_opener
orig_open=urllib.request.urlopen
class Fixture:
 def __init__(self,mode='ok',code=302):self.calls=[];self.closed=[];self.mode=mode;self.code=code;self.clock=0
 def request(self,req):
  self.calls.append((req.full_url, req.get_method(), req.data, tuple(sorted(k.lower() for k,v in req.header_items()))))
  h=email.message.Message();code=200;date=NOW;body=None
  if self.mode in ('http','https','same') and req.full_url==luna_divisas.URL:
   code=self.code;h['Location']=('https://open.er-api.com/v6/other/EUR' if self.mode=='same' else self.mode+'://different-origin.invalid/external');body=b''
  if self.mode=='429':code=429;body=b'';h['Retry-After']='1200'
  if self.mode=='stale':date=NOW-49*3600
  if self.mode=='future':date=NOW+301
  if self.mode=='oversize':body=b'x'*65537
  if self.mode=='malformed':body=b'{bad'
  if body is None:body=json.dumps({'result':'success','base_code':'EUR','time_last_update_unix':date,'rates':{'EUR':1,'ALL':89.52}}).encode()
  f=self
  class Body(io.BytesIO):
   def close(self):
    if not self.closed:f.closed.append(True)
    super().close()
  r=urllib.response.addinfourl(Body(body),h,req.full_url,code);r.msg='fixture';return r
 def build(self,*args):
  f=self
  class H(urllib.request.HTTPHandler):
   def http_open(self,r):return f.request(r)
  class S(urllib.request.HTTPSHandler):
   def https_open(self,r):return f.request(r)
  return orig_build(*args,H(),S()) if any(isinstance(x,urllib.request.ProxyHandler) for x in args) else orig_build(urllib.request.ProxyHandler({}),*args,H(),S())
 def urlopen(self,req,timeout=0):return self.build().open(req,timeout=timeout)
 def mono(self):return self.clock
 def reply(self,mod,t=0,q=QUESTION):
  self.clock=t
  return mod.responder(q,ahora=NOW+t)
 def verify(self):
  assert all(x[0]==luna_divisas.URL and x[1]=='GET' and x[2] is None and set(x[3])=={'accept','host','user-agent'} for x in self.calls),self.calls
  assert len(self.closed)==len(self.calls),(len(self.closed),len(self.calls))
 def context(self):
  return patch.multiple(urllib.request,build_opener=self.build,urlopen=self.urlopen)
def no_socket(*a,**k):raise AssertionError('socket forbidden in fixture')
results=[]
with patch.object(socket,'socket',side_effect=no_socket):
 for mode in ('http','https','same'):
  for code in (301,302,303,307,308):
   b=importlib.reload(baseline);f=Fixture(mode,code)
   with f.context():assert f.reply(b).startswith(GOOD) and len(f.calls)==2
   c=importlib.reload(luna_divisas);f=Fixture(mode,code)
   with f.context(),patch.object(c.time,'monotonic',f.mono):
    assert f.reply(c).startswith(ERR) and f.reply(c,1).startswith(ERR) and len(f.calls)==1
   f.verify();results.append(('redirect',mode,code,'baseline followed; candidate refused, closed'))
 for mode in ('429','stale','future','oversize','malformed'):
  c=importlib.reload(luna_divisas);f=Fixture(mode)
  with f.context(),patch.object(c.time,'monotonic',f.mono):
   for t in (0,1,899,900,1200,3599):assert f.reply(c,t).startswith(ERR)
   assert len(f.calls)==1
   f.mode='ok';assert f.reply(c,3600).startswith(GOOD);assert len(f.calls)==2
  f.verify();results.append(('backoff',mode,'one in first hour; next valid accepted'))
 b=importlib.reload(baseline);f=Fixture('429')
 with f.context():
  for t in (0,1,899,900,901,1799,1800):assert f.reply(b,t).startswith(ERR)
 assert len(f.calls)==7;results.append(('baseline429','7/7 attempted'))
 c=importlib.reload(luna_divisas);f=Fixture()
 with f.context(),patch.object(c.time,'monotonic',f.mono):
  assert 'ALL de hoy' in f.reply(c,0,'Cuantos euros son 5000 lek viejos') and not f.calls
  assert f.reply(c,0).startswith(GOOD)
  for t in (1,900,1200,3599):assert f.reply(c,t).startswith(GOOD)
  assert len(f.calls)==1
  assert f.reply(c,3600).startswith(GOOD) and len(f.calls)==2
 f.verify();results.append(('good','exact unchanged, 2 requests, old lek zero'))
 c=importlib.reload(luna_divisas);f=Fixture()
 with f.context(),patch.object(c.time,'monotonic',f.mono):
  with ThreadPoolExecutor(max_workers=8) as pool:out=list(pool.map(lambda i:c.responder(QUESTION,ahora=NOW),range(16)))
  assert all(x.startswith(GOOD) for x in out) and len(f.calls)==1
 f.verify();results.append(('concurrency','16 callers; one transport'))
 c=importlib.reload(luna_divisas);f=Fixture()
 with f.context(),patch.object(c.time,'monotonic',f.mono):
  assert f.reply(c).startswith(GOOD)
  assert c.responder(QUESTION,ahora=NOW+49*3600).startswith(ERR) and len(f.calls)==1
 f.verify();results.append(('clock_jump','stale never rendered'))
 for result in results:print(json.dumps(result,ensure_ascii=False))
 print('PASS',len(results),'synthetic cases; actual urllib redirects, no socket')
