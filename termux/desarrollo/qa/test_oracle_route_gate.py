"""Inert QA only. No OCI SDK, sockets, credentials, or resource changes."""
import inspect
import textwrap
import unittest
from types import SimpleNamespace as NS

OLD = 'if not any(rule.destination=="0.0.0.0/0" and "internetgateway" in rule.network_entity_id for rule in rt.route_rules):continue'


def route_ready(net, rt, vcn):
    # Conservative direct IPv4 topology: no other public route or ingress override.
    if rt.lifecycle_state != 'AVAILABLE' or rt.vcn_id != vcn.id:
        return False
    rules = rt.route_rules
    if len(rules) != 1:
        return False
    rule = rules[0]
    if (rule.destination_type != 'CIDR_BLOCK' or rule.destination != '0.0.0.0/0'
            or not rule.network_entity_id.startswith('ocid1.internetgateway.')):
        return False
    gw = net.get_internet_gateway(rule.network_entity_id).data
    return (gw.id == rule.network_entity_id and gw.vcn_id == vcn.id
            and gw.lifecycle_state == 'AVAILABLE' and gw.is_enabled is True
            and not gw.route_table_id)


def candidate(workflow):
    anchor = '          def model_metadata():\n'
    if workflow.count(OLD) != 1 or workflow.count(anchor) != 1 or 'def route_ready(' in workflow:
        raise ValueError('base ausente, ambigua o ya modificada')
    code = textwrap.indent(inspect.getsource(route_ready), '          ')
    return workflow.replace(anchor, code + anchor, 1).replace(OLD, 'if not route_ready(net,rt,v):continue', 1)


class RouteQA(unittest.TestCase):
    def setUp(self):
        self.vcn = NS(id='vcn-test')
        self.rule = NS(destination_type='CIDR_BLOCK', destination='0.0.0.0/0', network_entity_id='ocid1.internetgateway.test')
        self.rt = NS(lifecycle_state='AVAILABLE', vcn_id=self.vcn.id, route_rules=[self.rule])
        self.gw = NS(id=self.rule.network_entity_id, vcn_id=self.vcn.id, lifecycle_state='AVAILABLE', is_enabled=True, route_table_id=None)
        self.net = NS(get_internet_gateway=lambda _: NS(data=self.gw))

    def check(self):
        return route_ready(self.net, self.rt, self.vcn)

    def test_valid(self):
        self.assertTrue(self.check())

    def test_disabled_gateway_false_positive(self):
        self.gw.is_enabled = False
        self.assertTrue(any(r.destination == '0.0.0.0/0' and 'internetgateway' in r.network_entity_id for r in self.rt.route_rules))
        self.assertFalse(self.check())

    def test_wrong_gateway(self):
        for field, value in [('id', 'wrong'), ('vcn_id', 'wrong'), ('lifecycle_state', 'TERMINATING'), ('route_table_id', 'custom')]:
            with self.subTest(field=field):
                before = getattr(self.gw, field)
                setattr(self.gw, field, value)
                self.assertFalse(self.check())
                setattr(self.gw, field, before)

    def test_override_route(self):
        self.rt.route_rules.append(NS(destination='8.8.8.8/32'))
        self.assertFalse(self.check())

    def test_invalid_table(self):
        self.rt.lifecycle_state = 'TERMINATED'
        self.assertFalse(self.check())

    def test_exact_anchor(self):
        fixture = '          def model_metadata():\n' + OLD
        result = candidate(fixture)
        self.assertIn('if not route_ready(net,rt,v):continue', result)
        for bad in (fixture + fixture, result, ''):
            with self.assertRaises(ValueError):
                candidate(bad)


if __name__ == '__main__':
    unittest.main()
