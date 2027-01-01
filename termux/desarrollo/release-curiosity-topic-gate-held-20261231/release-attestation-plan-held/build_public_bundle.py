"""Deterministic public-source bundle rehearsal only. No signing/installation.
The reviewed manifest independently identifies every exact public file. A
release signer must still separately authorize the final artifact digest.
"""
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,zipfile
from pathlib import Path
MAX_FILE=8*1024*1024
MAX_TOTAL=64*1024*1024
MAX_COUNT=1024
class Held(ValueError):pass
def require(ok,s):
    if not ok:raise Held(s)
def pairs(items):
    d={}
    for key,value in items:
        require(key not in d,'duplicate manifest key');d[key]=value
    return d
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(raw):
    require(len(raw)<=512*1024,'manifest exceeds limit')
    d=json.loads(raw,object_pairs_hook=pairs)
    require(type(d) is dict and set(d)=={'schema','commit','files'} and d['schema']=='LUNA-PUBLIC-SOURCE-BUNDLE-HELD-V1' and type(d['commit']) is str and re.fullmatch('[a-f0-9]{40}',d['commit']),'manifest schema')
    files=d['files'];require(type(files) is list and 0<len(files)<=MAX_COUNT,'manifest size');seen=set()
    for x in files:
        require(type(x) is dict and set(x)=={'path','sha256','size','mode'},'manifest entry')
        n=x['path'];require(type(n) is str and len(n)<=256 and n.startswith(('termux/desarrollo/','docs/')) and all(re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}',v) and v not in ('.','..') for v in n.split('/')),'nonpublic or unsafe path')
        require(not any(t.lower() in ('private','secrets','credentials','history','memory','backups') for t in n.split('/')) and not n.lower().endswith(('.pem','.key','.jks','.pkcs12','.p12','.apk','.age')),'unsafe file type')
        require(n not in seen and type(x['size']) is int and 0<x['size']<=MAX_FILE and type(x['sha256']) is str and re.fullmatch('[a-f0-9]{64}',x['sha256']) and x['mode'] in ('100644','100755'),'invalid or duplicate path');seen.add(n)
    require(sum(x['size'] for x in files)<=MAX_TOTAL and [x['path'] for x in files]==sorted(seen),'size or sort')
    return d
def git(repo,*args):
    env={'PATH':'/usr/bin:/bin','HOME':str(repo),'LANG':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
    return subprocess.check_output(['/usr/bin/git','-C',str(repo),*args],env=env,timeout=30,stderr=subprocess.DEVNULL)
def build(repo,raw):
    repo=Path(repo).resolve(strict=True);m=manifest(raw);commit=m['commit']
    require(git(repo,'rev-parse','--verify',commit+'^{commit}').decode().strip()==commit,'exact commit missing')
    out=io.BytesIO()
    # ZIP_STORED avoids compressor version variance. Exact ordering and metadata.
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for x in m['files']:
            n=x['path'];record=git(repo,'ls-tree','-z',commit,'--',n)
            require(len(record)<512 and record.count(b'\0')==1,'tree path not exact')
            mode,typ,rest=record[:-1].split(b' ',2);obj,path=rest.split(b'\t',1)
            require(mode.decode()==x['mode'] and typ==b'blob' and path.decode()==n,'tree mode/path')
            require(int(git(repo,'cat-file','-s',obj.decode()))==x['size'],'blob size')
            b=git(repo,'cat-file','blob',obj.decode());require(len(b)==x['size'] and sha(b)==x['sha256'],'public file hash')
            zi=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));zi.create_system=3;zi.external_attr=(stat.S_IFREG|int(x['mode'][-3:],8))<<16;zi.compress_type=zipfile.ZIP_STORED
            z.writestr(zi,b)
        zi=zipfile.ZipInfo('LUNA-PUBLIC-MANIFEST-HELD.json',date_time=(1980,1,1,0,0,0));zi.create_system=3;zi.external_attr=(stat.S_IFREG|0o644)<<16;zi.compress_type=zipfile.ZIP_STORED
        z.writestr(zi,raw)
    return out.getvalue()
def main():
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('manifest',type=Path);p.add_argument('manifest_sha');p.add_argument('output',type=Path);p.add_argument('expected_bundle_sha');a=p.parse_args()
    raw=a.manifest.read_bytes();require(sha(raw)==a.manifest_sha,'manifest pin');data=build(a.repo,raw)
    require(sha(data)==a.expected_bundle_sha,'expected artifact differs; no output')
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    print('LUNA_HELD_PUBLIC_BUNDLE_EXACT',len(data),sha(data))
if __name__=='__main__':main()
