"""QA-only: fetch exact official ARM64 voice package bytes, never execute/install.
No activation, extraction, publication, package manager or existing runtime access.
"""
import base64, concurrent.futures, gzip, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
MANIFEST_SHA = '1be852f8782d1613c0abf008fed25962c59b5207a2a61fa88c2eb9338e8d3f5e'
SNAPSHOT = '7b822e2d6dcf17900097159ac9eabb9126bfb476'
ROOT = 'https://packages.termux.dev/apt/termux-main/'
RAW = 'https://raw.githubusercontent.com/alfonsmalci-byte/Alfons-Malci/' + SNAPSHOT + '/'
FPR = 'CC72CF8BA7DBFA0182877D045A897D96E57CF20C'
ARCH = 'aarch64'
PACKAGES = 32
TOTAL = 17669620
TOKEN = re.compile(r'[A-Za-z0-9+_.-]+\Z')
HEX = re.compile(r'[0-9a-f]{64}\Z')
class Rejected(Exception): pass

def require(ok, msg):
    if not ok: raise Rejected(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def curl(url, dest, cap):
    # No redirect following, auth, cookies, or latest fallback. No user/private data.
    proc=subprocess.run(['curl','-q','--proto','=https','--proto-redir','=https','--max-redirs','0','--fail','--silent','--show-error','--connect-timeout','15','--max-time','90','--max-filesize',str(cap), '--output',str(dest),'--write-out','%{http_code}',url], capture_output=True,text=True,timeout=95)
    require(proc.returncode==0 and proc.stdout=='200', f'HTTP_{proc.stdout or "FAILED"}_RC_{proc.returncode}')
    require(dest.is_file() and dest.stat().st_size<=cap,'SIZE_CAP')

def get_metadata(manifest, directory):
    out={}
    for key in ('InRelease','Packages-gz','signer-key'):
        obj=manifest['data'][key]
        pieces=[]
        for i,p in enumerate(obj['parts']):
            path=p['path']; size=p['base64_len']
            require(re.fullmatch(r'termux/desarrollo/provenance/voice-arm64-20261227T103417Z/[A-Za-z0-9.-]+\.b64',path) is not None,'METADATA_PATH')
            require(type(size) is int and 0<size<=220000,'METADATA_SIZE')
            f=directory/f'{key}.{i}.b64'; curl(RAW+path,f,size+2)
            b=f.read_bytes().strip(); require(len(b)==size,'METADATA_PART_LENGTH')
            source=f.read_bytes(); blob=hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()
            require(blob==p['blob'],'METADATA_BLOB')
            pieces.append(b)
        b=b''.join(pieces); require(len(b)==obj['base64_len'] and sha(b)==obj['base64_sha256'],'METADATA_ENCODED_PIN')
        raw=base64.b64decode(b,validate=True); require(sha(raw)==obj['decoded_sha256'],'METADATA_PIN')
        f=directory/key; f.write_bytes(raw); out[key]=f
    sig=manifest['signature']
    require(sha(out['InRelease'].read_bytes())==sig['inrelease_sha256'] and sha(out['Packages-gz'].read_bytes())==sig['index_sha256'] and sha(out['signer-key'].read_bytes())==sig['public_key_sha256'],'SIGNATURE_PINS')
    home=directory/'gpg'; home.mkdir(mode=0o700)
    gp=['gpg','--no-options','--homedir',str(home),'--batch','--no-tty']
    key=subprocess.run(gp+['--with-colons','--show-keys',str(out['signer-key'])],capture_output=True,text=True,check=True,timeout=15)
    fprs=[x.split(':')[9] for x in key.stdout.splitlines() if x.startswith('fpr:')]
    require(fprs.count(FPR)==1 and len([x for x in key.stdout.splitlines() if x.startswith('pub:')])==1,'SIGNER_FPR')
    # Use the exact pinned local public keyring directly; no gpg-agent/import or network.
    gp += ['--no-default-keyring','--keyring',str(out['signer-key']),'--no-autostart','--no-auto-key-retrieve']
    clear=directory/'Release'
    v=subprocess.run(gp+['--status-fd','1','--output',str(clear),'--decrypt',str(out['InRelease'])],capture_output=True,text=True,timeout=15)
    vals=[x.split() for x in v.stdout.splitlines() if x.startswith('[GNUPG:] VALIDSIG ')]
    require(v.returncode==0 and len(vals)==1 and (vals[0][2]==FPR or vals[0][-1]==FPR),'GPG_VALID_SIGNATURE')
    block=clear.read_text().split('\nSHA256:\n',1)
    require(len(block)==2,'RELEASE_SHA256_FIELD')
    rows=[]
    for line in block[1].splitlines():
        if not line.startswith(' '): break
        bits=line.split()
        if len(bits)==3 and bits[2]==sig['index_path']:rows.append(bits)
    require(rows==[[sig['index_sha256'],str(out['Packages-gz'].stat().st_size), sig['index_path']]],'SIGNED_INDEX_BINDING')
    with gzip.open(out['Packages-gz'],'rb') as f: content=f.read(32*1024*1024+1)
    require(len(content)<=32*1024*1024,'INDEX_EXPANSION_LIMIT')
    return content.decode('utf-8')

def choose_rows(manifest, index):
    prior=manifest['receipt']['prior_rows']; require(len(prior)==PACKAGES,'COUNT')
    candidates={k:[] for k in prior}
    for stanza in index.split('\n\n'):
        fields={}
        for line in stanza.splitlines():
            if line.startswith((' ','\t')):continue
            if ': ' not in line:continue
            k,v=line.split(': ',1)
            require(k not in fields,'DUP_FIELD');fields[k]=v
        name=fields.get('Package')
        if name in prior and [fields.get(k) for k in ('Version','Architecture','Size','SHA256')]==prior[name]: candidates[name].append(fields)
    result=[]
    for name in sorted(candidates):
        require(len(candidates[name])==1,'SIGNED_ROW_MISSING_OR_AMBIGUOUS_'+name)
        f=candidates[name][0]; path=f['Filename']; parts=path.split('/')
        version,arch,size,digest=prior[name]
        require(TOKEN.fullmatch(name) and arch in (ARCH,'all') and HEX.fullmatch(digest),'INVALID_IDENTITY')
        require(len(parts)==5 and parts[:2]==['pool','main'] and parts[3]==name and all(TOKEN.fullmatch(p) and p not in ('.','..') for p in parts) and parts[4].endswith('.deb'),'UNSAFE_FILENAME')
        size=int(size); require(0<size<=10_000_000,'PACKAGE_LIMIT')
        result.append((name,path,size,digest))
    require(len(set(x[1] for x in result))==PACKAGES and sum(x[2] for x in result)==TOTAL,'TOTAL_OR_DUPLICATE')
    return result

def fetch_one(row, directory, fetcher=curl):
    name,path,size,digest=row
    dest=directory/(name+'.deb')
    fetcher(ROOT+path,dest,size)
    require(dest.is_file() and dest.stat().st_size==size,'PACKAGE_LENGTH_'+name)
    require(sha(dest.read_bytes())==digest,'PACKAGE_HASH_'+name)
    return {'package':name,'filename':path,'size':size,'sha256':digest,'status':'exact_bytes'}

def stage_packages(rows, directory, fetcher=curl, workers=4):
    # This isolated directory is the only destination. No promotion or extraction.
    require(not any(directory.iterdir()),'STAGE_NOT_EMPTY')
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(fetch_one,row,directory,fetcher) for row in rows]
        results=[]
        try:
            for f in futures:results.append(f.result())
        except BaseException:
            for f in futures:f.cancel()
            raise
    require(len(results)==len(rows),'INCOMPLETE')
    return results

def negative_tests(directory):
    # No network for synthetic faults; sentinel files model existing core/voice/prefix.
    guards=directory/'guards'; guards.mkdir()
    sentinels={name:(guards/name) for name in ('core','existing_voice','prefix')}
    for name,f in sentinels.items(): f.write_bytes((name+'-unchanged').encode())
    initial={name:sha(f.read_bytes()) for name,f in sentinels.items()}
    good=b'fake-verified-package'; rows=[('a','pool/main/a/a/a.deb',len(good),sha(good)),('b','pool/main/b/b/b.deb',len(good),sha(good))]
    tests={}
    for mode in ('missing_second','wrong_hash','wrong_size'):
        stage=directory/mode; stage.mkdir()
        def fixture(url,dest,cap):
            if mode=='missing_second' and dest.name=='b.deb':raise Rejected('HTTP_404')
            dest.write_bytes((b'x'*len(good) if mode=='wrong_hash' and dest.name=='b.deb' else good+b'x' if mode=='wrong_size' and dest.name=='b.deb' else good))
        try:stage_packages(rows,stage,fixture,workers=1)
        except Rejected as e: tests[mode]={'rejected':str(e),'guard_files_unchanged':initial=={name:sha(f.read_bytes()) for name,f in sentinels.items()}}
        else:raise Rejected('NEGATIVE_ACCEPTED_'+mode)
    require(all(x['guard_files_unchanged'] for x in tests.values()),'GUARD_MUTATION')
    return tests

def main():
    raw=Path(sys.argv[1]).read_bytes(); require(len(raw)==11201 and sha(raw)==MANIFEST_SHA,'MANIFEST_PIN')
    m=json.loads(raw); require(m['snapshot_commit']==SNAPSHOT and m['official_archive']==ROOT and m['signature']['fingerprint']==FPR,'MANIFEST_IDENTITY')
    with tempfile.TemporaryDirectory(prefix='luna-voice-fetch-HELD-') as tmp:
        d=Path(tmp); index=get_metadata(m,d); rows=choose_rows(m,index)
        negatives=negative_tests(d)
        stage=d/'staging'; stage.mkdir()
        results=stage_packages(rows,stage)
        report={'schema':'luna-arm64-direct-fetch-preflight-held-v1','status':'exact official bytes available at this observation; no installation, activation, license clearance, or actual Android ARM','manifest_sha256':MANIFEST_SHA,'arch':ARCH,'signed_index_verified':True,'signature_fingerprint':FPR,'signed_index_sha256':m['signature']['index_sha256'],'packages':len(results),'total_bytes':sum(r['size'] for r in results),'results':results,'synthetic_negative_preflight':negatives,'staging_cleanup':'all temporary downloads removed when QA returns; no runtime or PREFIX target was opened'}
    require(not d.exists(),'STAGE_CLEANUP')
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main()
