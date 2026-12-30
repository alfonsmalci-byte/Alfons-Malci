import hashlib,sys,resource,time,unittest,os
from pathlib import Path
from unittest.mock import patch
from xml.parsers import expat
root=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(root/'qa-src'))
import telegram_luna as t
os.chdir(root/'qa-src')
print("NATIVE_DOCX_EXPAT",expat.EXPAT_VERSION,flush=True)
cases=unittest.defaultTestLoader.loadTestsFromName('test_telegram_luna.DocumentosTests')
assert cases.countTestCases()==10
with patch.object(t,'exigir_ram',lambda *_:None):
 result=unittest.TextTestRunner(verbosity=2).run(cases)
assert result.wasSuccessful() and result.testsRun==10 and not result.skipped
raw=(root/'fixture-real-format.docx').read_bytes()
assert hashlib.sha256(raw).hexdigest()=="0c2f5c9b1da3b48f1666cf54422664f839ad4130b498d078eacb65732ae38a05"
want=" Përshëndetje, 15,50 € \n\nMañana\tDritë\nfată\nItalia\n50,15 €"
times=[]
for _ in range(100):
 s=time.perf_counter();v=t.extraer_texto_documento(raw,"fixture.docx");times.append((time.perf_counter()-s)*1000)
 assert v==want
times.sort()
print("NATIVE_DOCX_REAL_FORMAT_100_EXACT",round(times[49],3),round(times[94],3),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
print("NATIVE_DOCX_10_DIRECT_PASS",flush=True)
