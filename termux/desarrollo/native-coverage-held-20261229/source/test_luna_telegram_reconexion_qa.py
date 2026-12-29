"""Prueba del contrato de reconexión del transporte Telegram, sin red."""
import unittest
from unittest.mock import Mock,patch
import telegram_luna as tl

class ReconexionTests(unittest.TestCase):
    def bot(self,fn):
        return tl.TelegramBot("123:synthetic",solicitante=fn)
    def test_batch_result_malformed_is_not_recovery(self):
        for result in (None,False,{},[None],[{"message":{"text":"synthetic"}}],
                       [{"update_id":True}],[{"update_id":-1}],
                       [{"update_id":9},{"update_id":9}]):
            with self.subTest(result=result),self.assertRaises(tl.LunaError):
                self.bot(lambda *_a,**_k:{"ok":True,"result":result}).actualizaciones(8)
    def test_empty_valid_batch_and_offset_are_preserved(self):
        calls=[]
        def fake(url,**kw):
            calls.append(kw["cuerpo"])
            return {"ok":True,"result":[]}
        self.assertEqual(self.bot(fake).actualizaciones(12),[])
        self.assertEqual(calls[0]["offset"],12)
        self.assertEqual(calls[0]["allowed_updates"],["message"])
    def test_network_failure_at_start_holds_then_explicit_later_setup(self):
        calls=[];sleeps=[]
        def fake(url,**kw):
            name=url.split("/")[-1];calls.append(name)
            if name=="getWebhookInfo" and calls.count(name)<=2:
                raise tl.LunaError("network temporary")
            if name=="getMyCommands":return {"ok":True,"result":[{"command":"estado","description":"Estado de Luna"},{"command":"ayuda","description":"Ayuda breve"}]}
            if name=="getWebhookInfo":return {"ok":True,"result":{"url":"","pending_update_count":0}}
            raise AssertionError(name)
        bot=self.bot(fake)
        # Each unsuccessful admission returns to its caller, not an
        # inner retry that would keep the only consumer lock occupied.
        for _ in range(2):
            with self.assertRaises(tl.WebhookNoComprobable):
                bot.preparar_long_polling_con_reintento(dormir=sleeps.append)
        bot.preparar_long_polling_con_reintento(dormir=sleeps.append)
        self.assertEqual(sleeps,[])
        self.assertEqual(calls,["getWebhookInfo","getWebhookInfo","getWebhookInfo","getMyCommands"])
    def test_authentication_or_conflict_does_not_retry_startup_blindly(self):
        for status in (401,403,409):
            calls=[];sleep=Mock()
            def fake(url,**kw):
                calls.append(url)
                raise tl.HttpJsonError(status,"synthetic")
            with self.subTest(status=status),self.assertRaises(tl.LunaError):
                self.bot(fake).preparar_long_polling_con_reintento(dormir=sleep)
            self.assertEqual(len(calls),1)
            sleep.assert_not_called()
    def test_unverified_webhook_503_never_retries_or_changes_menu(self):
        calls=[];sleeps=[]
        def fake(url,**kw):
            name=url.split("/")[-1];calls.append(name)
            if name=="getWebhookInfo":raise tl.HttpJsonError(503,"synthetic")
            raise AssertionError(name)
        with self.assertRaises(tl.WebhookNoComprobable):
            self.bot(fake).preparar_long_polling_con_reintento(dormir=sleeps.append)
        self.assertEqual(sleeps,[])
        self.assertEqual(calls,["getWebhookInfo"])

    def test_getme_retries_real_bot_method_before_create_workers(self):
        calls=[]; sleeps=[]
        def fake(url,**kw):
            name=url.split("/")[-1]; calls.append(name)
            if len(calls)==1: raise tl.LunaError("network temporary")
            if len(calls)==2: return {"ok":True,"result":None}
            return {"ok":True,"result":{"id":123,"is_bot":True,"username":"synthetic"}}
        bot=self.bot(fake)
        original=bot.get_me_con_reintento
        with patch.object(bot,"get_me_con_reintento",side_effect=lambda:original(sleeps.append)), \
             patch.object(tl,"cargar_env",return_value={"TELEGRAM_TOKEN":"123:synthetic"}), \
             patch.object(tl,"TelegramBot",return_value=bot), \
             patch.object(tl,"MotorIA",side_effect=RuntimeError("stop after getMe")) as motor, \
             patch.object(tl,"adquirir_bloqueo") as lock, \
             patch.object(tl,"Aplicacion") as app:
            with self.assertRaisesRegex(RuntimeError,"stop after getMe"):
                tl.ejecutar()
            motor.assert_called_once();lock.assert_not_called();app.assert_not_called()
        self.assertEqual(calls,["getMe"]*3);self.assertEqual(sleeps,[2,4])

    def test_getme_rejects_malformed_identity(self):
        for result in (None,False,[],{},{"id":True,"is_bot":True},{"id":0,"is_bot":True},
                       {"id":123,"is_bot":False},{"id":"123","is_bot":True}):
            with self.subTest(result=result),self.assertRaises(tl.LunaError):
                self.bot(lambda *_a,**_k:{"ok":True,"result":result}).get_me()

    def test_getme_authentication_or_conflict_stops_startup(self):
        for status in (401,403,409):
            calls=[];sleep=Mock()
            def fake(url,**kw):
                calls.append(url.split("/")[-1]);raise tl.HttpJsonError(status,"synthetic")
            with self.subTest(status=status),self.assertRaises(tl.LunaError):
                self.bot(fake).get_me_con_reintento(dormir=sleep)
            self.assertEqual(calls,["getMe"]);sleep.assert_not_called()

    def test_getme_backoff_capped(self):
        calls=[]; sleeps=[]
        def fake(url,**kw):
            calls.append(url.split("/")[-1])
            if len(calls)<=7:raise tl.HttpJsonError(503,"synthetic")
            return {"ok":True,"result":{"id":123,"is_bot":True}}
        self.assertEqual(self.bot(fake).get_me_con_reintento(sleeps.append)["id"],123)
        self.assertEqual(calls,["getMe"]*8);self.assertEqual(sleeps,[2,4,8,16,30,30,30])

    def test_getme_explicit_diagnostics_do_not_repeat(self):
        for co,cr in ((True,False),(False,True),(True,True)):
            calls=[]
            def fake(url,**kw):
                calls.append(url.split("/")[-1]);raise tl.LunaError("network temporary")
            with patch.object(tl,"cargar_env",return_value={"TELEGRAM_TOKEN":"123:synthetic"}), \
                 patch.object(tl,"TelegramBot",return_value=self.bot(fake)), \
                 patch.object(tl,"MotorIA") as motor, \
                 patch.object(tl,"adquirir_bloqueo") as lock:
                with self.assertRaises(tl.LunaError):
                    tl.ejecutar(check_only=co,check_real=cr)
                motor.assert_not_called();lock.assert_not_called()
            self.assertEqual(calls,["getMe"])
