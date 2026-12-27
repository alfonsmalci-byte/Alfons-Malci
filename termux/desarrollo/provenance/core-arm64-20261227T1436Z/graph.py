import sys,os,re,subprocess,hashlib,json
from pathlib import Path
p=Path(sys.argv[1]).resolve()
root=(p/'payload/data/data/com.termux/files/usr').resolve()
nodes={}; files={}
for base, dirs, names in os.walk(root,followlinks=False):
 for n in names:
  f=Path(base)/n
  if f.is_symlink() or not f.is_file(): continue
  with f.open('rb') as h:
   if h.read(4)!=b'\x7fELF': continue
  rel=str(f.relative_to(root))
  hdr=subprocess.check_output(['readelf','-h',str(f)],text=True)
  assert re.search(r'Machine:\s+AArch64',hdr),rel
  dy=subprocess.check_output(['readelf','-d',str(f)],text=True)
  ph=subprocess.check_output(['readelf','-l',str(f)],text=True)
  needed=re.findall(r'\(NEEDED\).*?\[([^]]+)\]',dy)
  runpaths=re.findall(r'\((?:RUNPATH|RPATH)\).*?\[([^]]+)\]',dy)
  interp=re.findall(r'Requesting program interpreter:\s*([^]]+)',ph)
  assert not interp or interp==['/system/bin/linker64'],(rel,interp)
  files[rel]=f
  nodes[rel]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'size':f.stat().st_size,'needed':needed,'runpaths':runpaths,'interp':interp}
for rel,node in nodes.items():
 resolved={}; absent=[]
 for lib in node['needed']:
  f=root/'lib'/lib
  if f.exists():
   dest=f.resolve()
   assert dest.is_relative_to(root) and str(dest.relative_to(root)) in nodes,(rel,lib)
   resolved[lib]=str(dest.relative_to(root))
  else: absent.append(lib)
 node['private_lib_candidates']=resolved
 node['not_in_private_lib']=absent
print('ALL_ELF_AARCH64',len(nodes),'canonical_RUNPATH',sum(any('/data/data/com.termux/files/usr/lib' in x for x in v['runpaths']) for v in nodes.values()),'external_needed',sorted({x for v in nodes.values() for x in v['not_in_private_lib']}),flush=True)
for target in ['bin/python3.14','bin/age','bin/runsv']:
 seen=set(); queue=[target]; missing=set()
 while queue:
  x=queue.pop()
  if x in seen:continue
  seen.add(x)
  missing.update(nodes[x]['not_in_private_lib'])
  queue.extend(nodes[x]['private_lib_candidates'].values())
 print(target,'closure',len(seen),'not-private',sorted(missing),flush=True)
(p/'elf-graph.json').write_text(json.dumps(nodes,sort_keys=True,indent=2)+'\n')
