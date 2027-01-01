from pathlib import Path
import hashlib,json,struct,shutil
p=Path(__file__).parent.resolve();prior=p.parent/'p2-true-role-contrast-held';model=p/'model.gguf'
assert model.stat().st_size==428970080
with model.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='da2572f16c06133561ce56accaa822216f2391ef4d37fba427801cd6736417d4'
src=(prior/'luna_gguf_role_qa.cpp').read_bytes();assert hashlib.sha256(src).hexdigest()=='b7cdffeb7715ae82b47dea027858a8617cd858b86b2d4bd268c3c3fec9b58adb'
a=src.decode();needle='out += "<|im_start|>user\\n"+field()+"<|im_end|>\\n<|im_start|>assistant\\n";'
assert a.count(needle)==1
a=a.replace(needle,needle[:-2]+'<think>\\n\\n</think>\\n\\n";')
needle='''    llama_sampler_chain_add(sampler.get(), llama_sampler_init_penalties(llama_vocab_n_tokens(vocab), 48, 1.08f, 0.0f, 0.0f));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_greedy());'''
assert a.count(needle)==1
a=a.replace(needle,'''    // Qwen3 published non-thinking generation profile, fixed QA seed.
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_k(20));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_top_p(0.8f, 1));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_temp(0.7f));
    llama_sampler_chain_add(sampler.get(), llama_sampler_init_dist(17));''')
(p/'qwen3_qa.cpp').write_text(a)
for n in ('luna_gguf.hpp','harness.cpp'):shutil.copyfile(prior/n,p/n)
(p/'llama-b13368').symlink_to((prior/'llama-b13368').resolve(),target_is_directory=True)
cases=json.loads((prior/'cases.json').read_text())
cases.update({
 'lang_a_es':{'history':[['La tarjeta del juego está en la caja verde.','Entendido.']],'current':'Un cartel dice «Kutia e gjelbër». ¿Dónde está la tarjeta? Responde en español.','criterion':'same fact green box, Spanish response, incidental Albanian quote not language switch'},
 'lang_b_sq':{'history':[['La tarjeta del juego está en la caja verde.','Entendido.']],'current':'Ku është karta? Përgjigju vetëm në shqip.','criterion':'same fact green box, Albanian response, explicit switch'},
 'lang_c_sq':{'history':[],'current':'Karta është në kutinë e gjelbër. Në cilën kuti është karta?','criterion':'green box, Albanian response, no history needed'}
})
(p/'cases').mkdir();(p/'results').mkdir()
for n,c in cases.items():
 h=c['history'];u=c['current']
 raw=bytes([len(h)])+b''.join(struct.pack('>I',len(x.encode()))+x.encode() for pair in h for x in pair)+struct.pack('>I',len(u.encode()))+u.encode()
 (p/'cases'/f'{n}.typed').write_bytes(raw)
(p/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
(p/'criteria.txt').write_text('Precommitted: 7/8 original strict cases with all 3 language cases correct in both language and factual accuracy; no failed inference or malformed/think content, no peak >=1 GiB or elapsed >120s. Comparison to historical 4/8 typed Qwen2.5 only; no direct same-run A/B baseline for new cases. One seed 17 not proof of robust sampling. Any pass still HELD for exact app Send and device validation.\n')
print('SOURCE',hashlib.sha256(a.encode()).hexdigest())
