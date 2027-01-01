"""HELD managed voice authority, separate from the previously proven native engine.
The release launcher must authenticate the runtime manifest pin independently.
No fixture transport, fallback or provider in this module.
"""
import json,os,stat,sys
from pathlib import Path
import inline_reader_binding_held as b
from luna_recursos import memoria_kb
ENGINE_PIN='019f105382a03301d4667b585fb47dd07580bc57954358b60e90f81e545a0763'
def bind_voice(policy,authority,root,manifest,pin,work):
    b.check_policy_type(policy)
    b.require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated voice')
    authority,root,manifest,work=map(Path,(authority,root,manifest,work))
    for p in (authority,root,manifest,work):
        b.require(p.is_absolute() and p.resolve(strict=True)==p and p!=policy.root and policy.root not in p.parents,'voice authority scope')
    b.require(stat.S_IMODE(work.stat().st_mode)==0o700 and work.stat().st_uid==os.getuid(),'voice work mode')
    b.require(type(pin) is str and len(pin)==64 and all(c in '0123456789abcdef' for c in pin),'voice manifest pin')
    policy_pin=policy.pin
    def admit():
        b.require(policy.pin==policy_pin and policy.ready(),'managed voice policy')
        expected=json.loads(b.known(authority/'product-map.json',b.MAP_PIN,65536),object_pairs_hook=b.g.unique_pairs)
        b.variant_equivalent(policy,expected)
        b.require(memoria_kb().get('MemAvailable',0)>=256*1024,'voice RAM not verified')
        raw=b.known(authority/'voice_runtime_held.py',ENGINE_PIN,32768)
        b.require(policy.ready(),'voice policy changed')
        return raw
    raw=admit()
    engine=b.exact_module('managed_voice_native',raw).Authority(root,manifest,pin,work)
    def synth(text,lang):
        b.require(admit()==raw,'voice authority changed before synthesis')
        audio,duration=engine.synth(text,lang)
        b.require(admit()==raw,'voice authority changed after synthesis')
        return audio,duration
    return synth
