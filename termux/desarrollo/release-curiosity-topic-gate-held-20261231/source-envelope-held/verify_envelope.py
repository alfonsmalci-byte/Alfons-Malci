"""Offline inspection of unsigned held f334 source envelope. No extraction/install."""
import hashlib, json, os, re, stat, struct, sys, zipfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
SOURCE='f3345b11af390a549a2abf2384f64a4c7b4eaf8d799d1267b80a72f08bc2a13d'
PACKAGE='7044fe852e68550d159043026ec2e504f85c44ed782c30636504a86ec30cb85d'
DELTA='dc0c453d9d472bb276e1800e4e33167cb809d1ac8987270d39eb6b724b9aee2c'
LEDGER='1f5dcf6f7d7691f21477b13abd85406fe1bb403d38b75b8eed2099376c063b6c'
COMPOSITION='61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c'
OLD='81cbfa9eec073cac1e77ce515b116974d760ade234bea1b3e735ef491c570614'
PINS={'metadata/source-map.json':SOURCE,'metadata/package-map.json':PACKAGE,'metadata/delta.literal':DELTA,'metadata/role-ledger.json':LEDGER,'metadata/composition-receipt.json':COMPOSITION}
META='metadata/manifest.json'
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]*[.]py\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')
LIMIT=2*1024*1024; TOTAL=8*1024*1024
ZIP_MAX=5*1024*1024
DATE=(1980,1,1,0,0,0)
GATES=['physical Redmi ARM64 provenance and recursive seals','owner live service and safe rollback','public research and provider cost/privacy','isolated JavaScript navigator','physical voice and remaining language acceptance','durable original signing and distribution authorization']
class Held(ValueError):pass
def require(v,label):
 if not v:raise Held(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def unique(pairs):
 d={}
 for k,v in pairs:
  require(k not in d,'duplicate JSON key');d[k]=v
 return d
def parsed(raw):
 try:v=json.loads(raw,object_pairs_hook=unique)
 except (UnicodeError,json.JSONDecodeError):raise Held('invalid JSON') from None
 require(canon(v)==raw,'noncanonical JSON');return v
def validmap(m,n):
 require(type(m) is dict and len(m)==n and all(type(k) is str and NAME.fullmatch(k) and type(v) is str and HEX.fullmatch(v) for k,v in m.items()),'source map schema')
def read_member(z,info):
 with z.open(info,'r') as f:raw=f.read(info.file_size+1)
 require(len(raw)==info.file_size,'member size')
 return raw
def verify(path,expected_archive=None,return_sources=False):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  before=os.fstat(fd)
  require(stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1 and not before.st_mode&0o022 and 0<before.st_size<=ZIP_MAX,'archive file scope')
  with os.fdopen(fd,'rb',closefd=False) as f:
   zipped=f.read(ZIP_MAX+1);require(len(zipped)==before.st_size,'archive changed')
  after=os.fstat(fd);now=path.lstat()
  identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink)
  require(identity(before)==identity(after)==identity(now),'archive changed')
 finally:os.close(fd)
 h=sha(zipped)
 if expected_archive is not None:require(h==expected_archive,'archive digest')
 import io
 try:
  with zipfile.ZipFile(io.BytesIO(zipped),'r') as z:
   infos=z.infolist();names=[i.filename for i in infos]
   require(len(infos)==212 and len(set(names))==len(names) and not z.comment,'archive member scope')
   require(names==sorted(names),'archive order')
   # This source envelope has no ZIP64, multipart, prepended or trailing
   # data, hidden local members, gaps or data descriptors. Verify exact
   # local-header topology before opening any member.
   require(len(zipped)>=22 and zipped[-22:-18]==b'PK\x05\x06','end record')
   sig,disk,central_disk,on_disk,count,central_size,central_off,comment_len=struct.unpack('<4s4H2IH',zipped[-22:])
   require(disk==central_disk==comment_len==0 and on_disk==count==len(infos) and central_off==z.start_dir and central_off+central_size==len(zipped)-22,'central directory scope')
   pos=0
   for i in infos:
    require(i.header_offset==pos and pos+30<=central_off,'local topology')
    sig,version,flags,method,mtime,mdate,crc,packed,size,nlen,xlen=struct.unpack('<4s5H3I2H',zipped[pos:pos+30])
    require(sig==b'PK\x03\x04' and version==20 and flags==0 and method==zipfile.ZIP_DEFLATED and mtime==0 and mdate==33 and crc==i.CRC and packed==i.compress_size and size==i.file_size and xlen==0,'local header')
    start=pos+30;end=start+nlen
    require(end<=central_off and zipped[start:end]==i.filename.encode('ascii'),'local filename')
    pos=end+packed
   require(pos==central_off,'local directory coverage')
   require(sum(i.file_size for i in infos)<=TOTAL,'archive expanded size')
   for i in infos:
    require(i.orig_filename==i.filename and not i.is_dir() and i.create_system==3 and i.external_attr==(stat.S_IFREG|0o600)<<16 and i.compress_type==zipfile.ZIP_DEFLATED and i.flag_bits==0 and not i.extra and not i.comment and i.date_time==DATE and 0<i.file_size<=LIMIT,'member metadata')
   by={i.filename:i for i in infos}
   require(set(PINS)|{META}<=set(by),'metadata missing')
   blobs={n:read_member(z,by[n]) for n in PINS}
   require(all(sha(b)==PINS[n] for n,b in blobs.items()),'metadata digest')
   source=parsed(blobs['metadata/source-map.json']);validmap(source,206)
   package=parsed(blobs['metadata/package-map.json']);require(set(package)=={'old','new'},'package map')
   validmap(package['old'],112);require(sha(canon(package['old']))==OLD and package['new']==source,'package/source mismatch')
   roles=parsed(blobs['metadata/role-ledger.json'])
   require(roles.get('canonical_product_map_sha256')==SOURCE and roles.get('schema')=='luna-release-role-ledger-HELD-v1','ledger authority')
   role=roles['roles'];require(set(role)==set(source),'role scope')
   expected={}
   counts={'runtime':0,'verification':0}
   for n,h in source.items():
    r=role[n];require(set(r)=={'role','sha256'} and r['sha256']==h,'role digest')
    section={'operational-or-support':'runtime','verification-only':'verification'}.get(r['role']);require(section is not None,'role type')
    counts[section]+=1;expected[section+'/'+n]=h
   require(counts=={'runtime':77,'verification':129},'role count')
   require(set(names)==set(expected)|set(PINS)|{META},'unapproved member')
   manifest=parsed(read_member(z,by[META]))
   fields={'schema','held','signed','installable','source_map','package_map','delta','role_ledger','composition','qa','pending','members'}
   require(set(manifest)==fields and manifest['schema']=='luna-source-envelope-HELD-v1' and manifest['held'] is True and manifest['signed'] is False and manifest['installable'] is False,'release hold')
   require([manifest[x] for x in ('source_map','package_map','delta','role_ledger','composition')]==[SOURCE,PACKAGE,DELTA,LEDGER,COMPOSITION],'manifest pins')
   require(manifest['qa']=={'commit':'3afe8f50078380f71132c78f5e224a6547ca415e','run':53043681695,'jobs':[164249005815,164249006166]} and manifest['pending']==GATES,'gate state')
   require(set(manifest['members'])==set(expected)|set(PINS),'manifest member scope')
   sources={}
   for n,h in {**expected,**PINS}.items():
    raw=blobs[n] if n in blobs else read_member(z,by[n])
    require(sha(raw)==h and manifest['members'][n]=={'size':len(raw),'sha256':h},'member digest or size')
    if n in expected:sources[n.split('/',1)[1]]=raw
   require({n:sha(b) for n,b in sources.items()}==source,'flat reconstruction')
   if return_sources:return sources
   return {'archive_sha256':sha(zipped),'bytes':len(zipped),'members':len(names),'runtime_sources':77,'verification_sources':129,'source_map':SOURCE,'package_map':PACKAGE,'delta':DELTA,'role_ledger':LEDGER,'signed':False,'installable':False,'held':True}
 except (zipfile.BadZipFile,RuntimeError,KeyError,TypeError,AttributeError,UnicodeError,struct.error) as e:
  raise Held('invalid archive') from None
if __name__=='__main__':
 require(len(sys.argv) in (2,3),'arguments')
 print(json.dumps(verify(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None),sort_keys=True))
