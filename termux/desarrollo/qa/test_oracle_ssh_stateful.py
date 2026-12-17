"""Offline QA for the proposed SSH ingress gate; no network or deployment."""
import ipaddress
import unittest
from types import SimpleNamespace as NS

# Exact excerpt from the earlier inert SSH candidate.
OLD = '''            if (rule.protocol != "6" or port is None or
                    port.min != 22 or port.max != 22 or n != approved):
                return False
            ssh = True
'''
NEW = '''            if (rule.protocol != "6" or port is None or
                    port.min != 22 or port.max != 22 or n != approved):
                return False
            # Direct SSH must support tracked responses and ephemeral client ports.
            if getattr(rule, "is_stateless", None) is not False:
                return False
            if getattr(tcp, "source_port_range", None) is not None:
                return False
            ssh = True
'''

def candidate(workflow):
    """Apply after the previous SSH gate, to text only; fail on stale anchors."""
    import textwrap
    old, new = (textwrap.indent(s, '          ') for s in (OLD, NEW))
    if workflow.count(old) != 1:
        raise ValueError('ancla SSH ausente o ambigua')
    return workflow.replace(old, new, 1)

# Isolated faithful fragment of prior gate, with synthetic OCI attributes.
BASE = '''def safe_ingress(net, subnet, approved):
    ssh = False
    for sid in subnet.security_list_ids:
        for rule in net.get_security_list(sid).data.ingress_security_rules:
            if rule.protocol in ("1", "58"):
                continue
            # A security-list union permits traffic if ANY rule permits it.
            if getattr(rule, "source_type", None) != "CIDR_BLOCK":
                return False
            try:
                n = ipaddress.ip_network(rule.source, strict=True)
            except (ValueError, TypeError):
                return False
            tcp = getattr(rule, "tcp_options", None)
            port = getattr(tcp, "destination_port_range", None)
''' + OLD + '    return ssh\n'

def evaluate(source, *rules):
    env = {'ipaddress': ipaddress}
    exec(source, env)
    net = NS(get_security_list=lambda sid: NS(data=NS(ingress_security_rules=rules)))
    return env['safe_ingress'](net, NS(security_list_ids=[0]), ipaddress.ip_network('8.8.8.8/32'))

def rule(stateless=False, source_port=None):
    return NS(protocol='6', source_type='CIDR_BLOCK', source='8.8.8.8/32',
              is_stateless=stateless, tcp_options=NS(destination_port_range=NS(min=22, max=22), source_port_range=source_port))

class TestSSH(unittest.TestCase):
    fixed = BASE.replace(OLD, NEW)
    def test_reproduce_stateless_false_positive(self):
        self.assertTrue(evaluate(BASE, rule(True)))
        self.assertFalse(evaluate(self.fixed, rule(True)))
    def test_source_port_false_positive(self):
        r = rule(source_port=NS(min=22, max=22))
        self.assertTrue(evaluate(BASE, r))
        self.assertFalse(evaluate(self.fixed, r))
    def test_stateful_unrestricted_client_ports(self):
        self.assertTrue(evaluate(self.fixed, rule()))
    def test_missing_state_and_conflicting_stateless_rule(self):
        r = rule(); del r.is_stateless
        self.assertFalse(evaluate(self.fixed, r))
        self.assertFalse(evaluate(self.fixed, rule(), rule(True)))
    def test_exact_anchor(self):
        import textwrap
        src = textwrap.indent(BASE, '          ')
        self.assertEqual(candidate(src), textwrap.indent(self.fixed, '          '))
        for bad in ('', src + src):
            with self.assertRaises(ValueError):
                candidate(bad)

if __name__ == '__main__':
    unittest.main()
