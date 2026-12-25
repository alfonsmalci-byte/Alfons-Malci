"""Actual product protected path, disposable synthetic HOME and tiny GGUF.
No real user/private model or external provider. Does not measure chat quality.
"""
import os,pathlib,shutil,socket,sys,tempfile,time,hashlib
import luna_cerebro_local as c
import luna_cerebro_runtime as rt
import luna_cerebro_socket as wire
from collections import Counter
def main():
    root=pathlib.Path(sys.argv[1]).resolve();model=root/"stories260K.gguf"
    assert model.stat().st_size==1185376 and hashlib.sha256(model.read_bytes()).hexdigest()=="047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b"
    def tcp():
        result=[]
        for port in (8080,8089,9931):
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
                s.settimeout(.3);result.append(s.connect_ex(("127.0.0.1",port))==0)
        return tuple(result)
    assert not any(tcp()),"TCP listener already active"
    binary=rt.verify();assert binary==rt.prefix()/"bin/llama-server"
    print("LUNA_PROTECTED_PINNED_RUNTIME_PASS",len(rt.PINS[__import__("platform").machine()]),flush=True)
    # Instrument the actual pinned child response at the transport boundary.
    # The unmodified production parser still runs on that same response.
    routes=Counter();current=[None];raw_request=wire.request;raw_parse=wire.read_json_response
    def observed_request(path,pid,key,route,body=None,timeout=5):
        current[0]=route
        try:return raw_request(path,pid,key,route,body,timeout)
        finally:current[0]=None
    def observed_parse(r):
        if r.status==200:
            lengths=r.headers.get_all("Content-Length") or []
            transfers=r.headers.get_all("Transfer-Encoding") or []
            assert len(lengths)==1 and not transfers and not r.chunked and r.length>0, "Pinned route lacks explicit Content-Length"
            result=raw_parse(r)
            routes[current[0]]+=1
            return result
        return raw_parse(r)
    wire.request=observed_request;wire.read_json_response=observed_parse
    original=os.environ.get("HOME")
    with tempfile.TemporaryDirectory(prefix="product-",dir=root) as home:
        os.environ["HOME"]=home
        try:
            d=c.carpeta();assert d.parent==pathlib.Path(home)
            d.mkdir(mode=0o700)
            shutil.copyfile(model,d/c.MODELO)
            c.fijar_modo("local")
            before=(d/c.MODELO).read_bytes()
            for i,text in enumerate(("Once upon a time","A little story"),start=1):
                started=time.monotonic()
                reply=c.responder_protegido([{"role":"user","content":text}],32)
                assert isinstance(reply,str) and reply.strip()
                assert not any(tcp()) and not (d/"api_key").exists()
                assert not list(d.glob(".infer-*"))
                assert (d/c.MODELO).read_bytes()==before and c.seleccion()=="0.5b" and c.modo()=="local"
                print("LUNA_PROTECTED_NATIVE_TURN_PASS",i,round(time.monotonic()-started,3),flush=True)
            # Input is synthetically long but below the character gate;
            # actual template/tokenizer, rather than a guessed character ratio,
            # must reject it without sending a generation request.
            try:
                c.responder_protegido([{"role":"user","content":("a b c d e f g h i j k l m n o p q r s t u v w y z "*180)[:8800]}],128)
            except c.CerebroError as exc:
                assert "Contexto local insuficiente" in str(exc),type(exc).__name__+": "+str(exc)
            else:raise AssertionError("Over-budget actual tokenizer allowed inference")
            assert not any(tcp()) and not (d/"api_key").exists()
            assert not list(d.glob(".infer-*"))
            assert (d/c.MODELO).read_bytes()==before
            print("LUNA_PROTECTED_ACTUAL_TOKEN_BUDGET_REFUSED_PASS",flush=True)
            assert set(routes)=={"/v1/models","/apply-template","/tokenize","/v1/chat/completions"} and routes["/v1/chat/completions"]==2 and all(n>=2 for n in routes.values()), dict(routes)
            for route,count in sorted(routes.items()):print("LUNA_ACTUAL_EXPLICIT_LENGTH_ROUTE_PASS",route,count,flush=True)
            print("LUNA_ACTUAL_ALL_PINNED_NONSTREAM_ROUTES_EXPLICIT_LENGTH_PASS",flush=True)
            print("LUNA_PROTECTED_NATIVE_PRODUCT_REAPED_AND_NO_TCP_PASS",flush=True)
        finally:
            wire.request=raw_request;wire.read_json_response=raw_parse
            if original is None:os.environ.pop("HOME",None)
            else:os.environ["HOME"]=original
if __name__=="__main__":main()
