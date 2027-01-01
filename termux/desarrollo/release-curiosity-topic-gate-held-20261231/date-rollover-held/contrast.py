import os,sys,time,unittest,socket
from pathlib import Path
from unittest.mock import patch
stage=Path(sys.argv[1]).resolve();stamp=time.strptime(sys.argv[2],'%Y-%m-%dT%H:%M:%SZ')
sys.path.insert(0,str(stage))
def deny(event,args):
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('No network or child')
# unittest baseline needs regular imports, no network/child for this test
import test_luna_referencia_guardada_qa as t
sys.addaudithook(deny)
with patch('luna_web_real.time.gmtime',return_value=stamp):
 r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([t.SavedReferenceQA('test_existing_db_dedup_reopen_no_network')]))
sys.exit(not r.wasSuccessful())
