"""Public signed Termux voice closure, no installation or device access."""
import concurrent.futures,gzip,hashlib,json,re,subprocess,sys,urllib.parse
from pathlib import Path
BASE='https://packages.termux.dev/apt/termux-main/'
FPR='CC72CF8BA7DBFA0182877D045A897D96E57CF20C'
KEY='21c385d5a30107453bd60582d64e2f6e5f5ce11e340ac05e57f943f9c0235420'
FIELDS=('Package','Version','Architecture','Filename','Size','SHA256')
def sha(b):return hashlib.sha256(b).hexdigest()
def main(lab,pins):
    pin=json.loads(pins.read_text());assert set(pin)=={'x86_64','aarch64'} and all(len(d)==32 for d in pin.values())
    assert sha((lab/'key.gpg').read_bytes())==KEY
    rel=lab/'voice-release';sig=subprocess.run(['gpgv','--keyring',str(lab/'key.gpg'),'--status-fd','1','--output',str(rel),str(lab/'InRelease')],check=True,capture_output=True,text=True)
    assert any(x.startswith('[GNUPG:] VALIDSIG '+FPR+' ') and x.split()[-1]==FPR for x in sig.stdout.splitlines())
    bypath={p:(h,int(n)) for h,n,p in [x.split() for x in rel.read_text().split('\nSHA256:\n',1)[1].split('\nSHA512:',1)[0].splitlines() if x.strip()]}
    for arch,rows in pin.items():
        data=(lab/(arch+'.gz')).read_bytes();assert (sha(data),len(data))==bypath['main/binary-'+arch+'/Packages.gz']
        idx={}
        for stanza in gzip.decompress(data).decode().split('\n\n'):
            d={k:v for k,v in [l.split(': ',1) for l in stanza.splitlines() if l and not l.startswith(' ') and ': ' in l]}
            if 'Package' in d:idx.setdefault(d['Package'],[]).append(d)
        for n,q in rows.items():
            assert set(q)==set(FIELDS) and n==q['Package'] and sum({k:d[k] for k in FIELDS}==q for d in idx[n])==1,('signed voice package changed',arch,n)
    out=lab/'voice-debs';out.mkdir(mode=0o700);extract=lab/'voice-extracted';extract.mkdir(mode=0o700)
    def get(arch,n,q):
        name=q['Filename'];size=int(q['Size']);h=q['SHA256'];assert 0<size<30_000_000 and re.fullmatch('[a-f0-9]{64}',h) and re.fullmatch(r'pool/main/[a-z0-9+.-]+/[a-z0-9+.-]+/[A-Za-z0-9._:+~-]+\.deb',name)
        dest=out/(arch+'-'+n+'.deb')
        prior=lab/'debs'/(n+'.deb')
        if arch=='x86_64' and prior.is_file() and sha(prior.read_bytes())==h:
            dest.write_bytes(prior.read_bytes())
        else:
            subprocess.run(['curl','-q','--proto','=https','--proto-redir','=https','-fLsS','--max-time','90','--max-filesize',str(size),BASE+urllib.parse.quote(name,safe='/:+~'),'-o',str(dest)],check=True)
        assert dest.stat().st_size==size and sha(dest.read_bytes())==h
        d=subprocess.check_output(['dpkg-deb','-f',str(dest),'Package','Version','Architecture'],text=True)
        assert all(k+': '+q[k] in d for k in ('Package','Version','Architecture'))
        return dest
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(get,arch,n,q) for arch,rows in pin.items() for n,q in rows.items()]
        for f in futures:f.result()
    for arch,rows in pin.items():
        root=extract/arch;root.mkdir(mode=0o700)
        for n in sorted(rows):subprocess.run(['dpkg-deb','-x',str(out/(arch+'-'+n+'.deb')),str(root)],check=True)
    print('VOICE_64_SIGNED_PACKAGE_BYTES_AND_BOTH_ABI_CLOSURES_PASS',flush=True)
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
