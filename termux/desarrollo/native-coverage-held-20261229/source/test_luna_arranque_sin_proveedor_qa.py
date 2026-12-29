"""Real entry and real local handlers using a synthetic Telegram transport.
No network, no keys except a non-secret synthetic Telegram token; no model.
"""
import json,io,os,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
SRC=Path(__file__).resolve().parent
HARNESS=r'''
import sys,io,json,os,socket
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
import telegram_luna as tl
def blocked(*a,**k):raise AssertionError("unexpected external socket")
socket.socket.connect=blocked;socket.socket.connect_ex=blocked
socket.getaddrinfo=blocked;socket.create_connection=blocked
calls=[]; outgoing=[];polls=0
def fake(req,timeout):
    global polls
    prefix="https://api.telegram.org/bot123:synthetic/"
    assert req.full_url.startswith(prefix),"unexpected external transport"
    method=req.full_url[len(prefix):];payload=json.loads(req.data or b"{}")
    calls.append(method)
    if method=="getMe": result={"id":123,"is_bot":True,"username":"qa_bot"}
    elif method=="getWebhookInfo":result={"url":"","pending_update_count":0}
    elif method=="getMyCommands":result=[{"command":"estado","description":"Estado de Luna"},{"command":"ayuda","description":"Ayuda breve"}]
    elif method=="getUpdates":
        polls+=1
        if polls==1:
            result=[{"update_id":100,"message":{"message_id":100,"chat":{"id":42,"type":"private"},"text":"/version"}},
                    {"update_id":101,"message":{"message_id":101,"chat":{"id":42,"type":"private"},"text":"17+35×2"}},
                    {"update_id":102,"message":{"message_id":102,"chat":{"id":42,"type":"private"},"text":"/vigilar"}}]
        else:
            assert payload["offset"]==103
            raise KeyboardInterrupt
    elif method=="sendMessage":
        assert payload["chat_id"]==42
        outgoing.append(payload["text"])
        result={"message_id":len(outgoing),"chat":{"id":42}}
    elif method=="sendChatAction":result=True
    else:raise AssertionError("unexpected Telegram method "+method)
    return io.BytesIO(json.dumps({"ok":True,"result":result}).encode())
tl._abrir_api=fake
if sys.argv[2]=="normal":
    try:tl.ejecutar()
    except KeyboardInterrupt:pass
    assert (root/tl.OFFSET_FILE.name).read_text()=="103"
    assert len(outgoing)==3, outgoing
    assert "8.0.44" in outgoing[0]
    assert "87" in outgoing[1],outgoing
    assert "ningún proveedor externo configurado" in outgoing[2]
    assert polls==2
    print("NO_REMOTE_KEYS_ACTUAL_ENTRY_LOCAL_VERSION_MATH_HEALTH",json.dumps(calls))
else:
    try:tl.ejecutar(check_only=sys.argv[2]=="check",check_real=sys.argv[2]=="real")
    except tl.LunaError as e:assert "No hay ninguna clave" in str(e)
    else:raise AssertionError("explicit diagnostics should fail")
    assert calls==["getMe"]
    assert not (root/tl.LOCK_FILE.name).exists()
    print("NO_REMOTE_KEYS_EXPLICIT_DIAGNOSTIC_FAILS_CLOSED")
'''
class Test(unittest.TestCase):
    def invoke(self,mode):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"luna";root.mkdir()
            for f in SRC.glob("*.py"):
                shutil.copy2(f,root/f.name)
            (root/".env").write_text("TELEGRAM_TOKEN=123:synthetic\n")
            (root/".telegram_owner").write_text("42");(root/".telegram_owner").chmod(0o600)
            history=root/"memoria_telegram.json";history.write_text('{"42":[]}');history.chmod(0o600)
            if mode=="normal":
                from luna_entrega_telegram import RegistroEntrega
                RegistroEntrega(root,bot_id=123)
            env={"HOME":d,"TMPDIR":d,"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
            p=subprocess.run([sys.executable,"-I","-c",HARNESS,str(root),mode],env=env,cwd=root,capture_output=True,text=True,timeout=25)
            self.assertEqual(p.returncode,0,p.stdout+"\n"+p.stderr)
            return p.stdout
    def test_normal_actual_entry_without_provider(self):
        self.assertIn("NO_REMOTE_KEYS_ACTUAL_ENTRY_LOCAL_VERSION_MATH_HEALTH",self.invoke("normal"))
    def test_explicit_check(self):
        self.assertIn("EXPLICIT_DIAGNOSTIC_FAILS_CLOSED",self.invoke("check"))
    def test_explicit_real_check(self):
        self.assertIn("EXPLICIT_DIAGNOSTIC_FAILS_CLOSED",self.invoke("real"))
if __name__=="__main__":unittest.main(verbosity=2)
