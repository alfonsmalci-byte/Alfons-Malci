import sys,concurrent.futures,hashlib,json,re,subprocess,tarfile,urllib.parse,io,os
from pathlib import Path
p=Path(sys.argv[1]).resolve()
def verify(path, n, sha=None):
 b=path.read_bytes()
 assert len(b)==n,(path.name,len(b),n)
 a=hashlib.sha256(b).hexdigest()
 assert sha is None or a==sha,(path.name,a,sha)
 return a
def download(url,dest,n,sha=None):
 assert url.startswith('https://')
 subprocess.run(['curl','-q','--proto','=https','--proto-redir','=https','-fLsS','--max-time','90','--max-filesize',str(n),url,'-o',str(dest)],check=True)
 return verify(dest,n,sha)
pins=json.loads((p/'arm-pins.json').read_text())
assert len(pins)==22
out=p/'debs';out.mkdir(mode=0o700,exist_ok=True)
base='https://packages.termux.dev/apt/termux-main/'
prefix='data/data/com.termux/files/usr'
def fetch(name, pin):
 assert name==pin['Package'] and re.fullmatch(r'pool/main/[a-z0-9+.-]+/[a-z0-9+.-]+/[A-Za-z0-9._:+~-]+\.deb',pin['Filename'])
 dest=out/(name+'.deb'); sha=verify(dest,int(pin['Size']),pin['SHA256']) if dest.is_file() else download(base+urllib.parse.quote(pin['Filename'],safe='/:+~'),dest,int(pin['Size']),pin['SHA256'])
 for key in ('Package','Version','Architecture'):
  assert subprocess.check_output(['dpkg-deb','-f',str(dest),key],text=True).strip()==pin[key]
 # Verify path namespace before extracting any signed package; only ordinary
 # entries, directories and links in the Termux path. No scripts executed.
 tb=subprocess.check_output(['dpkg-deb','--fsys-tarfile',str(dest)])
 assert len(tb)<80_000_000
 with tarfile.open(fileobj=io.BytesIO(tb),mode='r:') as tar:
  members=tar.getmembers(); total=0; paths=set()
  for m in members:
   x=m.name.removeprefix('./').rstrip('/')
   if x in ('','.'): assert m.isdir(); continue
   assert not x.startswith('/') and '..' not in x.split('/') and x not in paths,(name,x)
   paths.add(x)
   assert x==prefix or x.startswith(prefix+'/') or (prefix.startswith(x+'/') and m.isdir()),(name,x)
   assert m.isdir() or m.isfile() or m.issym() or m.islnk(),(name,x)
   if m.islnk():
    target=m.linkname.removeprefix('./')
    assert target.startswith(prefix+'/') and '..' not in target.split('/'),(name,x,target)
   if m.isfile(): total+=m.size
  return {'members':len(members),'expanded_files_bytes':total,'deb_bytes':int(pin['Size']),'sha256':sha}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 fut={n:pool.submit(fetch,n,v) for n,v in pins.items()}
 result={n:f.result() for n,f in fut.items()}
assert len(result)==22
print('ALL_22_ARM_DEB_PINS_CONTROL_AND_NAMESPACE_PASS',sum(x['deb_bytes'] for x in result.values()),sum(x['expanded_files_bytes'] for x in result.values()),flush=True)
(p/'package-inspection.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
# No install scripts; payload extraction regular files and package links only.
root=p/'payload';root.mkdir(mode=0o700)
for n in sorted(pins):
 subprocess.run(['dpkg-deb','-x',str(out/(n+'.deb')),str(root)],check=True)
runtime=root/prefix
for name in ('python3.14','age','runsv'):
 e=runtime/'bin'/name
 assert e.is_file() and not e.is_symlink()
 hdr=subprocess.check_output(['readelf','-h',str(e)],text=True)
 assert re.search(r'Machine:\s+AArch64',hdr)
 print('ARM64_ENTRY_ELF_NOT_EXECUTED',name,hashlib.sha256(e.read_bytes()).hexdigest(),e.stat().st_size,flush=True)
# Verify direct DT_NEEDED of three executable entries (full transitive graph
# considered separately, not implied by direct check).
for name in ('python3.14','age','runsv'):
 e=runtime/'bin'/name
 print(name,subprocess.check_output(['readelf','-d',str(e)],text=True).splitlines(),flush=True)
