"""Inert QA: stop OCI retries at the first rejection; no network or credentials."""
import inspect
import textwrap
import unittest
from types import SimpleNamespace as NS

OLD = '''def allrows(fn, *args, **kw):
    return oci.pagination.list_call_get_all_results(fn,*args,**kw).data
'''
CLIENTS = ('identity.IdentityClient', 'core.ComputeClient',
           'core.VirtualNetworkClient', 'core.BlockstorageClient', 'limits.LimitsClient')


def allrows(fn, *args, **kw):
    # The SDK pagination convenience helper itself retries. Use distinct pages
    # with explicit no-retry instead; never continue with an incomplete inventory.
    if 'page' in kw or 'retry_strategy' in kw:
        raise RuntimeError('paginacion OCI inesperada')
    rows, seen = [], set()
    for _ in range(100):
        response = fn(*args, retry_strategy=oci.retry.NoneRetryStrategy(), **kw)
        rows.extend(response.data)
        token = response.next_page
        if not token:
            return rows
        if token in seen:
            raise RuntimeError('paginacion OCI repetida')
        seen.add(token)
        kw['page'] = token
    raise RuntimeError('inventario OCI supera limite seguro de paginas')


def candidate(workflow):
    old = textwrap.indent(OLD, '          ')
    if workflow.count(old) != 1:
        raise ValueError('ancla de paginacion ausente o ambigua')
    workflow = workflow.replace(old, textwrap.indent(inspect.getsource(allrows), '          '), 1)
    for client in CLIENTS:
        old = 'oci.' + client + '(c)'
        if workflow.count(old) != 1:
            raise ValueError('ancla de cliente ausente o ambigua')
        workflow = workflow.replace(old, 'oci.' + client + '(c,retry_strategy=oci.retry.NoneRetryStrategy())', 1)
    return workflow


class NoRetry:
    pass


class Throttled(Exception):
    pass


class Tests(unittest.TestCase):
    def run_rows(self, fn):
        scope = {'oci': NS(retry=NS(NoneRetryStrategy=NoRetry))}
        exec(inspect.getsource(allrows), scope)
        return scope['allrows'](fn, 'tenant')

    def test_distinct_pages(self):
        calls = []
        def fn(tenant, **kw):
            self.assertEqual(tenant, 'tenant')
            self.assertIsInstance(kw['retry_strategy'], NoRetry)
            calls.append(kw.get('page'))
            return NS(data=[len(calls)], next_page='second' if len(calls) == 1 else None)
        self.assertEqual(self.run_rows(fn), [1, 2])
        self.assertEqual(calls, [None, 'second'])

    def test_throttle_first_page(self):
        calls = []
        def fn(*args, **kw):
            calls.append(kw)
            raise Throttled(429)
        with self.assertRaises(Throttled):
            self.run_rows(fn)
        self.assertEqual(len(calls), 1)
        self.assertIsInstance(calls[0]['retry_strategy'], NoRetry)

    def test_throttle_later_page_no_partial_inventory(self):
        calls = []
        def fn(*args, **kw):
            calls.append(kw.get('page'))
            if len(calls) == 1:
                return NS(data=['disk'], next_page='second')
            raise Throttled(429)
        with self.assertRaises(Throttled):
            self.run_rows(fn)
        self.assertEqual(calls, [None, 'second'])

    def test_repeated_token(self):
        calls = []
        def fn(*args, **kw):
            calls.append(kw.get('page'))
            return NS(data=[], next_page='same')
        with self.assertRaisesRegex(RuntimeError, 'repetida'):
            self.run_rows(fn)
        self.assertEqual(calls, [None, 'same'])

    def test_page_limit(self):
        calls = []
        def fn(*args, **kw):
            calls.append(kw.get('page'))
            return NS(data=[], next_page=str(len(calls)))
        with self.assertRaisesRegex(RuntimeError, 'limite'):
            self.run_rows(fn)
        self.assertEqual(len(calls), 100)

    def test_exact_anchors(self):
        fixture = textwrap.indent(OLD, '          ') + ';'.join('oci.' + c + '(c)' for c in CLIENTS)
        result = candidate(fixture)
        self.assertNotIn('oci.pagination.', result)
        self.assertEqual(result.count('retry_strategy=oci.retry.NoneRetryStrategy()'), 6)
        with self.assertRaises(ValueError):
            candidate(fixture + fixture)
        with self.assertRaises(ValueError):
            candidate(result)


if __name__ == '__main__':
    unittest.main()
