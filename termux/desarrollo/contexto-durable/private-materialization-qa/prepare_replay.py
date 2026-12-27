import yaml,re,pathlib,hashlib,tarfile,json,os
P=pathlib.Path('.').resolve();src=P/'source';inputs=P/'inputs';cache=inputs/'cache';work=P/'work';bin=inputs/'bin';bin.mkdir(exist_ok=True,mode=0o700)
a=yaml.safe_load((src/'.github/actions/luna-termux-exact-stage/action.yml').read_text())['runs']['steps']; w=yaml.safe_load((src/'.github/workflows/luna-termux-manual-independent-pin-qa.yml').read_text())['jobs']['exact-source']['steps'];assert len(a)==14 and len(w)==13
with tarfile.open(inputs/'manual-kit.tar') as t:
 for m in t.getmembers(): assert (m.isfile() or m.isdir()) and m.name.startswith('termux') and '..' not in pathlib.PurePosixPath(m.name).parts and not m.name.startswith('/')
# Local-only substitute for explicitly prefetched HTTPS public inputs. Original per-file checksum gates remain.
(bin/'curl').write_text('''#!/usr/bin/python3 -I
import sys,json,pathlib,hashlib
u=sys.argv[-1];index=json.loads(pathlib.Path('/inputs/cache-index.json').read_text()); r=index.get(u)
if not r: raise SystemExit('PREFETCH_CACHE_MISS')
p=pathlib.Path('/inputs/cache')/r['name']; data=p.read_bytes()
assert hashlib.sha256(data).hexdigest()==r['sha256'] and len(data)==r['bytes']
print('REPLAY_PUBLIC_PREFETCH_PIN',r['sha256'],file=sys.stderr)
sys.stdout.buffer.write(data)
''');(bin/'curl').chmod(0o500)
# Only outer CI shell isolation and fetch prerequisites are adapted; no product/applicator strings are modified.
def adapt(q,kind,i):
 orig=q
 q=re.sub(r'^sudo unshare --net -- /bin/bash -c ',r'/bin/bash -c ',q,flags=re.M)
 q=re.sub(r'^\s*/usr/sbin/ip link set lo up\s*\n','\n',q,flags=re.M)
 q=re.sub(r'^\s*test "\$\(/usr/sbin/ip -o link show \| wc -l\)" (?:-eq|=) 1\s*\n','\n',q,flags=re.M)
 q=re.sub(r'^\s*if /usr/sbin/ip(?: -6)? route get [^;]+; then exit 1; fi\s*\n','\n',q,flags=re.M)
 q=re.sub(r'(^\s*exec )/usr/sbin/runuser -u "\$1" -- ',r'\1',q,flags=re.M)
 q=q.replace('$(id -un)','$(id -u)')
 q=re.sub(r'(^\s*echo )[^\n]*?(?:LOOPBACK_ONLY|NO_EGRESS|NO_NETWORK|NETWORK_NAMESPACE)[^\n]*?PASS\s*$',r'\1REPLAY_OUTER_BWRAP_SECCOMP_NO_EGRESS_ASSERTED',q,flags=re.M)
 if kind=='a' and i==0: q=q.replace('mktemp -d /tmp/lq.XXXXXX','mktemp -d /work/lq.XXXXXX')
 if kind=='w' and i==8:
  q=q.replace('git fetch --no-tags --depth=1 origin 2fe7dde7a6e278d96695a8f9c025c3d2f24df568\n','')
  q=q.replace('test "$(git rev-parse \'2fe7dde7a6e278d96695a8f9c025c3d2f24df568^{commit}\')" = 2fe7dde7a6e278d96695a8f9c025c3d2f24df568\n','')
  q=q.replace('git show 2fe7dde7a6e278d96695a8f9c025c3d2f24df568:termux/desarrollo/manifiesto-8.0.44-ocr-uniforme-HELD-QA.json','cat /inputs/held-uniform-map.json')
 if kind=='w' and i==10:
  q=q.replace('git fetch --no-tags --depth=1 origin "$ref"\n','')
  q=q.replace('test "$(git rev-parse "$ref^{commit}")" = "$ref"\n','')
  q=q.replace('git archive "$ref" termux/desarrollo/qa |','cat /inputs/manual-kit.tar |')
 if '/usr/sbin/ip ' in q or re.search(r'^\s*sudo unshare ',q,re.M) or '/usr/sbin/runuser -u' in q or re.search(r'^git fetch ',q,re.M):raise ValueError((kind,i,'remaining namespace/egress command'))
 return q
steps=work/'steps'; steps.mkdir(exist_ok=True,mode=0o700)
entries=[]
for kind,ls,indices in [('a',a,range(14)),('w',w,range(3,13))]:
 for i in indices:
  q=adapt(ls[i]['run'],kind,i);p=steps/(kind+f'{i:02}.sh');p.write_text(q);p.chmod(0o500);entries.append((p.name,ls[i]['name']))
runner='''#!/bin/bash\nset -euo pipefail\ncd /source\nexport GITHUB_WORKSPACE=/source GITHUB_ENV=/work/env PATH=/inputs/bin:/usr/bin:/bin LANG=C.UTF-8 HOME=/work\n: > /work/env\n/usr/bin/python3 -I -c 'import socket,errno,pathlib,os,subprocess; assert not pathlib.Path("/home").exists() and not pathlib.Path("/workspace").exists(); assert os.environ.get("HTTP_PROXY") is None; exec("for f in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):\\n try: s=socket.socket(f,socket.SOCK_STREAM)\\n except OSError as e: assert e.errno==errno.EPERM\\n else: raise AssertionError()") ; print("REPLAY_BWRAP_CLOSED_FS_NO_SOCKET")'\n'''
for f,n in entries:runner+=f'echo "REPLAY {f} {n}"\n/bin/bash /work/steps/{f}\nif test -s /work/env; then source /work/env; export LUNA_RUNIT_LAB; fi\n'
runner+='test "$(stat -c "%s %a" "$LUNA_RUNIT_LAB/current-manual-QA.py")" = "3068699 600"\nprintf "%s  %s\\n" dccd9801cbe8f505673390a78799fd4877a3c2af254bad0d4a3c67da5662b276 "$LUNA_RUNIT_LAB/current-manual-QA.py" | sha256sum -c -\necho REPLAY_PRIVATE_MANUAL_FILE_EXACT_NO_EXEC\n'
(work/'run.sh').write_text(runner);(work/'run.sh').chmod(0o500)
print('REPLAY_PREPARED',len(entries))
