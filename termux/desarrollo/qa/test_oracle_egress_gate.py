"""Inert QA for existing OCI egress; no network, SDK, credentials or deployment."""
import inspect
import textwrap
import unittest
from types import SimpleNamespace as NS


def https_egress_ready(net, subnet):
    # The bootstrap fetches packages, llama.cpp and the model over HTTPS.
    # Require an existing stateful IPv4 path; never add or widen rules.
    allowed = False
    for sid in subnet.security_list_ids:
        for rule in net.get_security_list(sid).data.egress_security_rules:
            if rule.protocol not in ('all', '6'):
                continue
            tcp = getattr(rule, 'tcp_options', None)
            port = getattr(tcp, 'destination_port_range', None)
            if rule.protocol == '6' and port is not None and not (port.min <= 443 <= port.max):
                continue
            # Conservatively reject any overlapping untracked HTTPS rule.
            if getattr(rule, 'is_stateless', None) is not False:
                return False
            if getattr(rule, 'destination_type', None) != 'CIDR_BLOCK':
                continue
            if rule.destination != '0.0.0.0/0':
                continue
            if getattr(tcp, 'source_port_range', None) is not None:
                continue
            allowed = True
    return allowed


def candidate(workflow):
    """Apply after prior SSH and route candidates, returning text only."""
    anchor = '          def model_metadata():\n'
    old = 'if safe_ingress(net,sub,approved):candidates.append((ad,sub))'
    if (workflow.count(anchor) != 1 or workflow.count(old) != 1
            or 'def https_egress_ready(' in workflow):
        raise ValueError('base ausente, ambigua o ya modificada')
    code = textwrap.indent(inspect.getsource(https_egress_ready), '          ')
    return workflow.replace(anchor, code + anchor, 1).replace(
        old, 'if safe_ingress(net,sub,approved) and https_egress_ready(net,sub):candidates.append((ad,sub))', 1)


def rule(protocol='6', dest='0.0.0.0/0', lo=443, hi=443, stateless=False,
         source=None, dest_type='CIDR_BLOCK'):
    return NS(protocol=protocol, destination=dest, destination_type=dest_type,
              is_stateless=stateless, tcp_options=NS(
                  destination_port_range=None if lo is None else NS(min=lo, max=hi),
                  source_port_range=source))


def check(*lists):
    net = NS(get_security_list=lambda sid: NS(data=NS(egress_security_rules=lists[sid])))
    return https_egress_ready(net, NS(security_list_ids=list(range(len(lists)))))


class EgressQA(unittest.TestCase):
    def test_existing_filter_ignores_no_egress(self):
        # Faithful candidate selection condition before the new check.
        fixture = 'if safe_ingress(net,sub,approved):candidates.append((ad,sub))'
        net = NS(get_security_list=lambda _: NS(data=NS(egress_security_rules=[])))
        ns = dict(safe_ingress=lambda *_: True, net=net, sub=NS(security_list_ids=[0]),
                  approved=object(), ad=object(), candidates=[])
        exec(fixture, ns)
        self.assertEqual(len(ns['candidates']), 1)
        ns.update(candidates=[], https_egress_ready=https_egress_ready)
        exec(fixture.replace('safe_ingress(net,sub,approved)',
                             'safe_ingress(net,sub,approved) and https_egress_ready(net,sub)'), ns)
        self.assertEqual(ns['candidates'], [])

    def test_existing_https_or_all(self):
        for r in (rule(), rule(lo=1, hi=65535), rule(lo=None), rule(protocol='all')):
            with self.subTest(r=r):
                self.assertTrue(check([r]))

    def test_missing_or_unproven_https(self):
        for rules in ([], [rule(lo=80, hi=80)], [rule(protocol='17')],
                      [rule(dest='::/0')], [rule(dest='10.0.0.0/8')],
                      [rule(dest_type='SERVICE_CIDR_BLOCK')],
                      [rule(source=NS(min=443, max=443))]):
            with self.subTest(rules=rules):
                self.assertFalse(check(rules))

    def test_stateless_conflict_in_another_list(self):
        self.assertFalse(check([rule()], [rule(stateless=True)]))
        self.assertFalse(check([rule()], [rule(stateless=None)]))
        self.assertTrue(check([rule()], [rule(lo=80, hi=80, stateless=True)]))

    def test_exact_anchor(self):
        fixture = ('          def model_metadata():\n'
                   'if safe_ingress(net,sub,approved):candidates.append((ad,sub))')
        result = candidate(fixture)
        self.assertIn('and https_egress_ready(net,sub)', result)
        self.assertIn('def https_egress_ready(', result)
        for bad in (fixture + fixture, result, ''):
            with self.assertRaises(ValueError):
                candidate(bad)


if __name__ == '__main__':
    unittest.main()
