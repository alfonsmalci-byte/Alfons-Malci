import datetime as dt
import unittest
from unittest.mock import Mock

# Candidate guard: no OCI client creation or credential read before allowed time.
GUARD = '''def require_cooldown(now):
    from datetime import datetime, timezone
    if now.tzinfo is None or now.utcoffset() is None:
        raise RuntimeError("reloj UTC no verificable")
    if now.astimezone(timezone.utc) < datetime(2026, 12, 17, 6, 22, 46, tzinfo=timezone.utc):
        raise RuntimeError("enfriamiento OCI vigente: no consultar ni lanzar")
'''
class GateTests(unittest.TestCase):
    def run_gate(self, now):
        env = {}
        exec(compile(GUARD, '<cooldown>', 'exec'), env)
        setup = Mock()
        def main():
            env['require_cooldown'](now)
            setup()
        return main, setup
    def test_before_cutoff(self):
        main, setup = self.run_gate(dt.datetime(2026,12,17,6,22,45,tzinfo=dt.timezone.utc))
        with self.assertRaises(RuntimeError): main()
        setup.assert_not_called()
    def test_naive_clock(self):
        main, setup = self.run_gate(dt.datetime(2026,12,17,7,22,46))
        with self.assertRaises(RuntimeError): main()
        setup.assert_not_called()
    def test_exact_cutoff(self):
        main, setup = self.run_gate(dt.datetime(2026,12,17,6,22,46,tzinfo=dt.timezone.utc))
        main(); setup.assert_called_once()
    def test_timezone_conversion(self):
        main, setup = self.run_gate(dt.datetime(2026,12,17,7,22,45,tzinfo=dt.timezone(dt.timedelta(hours=1))))
        with self.assertRaises(RuntimeError): main()
        setup.assert_not_called()
    def test_later_is_only_permission_to_preflight(self):
        main, setup = self.run_gate(dt.datetime(2026,12,17,6,30,tzinfo=dt.timezone.utc))
        main(); setup.assert_called_once()
if __name__ == '__main__': unittest.main()
