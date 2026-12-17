"""Inert QA only: no OCI calls, no deployment, no actual source address.
Run: python test_oracle_ssh_ingress.py
candidate() prepares text for review; do not activate without a verified owner source.
"""
import ipaddress
import unittest
from types import SimpleNamespace as NS

ORIGINAL = '''def safe_ingress(net, subnet):
    ssh=False
    for sid in subnet.security_list_ids:
        for rule in net.get_security_list(sid).data.ingress_security_rules:
            if rule.protocol in ("1","58"):continue
            if rule.protocol=="6" and rule.tcp_options and rule.tcp_options.destination_port_range:
                port=rule.tcp_options.destination_port_range
                if port.min==22 and port.max==22:
                    ssh=True;continue
            # Refuse any broad public access, never alter existing rules.
            try:
                n=ipaddress.ip_network(rule.source,strict=False)
            except ValueError:return False
            if not n.is_private:return False
    return ssh
'''


def approved_source(value):
    """One explicitly approved public host; no guessed or logged address."""
    try:
        n = ipaddress.ip_network(value, strict=True)
    except (ValueError, TypeError):
        raise RuntimeError("origen SSH autorizado no verificado") from None
    if n.prefixlen != n.max_prefixlen or not n.is_global or n.is_multicast:
        raise RuntimeError("origen SSH autorizado no es un host publico")
    return n


def safe_ingress(net, subnet, approved):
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
            if (rule.protocol != "6" or port is None or
                    port.min != 22 or port.max != 22 or n != approved):
                return False
            ssh = True
    return ssh


def candidate(workflow):
    """Require exact integrated candidate; return text only, never write it."""
    import inspect
    import textwrap
    indent = lambda s: textwrap.indent(s, '          ')
    before = indent(ORIGINAL)
    after = indent(inspect.getsource(approved_source) + '\n' + inspect.getsource(safe_ingress))
    pairs = [(before, after),
             ('              require_cooldown(datetime.now(timezone.utc))\n',
              '              require_cooldown(datetime.now(timezone.utc))\n'
              '              approved=approved_source(os.environ.get("LUNA_APPROVED_SSH_SOURCE", ""))\n'),
             ('if safe_ingress(net,sub):candidates.append((ad,sub))',
              'if safe_ingress(net,sub,approved):candidates.append((ad,sub))')]
    for old, new in pairs:
        if workflow.count(old) != 1:
            raise ValueError('ancla de candidato ausente o ambigua')
        workflow = workflow.replace(old, new, 1)
    return workflow


def rule(source, protocol='6', lo=22, hi=22, source_type='CIDR_BLOCK'):
    return NS(source=source, source_type=source_type, protocol=protocol,
              tcp_options=NS(destination_port_range=NS(min=lo, max=hi)))


def inventory(*lists):
    return (NS(get_security_list=lambda sid: NS(data=NS(ingress_security_rules=lists[sid]))),
            NS(security_list_ids=list(range(len(lists)))))


class TestIngress(unittest.TestCase):
    def setUp(self):
        # Synthetic address, NOT a user source or a network target.
        self.approved = approved_source('8.8.8.8/32')
        self.rule = rule('8.8.8.8/32')

    def check(self, *lists):
        return safe_ingress(*inventory(*lists), self.approved)

    def test_original_reproduces_open_ssh(self):
        env = {'ipaddress': ipaddress}
        exec(ORIGINAL, env)
        for source in ('0.0.0.0/0', '::/0'):
            self.assertTrue(env['safe_ingress'](*inventory([rule(source)])))
            self.assertFalse(self.check([rule(source)]))

    def test_exact_host(self):
        self.assertTrue(self.check([self.rule]))
        self.assertTrue(self.check([rule('0.0.0.0/0', protocol='1'), self.rule]))

    def test_union_rejects_broad_second_list(self):
        self.assertFalse(self.check([self.rule], [rule('0.0.0.0/0')]))

    def test_other_sources_and_ports(self):
        for bad in (rule('8.8.4.4/32'), rule('8.8.8.0/24'), rule('8.8.8.8/32', hi=8089),
                    rule('10.0.0.0/8', lo=8089, hi=8089), rule('8.8.8.8/32', protocol='17'),
                    rule('bad'), rule('8.8.8.8/32', source_type='SERVICE_CIDR_BLOCK')):
            with self.subTest(bad=bad):
                self.assertFalse(self.check([self.rule, bad]))

    def test_missing_source_and_non_host(self):
        for value in ('', None, '0.0.0.0/0', '::/0', '10.0.0.1/32', '224.0.0.1/32', '8.8.8.0/24'):
            with self.subTest(value=value):
                with self.assertRaises(RuntimeError):
                    approved_source(value)

    def test_no_ssh(self):
        self.assertFalse(self.check([]))
        self.assertFalse(self.check([rule('0.0.0.0/0', protocol='1')]))

    def test_candidate_exact_anchors(self):
        import textwrap
        src = textwrap.indent(ORIGINAL, '          ') + (
            '              require_cooldown(datetime.now(timezone.utc))\n'
            '              if safe_ingress(net,sub):candidates.append((ad,sub))\n')
        fixed = candidate(src)
        self.assertIn('LUNA_APPROVED_SSH_SOURCE', fixed)
        self.assertIn('safe_ingress(net,sub,approved)', fixed)
        with self.assertRaises(ValueError):
            candidate(src + src)


if __name__ == '__main__':
    unittest.main()
