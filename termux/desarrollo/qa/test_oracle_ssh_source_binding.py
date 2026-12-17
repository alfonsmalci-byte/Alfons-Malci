"""Inert QA: wire the approved SSH source privately; never provision OCI.
Apply only to the integrated SSH candidate, not the current main workflow.
"""
import ipaddress
import unittest
from unittest.mock import patch
import os
import yaml
from test_oracle_ssh_ingress import approved_source

ANCHOR = '      - name: Provision only within verified free limits\n        env:\n'
ENV = '          LUNA_APPROVED_SSH_SOURCE: ${{ secrets.LUNA_APPROVED_SSH_SOURCE }}\n'
GUARD = '              approved=approved_source(os.environ.get("LUNA_APPROVED_SSH_SOURCE", ""))\n'
IPV4 = '              require(approved.version == 4,"ruta SSH IPv4 no verificada")\n'


def candidate(workflow):
    """Return text only; fail closed on an unexpected or already modified base."""
    if ENV in workflow or IPV4 in workflow or 'LUNA_APPROVED_SSH_SOURCE:' in workflow:
        raise ValueError('configuracion SSH ya existente: revisar')
    if workflow.count(ANCHOR) != 1 or workflow.count(GUARD) != 1:
        raise ValueError('ancla de candidato ausente o ambigua')
    if workflow.count('              c=setup()') != 1 or workflow.index(GUARD) > workflow.index('              c=setup()'):
        raise ValueError('origen debe validarse antes de OCI')
    return workflow.replace(ANCHOR, ANCHOR + ENV, 1).replace(GUARD, GUARD + IPV4, 1)


FIXTURE = '''jobs:
  provision:
    steps:
      - name: Provision only within verified free limits
        env:
          OCI_CONFIG: ${{ secrets.OCI_CONFIG }}
        run: |
          def main():
              approved=approved_source(os.environ.get("LUNA_APPROVED_SSH_SOURCE", ""))
              c=setup()
'''


class TestSourceBinding(unittest.TestCase):
    def test_secret_bound_to_step_only(self):
        updated = candidate(FIXTURE)
        step = yaml.safe_load(updated)['jobs']['provision']['steps'][0]
        self.assertEqual(step['env']['LUNA_APPROVED_SSH_SOURCE'], '${{ secrets.LUNA_APPROVED_SSH_SOURCE }}')
        self.assertEqual(step['env']['OCI_CONFIG'], '${{ secrets.OCI_CONFIG }}')
        self.assertNotIn('LUNA_APPROVED_SSH_SOURCE:', step['run'])

    def test_unknown_or_ambiguous_base(self):
        for bad in (FIXTURE.replace(ANCHOR, ''), FIXTURE.replace(GUARD, ''), FIXTURE + FIXTURE,
                    candidate(FIXTURE), FIXTURE.replace(GUARD, '').replace('              c=setup()\n', '              c=setup()\n' + GUARD)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    candidate(bad)

    def test_actual_generated_guard_before_setup(self):
        code = yaml.safe_load(candidate(FIXTURE))['jobs']['provision']['steps'][0]['run']
        calls = []
        def require(cond, msg):
            if not cond:
                raise RuntimeError(msg)
        ns = dict(approved_source=approved_source, os=os, require=require, setup=lambda: calls.append('setup'))
        exec(compile(code, '<synthetic guard>', 'exec'), ns)
        for value in (None, '', '0.0.0.0/0', '8.8.8.0/24', '10.0.0.1/32', '2001:4860:4860::8888/128'):
            with self.subTest(value=value), patch.dict(os.environ, {}, clear=True):
                if value is not None:
                    os.environ['LUNA_APPROVED_SSH_SOURCE'] = value
                with self.assertRaises(RuntimeError):
                    ns['main']()
                self.assertEqual(calls, [])
        with patch.dict(os.environ, {'LUNA_APPROVED_SSH_SOURCE': '8.8.8.8/32'}, clear=True):
            ns['main']()
        self.assertEqual(calls, ['setup'])


if __name__ == '__main__':
    unittest.main()
