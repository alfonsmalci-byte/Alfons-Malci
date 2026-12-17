import unittest
from unittest.mock import patch
import oracle_inferencia_qa as qa


def fixture(number):
    return {'model': qa.MODEL, 'choices': [{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': str(number)}}]}


class ProbeTests(unittest.TestCase):
    def run_probe(self, replies):
        calls = []
        def transport(*args):
            calls.append(args)
            return next(replies)
        return qa.check(18089, transport), calls

    def test_two_distinct_probes(self):
        result, calls = self.run_probe(iter([{'status':'ok'}, {'data':[{'id':qa.MODEL}]}, fixture(7), fixture(13)]))
        self.assertIn('QA_ENDPOINT_LOCAL_OK', result)
        self.assertEqual(len(calls), 4)
        self.assertNotEqual(calls[2][3]['messages'], calls[3][3]['messages'])
        self.assertTrue(all(c[0] == 18089 for c in calls))

    def test_not_ready(self):
        with self.assertRaises(ValueError):
            self.run_probe(iter([{'status':'loading'}]))

    def test_wrong_model_list(self):
        with self.assertRaises(ValueError):
            self.run_probe(iter([{'status':'ok'}, {'data':[{'id':'other'}]}]))

    def test_repeated_answer(self):
        with self.assertRaises(ValueError):
            self.run_probe(iter([{'status':'ok'}, {'data':[{'id':qa.MODEL}]}, fixture(7), fixture(7)]))

    def test_wrong_response_model(self):
        wrong = fixture(7); wrong['model'] = 'other'
        with self.assertRaises(ValueError):
            self.run_probe(iter([{'status':'ok'}, {'data':[{'id':qa.MODEL}]}, wrong]))

    def test_truncated(self):
        wrong = fixture(7); wrong['choices'][0]['finish_reason'] = 'length'
        with self.assertRaises(ValueError):
            self.run_probe(iter([{'status':'ok'}, {'data':[{'id':qa.MODEL}]}, wrong]))

    def test_bad_port(self):
        with self.assertRaises(ValueError):
            qa.check(80, lambda *_: self.fail('unexpected request'))

    def test_no_external_host_no_redirect(self):
        with patch.object(qa.http.client, 'HTTPConnection') as conn:
            obj = conn.return_value
            r = obj.getresponse.return_value.__enter__.return_value
            r.status = 302
            with self.assertRaises(ValueError):
                qa.request(18089, 'GET', '/health')
            conn.assert_called_once_with('127.0.0.1', 18089, timeout=180)
            obj.request.assert_called_once()
            obj.close.assert_called_once()

    def test_response_limit(self):
        with patch.object(qa.http.client, 'HTTPConnection') as conn:
            r = conn.return_value.getresponse.return_value.__enter__.return_value
            r.status = 200; r.read.return_value = b'x'*(qa.MAX_BYTES+1)
            with self.assertRaises(ValueError):
                qa.request(18089, 'GET', '/health')
            r.read.assert_called_once_with(qa.MAX_BYTES+1)


if __name__ == '__main__':
    unittest.main()
