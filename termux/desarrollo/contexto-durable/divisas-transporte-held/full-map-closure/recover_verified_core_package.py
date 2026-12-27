"""Static recovery of previously verified exact private QA bytes; never imports or executes the payload."""
import ast,base64,hashlib,io,json,os,pathlib,stat,sys,zipfile
assert sys.flags.isolated and len(sys.argv)==3
D=pathlib.Path(sys.argv[1]);B=pathlib.Path(sys.argv[2]);h=lambda b:hashlib.sha256(b).hexdigest()
assert h(B.read_bytes())=='5a0014e998c203e82ea15b3ba95230d14634eefe5aef7fc7c110c0924e48814f'
mod=ast.parse(B.read_bytes());nodes=[n for n in mod.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='supervisor_spec'];assert len(nodes)==1
call=nodes[0].value;assert isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr=='loads' and len(call.args)==1
spec=json.loads(ast.literal_eval(call.args[0]));assert spec['manual_sha256']=='b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1' and len(spec['components'])==1
old=D/'Luna-8.0.44-Phase-Guard-HELD-QA.py';raw=old.read_bytes();assert h(raw)==spec['manual_sha256'] and len(raw)==3071879 and old.stat().st_nlink==1

def unpack(raw):
 s=raw.decode();a={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(s).body if isinstance(n,ast.Assign)};body=base64.b64decode(a['PAYLOAD'],validate=True);assert h(body)==a['PAYLOAD_SHA']
 with zipfile.ZipFile(io.BytesIO(body)) as z:
  assert set(z.namelist())==set(a['PINS']) and len(z.namelist())==len(a['PINS']) and all(i.create_system==3 and stat.S_ISREG(i.external_attr>>16) and stat.S_IMODE(i.external_attr>>16)==0o600 and i.compress_type==zipfile.ZIP_DEFLATED for i in z.infolist());data={n:z.read(n) for n in z.namelist()};assert all(h(v)==a['PINS'][n] for n,v in data.items())
 return s,a,body,data

def pack(data):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,v in sorted(data.items()):
   i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 return b.getvalue()

def repl(s,old,new):
 assert s.count(old)==1,(old[:50],s.count(old));return s.replace(old,new,1)

def envelope(s,a,data,body,more=()):
 pins={n:h(v) for n,v in sorted(data.items())}
 for old,new in [(repr(a['PINS']),repr(pins)),(repr(a['PAYLOAD_SHA']),repr(h(body))),(repr(a['PAYLOAD']),repr(base64.b64encode(body).decode())),*more]:s=repl(s,old,new)
 compile(s,'pinned-static-envelope','exec');return s.encode()

def save(p,data,expected):
 assert h(data)==expected
 if p.exists():assert not p.is_symlink() and p.read_bytes()==data
 else:
  fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 assert p.stat().st_nlink==1 and stat.S_IMODE(p.stat().st_mode)==0o600 and h(p.read_bytes())==expected
s,a,body,data=unpack(raw);assert h(body)=='1f053d40a3e463d7fa80927d51be8b5892af1c183e4924cb76bd3283fefa4d65' and pack(data)==body
c=spec['components'][0];n=c['name'];assert n=='run_script_env_gate_qa.py' and h(data[n])==c['base_sha256']=='de9813fd6881e89b07d90e362c7bc6c9c54b228782b44eefd6d4cee2253fc5d9';orig=data[n].decode();new=orig
for x,y in c['replacements']:new=repl(new,x,y)
inv=new
for x,y in reversed(c['replacements']):inv=repl(inv,y,x)
assert inv==orig and h(new.encode())==c['candidate_sha256']=='cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367';compile(new,n,'exec')
prior=dict(data);data[n]=new.encode();inner=data['__main__.py'].decode();data['__main__.py']=repl(inner,c['base_sha256'],c['candidate_sha256']).encode();assert {k for k in data if data[k]!=prior[k]}=={n,'__main__.py'}
body2=pack(data);assert len(body2)==2299103 and h(body2)=='7e8edcda676a123e1ef1381246e9bec5985b2389cd46755a6029ab2700eb6968';r2=envelope(s,a,data,body2);assert len(r2)==3072791
save(D/'Luna-8.0.44-Phase-Supervisor-Guard-HELD-QA.py',r2,'85339087e4be48b84fe42b91bbcc823cd3028a2d570fe8658326bfd23a7bae52')
s2,a2,body2x,d2=unpack(r2);assert body2==body2x and d2==data
removed={'embedded_vision_phase_qa.py','objeto_worker_encoded_arm64_qa.b64'};d3={k:v for k,v in d2.items() if k not in removed};assert len(d3)==19 and len(d2)==21 and all(d3[k]==d2[k] for k in d3)
assert h(d3['delta.literal'])=='3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6' and h(d3['manual_1126_installed_maps.json'])=='344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716' and h(d3['ocr-LICENSE.txt'])=='cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'
body3=pack(d3);assert len(body3)==2290585 and h(body3)=='5b6c7366e1e1c88e15a660de17ec38a6dac435bb59c6446458cda6d3606723dd'
r3=envelope(s2,a2,d3,body3,[('("--verificar-paquete","--check","--abrir","--abrir-vision")','("--verificar-paquete","--check","--abrir")'),('        from embedded_vision_phase_qa import options\n',''),('**options(mode,data)','vision_selected=False')]);assert len(r3)==3061161
save(D/'Luna-8.0.44-Core-Compatibility-HELD-QA.py',r3,'ede5a6d54900e9285a1100cac99a1bd25492774f3b3708bab754756856deeb63')
# Outer user-compatible ZIP unchanged, one exact private-code member.
b=io.BytesIO();name='Luna-8.0.44-Instalador.py'
with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 i=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,r3,compresslevel=9)
r4=b.getvalue();assert len(r4)==2312605
with zipfile.ZipFile(io.BytesIO(r4)) as z:assert z.namelist()==[name] and z.read(name)==r3
save(D/'Luna-8.0.44-Actualizacion.zip',r4,'e34b9228b56d54b87583b621f1d4db1f08c58fd661b506125c688cd2bbbf813a')
assert h(old.read_bytes())==spec['manual_sha256'];print('EXACT_PREVIOUSLY_TESTED_CORE_AND_OUTER_ZIP_RECOVERED',h(r2),h(r3),h(r4),sep='\n')
