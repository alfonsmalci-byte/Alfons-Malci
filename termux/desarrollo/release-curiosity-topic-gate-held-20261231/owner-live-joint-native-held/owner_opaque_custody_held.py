"""HELD QA only: metadata custody of unreviewed sources and recursive seals.
No unknown file content read, copied, hashed, imported, or executed. Only
known public flat source bytes and the seal manifest are read; manifest
claims about opaque bytes are not authority. No production installer.
"""
import os,stat,sys,hmac,json,hashlib
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_actual_descriptor_qa as d
import owner_joint_transaction as j
import owner_wrapper_exchange as wx
SCHEMA='LUNA-OPAQUE-METADATA-CUSTODY-HELD-V1'
MAX_FILE_META=64*1024*1024;MAX_TREE_META=256*1024*1024
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
def auth(key,raw):return hmac.digest(key,b'LUNA-OPAQUE-METADATA-CUSTODY-HELD-V1\0'+raw,'sha256')
def meta(st,*,relocated=False):
 # A rename may alter only the relocated directory's ctime. Its inode,
 # mode, directory size/mtime, and every descendant's full metadata bind.
 return [st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns]+([] if relocated else [st.st_ctime_ns])
def regular(st):
 require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and 0<=st.st_size<=MAX_FILE_META,'opaque metadata type/mode/bound')
def allowed_known(known,old,new,*,previous=False):
 require(type(known) is dict and len(known)<=g.MAX_ENTRIES,'known source map')
 require(all('/' not in n and d.safe_legacy_relative(n,h,old,new,previous=previous) for n,h in known.items()),'known public provenance')
def top(root,known,old,new):
 allowed_known(known,old,new)
 require(set(old)<=set(known),'known managed source missing')
 with g.directory(root) as fd:
  names=os.listdir(fd);require(len(names)<=2048 and len(names)==len(set(names)),'root entries bound')
  executable={n for n in names if n.endswith(('.py','.sh'))};require(set(known)<=executable and len(executable)<=g.MAX_ENTRIES,'root executable scope')
  opaque=executable-set(known);require(not opaque&set(new),'opaque collides with managed destination')
  shadow=set(sys.stdlib_module_names)|{'sitecustomize','usercustomize','conftest'}
  require(all(g.TOP.fullmatch(n) and not (n.endswith('.py') and Path(n).stem in shadow) for n in executable),'opaque executable name')
  # Refuse foreign importable binaries or packages without opening them.
  for n in names:
   require(not n.endswith(('.pyc','.pyo','.so','.pyd','.dylib','.dll')),'foreign importable binary')
   if n in shadow|{Path(x).stem for x in executable if x.endswith('.py')}:
    q=os.stat(n,dir_fd=fd,follow_symlinks=False);require(not (stat.S_ISDIR(q.st_mode) or stat.S_ISLNK(q.st_mode)),'shadow path')
  seen={};total=0
  for n in sorted(executable):
   st=os.stat(n,dir_fd=fd,follow_symlinks=False);regular(st);total+=st.st_size;require(total<=MAX_TREE_META,'root source size bound')
   if n in known:
    raw,mode,ident=g.read_at(fd,n,g.MAX_FILE);require(g.sha(raw)==known[n] and meta(ident)==meta(st),'known source bytes')
   # For opaque entries this is the only file operation, no open().
   seen[n]=meta(st)
  require({n for n in os.listdir(fd) if n.endswith(('.py','.sh'))}==executable,'root names changed')
  for n,m in seen.items():require(meta(os.stat(n,dir_fd=fd,follow_symlinks=False))==m,'root source metadata changed')
 return {'known':dict(known),'metadata':seen,'opaque':sorted(opaque)}
def tree(path,known,old,new,*,previous=False,want_version=None):
 allowed_known(known,old,new,previous=previous);path=Path(path)
 if not os.path.lexists(path):
  require(previous and not known,'required seal absent');return None
 with g.directory(path) as rootfd:
  initial=os.fstat(rootfd);manifest,mode,mi=g.read_at(rootfd,'manifest.json',g.MAX_MANIFEST);m=g.parse_manifest(manifest)
  require(want_version is None or m['version']==want_version,'seal version')
  listed=m['files'];require(set(known)<=set(listed) and all(listed[n]==h for n,h in known.items()),'known seal manifest coverage')
  dirs={q for n in listed for q in ('/'.join(n.split('/')[:i]) for i in range(1,len(n.split('/'))))};require(len(dirs)<=g.MAX_ENTRIES,'seal directory bound')
  require(all(not n.startswith('.') and all(not p.startswith('.') for p in n.split('/')) for n in listed),'hidden seal path')
  files={};found_dirs={};total=0
  def walk(fd,prefix=''):
   nonlocal total
   names=os.listdir(fd);require(len(names)<=g.MAX_ENTRIES+1 and len(names)==len(set(names)),'seal entry bound')
   for n in sorted(names):
    rel=prefix+n
    if rel=='manifest.json':continue
    require(g.safe_relative(rel),'seal path')
    st=os.stat(n,dir_fd=fd,follow_symlinks=False)
    if stat.S_ISDIR(st.st_mode):
     require(rel in dirs,'unlisted seal directory');g.owner_dir(st);child=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
     try:
      require(meta(os.fstat(child))==meta(st),'seal directory changed');found_dirs[rel]=meta(st);walk(child,rel+'/')
      require(meta(os.fstat(child))==meta(st)==meta(os.stat(n,dir_fd=fd,follow_symlinks=False)),'seal directory changed')
     finally:os.close(child)
    else:
     require(rel in listed,'unlisted seal file');regular(st);total+=st.st_size;require(total<=MAX_TREE_META,'seal size bound')
     if rel in known:
      raw,mode2,st2=g.read_at(fd,n,g.MAX_FILE);require(g.sha(raw)==known[rel] and meta(st2)==meta(st),'known seal bytes')
     # Opaque member: do NOT open or compare manifest hash to bytes.
     files[rel]=meta(st)
   require(set(os.listdir(fd))==set(names),'seal names changed')
  walk(rootfd)
  require(set(files)==set(listed) and set(found_dirs)==dirs,'incomplete seal manifest')
  raw2,mode2,mi2=g.read_at(rootfd,'manifest.json',g.MAX_MANIFEST)
  require(raw2==manifest and mode2==mode and meta(mi2)==meta(mi) and meta(os.fstat(rootfd))==meta(initial),'seal changed')
  return {'version':m['version'],'root':meta(initial,relocated=True),'manifest':{'sha':g.sha(manifest),'metadata':meta(mi)},'known':dict(known),'files':files,'dirs':found_dirs,'opaque':sorted(set(files)-set(known))}
def synthetic_scope(layout):
 require(layout.check() and layout.home.parent.name.startswith('luna-runsv-bank-native-held.') and layout.root==layout.home/'luna' and layout.home!=Path('/data/data/com.termux/files/home'),'synthetic fixture only')
 require(j.read(layout.root/'.luna_synthetic_fixture_ONLY',64)==b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n','synthetic marker')
 return True
def scope(layout,gate,fd,token):
 synthetic_scope(layout);j.verify_locks(layout.root,token);return wx.gate_identity(layout,gate,fd)
def vault(layout):return layout.home/'.luna-release'/'opaque-vault-held'
def key_identity(layout,key,keypin):
 wx.check_key(key,keypin);m,b=wx.get(layout.home/'.luna-release'/'authority.key',32,0o600);require(hmac.compare_digest(b,key),'local authority');return m
def prepare(layout,gate,fd,token,key,keypin,old,new,known_live,known_prev):
 gateid=scope(layout,gate,fd,token);k=key_identity(layout,key,keypin);v=vault(layout);require(not os.path.lexists(v),'opaque vault already present')
 live=top(layout.root,known_live,old,new)
 active=tree(layout.root/g.SEALS[0],known_live,old,new,want_version='8.0.43');prev=tree(layout.root/g.SEALS[1],known_prev,old,new,previous=True)
 require(active is not None,'active seal missing')
 # Known source mode/size match live source, but distinct inode is expected.
 require(all(active['files'][n][4]==live['metadata'][n][4] and active['files'][n][6]==live['metadata'][n][6] for n in known_live),'known seal/live metadata mismatch')
 wx.mk(v);doc={'schema':SCHEMA,'held':True,'layout':j.normal(layout.identities),'gate':gateid,'key':k,'vault':wx.d_id(v),'old_map':old,'new_map':new,'live':live,'seals':{g.SEALS[0]:active,g.SEALS[1]:prev}}
 raw=j.canon(doc);require(len(raw)<=g.MAX_MANIFEST,'vault receipt bound');wx.put(v/'journal.json',raw,0o600);wx.put(v/'journal.tag',auth(key,raw),0o600)
 load(layout,gate,fd,token,key,keypin);return j.sha(raw)
def authority_readonly(layout,gateid,key,keypin):
 synthetic_scope(layout);v=vault(layout);raw=j.read(v/'journal.json',g.MAX_MANIFEST);tag=j.read(v/'journal.tag',32)
 require(len(tag)==32 and hmac.compare_digest(tag,auth(key,raw)),'opaque custody HMAC');doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(j.canon(doc)==raw and set(doc)=={'schema','held','layout','gate','key','vault','old_map','new_map','live','seals'} and doc['schema']==SCHEMA and doc['held'] is True and doc['layout']==j.normal(layout.identities) and doc['gate']==gateid and doc['vault']==wx.d_id(v) and doc['key']==key_identity(layout,key,keypin),'opaque custody scope')
 require(j.read(v/'journal.json',g.MAX_MANIFEST)==raw and j.read(v/'journal.tag',32)==tag,'vault authority changed');return doc

def authority(layout,gate,fd,token,key,keypin):return authority_readonly(layout,scope(layout,gate,fd,token),key,keypin)

def load(layout,gate,fd,token,key,keypin):
 doc=authority(layout,gate,fd,token,key,keypin);v=vault(layout);raw=j.canon(doc);tag=auth(key,raw)
 require(top(layout.root,doc['live']['known'],doc['old_map'],doc['new_map'])==doc['live'],'opaque live metadata changed')
 states={}
 for n,expected in doc['seals'].items():
  root=layout.root/n;arch=v/n;present=[p for p in (root,arch) if os.path.lexists(p)]
  if expected is None:require(not present,'unexpected absent old seal');states[n]='absent';continue
  require(len(present)==1,'ambiguous original seal location')
  got=tree(present[0],expected['known'],doc['old_map'],doc['new_map'],previous=n!=g.SEALS[0],want_version=expected['version'])
  require(got==expected,'opaque recursive seal metadata changed');states[n]='live' if present[0]==root else 'vault'
 require(j.read(v/'journal.json',g.MAX_MANIFEST)==raw and j.read(v/'journal.tag',32)==tag,'vault journal changed');return doc,states

def transition(layout,gate,fd,token,key,keypin,target,checkpoint=lambda _:None):
 require(target in ('vault','live'),'custody direction');v=vault(layout)
 for n in g.SEALS:
  doc,states=load(layout,gate,fd,token,key,keypin)
  if states[n] in ('absent',target):continue
  src,dst=(layout.root,v) if target=='vault' else (v,layout.root)
  with g.directory(src) as sf,g.directory(dst) as df:g.move_noreplace(sf,n,df,n)
  newdoc,newstates=load(layout,gate,fd,token,key,keypin);require(newdoc==doc and newstates[n]==target,'custody move not verified');checkpoint(n)
 doc,states=load(layout,gate,fd,token,key,keypin);require(all(x in ('absent',target) for x in states.values()),'custody phase');return True

def public_counts(doc):
 # Categorical only; never export the private receipt or any opaque path/hash.
 return {'top_opaque':len(doc['live']['opaque']),'active_manifest_entries':len(doc['seals'][g.SEALS[0]]['files']),'active_opaque':len(doc['seals'][g.SEALS[0]]['opaque']),'opaque_bytes_verified':False,'installation_authorized':False}
