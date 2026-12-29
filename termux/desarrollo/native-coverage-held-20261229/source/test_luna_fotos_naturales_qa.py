"""Entrada real de Telegram con datos y transporte de prueba; no cuenta real."""
import io,json,tempfile,time,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
from test_telegram_luna import _aplicacion_falsa,_RendimientoFalso

class FotosNaturales(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.motor=Mock(modo_motor="nube")
        self.motor.responder.return_value=("respuesta de prueba","modelo","fake")
        self.motor.responder_imagen.side_effect=tl.LunaError("sin vision")
        self.app=_aplicacion_falsa(self.motor)
        self.app.telegram.descargar_archivo=Mock(return_value=b"synthetic-image")
        self.app._estado=Mock(return_value="Estado real de prueba")
        self.app._diagnostico=Mock(return_value="Diagnóstico real de prueba")
    def message(self,chat=1,**kw):
        return {"chat":{"id":chat,"type":"private"},"from":{"id":chat},"message_id":100,**kw}
    def photo(self,chat=1,file_id="SYNTH-photo-A",caption="😉",**kw):
        return self.message(chat,photo=[{"file_id":file_id,"file_size":42,"width":200,"height":200}],caption=caption,**kw)
    def send(self,m):
        with patch.object(tl,"ROOT",self.root):
            self.app.manejar(m)
        return self.app.telegram.enviados[-1][1]
    def test_video_emoji_and_literal_followup_no_invented_path(self):
        r=self.send(self.photo())
        self.assertIn("Recibí la foto",r);self.assertIn("no puedo analizar los objetos",r)
        self.assertIn("Analiza esta imagen",self.motor.responder_imagen.call_args.args[0][-1]["content"])
        self.assertIsNone(self.app.memoria_chat.guardado)
        r=self.send(self.message(text="Lo puedes ver la foto que te mandé"))
        self.assertIn("Recibí la foto",r)
        self.assertEqual(self.app.telegram.descargar_archivo.call_count,2)
        self.motor.responder.assert_not_called()
        self.assertNotIn("ruta completa",r)
        self.assertNotIn("synthetic-image",repr(self.app.contexto_fotos.ultima))
    def test_ocr_natural_after_photo_uses_existing_reference(self):
        self.send(self.photo())
        self.motor.responder_imagen.reset_mock()
        with patch.object(tl,"ocr_imagen",return_value="[Texto OCR; puede contener errores de reconocimiento]\nABC") as ocr:
            r=self.send(self.message(text="Lee el texto de la foto"))
        self.assertIn("ABC",r)
        ocr.assert_called_once_with(b"synthetic-image",modo="auto",idioma=None)
        self.assertEqual(self.app.telegram.descargar_archivo.call_count,2)
        self.motor.responder_imagen.assert_not_called();self.motor.responder.assert_not_called()
    def test_standalone_ocr_when_no_reference_then_emoji_photo(self):
        self.assertIn("Envíame la foto directamente",self.send(self.message(text="/ocr")))
        with patch.object(tl,"ocr_imagen",return_value="OCR: XYZ") as ocr:
            self.assertIn("XYZ",self.send(self.photo()))
        ocr.assert_called_once()
        self.motor.responder_imagen.assert_not_called();self.motor.responder.assert_not_called()
    def test_pending_ocr_does_not_override_explicit_vision_caption(self):
        self.send(self.message(text="/ocr"))
        with patch.object(tl,"ocr_imagen") as ocr:
            r=self.send(self.photo(caption="Describe lo que ves"))
        self.assertIn("Recibí la foto",r)
        ocr.assert_not_called()
        self.assertEqual(self.motor.responder_imagen.call_args.args[0][-1]["content"],"Describe lo que ves")
    def test_reply_owner_photo_chooses_replied_photo_not_latest(self):
        a=self.photo(file_id="SYNTH-photo-A")
        b=self.photo(file_id="SYNTH-photo-B")
        self.send(a);self.send(b)
        with patch.object(tl,"ocr_imagen",return_value="OCR textos"):
            self.send(self.message(text="Lee el texto de esta foto",reply_to_message=a))
        self.assertEqual(self.app.telegram.descargar_archivo.call_args.args,("SYNTH-photo-A",))
        self.motor.responder.assert_not_called()
    def test_cross_chat_or_wrong_sender_reply_never_downloaded(self):
        self.send(self.photo())
        before=self.app.telegram.descargar_archivo.call_count
        other=self.photo(chat=2)
        r=self.send(self.message(text="Lee el texto de la foto",reply_to_message=other))
        self.assertIn("remitente",r)
        wrong=self.photo();wrong["from"]={"id":999}
        r=self.send(self.message(text="Lo puedes ver la foto que te mandé",reply_to_message=wrong))
        self.assertIn("remitente",r)
        self.assertEqual(self.app.telegram.descargar_archivo.call_count,before)
        self.motor.responder.assert_not_called()
    def test_cache_expiry_and_isolation(self):
        self.send(self.photo())
        self.app.contexto_fotos.ultima=(time.monotonic()-1801,1,self.app.contexto_fotos.ultima[2])
        r=self.send(self.message(text="Lo puedes ver la foto que te mandé"))
        self.assertIn("No tengo acceso a una foto reciente",r)
        self.send(self.photo())
        before=self.app.telegram.descargar_archivo.call_count
        r=self.send(self.message(chat=2,text="Lo puedes ver la foto que te mandé"))
        self.assertIn("No tengo acceso",r)
        self.assertEqual(self.app.telegram.descargar_archivo.call_count,before)
    def test_bad_new_photo_does_not_reuse_older_photo(self):
        self.send(self.photo())
        with patch.object(self.app.telegram,"descargar_archivo",side_effect=tl.LunaError("descarga fallida")):
            self.send(self.photo(file_id="SYNTH-photo-B"))
        r=self.send(self.message(text="Lo puedes ver la foto que te mandé"))
        self.assertIn("No tengo acceso a una foto reciente",r)
        self.motor.responder.assert_not_called()
    def test_natural_ocr_caption_and_no_automatic_ocr_of_objects(self):
        with patch.object(tl,"ocr_imagen",return_value="Texto leído") as ocr:
            self.assertIn("Texto leído",self.send(self.photo(caption="Lee el texto de esta imagen")))
        ocr.assert_called_once()
        with patch.object(tl,"ocr_imagen") as ocr:
            self.send(self.photo(caption="¿Qué ves en la foto?"))
        ocr.assert_not_called()
    def test_help_two_commands_and_natural_status_no_model(self):
        help_text=self.send(self.message(text="¿Qué puedes hacer?"))
        self.assertLessEqual(len(help_text),400)
        self.assertEqual(help_text.count("/"),2)
        self.assertIn("OCR local",help_text)
        self.assertEqual(self.send(self.message(text="/funciones")),help_text)
        self.assertEqual(self.send(self.message(text="Revisa tu estado")),"Estado real de prueba")
        self.assertEqual(self.send(self.message(text="Revisa tus conexiones")),"Diagnóstico real de prueba")
        self.motor.responder.assert_not_called()
    def test_delete_history_disabled_and_existing_photo_archive_not_touched(self):
        self.app.memoria_chat.borrar=Mock()
        self.assertIn("conservo",self.send(self.message(text="/reiniciar")))
        self.assertIn("conservo",self.send(self.message(text="/borrar_conversacion")))
        self.app.memoria_chat.borrar.assert_not_called()
    def test_menu_default_changed_once_and_compatible_polling(self):
        state=[{"command":"old","description":"old"}];calls=[]
        def fake(url,**kw):
            nonlocal state
            method=url.split("/")[-1];calls.append(method)
            if method=="getMyCommands":return {"ok":True,"result":state}
            if method=="setMyCommands":
                self.assertEqual(kw["cuerpo"]["scope"],{"type":"default"})
                state=kw["cuerpo"]["commands"]
                return {"ok":True,"result":True}
            if method=="getWebhookInfo":
                return {"ok":True,"result":{"url":"","pending_update_count":0}}
            raise AssertionError(method)
        bot=tl.TelegramBot("123:synthetic",solicitante=fake)
        bot.preparar_long_polling();bot.preparar_long_polling()
        self.assertEqual([x["command"] for x in state],["estado","ayuda"])
        self.assertEqual(calls.count("setMyCommands"),1)
        self.assertEqual(calls.count("getWebhookInfo"),2)
        self.assertNotIn("deleteWebhook",calls)
    def test_default_real_vision_no_provider_or_catalog_call(self):
        motor=tl.MotorIA({"LUNA_PROVIDERS":"openrouter,gemini,openai","OPENROUTER_API_KEY":"synthetic","GEMINI_API_KEY":"synthetic","OPENAI_API_KEY":"synthetic"},
                         rendimiento=_RendimientoFalso(),decisiones=Mock())
        with patch.object(tl.cerebro,"modo",return_value="nube"),patch.object(tl,"_abrir_api",side_effect=AssertionError("unexpected external")) as network:
            with self.assertRaises(tl.CosteNoVerificado):
                motor.responder_imagen([{"role":"user","content":"ve la foto"}],b"synthetic","image/jpeg")
        network.assert_not_called()

    def test_explicit_visual_question_and_old_photo_after_new_non_photo(self):
        self.send(self.photo())
        self.send(self.message(text="¿Qué hay en la imagen?"))
        self.assertEqual(self.app.telegram.descargar_archivo.call_count,2)
        self.motor.responder.assert_not_called()
    def test_expired_pending_and_language_command(self):
        self.send(self.message(text="/ocr_linea_eng"))
        self.app.contexto_fotos.pendiente=(time.monotonic()-1,1,"/ocr_linea_eng")
        with patch.object(tl,"ocr_imagen") as ocr:
            r=self.send(self.photo())
        self.assertIn("Recibí la foto",r);ocr.assert_not_called()
        with patch.object(tl,"ocr_imagen",return_value="OCR English") as ocr:
            self.assertIn("English",self.send(self.message(text="/ocr_linea_eng")))
        ocr.assert_called_once_with(b"synthetic-image",modo="linea",idioma="eng")
    def test_no_private_context_or_network_in_ocr_reference(self):
        self.send(self.photo())
        self.app.memoria_chat.obtener=Mock(return_value=[{"role":"user","content":"synthetic secret"}])
        with patch.object(tl,"ocr_imagen",return_value="OCR local") as ocr:
            self.assertIn("OCR local",self.send(self.message(text="¿Qué texto aparece en esta imagen?")))
        self.app.memoria_chat.obtener.assert_not_called()
        self.motor.responder.assert_not_called()
        ocr.assert_called_once()
