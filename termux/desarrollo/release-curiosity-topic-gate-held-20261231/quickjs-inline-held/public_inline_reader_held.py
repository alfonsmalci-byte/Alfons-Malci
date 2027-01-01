"""HELD public inline JavaScript text reader, not Chromium or full DOM.

Caller must authenticate the statically linked core binary and obtain HTML from the existing
public-only HTTP broker. No fetch, external scripts, SPA, secret, browser
profile, form or claim of CSS visibility from this reader.
"""
import hashlib,json,os,re,stat,subprocess,tempfile,time
from html.parser import HTMLParser
from pathlib import Path
MAX_HTML=60_000
MAX_OUTPUT=64*1024
ID=re.compile(r'[A-Za-z0-9_:-]{1,128}\Z')
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
JS_TYPES={'','text/javascript','application/javascript'}
NON_JS={'application/json','application/ld+json'}
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
class Document(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.stack=[];self.ids={};self.buttons={};self.title=[];self.scripts=[];self.handlers=[];self.script=None;self.visibility_uncertain=False
 def handle_starttag(self,tag,attrs):
  require(len(attrs)==len(dict(attrs)),'Atributos repetidos; documento fuera del lector limitado.')
  a=dict(attrs)
  require(tag not in {'noscript','template','textarea','xmp','noembed','noframes','plaintext'},'Contexto inerte o texto especial fuera del lector limitado.')
  require(not any(t=='title' for t,_,_ in self.stack),'Marcado dentro de titulo fuera del lector limitado.')
  if tag in ('style','details','dialog','template') or (tag=='link' and str(a.get('rel') or '').lower()=='stylesheet') or any(k in a for k in ('style','class','hidden','inert','aria-hidden')):self.visibility_uncertain=True
  require(tag not in {'form','iframe','object','embed','base'},'Documento con formulario/origen externo fuera del lector limitado.')
  require(not (tag=='meta' and str(a.get('http-equiv','')).lower()=='refresh'),'Redirección no admitida.')
  ident=a.get('id');kind=''
  if 'id' in a:
   require(type(ident) is str and ID.fullmatch(ident) is not None and ident not in self.ids and len(self.ids)<128,'Identificador de elemento no comprobable.')
   self.ids[ident]=[]
  if tag=='script':
   typ=str(a.get('type') or '').strip().lower()
   require(typ in JS_TYPES|NON_JS,'Módulo o tipo de script no admitido.')
   require('src' not in a and not any(k in a for k in ('async','defer','nomodule')),'Script externo o diferido no ejecutado.')
   require(not any(k.startswith('on') for k in a),'Evento externo no admitido.')
   kind='js' if typ in JS_TYPES else 'data'
   if kind=='js':require(ident is None,'Script con ID fuera del lector limitado.')
   self.script=[]
  else:
   events=[k for k in a if k.startswith('on')]
   if events:
    require(events==['onclick'] and tag=='button' and ident is not None and type(a['onclick']) is str,'Evento no admitido.')
    self.handlers.append((ident,a['onclick']))
   if tag=='input':require(str(a.get('type') or '').lower()=='button' and ident is not None,'Entrada fuera del lector limitado.')
   if tag in ('button','input'):
    require(ident is not None and not any(k in a for k in ('disabled','hidden','form','formaction')),'Botón no comprobable.')
    if tag=='button':require(str(a.get('type') or 'button').lower()=='button','Botón de envío no admitido.')
    self.buttons[ident]=True
    if tag=='input':self.ids[ident].append(str(a.get('value') or ''))
  if tag not in VOID:self.stack.append((tag,ident,kind))
 def handle_startendtag(self,tag,attrs):
  self.handle_starttag(tag,attrs)
  if tag not in VOID:self.handle_endtag(tag)
 def handle_endtag(self,tag):
  if tag in VOID:return
  require(bool(self.stack) and self.stack[-1][0]==tag,'HTML no completamente delimitado; lector limitado retenido.')
  old,ident,kind=self.stack.pop()
  if tag=='script':
   raw=''.join(self.script);self.script=None
   if kind=='js' and raw.strip():self.scripts.append(raw)
   elif kind=='data' and ident is not None:self.ids[ident]=[raw]
 def handle_data(self,data):
  if self.script is not None:self.script.append(data);return
  # Only ID text/title; do not pretend full layout or innerText visibility.
  if any(t in ('style','noscript') for t,_,_ in self.stack):return
  if any(t=='title' for t,_,_ in self.stack):self.title.append(data)
  for _,ident,_ in self.stack:
   if ident is not None:self.ids[ident].append(data)
 def result(self,click=None):
  require(not self.stack and self.script is None,'Documento HTML incompleto.')
  for ident,raw in self.handlers:
   require(ident in self.buttons,'Evento sin botón identificado.')
   self.scripts.append('document.getElementById('+json.dumps(ident)+').onclick=function(event){\n'+raw+'\n};')
  cells={k:''.join(v) for k,v in self.ids.items()}
  title=' '.join(''.join(self.title).split())
  require(0<len(self.scripts)<=16 and all(0<len(x.encode('utf-8'))<=MAX_HTML for x in self.scripts),'Sin scripts inline comprobables, o límite excedido.')
  require(len(title)<=4096 and all(len(v)<=4096 for v in cells.values()),'Texto de elemento fuera de límite.')
  require(click is None or (type(click) is str and 0<len(click.strip())<=80 and not any(ord(c)<32 for c in click)),'Etiqueta de clic no comprobable.')
  if click is not None:require(not self.visibility_uncertain,'Clic retenido: visibilidad CSS o árbol no comprobados.')
  return {'title':title,'ids':cells,'buttons':dict(self.buttons),'scripts':list(self.scripts),'click':None if click is None else click.strip()}
def document(html,click=None):
 require(type(html) is str and 0<len(html.encode('utf-8'))<=MAX_HTML,'HTML público vacío o superior a 60 KB.')
 p=Document();p.feed(html);p.close();return p.result(click)
def stamp(st):return st.st_dev,st.st_ino,st.st_uid,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns
def pinned_fd(path,pin,*,executable=False):
 path=Path(path);require(path.is_absolute() and path.resolve(strict=True)==path and re.fullmatch('[a-f0-9]{64}',pin or '') is not None,'Autoridad del motor no comprobable.')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=path.lstat();require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and 0<st.st_size<=5*1024*1024 and stamp(st)==stamp(z) and (not executable or bool(st.st_mode&stat.S_IXUSR)),'Identidad del motor no comprobada.')
  with os.fdopen(fd,'rb',closefd=False) as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
  require(digest==pin and stamp(st)==stamp(os.fstat(fd))==stamp(path.lstat()),'Motor o biblioteca cambió.')
  return fd,stamp(st)
 except BaseException:os.close(fd);raise
def pairs(xs):
 d={}
 for k,v in xs:
  require(k not in d,'Salida JavaScript repetida.');d[k]=v
 return d
class Authority:
 def __init__(self,binary,binarypin,work):
  self.binary=Path(binary);self.binarypin=binarypin;self.work=Path(work);st=self.work.lstat()
  require(self.work.is_absolute() and self.work.resolve(strict=True)==self.work and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and st.st_uid==os.getuid(),'Directorio aislado no comprobable.')
  self.workid=(st.st_dev,st.st_ino,st.st_uid,st.st_mode)
 def execute(self,fixture):
  st=self.work.lstat();require((st.st_dev,st.st_ino,st.st_uid,st.st_mode)==self.workid,'Directorio aislado cambió.')
  raw=json.dumps(fixture,separators=(',',':'),ensure_ascii=True).encode();require(len(raw)<=256*1024,'Entrada JavaScript fuera de límite.')
  fd,identity=pinned_fd(self.binary,self.binarypin,executable=True)
  try:
   with tempfile.TemporaryDirectory(prefix='luna-public-inline-',dir=self.work) as tmp:
    env={'HOME':tmp,'TMPDIR':tmp,'PATH':'/system/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
    start=time.monotonic()
    p=subprocess.Popen([str(self.binary)],executable=f'/proc/self/fd/{fd}',pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=tmp,start_new_session=True)
    try:out,err=p.communicate(raw,timeout=2.5)
    except subprocess.TimeoutExpired:
     if p.poll() is None:p.kill()
     p.communicate(timeout=2);raise Held('JavaScript interrumpido; proceso recogido.') from None
    finally:
     if p.poll() is None:p.kill();p.wait(timeout=2)
    require(p.returncode==0 and err==b'LUNA_INLINE_JS_KERNEL_SCOPE_PASS\n' and 0<len(out)<=MAX_OUTPUT+1 and time.monotonic()-start<=2.5,'Motor limitado o script no admitido; resultado no comprobado.')
   require(stamp(os.fstat(fd))==identity==stamp(self.binary.lstat()),'Motor cambió durante lectura.')
  finally:
   os.close(fd)
  try:r=json.loads(out,object_pairs_hook=pairs)
  except (ValueError,UnicodeError,RecursionError):raise Held('Salida JavaScript no legible.') from None
  require(type(r) is dict and set(r)=={'title','ids','clicked'} and type(r['title']) is str and len(r['title'])<=4096 and type(r['ids']) is dict and set(r['ids'])==set(fixture['ids']) and all(type(x) is str and len(x)<=4096 for x in r['ids'].values()) and type(r['clicked']) is bool and r['clicked']==(fixture.get('click') is not None),'Salida JavaScript fuera de alcance.')
  return r
 def preflight(self):
  raw={'title':'synthetic','ids':{'value':'pending'},'buttons':{},'scripts':['document.getElementById("value").textContent=String(7*13);'],'click':None}
  require(self.execute(raw)=={'title':'synthetic','ids':{'value':'91'},'clicked':False},'Preflight JavaScript real no comprobado.')
  return True
 def render(self,html,click=None):
  f=document(html,click);r=self.execute(f)
  return {'motor':'QuickJS-NG 0.19.0 / DOM de texto limitado','javascript_ejecutado':True,'scripts_inline':len(f['scripts']),'titulo':r['title'],'texto_ids':r['ids'],'ids_modificados':[n for n in r['ids'] if r['ids'][n]!=f['ids'][n]],'clic_local_ejecutado':r['clicked'],'visibilidad_css_comprobada':False,'red_motor':False,'navegador_completo':False}
