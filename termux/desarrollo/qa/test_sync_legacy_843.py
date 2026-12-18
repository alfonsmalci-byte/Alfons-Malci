"""Offline candidate only: disable the legacy .env rsync path in P1 8.0.43.
No network, no real configuration, no changes to the update engine.
This does not implement the replacement authenticated memory sync.
"""
import ast
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

ORIGINAL = '''def sincronizar_nube():
    host = os.getenv("LUNA_CLOUD_HOST")
    user = os.getenv("LUNA_CLOUD_USER")
    key = os.getenv("LUNA_CLOUD_KEY")
    if host and user and key and os.path.exists(key):
        cmd = f"rsync -avz -e 'ssh -i {key} -p 22' ~/luna/.env {user}@{host}:~/backup_luna/ > /dev/null 2>&1"
        subprocess.Popen(cmd, shell=True)
        return True
    return False'''

REPLACEMENT = '''def sincronizar_nube():
    # Legacy sync is intentionally disabled: .env is not authorized sync data.
    # Return failure until the approved private state/memory protocol is used.
    return False'''


def candidate(source):
    """Return a proposed source change; fail on a changed or ambiguous base."""
    nodes = [n for n in ast.parse(source).body
             if isinstance(n, ast.FunctionDef) and n.name == 'sincronizar_nube']
    if len(nodes) != 1 or ast.get_source_segment(source, nodes[0]) != ORIGINAL:
        raise ValueError('legacy sync source differs from reviewed 8.0.43 function')
    if source.count(ORIGINAL) != 1:
        raise ValueError('ambiguous legacy sync source')
    changed = source.replace(ORIGINAL, REPLACEMENT, 1)
    ast.parse(changed)
    return changed


class LegacySyncQA(unittest.TestCase):
    def run_function(self, code, configured=True):
        values = {'LUNA_CLOUD_HOST': 'test.invalid', 'LUNA_CLOUD_USER': 'test',
                  'LUNA_CLOUD_KEY': '/synthetic/not-a-key'} if configured else {}
        getenv = Mock(side_effect=values.get)
        exists = Mock(return_value=True)
        popen = Mock()
        ns = {'os': SimpleNamespace(getenv=getenv, path=SimpleNamespace(exists=exists)),
              'subprocess': SimpleNamespace(Popen=popen)}
        exec(compile(code, '<isolated-reviewed-function>', 'exec'), ns)
        return ns['sincronizar_nube'](), getenv, exists, popen

    def test_original_attempts_secret_transfer_and_reports_success(self):
        result, _, _, popen = self.run_function(ORIGINAL)
        self.assertTrue(result)
        popen.assert_called_once()
        self.assertIn('~/luna/.env', popen.call_args.args[0])
        self.assertTrue(popen.call_args.kwargs['shell'])

    def test_candidate_configured_no_side_effects(self):
        result, getenv, exists, popen = self.run_function(candidate(ORIGINAL))
        self.assertFalse(result)
        for mock in (getenv, exists, popen):
            mock.assert_not_called()

    def test_candidate_unconfigured_no_side_effects(self):
        result, getenv, exists, popen = self.run_function(candidate(ORIGINAL), False)
        self.assertFalse(result)
        for mock in (getenv, exists, popen):
            mock.assert_not_called()

    def test_other_code_unchanged(self):
        suffix = '\n\ndef other():\n    return 17\n'
        self.assertEqual(candidate(ORIGINAL + suffix), REPLACEMENT + suffix)

    def test_reject_changed_anchor(self):
        with self.assertRaises(ValueError):
            candidate(ORIGINAL.replace('rsync -avz', 'rsync -av'))

    def test_reject_duplicate_function(self):
        with self.assertRaises(ValueError):
            candidate(ORIGINAL + '\n\n' + ORIGINAL)


if __name__ == '__main__':
    unittest.main(verbosity=2)
