"""Build only disposable, local native voice probe from signed package files."""
import hashlib,json,os,re,shutil,stat,subprocess,sys
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def readelf(p,flag):
    return subprocess.check_output(['readelf',flag,str(p)],text=True)
def elf(p,machine):
    h=p.read_bytes()[:64]
    assert len(h)==64 and h[:7]==b'\x7fELF\x02\x01\x01' and int.from_bytes(h[18:20],'little')==machine,p.name
def needed(p):
    return re.findall(r'\(NEEDED\).*?\[(.*?)\]',readelf(p,'-d'))
def stage(lab,source,ndk,arch):
    sysroot=ndk/'toolchains/llvm/prebuilt/linux-x86_64/sysroot'
    tools=ndk/'toolchains/llvm/prebuilt/linux-x86_64/bin'
    assert re.search(r'Pkg.Revision\s*=\s*27\.2\.12479018', (ndk/'source.properties').read_text())
    prefix=lab/'voice-extracted'/arch/'data/data/com.termux/files/usr';assert prefix.is_dir()
    target=lab/('voice-'+arch);target.mkdir(mode=0o700)
    for n in ('bin','lib','share'):(target/n).mkdir(mode=0o700)
    machine=62 if arch=='x86_64' else 183
    binary=target/'bin/luna-voice-stream';cc=tools/(arch+'-linux-android35-clang')
    subprocess.run([str(cc),'-std=gnu11','-O2','-D_GNU_SOURCE','-ffile-prefix-map='+str(source.parent)+'=/luna-voice','-fstack-protector-strong','-fPIE','-pie','-Wl,-z,noexecstack,-z,relro,-z,now','-I'+str(prefix/'include'),'-I'+str(prefix/'include/opus'),str(source),'-L'+str(prefix/'lib'),'-lespeak-ng','-lopusenc','-lopus','-lm','-o',str(binary)],check=True)
    binary.chmod(0o700);elf(binary,machine)
    assert {'libespeak-ng.so','libopusenc.so'}<=set(needed(binary))
    assert re.search(r'GNU_STACK.*RW\s',readelf(binary,'-lW'))
    decoder=prefix/'bin/opusdec';elf(decoder,machine);shutil.copyfile(decoder,target/'bin/opusdec');(target/'bin/opusdec').chmod(0o700)
    # Copy only exact recursively required ELF objects from the verified
    # package closure; no ambient LD_LIBRARY_PATH or implicit package install.
    index={}
    for p in (prefix/'lib').rglob('*'):
        if p.is_file() and '.so' in p.name:
            q=p.resolve(strict=True)
            assert q.is_relative_to(prefix/'lib')
            if q.read_bytes()[:4]==b'\x7fELF':index.setdefault(p.name,set()).add(q)
    system_dir=sysroot/'usr/lib'/(arch+'-linux-android')/'35'
    system=set(p.name for p in system_dir.glob('*.so'))
    # Only public Android system libs that are actual NDK 35 stubs.
    allowed_system=system&{'libc.so','libm.so','libdl.so','liblog.so','libandroid.so','libOpenSLES.so','libz.so','libaaudio.so','libEGL.so','libGLESv2.so'}
    todo=list(needed(binary))+list(needed(decoder));done=set()
    while todo:
        n=todo.pop()
        assert re.fullmatch(r'lib[A-Za-z0-9_.+-]+[.]so(?:[.][0-9]+)*',n),n
        if n in done:continue
        done.add(n)
        if n in allowed_system:continue
        hits=index.get(n,set())
        assert len(hits)==1,(arch,n,[str(p.relative_to(prefix)) for p in hits])
        q=next(iter(hits));elf(q,machine)
        out=target/'lib'/n;shutil.copyfile(q,out);out.chmod(0o700)
        todo.extend(needed(q))
    data=prefix/'share/espeak-ng-data';out=target/'share/espeak-ng-data';out.mkdir(mode=0o700)
    for p in sorted(data.rglob('*')):
        r=p.relative_to(data);assert not p.is_symlink() and (p.is_dir() or p.is_file())
        q=out/r
        if p.is_dir():q.mkdir(mode=0o700)
        else:shutil.copyfile(p,q);q.chmod(0o600)
    female=(out/'voices/!v/f3').read_text();assert 'name female3' in female and 'gender female' in female
    for lang in ('es','en','it','sq','ro'):assert len(list((out/'lang').rglob(lang)))==1
    files={}
    for p in sorted(target.rglob('*')):
        if p.is_file():
            raw=p.read_bytes();files[str(p.relative_to(target))]={'bytes':len(raw),'sha256':sha(raw),'mode':stat.S_IMODE(p.stat().st_mode)}
    manifest=json.dumps({'schema':'LUNA-VOICE-RUNTIME-HELD-V1','abi':arch,'files':files},sort_keys=True,separators=(',',':')).encode()
    (lab/('voice-'+arch+'.json')).write_bytes(manifest)
    print('VOICE_ELF_AND_PRIVATE_MAP_PASS',arch,len(files),len(done),sha(manifest),files['bin/luna-voice-stream']['sha256'],flush=True)
if __name__=='__main__':
    lab,source,ndk=map(lambda x:Path(x).resolve(),sys.argv[1:])
    for arch in ('x86_64','aarch64'):stage(lab,source,ndk,arch)
