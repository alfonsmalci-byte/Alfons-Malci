"""HELD local female3 synthesis. Pinned native engine/data/libs; no network/API."""
import hashlib,json,os,re,stat,subprocess,tempfile,time,struct
from pathlib import Path
MAX_TEXT=700;MAX_AUDIO=2*1024*1024
class Held(ValueError):pass
def require(ok,msg):
    if not ok:raise Held(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(values):
    d=dict(values);require(len(d)==len(values),'duplicate manifest entry');return d
def stamp(st):return st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns
def dirid(st):return st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode
def regular(p,meta=None):
    s=p.lstat();require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and 0<s.st_size<=32*1024*1024,'voice file scope')
    if meta is not None:require(s.st_size==meta['bytes'] and stat.S_IMODE(s.st_mode)==meta['mode'],'voice file meta')
    return s
def pinned_fd(p,expected,meta=None):
    require(p.is_absolute() and p.resolve(strict=True)==p,'voice file path')
    s=regular(p,meta);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        require(stamp(os.fstat(fd))==stamp(s),'voice file replaced')
        with os.fdopen(fd,'rb',closefd=False) as f:d=hashlib.file_digest(f,'sha256').hexdigest()
        require(d==expected and stamp(os.fstat(fd))==stamp(p.lstat())==stamp(s),'voice file pin')
        os.lseek(fd,0,os.SEEK_SET)
        return fd,stamp(s)
    except BaseException:os.close(fd);raise
def crc_table():
    out=[]
    for i in range(256):
        c=i<<24
        for _ in range(8):c=((c<<1)^(0x04c11db7 if c&0x80000000 else 0))&0xffffffff
        out.append(c)
    return tuple(out)
CRC=crc_table()
def ogg_check(data,rate,frames):
    require(type(data) is bytes and 64<=len(data)<=MAX_AUDIO,'Ogg bound')
    i=0;seq=0;serial=None;granule=0;packets=[];cont=bytearray();eos=False
    while i<len(data):
        require(not eos and len(data)-i>=27 and data[i:i+4]==b'OggS' and data[i+4]==0,'Ogg page')
        flags=data[i+5];gp,ss,ps,cs=struct.unpack_from('<QIII',data,i+6)
        segs=data[i+26];end=i+27+segs;require(end<=len(data),'Ogg segment header')
        sizes=data[i+27:end];stop=end+sum(sizes);require(stop<=len(data) and ps==seq,'Ogg sequence')
        if not seq:require(flags&2 and not flags&1,'Ogg BOS');serial=ss
        require(ss==serial and bool(flags&1)==bool(cont),'Ogg serial/continuation')
        page=bytearray(data[i:stop]);page[22:26]=b'\0'*4;c=0
        for x in page:c=((c<<8)&0xffffffff)^CRC[((c>>24)^x)&255]
        require(c==cs,'Ogg CRC')
        j=end
        for n in sizes:
            cont.extend(data[j:j+n]);j+=n;require(len(cont)<=MAX_AUDIO,'Ogg packet bound')
            if n<255:
                if len(packets)<3:packets.append(bytes(cont))
                cont.clear()
        if gp!=(1<<64)-1:require(gp>=granule,'Ogg granule');granule=gp
        eos=bool(flags&4);i=stop;seq+=1
    require(eos and not cont and len(packets)>=3,'Ogg EOS/packets')
    h=packets[0];require(len(h)==19 and h.startswith(b'OpusHead') and h[8:10]==b'\x01\x01' and h[18]==0,'Opus mono header')
    skip,declared=struct.unpack_from('<HI',h,10)
    require(declared==rate and packets[1].startswith(b'OpusTags') and granule>skip,'Opus metadata')
    seconds=(granule-skip)/48000
    require(.1<=seconds<=90 and abs(seconds-frames/rate)<=.15,'Opus duration not confirmed')
    return seconds
class Authority:
    def __init__(self,root,manifest,pin,work):
        self.root=Path(root);self.manifest=Path(manifest);self.work=Path(work)
        for p in (self.root,self.work):
            require(p.is_absolute() and p.resolve(strict=True)==p and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o700,'voice directory')
        require(self.work!=self.root and self.root not in self.work.parents,'voice work must be separate')
        fd,self.manifestid=pinned_fd(self.manifest,pin)
        try:
            with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(256*1024+1)
        finally:os.close(fd)
        require(len(raw)<=256*1024,'voice manifest bound');m=json.loads(raw,object_pairs_hook=pairs)
        abi=os.uname().machine;abi='aarch64' if abi=='arm64' else abi
        require(type(m) is dict and set(m)=={'schema','abi','files'} and m['schema']=='LUNA-VOICE-RUNTIME-HELD-V1' and m['abi']==abi,'voice architecture')
        files=m['files'];require(type(files) is dict and 400<len(files)<900 and 'bin/luna-voice-stream' in files and 'share/espeak-ng-data/voices/!v/f3' in files,'voice file map')
        total=0
        for n,meta in files.items():
            require(type(n) is str and n.startswith(('bin/','lib/','share/espeak-ng-data/')) and len(n)<=256 and all(re.fullmatch(r'[A-Za-z0-9_!.+ -]{1,128}',x) and x.strip()==x and x not in ('.','..') for x in n.split('/')),'voice file path')
            require(type(meta) is dict and set(meta)=={'bytes','sha256','mode'} and type(meta['bytes']) is int and 0<meta['bytes']<=32*1024*1024 and type(meta['sha256']) is str and re.fullmatch('[a-f0-9]{64}',meta['sha256']) and meta['mode'] in (0o600,0o700),'voice file entry')
            total+=meta['bytes']
        require(total<=160*1024*1024,'voice runtime bound')
        self.files=files;self.pin=pin;self.binary=self.root/'bin/luna-voice-stream';self.lib=self.root/'lib';self.data=self.root/'share'
        self.workid=dirid(self.work.lstat())
        self.snapshot=self.metadata(verify_hashes=True)
    def metadata(self,*,verify_hashes=False):
        require(dirid(self.work.lstat())==self.workid and stamp(self.manifest.lstat())==self.manifestid,'voice authority changed')
        expected_dirs={''}|{str(Path(n).parent) for n in self.files}
        for n in list(expected_dirs):
            if n:expected_dirs.update(str(p) for p in Path(n).parents if str(p)!='.')
        seen={};dirs={}
        def walk_error(exc):
            raise Held('voice directory scan failed') from exc
        for directory,names,filenames in os.walk(self.root,followlinks=False,onerror=walk_error):
            p=Path(directory);rel=str(p.relative_to(self.root));rel='' if rel=='.' else rel
            require(rel in expected_dirs and p.resolve(strict=True)==p and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o700,'voice directory changed')
            dirs[rel]=dirid(p.stat())
            for n in names:
                require(str((p/n).relative_to(self.root)) in expected_dirs and not (p/n).is_symlink(),'voice unknown directory or link')
            for n in filenames:
                q=p/n;k=str(q.relative_to(self.root));require(k in self.files,'voice unknown file')
                meta=self.files[k];s=regular(q,meta)
                if verify_hashes:
                    fd,identity=pinned_fd(q,meta['sha256'],meta);os.close(fd);require(identity==stamp(s),'voice file changed')
                seen[k]=stamp(s)
        require(set(seen)==set(self.files) and set(dirs)==expected_dirs,'voice incomplete tree')
        return seen,dirs
    def synth(self,text,lang):
        require(lang in ('es','en','it','sq','ro') and type(text) is str and 0<len(text)<=MAX_TEXT and bool(text.strip()) and '\x00' not in text,'voice text/lang')
        raw=text.encode('utf-8');require(len(raw)<=2800,'voice text bytes')
        require(self.metadata()==self.snapshot,'voice authority changed before synthesis')
        meta=self.files['bin/luna-voice-stream'];fd,identity=pinned_fd(self.binary,meta['sha256'],meta)
        try:
            with tempfile.TemporaryDirectory(prefix='luna-private-voice-',dir=self.work) as tmp:
                env={'HOME':tmp,'TMPDIR':tmp,'LANG':'C.UTF-8','PATH':'/system/bin:/usr/bin:/bin','LD_LIBRARY_PATH':str(self.lib)}
                start=time.monotonic();p=subprocess.Popen([str(self.binary),lang,str(self.data)],executable=f'/proc/self/fd/{fd}',pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=tmp,start_new_session=True)
                try:out,err=p.communicate(raw,timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill();p.communicate(timeout=2);raise Held('voice deadline') from None
                finally:
                    if p.poll() is None:p.kill();p.wait(timeout=2)
                if p.returncode!=0:
                    # Only fixed categories, never echo engine diagnostics.
                    code=next((x.decode() for x in err.splitlines() if re.fullmatch(rb'VOICE_[A-Z_]+_HELD',x)), 'VOICE_CHILD_HELD')
                    raise Held(code)
                match=re.fullmatch(rb'LUNA_VOICE_KERNEL_SCOPE_PASS\nLUNA_VOICE_SYNTH_PASS (es|en|it|sq|ro) female3 ([0-9]+) ([0-9]+) ([0-9]+) ([0-9]+)\n',err)
                require(match is not None and match[1].decode()==lang and time.monotonic()-start<=8,'voice receipt')
                rate,frames,n,rss=map(int,match.groups()[1:]);require(8000<=rate<=48000 and 0<frames<=rate*90 and n==len(out) and 0<rss<=128*1024,'voice receipt bounds')
            require(stamp(os.fstat(fd))==identity and self.metadata()==self.snapshot,'voice authority changed after synthesis')
            self.last_rss=rss
            return out,ogg_check(out,rate,frames)
        finally:os.close(fd)
