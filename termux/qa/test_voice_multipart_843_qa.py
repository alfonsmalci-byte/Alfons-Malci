#!/usr/bin/env python3
"""Termux 8.0.43 voice QA. Run within the verified source, never on a live bot."""
import ast
import email.policy
from email.parser import BytesParser
import hashlib
import io
import json
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import luna_voz_local as voz
import telegram_luna as telegram
import test_telegram_luna as helpers

PINS={
    "telegram_luna.py":"b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808",
    "luna_voz_local.py":"515757a58679c078d3adcadaba1744bb0b279976351e08eea48068aae3180be8",
}
class NoNetwork(socket.socket):
    def connect(self,*a,**k): raise AssertionError("Unexpected network")
    def connect_ex(self,*a,**k): raise AssertionError("Unexpected network")
    def sendto(self,*a,**k): raise AssertionError("Unexpected network")

def denied(*a,**k): raise AssertionError("Unexpected network")
def message(text):
    return {"chat":{"id":1,"type":"private"},"text":text}

def payload(req, timeout):
    assert req.get_method()=="POST" and req.full_url=="https://api.telegram.org/bot123:fixture/sendVoice"
    assert timeout==40 and int(req.get_header("Content-length"))==len(req.data)
    content=req.get_header("Content-type")
    parsed=BytesParser(policy=email.policy.default).parsebytes(
        b"MIME-Version: 1.0\r\nContent-Type: "+content.encode()+b"\r\n\r\n"+req.data)
    account,sound=tuple(parsed.iter_parts())
    assert account.get_param("name",header="Content-Disposition")=="chat_id"
    assert account.get_payload(decode=True)==b"1"
    assert sound.get_param("name",header="Content-Disposition")=="voice"
    assert sound.get_filename()=="luna.ogg" and sound.get_content_type()=="audio/ogg"
    return sound.get_payload(decode=True)
def ack():
    return io.BytesIO(json.dumps({"ok":True,"result":{"message_id":123,"voice":{"file_id":"synthetic"}}}).encode())

class VoiceMultipart(unittest.TestCase):
    def setUp(self):
        for name,expected in PINS.items():
            path=Path(telegram.__file__).with_name(name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),expected)
        self.motor=Mock()
        self.motor.resumen_configuracion.return_value="fixture pronto"
        self.app=helpers._aplicacion_falsa(self.motor)
        self.bot=telegram.TelegramBot("123:fixture",solicitante=Mock(side_effect=denied))
        self.app.telegram.enviar_voz=self.bot.enviar_voz
        self.ffmpeg=shutil.which("ffmpeg")
        self.ffprobe=shutil.which("ffprobe")
        if not (self.ffmpeg and self.ffprobe):
            self.fail("FFmpeg/ffprobe required for this QA")
        for p in (patch.object(socket,"socket",NoNetwork),patch.object(socket,"getaddrinfo",denied),
                  patch.object(socket,"create_connection",denied)):
            self.enterContext(p)
    def check_voice(self, command, disable_espeak=False):
        packets=[]
        def fake(req,timeout):
            packets.append(payload(req,timeout))
            return ack()
        which=shutil.which
        def select(name):
            if disable_espeak and name in {"espeak","espeak-ng"}:
                return None
            return which(name)
        with patch.object(telegram.urllib.request,"urlopen",side_effect=fake),patch.object(voz.shutil,"which",side_effect=select):
            self.app.manejar(message(command))
        self.assertEqual(self.app.telegram.enviados,[])
        self.motor.responder.assert_not_called()
        audio,=packets
        metadata=subprocess.check_output([self.ffprobe,"-v","error","-f","ogg","-show_entries",
                                          "stream=codec_name,channels","-of","json","pipe:0"],input=audio,timeout=10)
        values,=json.loads(metadata)["streams"]
        self.assertEqual(values,{"codec_name":"opus","channels":1})
        pcm=subprocess.check_output([self.ffmpeg,"-nostdin","-v","error","-f","ogg","-i","pipe:0",
                                     "-f","s16le","pipe:1"],input=audio,timeout=10)
        self.assertGreater(len(pcm),9600)
        self.assertTrue(any(pcm))
        print("VOICE_MULTIPART_DECODED",command.split()[0],len(audio),len(pcm))
    def test_english_actual_flite(self):
        self.check_voice("/voz_en Hello, this is Luna.",disable_espeak=True)
    def test_spanish_actual_espeak_if_available(self):
        if not (shutil.which("espeak") or shutil.which("espeak-ng")):
            self.skipTest("eSpeak not installed in this lab; no Spanish synthesis evidence")
        self.check_voice("/voz Hola, soy Luna.")
    def test_missing_spanish_no_multipart_or_inference(self):
        with patch.object(telegram.urllib.request,"urlopen",side_effect=denied) as transport:
            with patch.object(voz.shutil,"which",side_effect=lambda n:self.ffmpeg if n=="ffmpeg" else None):
                self.app.manejar(message("/voz Hola, soy Luna."))
            transport.assert_not_called()
        _,notification=self.app.telegram.enviados[0]
        self.assertIn("Falta espeak",notification)
        self.motor.responder.assert_not_called()
    def test_delayed_upload_blocks_serial_next_command_not_inference(self):
        # Exercise the actual polling body without starting services or a bot.
        func,=(n for n in ast.parse(Path(telegram.__file__).read_bytes()).body
               if isinstance(n,ast.FunctionDef) and n.name=="ejecutar")
        start,=(i for i,n in enumerate(func.body)
                if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call)
                and isinstance(n.value.func,ast.Name) and n.value.func.id=="cargar_offset")
        body=func.body[start:]
        assert len(body)==4 and isinstance(body[-1],ast.Try)
        code=compile(ast.Module(body=body,type_ignores=[]),"pinned_poll_loop","exec")
        entered,release,followup=threading.Event(),threading.Event(),threading.Event()
        errors=[];offsets=[]
        class Done(BaseException): pass
        def poll(offset):
            if offset is not None: raise Done
            return [{"update_id":100,"message":message("/voz_en Hello, this is Luna.")},
                    {"update_id":101,"message":message("/configuracion")}]
        self.app.telegram.actualizaciones=poll
        old=self.app.telegram.enviar
        def track(ch,text):
            old(ch,text);followup.set()
        self.app.telegram.enviar=track
        def stall(req,timeout):
            payload(req,timeout)
            entered.set()
            if not release.wait(5): raise TimeoutError("synthetic transport")
            return ack()
        noop=lambda:None
        def consume():
            try:
                exec(code,dict(cargar_offset=lambda:None,guardar_offset=offsets.append,
                               telegram=self.app.telegram,aplicacion=self.app,LunaError=telegram.LunaError,
                               HttpJsonError=telegram.HttpJsonError,time=time,sys=sys,
                               vigilante=SimpleNamespace(detener=noop),bloqueo=SimpleNamespace(close=noop)))
            except Done:
                pass
            except BaseException as err:
                errors.append(err)
        with patch.object(telegram.urllib.request,"urlopen",side_effect=stall):
            worker=threading.Thread(target=consume,daemon=True);worker.start()
            try:
                self.assertTrue(entered.wait(4))
                self.assertFalse(followup.wait(0.35))
                self.assertEqual(offsets,[])
            finally:
                release.set();worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors,[])
        self.assertTrue(followup.is_set())
        self.assertEqual(offsets,[101,102])
        self.assertEqual(self.app.telegram.enviados,[(1,"fixture pronto")])
        self.motor.responder.assert_not_called()
        print("VOICE_UPLOAD_SERIAL_BLOCKING_REPRODUCED")

if __name__=="__main__":
    unittest.main()
