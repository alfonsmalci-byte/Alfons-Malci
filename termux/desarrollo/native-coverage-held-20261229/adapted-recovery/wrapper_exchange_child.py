"""Private QA helper: actual rename exchange then wait for simulated loss of ack."""
import os,sys,time
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(Path(__file__).parent))
from transition_admission_qa import entry,swap
a,b=map(Path,sys.argv[1:3])
old,new=sys.argv[3:]
assert a.name=="run" and b.parent.name.startswith("luna-admission-qa.") and b.name=="inert-held"
assert (entry(a),entry(b))==(old,new)
swap(a,b)
assert (entry(a),entry(b))==(new,old)
print("EXCHANGE_DURABLE",flush=True)
time.sleep(60)
