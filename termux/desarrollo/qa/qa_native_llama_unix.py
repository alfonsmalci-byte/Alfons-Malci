"""Actual signed Termux llama-server transport with tiny public test GGUF.
This is ONLY library/API/peer validation, not a capable user model or release.
"""
import os,pathlib,subprocess,sys,time,tempfile,socket,hashlib
import luna_cerebro_socket as m
def die(note):raise RuntimeError(note)
def main():
    root=pathlib.Path(sys.argv[1]).resolve();model=root/"stories260K.gguf"
    assert model.stat().st_size==1185376 and hashlib.sha256(model.read_bytes()).hexdigest()=="047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b"
    prefix=pathlib.Path(os.environ["PREFIX"]);server=prefix/"bin/llama-server"
    if not server.is_file():die("Official llama-server entrypoint unavailable")
    # Staged signed runtime, no user configuration, no cloud or API env.
    env={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LD_LIBRARY_PATH") if k in os.environ}
    h=subprocess.run([str(server),"--help"],env=env,capture_output=True,text=True,timeout=15)
    if h.returncode:die("Official llama-server help failed: rc="+str(h.returncode))
    helptext=h.stdout+h.stderr
    if not all(x in helptext for x in ("--api-key-file","--alias","--host",".sock","--offline","--chat-template")):die("Native binary does not advertise required local socket/offline options")
    print("LLAMA_NATIVE_HELP_UNIX_OFFLINE_PASS",flush=True)
    # Test baseline local TCP only on disposable emulator. No token or
    # messages on TCP. Unexpected listeners block this fixture.
    def tcp():
        result=[]
        for port in (8080,8089,9931):
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
                s.settimeout(.3);result.append(s.connect_ex(("127.0.0.1",port))==0)
        return tuple(result)
    if any(tcp()):die("Unexpected pre-existing TCP listener")
    with tempfile.TemporaryDirectory(prefix="llama-native-",dir=root) as lab:
        with m.Session(pathlib.Path(lab)) as session:
            env.update(HOME=str(session.root),TMPDIR=str(session.root))
            args=[str(server),"-m",str(model),"--host",str(session.socket),"--api-key-file",str(session.keyfile),
                  "--alias","luna-fixture","-c","512","-t","1","--parallel","1","--n-gpu-layers","0",
                  "--offline","--chat-template","chatml"]
            if "--no-ui" in helptext:args.append("--no-ui")
            if "--log-disable" in helptext:args.append("--log-disable")
            logfile=session.root/"native-fixture.log"
            with logfile.open("wb") as stream:
                p=subprocess.Popen(args,env=env,stdout=stream,stderr=stream)
                try:
                    deadline=time.monotonic()+35;data=None
                    while time.monotonic()<deadline and p.poll() is None:
                        if session.socket.exists():
                            try:data=m.request(session.socket,p.pid,session.key,"/v1/models",timeout=1);break
                            except m.LocalSocketError:pass
                        time.sleep(.15)
                    if data is None:
                        tail=logfile.read_bytes()[-2000:].decode("utf-8","replace").replace(session.key,"[REDACTED]")
                        print("LLAMA_NATIVE_UNIX_DIAGNOSTIC",tail,flush=True)
                        die("Actual native child did not confirm private socket; no model prompt sent")
                    assert any(isinstance(i,dict) and i.get("id")=="luna-fixture" for i in data.get("data",[]))
                    assert not any(tcp()),"TCP listener detected"
                    try:m.request(session.socket,os.getpid(),session.key,"/v1/models")
                    except m.LocalSocketError:pass
                    else:die("Peer PID mismatch not rejected")
                    print("LLAMA_NATIVE_MODELS_PEER_AND_NO_TCP_PASS",flush=True)
                    response=m.request(session.socket,p.pid,session.key,"/v1/chat/completions",
                             {"model":"luna-fixture","messages":[{"role":"user","content":"Once upon a time"}],
                              "max_tokens":12,"temperature":0.0,"stream":False},timeout=30)
                    choice=response["choices"][0]["message"]["content"]
                    assert isinstance(choice,str) and choice.strip()
                    print("LLAMA_NATIVE_SYNTHETIC_GENERATION_PASS",len(choice),flush=True)
                    assert not any(tcp())
                finally:
                    if p.poll() is None:
                        p.terminate()
                        try:p.wait(timeout=6)
                        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
            assert p.poll() is not None
        assert not session.root.exists()
    print("LLAMA_NATIVE_OWNED_CHILD_CLOSED_PASS",flush=True)
if __name__=="__main__":main()
