"""QA only: reproduce manual install callback result gap at PR5 4f08195d.
No network, no actual installer, no real assets or service operations.
Run with Python 3; optionally pass the pinned manual_integrated_qa.py to
verify the exact source extract against GitHub's file before running tests.
"""
import hashlib
import sys
import textwrap
import unittest
from pathlib import Path
from unittest.mock import Mock

ORIGINAL = '''        def install():
            gate()
            if state()!="old":raise RuntimeError("Luna cambió antes de instalar")
            provision()
            gate()
            if state()!="old":raise RuntimeError("Luna cambió durante provisión")
            return lifecycle.apply(TARGET)
'''
# Proposed contract: if optional vision is not selected, use a distinct
# explicit result. If it is selected, success needs both an allowed status
# and a fresh verification by the pinned directory verifier. Do not delete
# or overwrite an existing unknown asset directory to make the check pass.
CANDIDATE = ORIGINAL.replace('            provision()\n', '''            result=provision()
            if vision_selected:
                if result not in ("prepared_verified", "already_verified") or not verify_assets():
                    raise RuntimeError("visión seleccionada no verificada; activos conservados")
            elif result!="not_requested":
                raise RuntimeError("provisión inesperada sin selección explícita")
''')

def fixture(source, result, *, selected=True, verified=True, error=None):
    g=dict(gate=Mock(),state=Mock(return_value="old"),provision=Mock(return_value=result,side_effect=error),
           lifecycle=Mock(),TARGET="8.0.44",vision_selected=selected,verify_assets=Mock(return_value=verified))
    g['lifecycle'].apply.return_value='new'
    exec(compile(textwrap.dedent(source),'<qa install closure>','exec'),g)
    return g

class Contract(unittest.TestCase):
    def test_existing_unknown_original_proceeds(self):
        g=fixture(ORIGINAL,'existing_assets_preserved',verified=False)
        self.assertEqual(g['install'](),'new')
        g['lifecycle'].apply.assert_called_once_with('8.0.44')
        g['verify_assets'].assert_not_called()
    def test_selected_invalid_assets_candidate_blocks(self):
        for status in ('existing_assets_preserved',None,'not_requested','unexpected'):
            with self.subTest(status=status):
                g=fixture(CANDIDATE,status,verified=False)
                with self.assertRaises(RuntimeError):g['install']()
                g['lifecycle'].apply.assert_not_called()
    def test_selected_success_must_reverify(self):
        for status in ('prepared_verified','already_verified'):
            with self.subTest(status=status):
                g=fixture(CANDIDATE,status,verified=False)
                with self.assertRaises(RuntimeError):g['install']()
                g['verify_assets'].assert_called_once()
                g['lifecycle'].apply.assert_not_called()
    def test_selected_valid_passes(self):
        for status in ('prepared_verified','already_verified'):
            with self.subTest(status=status):
                g=fixture(CANDIDATE,status)
                self.assertEqual(g['install'](),'new')
                g['verify_assets'].assert_called_once()
                g['lifecycle'].apply.assert_called_once_with('8.0.44')
    def test_not_requested_distinct_from_failed(self):
        g=fixture(CANDIDATE,'not_requested',selected=False,verified=False)
        self.assertEqual(g['install'](),'new')
        g['verify_assets'].assert_not_called()
        g=fixture(CANDIDATE,'prepared_verified',selected=False)
        with self.assertRaises(RuntimeError):g['install']()
        g['lifecycle'].apply.assert_not_called()
    def test_provision_exception_still_aborts(self):
        for source in (ORIGINAL,CANDIDATE):
            g=fixture(source,None,error=OSError('synthetic'))
            with self.assertRaises(OSError):g['install']()
            g['lifecycle'].apply.assert_not_called()
    def test_existing_post_provision_gate_preserved(self):
        g=fixture(CANDIDATE,'prepared_verified')
        g['state'].side_effect=['old','unknown']
        with self.assertRaises(RuntimeError):g['install']()
        self.assertEqual(g['gate'].call_count,2)
        g['lifecycle'].apply.assert_not_called()

if __name__=='__main__':
    if len(sys.argv)>1:
        full=Path(sys.argv.pop(1)).read_text(encoding='utf-8')
        assert full.count(ORIGINAL)==1,'source extract does not match'
    print('Original extract SHA256:',hashlib.sha256(ORIGINAL.encode()).hexdigest())
    unittest.main(verbosity=2)
