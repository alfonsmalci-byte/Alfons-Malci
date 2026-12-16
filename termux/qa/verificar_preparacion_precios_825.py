# Ensayo de preparación; no ejecuta un instalador ni servicios.
import ast,hashlib,os,pathlib,re
P=pathlib.Path
os.chdir(P(__file__).resolve().parents[2])
def norm(s):return s.rstrip('\n')+'\n'
def h(s):return hashlib.sha256(norm(s).encode()).hexdigest()
def get(p):
 for n in ast.parse(p.read_text()).body:
  if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('BASES','PATCHES'):
   d=ast.literal_eval(n.value)
   return list(d.items()) if n.targets[0].id=='BASES' else [(None,d)]
 raise RuntimeError(p)
root={p.name:norm(p.read_text()) for p in P('.').iterdir() if p.suffix in ('.py','.sh')}
known={(n,h(s)):s for n,s in root.items()}
def apply(n,d):
 if d['base'] is None:return norm(d['nuevo'])
 s=known.get((n,d['base']))
 if s is None:return
 lines=s.splitlines(keepends=True)
 for i,j,v in reversed(d['ediciones']):lines[i:j]=v.splitlines(keepends=True)
 s=''.join(lines)
 assert h(s)==d['final'],n
 return s
state=root.copy()
unresolved={}
for i in range(1,26):
 variants=get(P(f'termux/LUNA-Actualizacion-8.0.{i}.txt'))
 if i==10:
  rec=P('termux/LUNA-Recuperacion-8.0.9-R1.txt')
  if rec.exists():variants=get(rec)+variants
 changed={}
 for key, ds in variants:
  for n,d in ds.items():
   s=apply(n,d)
   if s is not None:
    known[n,h(s)]=s;changed[n]=s;unresolved.pop(n,None)
   elif n not in changed:
    unresolved[n]=(i,d['base'])
 state.update(changed)
 if i==22: state22=state.copy()
 print(i,'available',len(changed),'of',len(set(n for _,ds in variants for n in ds)))
print('unresolved',unresolved)
import difflib,tempfile
def prepare_source(n):
 return P(f'termux/LUNA-Actualizacion-8.0.{n}.txt').read_text()
def prepare(src,root):
 # Compile source, but execute only pure parsing/staging functions and the descriptor.
 parsed=ast.parse(src)
 names={'normalizar','huella','preparar'}
 nodes=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in names or isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='BASES']
 ns={'hashlib':hashlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'prepare','exec'),ns)
 return ns['preparar'](root)
with tempfile.TemporaryDirectory() as d:
 r=P(d)
 for n,s in state22.items():(r/n).write_text(s)
 (r/'memoria.json').write_text('{"synthetic":"unchanged"}')
 (r/'.env').write_text('SYNTHETIC=true')
 ds=lambda:{p.name:p.read_bytes() for p in r.iterdir()}
 def verify_point(s):
  before=ds()
  updates=prepare(s,r)
  assert ds()==before
  return updates
 try:verify_point(prepare_source(25))
 except RuntimeError as err:assert 'requiere Luna 8.0.24' in str(err)
 else:raise AssertionError('skip accepted')
 for i in (23,24,25):
  updates=verify_point(prepare_source(i))
  assert 'luna_resolver.py' not in updates
  for n,s in updates.items():(r/n).write_text(s)
 print('exact_prepare_823_824_825 PASS; skipped predecessor rejected')
 old=(r/'luna_resolver.py').read_text()
 # Both planner and tests use the exact patch defined against repository 8.0.22.
 from subprocess import run
 run(['patch','-o',str(r/'new.py'),str(r/'luna_resolver.py'),str(P('termux/qa/resolver-precios-822.patch').absolute())],capture_output=True,check=True)
 fixed=(r/'new.py').read_text();(r/'new.py').unlink()
 a,b=old.splitlines(keepends=True),fixed.splitlines(keepends=True)
 edits=[(i,j,''.join(b[k:l])) for op,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if op!='equal']
 base={h((r/'sabiduria_luna.py').read_text()):{'luna_resolver.py':{'base':h(old),'final':h(fixed),'ediciones':edits}}}
 src=re.sub(r'^BASES = .+$',lambda _: 'BASES = '+repr(base),prepare_source(25),count=1,flags=re.M)
 assert verify_point(src)=={'luna_resolver.py':fixed}
 (r/'luna_resolver.py').write_text(old+'\n# distinta revisión\n')
 before=ds()
 try:verify_point(src)
 except RuntimeError as err:assert 'Revisión diferente de luna_resolver.py' in str(err) and ds()==before
 else:raise AssertionError('wrong resolver revision accepted')
 assert (r/'memoria.json').read_text()=='{"synthetic":"unchanged"}' and (r/'.env').read_text()=='SYNTHETIC=true'
 print('price_stage_825_exact_base PASS; changed resolver rejected with no writes')
