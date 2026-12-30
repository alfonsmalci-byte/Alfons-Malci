import sys,unittest,runpy
from unittest.mock import patch
import luna_navigator_js as m
import luna_navegacion as nav

class AndroidGuard(unittest.TestCase):
 def blockers(self):
  from contextlib import ExitStack
  stack=ExitStack()
  for obj,name in ((m,'_motor'),(m,'memoria_kb'),(m,'_comprobar_red'),(m,'_CDP'),(m.subprocess,'Popen'),(m.subprocess,'run'),(nav,'descargar_publico')):
   stack.enter_context(patch.object(obj,name,side_effect=AssertionError('unexpected '+name)))
  return stack
 def all_entries(self):
  for call in (lambda:m._requisitos(),lambda:m._preflight(),lambda:m.abrir_js('https://example.com/'),lambda:m.renderizar_documento('<p>fixture</p>'),lambda:m._worker('<p>fixture</p>',None,'net:[0]','/bin/chromium','/tmp')):
   with self.subTest(call=call),self.assertRaisesRegex(m.NavigatorJSError,'motor aislado no comprobado'):
    call()
 def test_android_platform_marker(self):
  with patch.object(sys,'platform','android'),self.blockers():self.all_entries()
 def test_legacy_termux_interpreter_marker(self):
  with patch.object(sys,'platform','linux'),patch.object(sys,'executable','/data/data/com.termux/files/usr/bin/python'),self.blockers():self.all_entries()
 def test_relocated_termux_system_marker(self):
  with patch.object(sys,'platform','linux'),patch.object(sys,'executable','/tmp/isolated/bin/python'),patch.object(m.os.path,'isfile',side_effect=lambda n:n=='/system/bin/getprop'),self.blockers():self.all_entries()
 def test_android_api_marker(self):
  with patch.object(sys,'platform','linux'),patch.object(sys,'getandroidapilevel',lambda:35,create=True),self.blockers():self.all_entries()
 def test_actual_non_android_platform_guard_never_calls_engine(self):
  with self.blockers():m._exigir_plataforma_navegador()
 def test_direct_worker_cli_guard(self):
  for args in (['luna_navigator_js.py','--preflight','net:[0]'],):
   with patch.object(sys,'platform','android'),patch.object(sys,'argv',args):
    with self.assertRaises(SystemExit) as inexc:runpy.run_path('luna_navigator_js.py',run_name='__main__')
    self.assertEqual(inexc.exception.code,2)
if __name__=='__main__':unittest.main(verbosity=2)
