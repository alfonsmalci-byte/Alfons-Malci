import os,sys,json,hashlib,subprocess
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
stage=Path(sys.argv[1]).resolve();authority=Path(sys.argv[2]).resolve();registry=Path(sys.argv[3]).resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=authority.read_bytes();assert sha(raw)=='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
mp=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==mp
# Actual old parent fails before any child, because the exact current
# auditor pin no longer matches the old preflight helper.
sys.path.insert(0,str(registry));import adaptive_actual_descriptor_qa as old
try:old.isolated_ocr(stage,Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata'),Path('/usr/bin/tesseract'),mp)
except old.Hold as e:assert str(e)=='HELD_OCR_RUNTIME';print('ACTUAL_BASELINE_STALE_AUDITOR_PIN_REJECTED',flush=True)
else:raise AssertionError('stale descriptor accepted')
# Load exact corrected parent/helper from separate overlay without altering
# verified product source or running a second process against live state.
sys.modules.pop('adaptive_actual_descriptor_qa');sys.modules.pop('adaptive_ocr_preflight_qa')
sys.path.insert(0,str(here));import adaptive_actual_descriptor_qa as d
assert Path(d.__file__).parent==here
facts=d.isolated_ocr(stage,Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata'),Path('/usr/bin/tesseract'),mp)
assert all(facts[k]=='PASS' for k in ('AUTO3','LINE7','FALLBACK11','ENG_PIN','UNIFORM_NO_OCR'))
print('ACTUAL_PARENT_CHILD_REAL_TESSERACT_PREFLIGHT_PASS',json.dumps(facts,sort_keys=True),flush=True)
assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==mp
