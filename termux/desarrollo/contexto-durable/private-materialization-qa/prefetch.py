import yaml,re,hashlib,subprocess,pathlib,json,concurrent.futures,shlex,base64,os
P=pathlib.Path('.').resolve();src=P/'source';cache=P/'inputs'/'cache';cache.mkdir(exist_ok=True,mode=0o700)
a=yaml.safe_load((src/'.github/actions/luna-termux-exact-stage/action.yml').read_text())['runs']['steps']; w=yaml.safe_load((src/'.github/workflows/luna-termux-manual-independent-pin-qa.yml').read_text())['jobs']['exact-source']['steps'];root='https://raw.githubusercontent.com/alfonsmalci-byte/Alfons-Malci/';requests={}
def add(original,actual=None,expected=None,srcfile=None):requests[original]=(actual or original,expected,srcfile)
add(root+'62f345abfeb1166fadd3c4086d295d0123ad745a/termux/desarrollo/fuente-8.0.42.tar.gz.b64')
for m in re.finditer(r'^pin (\S+) ([0-9a-f]{64}) ([0-9a-f]{40}) (\S+)$',a[0]['run'],re.M):
 _,h,commit,path=m.groups(); add(root+commit+'/'+path,expected=h,srcfile=src/path)
base=root+'058275980954e56075708a7e98f314dfdf002b17/termux/desarrollo/qa/'
for m in re.finditer(r'^pin (\S+) ([0-9a-f]{64})$',a[9]['run'],re.M):
 name,h=m.groups();add(base+name,expected=h,srcfile=src/('termux/desarrollo/qa/'+name))
for m in re.finditer(r'"\$base/([0-9a-f]{40}/[^"\n]+)"',w[10]['run']):add(root+m.group(1))
for name,h in [('eng.traineddata','7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'),('LICENSE','cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30')]:
 add('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/'+name,'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/65727574dfcd264acbb0c3e07860e4e9e9b22185/'+name,h)
def worker(pair):
 u,(url,h,source)=pair;path=cache/hashlib.sha256(u.encode()).hexdigest()
 if source and source.is_file() and h==hashlib.sha256(source.read_bytes()).hexdigest(): data=source.read_bytes();method='pinned-local'
 else:
  data=subprocess.check_output(['curl','-q','--proto','=https','--proto-redir','=https','-fLsS','--retry','2','--max-time','60','--max-filesize','20000000',url],timeout=140);method='public-get'
 digest=hashlib.sha256(data).hexdigest();assert not h or h==digest,(u,digest,h)
 if u.endswith('/fuente-8.0.42.tar.gz.b64'):assert hashlib.sha256(base64.b64decode(data)).hexdigest()=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
 path.write_bytes(data);path.chmod(0o600);return {'url':u,'actual':url,'sha256':digest,'bytes':len(data),'method':method,'name':path.name}
with concurrent.futures.ThreadPoolExecutor(5) as pool:r=list(pool.map(worker,requests.items()))
(P/'inputs'/'cache-index.json').write_text(json.dumps({x['url']:x for x in r},indent=2)+'\n');print('PREFETCH_COMPLETE',len(r),sum(x['bytes'] for x in r),sum(x['method']=='public-get' for x in r))
