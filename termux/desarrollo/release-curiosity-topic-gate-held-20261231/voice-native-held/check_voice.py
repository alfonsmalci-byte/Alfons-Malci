"""Actual signed voice engine + local Opus decoder; only public lab phrases."""
import argparse,hashlib,os,struct,subprocess,sys,tempfile,wave
from pathlib import Path
base=Path(__file__).resolve().parent;sys.path.insert(0,str(base))
from voice_runtime_held import Authority,Held,sha,pinned_fd
def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('manifest',type=Path);p.add_argument('pin');p.add_argument('work',type=Path);a=p.parse_args()
    root,manifest,work=map(lambda x:x.resolve(strict=True),(a.root,a.manifest,a.work))
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    v=Authority(root,manifest,a.pin,work)
    decoder=root/'bin/opusdec';m=v.files['bin/opusdec']
    # Real output in all requested languages; no subjective claim of naturalness.
    phrases={'es':'Hola. Esta es una prueba de voz local.','en':'Hello. This is a local voice test.','it':'Ciao. Questa è una prova vocale locale.','sq':'Përshëndetje. Kjo është një provë e zërit lokal.','ro':'Bună. Aceasta este o probă vocală locală.'}
    hashes=set()
    for lang,text in phrases.items():
        try:opus,seconds=v.synth(text,lang)
        except Held as exc:
            # One diagnostic, only the synthetic fixed public phrase. No user audio.
            print('QA_SYNTHETIC_VOICE_HELD',lang,str(exc),flush=True)
            meta=v.files['bin/luna-voice-stream'];fd,_=pinned_fd(v.binary,meta['sha256'],meta)
            try:
                with tempfile.TemporaryDirectory(dir=work) as tmp:
                    env={'HOME':tmp,'TMPDIR':tmp,'LANG':'C.UTF-8','PATH':'/system/bin:/usr/bin:/bin','LD_LIBRARY_PATH':str(v.lib)}
                    r=subprocess.run([str(v.binary),lang,str(v.data)],executable=f'/proc/self/fd/{fd}',pass_fds=(fd,),input=text.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=tmp,timeout=8)
                    print('QA_SYNTHETIC_VOICE_DIAG',r.returncode,repr(r.stderr[:1000]),'output_bytes',len(r.stdout),flush=True)
            finally:os.close(fd)
            raise
        hashes.add(sha(opus))
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            d=Path(tmp);src=d/'test.ogg';dst=d/'test.wav';src.write_bytes(opus);src.chmod(0o600)
            fd,_=pinned_fd(decoder,m['sha256'],m)
            try:
                env={'HOME':tmp,'TMPDIR':tmp,'LANG':'C.UTF-8','PATH':'/system/bin:/usr/bin:/bin','LD_LIBRARY_PATH':str(v.lib)}
                r=subprocess.run([str(decoder),'--quiet','--rate','48000',str(src),str(dst)],executable=f'/proc/self/fd/{fd}',pass_fds=(fd,),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=tmp,timeout=8)
                assert r.returncode==0,(lang,r.returncode,repr(r.stderr[:500]))
            finally:os.close(fd)
            with wave.open(str(dst),'rb') as w:
                assert w.getnchannels()==1 and w.getsampwidth()==2 and w.getframerate()==48000
                n=w.getnframes();pcm=w.readframes(n);peak=max(abs(x[0]) for x in struct.iter_unpack('<h',pcm))
                assert peak>100 and abs(n/48000-seconds)<=.15
                print('LUNA_VOICE_ACTUAL_DECODE_PASS',lang,'female3',len(opus),'decoded_frames',n,'peak',peak,'rss_kib',v.last_rss,flush=True)
    assert len(hashes)==5 and not list(work.iterdir())
    def held(f):
        try:f()
        except Held:pass
        else:raise AssertionError('voice negative admitted')
    held(lambda:v.synth('', 'es'));held(lambda:v.synth('x'*701,'es'));held(lambda:v.synth('hola','xx'));held(lambda:Authority(root,manifest,'0'*64,work))
    target=root/'share/espeak-ng-data/voices/!v/f3';mode=target.stat().st_mode&0o777
    target.chmod(0o644)
    try:held(lambda:v.synth('Hola','es'))
    finally:target.chmod(mode)
    # A changed inode timestamp must not be silently trusted; create a fresh
    # authority from the unchanged, rehashed tree, then real recovery synthesis.
    v=Authority(root,manifest,a.pin,work);assert v.synth('Hola','es')[1]>.1
    assert not list(work.iterdir())
    print('LUNA_VOICE_REAL_PASS=1 LANGUAGES=5 FEMALE3=5 OPUS_DECODE=5 HELD=5 RECOVERY=1 NO_NETWORK=1',flush=True)
if __name__=='__main__':main()
