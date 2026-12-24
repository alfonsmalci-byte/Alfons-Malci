"""QA aislada del arranque P1 después de 829; no red ni instalación.
Uso: python qa_getme_829.py /ruta/copia-reconstruida/telegram_luna.py
Extrae AST de las funciones exactas. No importa ni ejecuta el módulo completo.
La propuesta se compone en memoria y verifica que los anclajes sean únicos.
"""
import ast
import contextlib
import io
import sys
import time
import unittest
from pathlib import Path

START = '''    info = telegram.get_me()
    usuario = info.get("username", "bot")'''
START_NEW = '''    # Los diagnósticos explícitos conservan una sola consulta. El servicio
    # tolera caída transitoria de getMe antes de crear cualquier trabajador.
    info = (telegram.get_me() if check_only or check_real
            else telegram.get_me_con_reintento())
    usuario = info.get("username", "bot")'''
PREP = '''    def preparar_long_polling_con_reintento(self, dormir=time.sleep) -> None:
        # El llamador ya posee el lock del único consumidor. Si Internet
        # falta al arrancar, no lanzar otro vigilante ni trabajador ni
        # reiniciar continuamente todo el servicio.
        espera=2
        while True:
            try:
                self.preparar_long_polling()
                return
            except HttpJsonError as error:
                if error.status in (401,403,409):
                    raise LunaError("Telegram no autorizó el arranque; autenticación o consumidor en conflicto.") from None
                print(f"⚠️ Telegram inicial HTTP {error.status}; reintento en {espera}s",file=sys.stderr)
            except LunaError:
                print(f"⚠️ Telegram inicial no disponible; reintento en {espera}s",file=sys.stderr)
            dormir(espera)
            espera=min(espera*2,30)
'''
PREP_NEW = '''    def _inicio_con_reintento(self, accion, dormir=time.sleep):
        espera=2
        while True:
            try:
                return accion()
            except HttpJsonError as error:
                if error.status in (401,403,409):
                    raise LunaError("Telegram no autorizó el arranque; autenticación o consumidor en conflicto.") from None
                print(f"⚠️ Telegram inicial HTTP {error.status}; reintento en {espera}s",file=sys.stderr)
            except LunaError:
                print(f"⚠️ Telegram inicial no disponible; reintento en {espera}s",file=sys.stderr)
            dormir(espera)
            espera=min(espera*2,30)

    def get_me_con_reintento(self, dormir=time.sleep) -> dict:
        # getMe es solo lectura y no consume actualizaciones de Telegram.
        return self._inicio_con_reintento(self.get_me,dormir)

    def preparar_long_polling_con_reintento(self, dormir=time.sleep) -> None:
        # El llamador ya posee el lock del único consumidor.
        self._inicio_con_reintento(self.preparar_long_polling,dormir)
'''

def candidato(source):
    for old in (START, PREP):
        if source.count(old)!=1:
            raise ValueError('Base 829 no coincide; no aplicar a otra fase sin revisar')
    result=source.replace(START,START_NEW,1).replace(PREP,PREP_NEW,1)
    ast.parse(result)
    return result

class LunaError(Exception): pass
class HttpJsonError(LunaError):
    def __init__(self,status): self.status=status

def extraer(source):
    tree=ast.parse(source)
    bot=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='TelegramBot')
    names={'get_me','preparar_long_polling_con_reintento','_inicio_con_reintento','get_me_con_reintento'}
    methods=[n for n in bot.body if isinstance(n,ast.FunctionDef) and n.name in names]
    cls=ast.ClassDef(name='BotQA',bases=[],keywords=[],body=methods,decorator_list=[])
    scope={'time':time,'sys':sys,'LunaError':LunaError,'HttpJsonError':HttpJsonError}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'<metodos-extraidos>','exec'),scope)
    return scope['BotQA'],tree

def probar(source):
    original,_=extraer(source)
    after=candidato(source)
    Bot,tree=extraer(after)
    class Pruebas(unittest.TestCase):
        def test_original_getme_falla_antes_de_preparar(self):
            b=original()
            def falla(*args,**kw): raise LunaError('red')
            b.llamar=falla
            with self.assertRaises(LunaError): b.get_me()
            self.assertFalse(hasattr(b,'get_me_con_reintento'))
        def test_recupera_getme_transitorio(self):
            b=Bot(); calls=[]; sleeps=[]
            def llamar(name):
                calls.append(name)
                if len(calls)<3: raise LunaError('red')
                return {'result':{'id':1,'is_bot':True,'username':'synthetic'}}
            b.llamar=llamar
            self.assertEqual(b.get_me_con_reintento(sleeps.append)['username'],'synthetic')
            self.assertEqual(calls,['getMe']*3);self.assertEqual(sleeps,[2,4])
        def test_auth_permanente_sin_reintento(self):
            for status in (401,403,409):
                b=Bot();calls=[];sleeps=[]
                def llamar(name): calls.append(name);raise HttpJsonError(status)
                b.llamar=llamar
                with self.assertRaises(LunaError): b.get_me_con_reintento(sleeps.append)
                self.assertEqual(calls,['getMe']);self.assertEqual(sleeps,[])
        def test_backoff_limitado(self):
            b=Bot();calls=[];sleeps=[]
            def llamar(name):
                calls.append(name)
                if len(calls)<=7:raise HttpJsonError(503)
                return {'result':{'id':1,'is_bot':True}}
            b.llamar=llamar
            self.assertEqual(b.get_me_con_reintento(sleeps.append)['id'],1)
            self.assertEqual(sleeps,[2,4,8,16,30,30,30])
        def test_preparar_conserva_reintento(self):
            b=Bot();calls=[];sleeps=[]
            def preparar():
                calls.append('prepare')
                if len(calls)<2:raise LunaError('red')
            b.preparar_long_polling=preparar
            self.assertIsNone(b.preparar_long_polling_con_reintento(sleeps.append))
            self.assertEqual(calls,['prepare']*2);self.assertEqual(sleeps,[2])
        def test_ejecutar_elige_ruta_segun_modo(self):
            run=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='ejecutar')
            node=next(n for n in run.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='info' for t in n.targets))
            expr=compile(ast.Expression(node.value),'<ruta-arranque>','eval')
            class Fake:
                def get_me(self):return 'simple'
                def get_me_con_reintento(self):return 'retry'
            for co,cr,want in [(False,False,'retry'),(True,False,'simple'),(False,True,'simple'),(True,True,'simple')]:
                self.assertEqual(eval(expr,{'telegram':Fake(),'check_only':co,'check_real':cr}),want)
        def test_base_distinta_rechazada(self):
            with self.assertRaises(ValueError):candidato(source.replace(START,'    info = None',1))
    with contextlib.redirect_stderr(io.StringIO()):
        result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Pruebas))
    return result.wasSuccessful()

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    raise SystemExit(0 if probar(Path(sys.argv[1]).read_text(encoding='utf-8')) else 1)
