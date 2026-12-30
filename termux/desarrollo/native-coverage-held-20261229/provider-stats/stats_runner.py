import sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(root/'qa-src'))
cases=unittest.defaultTestLoader.loadTestsFromName('test_automejora_luna.RendimientoTests')
assert cases.countTestCases()==7
result=unittest.TextTestRunner(verbosity=2).run(cases)
assert result.wasSuccessful() and result.testsRun==7 and not result.skipped
print("NATIVE_PROVIDER_STATS_7_DIRECT_PASS",flush=True)
