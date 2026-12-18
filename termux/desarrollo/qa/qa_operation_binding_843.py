"""P1 QA: bind coordinator intent to repair journal and verified baseline.
Synthetic adapter contract only. Caller holds coordinator and writer gates,
uses a strict journal reader and verified snapshots, and keeps services down.
No production paths, network or actual service changes.
"""
import hashlib
import json
import re
import unittest
from copy import deepcopy


class Blocked(RuntimeError):
    pass


def manifest(records):
    if type(records) is not dict or set(records) != {'a.py', 'b.py'}:
        raise Blocked('unexpected file set')
    for value in records.values():
        if (type(value) is not dict or set(value) != {'sha', 'mode'}
                or type(value['sha']) is not str
                or not re.fullmatch('[0-9a-f]{64}', value['sha'])
                or type(value['mode']) is not int or not 0 <= value['mode'] <= 0o777):
            raise Blocked('invalid manifest')
    return hashlib.sha256(json.dumps(records, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def reconcile(intent, requested, read, recover, live, healthy):
    """Return a disposition, never replay a repair or start a service.
    requested is the current durable operation ID, not inferred from journal.
    live returns independently measured metadata; healthy checks all services.
    recover is the strict rollback path and must not allocate a new operation.
    """
    if (type(requested) is not str or not re.fullmatch('[0-9a-f]{32}', requested)
            or intent['id'] != requested):
        raise Blocked('stale intent')
    if intent['phase'] not in ('repairing', 'verified', 'done'):
        raise Blocked('invalid intent phase')

    def bound(j):
        if not j or j['id'] != requested:
            raise Blocked('missing or stale repair journal')
        for side in ('old', 'new'):
            if manifest({n: r[side] for n, r in j['files'].items()}) != intent[side]:
                raise Blocked('baseline mismatch')
        return j

    j = bound(read())
    if j['phase'] == 'pending':
        if intent['phase'] != 'repairing':
            raise Blocked('contradictory phases')
        recover()
        j = bound(read())
        if j['phase'] != 'rolled_back':
            raise Blocked('rollback not confirmed')
    if j['phase'] == 'rolled_back':
        if intent['phase'] != 'repairing' or manifest(live()) != intent['old']:
            raise Blocked('rollback mismatch')
        return 'rolled_back_blocked'
    if j['phase'] != 'committed' or manifest(live()) != intent['new']:
        raise Blocked('commit not verified')
    if intent['phase'] == 'done' and healthy():
        return 'already_done'
    return 'restart_required'


def records(label):
    return {n: {'sha': hashlib.sha256((label+n).encode()).hexdigest(), 'mode': 0o600}
            for n in ('a.py', 'b.py')}


class Tests(unittest.TestCase):
    def setUp(self):
        self.op = 'a' * 32
        self.old, self.new = records('old'), records('new')
        self.intent = dict(id=self.op, phase='repairing', old=manifest(self.old), new=manifest(self.new))
        self.j = dict(id=self.op, phase='committed', files={n: {'old': self.old[n], 'new': self.new[n]} for n in self.old})
        self.actual = deepcopy(self.new)
        self.recoveries = 0
        self.good = True

    def recover(self):
        self.recoveries += 1
        self.actual = deepcopy(self.old)
        self.j['phase'] = 'rolled_back'

    def run_case(self):
        return reconcile(self.intent, self.op, lambda: self.j, self.recover,
                         lambda: self.actual, lambda: self.good)

    def test_committed_resume_without_repair(self):
        self.assertEqual(self.run_case(), 'restart_required')
        self.assertEqual(self.recoveries, 0)

    def test_pending_rolls_back_without_claiming_success(self):
        self.j['phase'] = 'pending'
        self.assertEqual(self.run_case(), 'rolled_back_blocked')
        self.assertEqual(self.run_case(), 'rolled_back_blocked')
        self.assertEqual(self.recoveries, 1)

    def test_previous_done_not_applied_to_new_operation(self):
        self.intent['phase'] = 'done'
        self.op = 'b' * 32
        with self.assertRaisesRegex(Blocked, 'stale intent'):
            self.run_case()

    def test_stale_pending_never_recovered(self):
        self.j.update(id='b'*32, phase='pending')
        with self.assertRaisesRegex(Blocked, 'stale repair journal'):
            self.run_case()
        self.assertEqual(self.recoveries, 0)

    def test_same_id_wrong_baseline_never_recovered(self):
        self.j['phase'] = 'pending'
        self.j['files']['a.py']['new'] = records('wrong')['a.py']
        with self.assertRaisesRegex(Blocked, 'baseline mismatch'):
            self.run_case()
        self.assertEqual(self.recoveries, 0)

    def test_committed_mixed_live_blocks(self):
        self.actual['b.py'] = self.old['b.py']
        with self.assertRaisesRegex(Blocked, 'commit not verified'):
            self.run_case()

    def test_missing_journal_blocks(self):
        self.j = None
        with self.assertRaisesRegex(Blocked, 'missing or stale'):
            self.run_case()

    def test_done_requires_joint_health_again(self):
        self.intent['phase'] = 'done'
        self.assertEqual(self.run_case(), 'already_done')
        self.good = False
        self.assertEqual(self.run_case(), 'restart_required')
        self.assertEqual(self.recoveries, 0)

    def test_verified_cannot_recover_pending(self):
        self.intent['phase'] = 'verified'
        self.j['phase'] = 'pending'
        with self.assertRaisesRegex(Blocked, 'contradictory'):
            self.run_case()
        self.assertEqual(self.recoveries, 0)

    def test_failed_rollback_not_accepted(self):
        self.j['phase'] = 'pending'
        self.recover = lambda: None
        with self.assertRaisesRegex(Blocked, 'rollback not confirmed'):
            self.run_case()


if __name__ == '__main__':
    unittest.main(verbosity=2)
