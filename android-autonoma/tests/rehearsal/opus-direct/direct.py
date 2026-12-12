from pathlib import Path
import hashlib, json, os, resource, sys, time, unicodedata
from netlock import apply
def digest(path):
 with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
types={'float32':'29931610da7466c36ab97a5e3629e297ce0f290a880dd3a1d789a0b648194c34','int8':'1bd002a7a15618f4068964e70478b745b1d00535b0b6f0b5e435b26b694867eb'}
typ=sys.argv[1]
folder='ct2-'+typ
if digest(folder+'/model.bin')!=types[typ]: raise RuntimeError('converted model mismatch')
for f,h in {'source.spm':'5b83535c80b834cba9cb38e020c2670b69cde15ac72dbfa8c48843acdb94187a','target.spm':'edcd2becb79155c949c3e454ea4f715b34829503951d208458ed8f281dec88a5'}.items():
 if digest('native/'+f)!=h: raise RuntimeError('unexpected tokenizer')
apply()
import ctranslate2
import sentencepiece as spm
source=spm.SentencePieceProcessor(model_file='native/source.spm')
target=spm.SentencePieceProcessor(model_file='native/target.spm')
started=time.perf_counter()
translator=ctranslate2.Translator(folder,device='cpu',compute_type=typ,intra_threads=2,inter_threads=1)
loaded=round((time.perf_counter()-started)*1000)
cases=[
 ('REVERSE','Përshëndetje'),
 ('REVERSE_DETAIL','Dera e gjelbër është e mbyllur.'),
 ('REVERSE_UNACCENTED','pershendetje'),
 ('CONTRAST_SQ_ES','Mos dërgo 12 euro. Dërgo 3 euro nesër.'),
 ('NAME_TIME_SQ_ES','Elira mbërrin të enjten në orën 16:30.'),
 ('HELD_SQ_ES','Autobusi i fundit niset në orën 21:15.'),
 ('CURRENCY_EUR_WORD','Bileta kushton 12 euro.'),
 ('CURRENCY_EUR_CODE','Bileta kushton 12 EUR.'),
 ('CURRENCY_EUR_SYMBOL','Bileta kushton 12 €.'),
 ('CURRENCY_USD_CONTROL','Bileta kushton 12 dollarë amerikanë.'),
 ('CONTRAST_KG_L','Mos merr 2 litra ujë. Merr 3 kilogramë miell.'),
 ('UNITS_HELD','Në depo ka 1,5 litra ujë dhe 2 kilogramë oriz.'),
 ('CURRENCY_MIXED','Kam 15 euro dhe 9 dollarë amerikanë.'),
 ('CURRENCY_NEGATION','Nuk kam 12 euro; kam vetëm 3 euro.'),
]
for name, text in cases:
 started=time.perf_counter()
 tok=source.encode(unicodedata.normalize('NFC',text),out_type=str)
 result=translator.translate_batch([tok],beam_size=6,length_penalty=1,max_decoding_length=96)
 output=target.decode(result[0].hypotheses[0])
 if not output.strip(): raise RuntimeError('Blank synthetic output '+name)
 print(json.dumps({'id':name,'output':output,'ms':round((time.perf_counter()-started)*1000)},ensure_ascii=False),flush=True)
print(json.dumps({'compute_type':translator.compute_type,'setup_ms':loaded,'process_max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),flush=True)
