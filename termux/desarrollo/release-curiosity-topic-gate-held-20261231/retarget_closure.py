"""Held QA: retarget only specified exact source/pin consumers. Old lineage unchanged."""
import ast,hashlib,json,sys,difflib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent;base=here.parent/'p1-normal-topology-held/verify';old=here.parent/'p1-old-full-cycle-held'
sha=lambda b:hashlib.sha256(b).hexdigest();canon=lambda d:json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def pinned(path,hash):
 b=path.read_bytes();assert sha(b)==hash,(path.name,sha(b));return b
r=json.loads(pinned(here/'composition-receipt.json','61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c'))
f3=json.loads(pinned(here.parent/'p1-voice-composition-held/composition-receipt.json','a9d3266ba37901e48b19f3dcc84581e725b70b85efad9921cb4dfb56cbeb644f'))
oldcur,newcur=r['source_delta']['luna_curiosidad.py']
# Most inputs were in exact latest normal worker bundle; old rollback worker/supervisor are separate. No historical descriptor edits.
oldnames=('old_normal_cycle_qa.py','normal_old_maintenance_entry_qa.py','normal_old_maintenance_worker_qa.py','normal_old_maintenance_supervisor_qa.py','recovery_scope_qa.py')
source_paths={p.name:p for p in base.glob('*.py')};source_paths.update({n:old/n for n in oldnames})
# Pin all current inputs, not merely files being changed.
inputs={'adapted_controller_qa.py': '0e75c4a1bf61b9460cebc1a37037dd67b2f8492ff33a895cb3078c8cd7f8a3c0', 'adaptive_actual_descriptor_qa.py': '479e711fc6a8df3ddc60a2a1aef9b0ca66bf9589579a74e7e4e9355caa1f2e0b', 'adaptive_code_transaction_qa.py': '72d518155f22a2cf21f7b7b9b47a398ba7055e5c587f2f14870f05e3f50be04c', 'adaptive_identity_profile_qa.py': 'd3c068a92ac579a76ffdd5b6cebd082ae0173bdc6610b8a25952fd98eeb9099c', 'adaptive_lifecycle_seal_qa.py': 'a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce', 'adaptive_managed_maintenance_qa.py': '476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d', 'adaptive_managed_stage_qa.py': 'dd9a83047a128a62e730aa44786b654454352170601a45e20b1c8550d36f82c7', 'adaptive_managed_workers_qa.py': '0c093dda0cd0c234b4eff959f7b6a9974e07402b56b3dd79bd79ab9d48032a3f', 'adaptive_ocr_preflight_qa.py': 'fb5df7bc4747478ba9a804ef5752553b5e7a48d7a613c0b39dab747a39fd8f32', 'audit_worker.py': '032c69d07e32697e540d43c4bbb0dc27591872d75035554e26c599fa657212e6', 'channel_admission_qa.py': '87ad266bc386713459c932a5fe108472086b6bb715715fdac446fbc18b811d0f', 'channel_worker.py': '630eb8e5ae801560fef4bd152714a3305f71bc05ea4370422fc0beddf55dbd85', 'crash_transition_admission_qa.py': 'ac7b1880ec4efdcfa79ad7ead7fb72f8646ff0595ae50100e1e67ff5fca8e45c', 'external_key_state_qa.py': 'cbc558286aace093740a9eb852ed26241ce31c3de5ece3960ea3c1db43c6cc98', 'fixture_helpers.py': 'e7070b9e84e790ee2192c5590132da407566577656f680d4fbc84e22e353ef26', 'identity_migration_held.py': '220ba3d97e6f25efd6102306ddc8e1e6f386605a99d294eaa35d5fddbf96c470', 'integrated_key_role_qa.py': 'f8976d09909436720091a6cf3b33098a2ce6c94ed9227c14c66279af498a1cf6', 'key_service_worker.py': 'f2e0211d68c9e1983118f2a90549ceec70eeeb4ddaefe52aea141d4e74823779', 'key_supervisor_binding_qa.py': 'd28f872bc9940064bc656af549ca3f3ba0c88f60247738e82072c240e6f410be', 'key_watcher_admission_qa.py': '4f51d97318639489ba3edcdc0f8cb486547d89fa81e164384ba515d5affd2f3c', 'key_watcher_worker.py': 'dbe0a4a5c6f9158aa213065b5176bcb5edf1e0ad34183f30326de747cd5db82a', 'managed_audit_launch_qa.py': '3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985', 'normal_audit_launcher_qa.py': '040ce55dd9ac89829634c428bb8e1872e0922c8532a08b9fa4f43299461756b9', 'normal_audit_scope_qa.py': '3a717271e2faabea8a51abadd661d0fa7bf284acf55070e0bb1aaeef8bd27778', 'normal_helper_registry_qa.py': 'e28a4855bdf5b650c45083f2b53ad8183faae68d8694748b73c8329e2e3d6b26', 'normal_key_supervisor_qa.py': '2cfbef2e3b503dba5e30f05f212c5e223f4764febdeff596dd2812bb6071eaf4', 'normal_key_worker_qa.py': '6bf64830710ca3396a8c0d6e5fc4c92de31b342e09986f835070477ba59fe898', 'normal_maintenance_entry_qa.py': 'e3a6e5f274ce35649776e1fe135c4e84a16aedf2156b56034eedda149521b438', 'normal_maintenance_supervisor_qa.py': 'e2c132358b73587c9e7274bc160ba51ef753f82165682f0bc22a25a4cefb83d0', 'normal_maintenance_worker_qa.py': '65db8e51c40fbc53ddf8e3852893b8c229f4c7d28a42a87539a433fb7dc67447', 'normal_old_maintenance_entry_qa.py': '93af443a64a00523ff5b756b475cb34dc898d9cfd375021e167162886c02c3be', 'normal_old_maintenance_supervisor_qa.py': '2b44a9b492ee987fd450a0eea0fba00490f8ac88c4819f47c27220da861e3a6f', 'normal_old_maintenance_worker_qa.py': '3f51c7ce88b8184cbfbe498164b87877536129595a4df874f3cf5b9fcd6a8ac2', 'normal_telegram_supervisor_qa.py': '5dad2c9b9f4354076591b1e8d0ddbfee24013390e525fa6a28e46bbe813b7336', 'normal_telegram_worker_qa.py': '0889bba30ffcfd0d7796758f099484ecbd8733662595dc0039d1dfff5a1bfde9', 'ocr_binding_qa.py': '7d3dc8a7e56a471068c264b2ef05a609ec67fb21a929b399b2144f000d656732', 'old_normal_cycle_qa.py': '3584bd317f7565705da6d2a75132482c3a5cfe1ef7f272f866d41ecc33a14c0b', 'pdf_binding_qa.py': '93637d2fde34f6913d87c083eab5983f3bb8d7d67cd23c3c23d1c4912daaff7a', 'recovery_scope_qa.py': '8b6d0ab15685997ca8f1e4dbf7690e646133dd75f80996f489fbb8e248f34b59', 'supervisor_survival_qa.py': 'c83306e8b48e394c1188df87f5a25bfd79242b51ad60eebf5939ab16c475a4f1', 'test_new_normal.py': '88503e5299314604be846098b8ebcc5fb174b81d607ff0fcfb435b7f0bf75563', 'test_old_normal.py': '9b2b6432b0d7dd32363cd117d90778edbd643812bac21d8a689ec402396d441c', 'transition_admission_qa.py': '681c8dd43c7448f9740e4f5c5ac192c43b466a85823be8d8092bbea673e01b6e', 'triple_fence_held_qa.py': '927b4d163cbccc3312464ad0348c3304aa2ec650032b1c94be3dfa75e177d12a', 'wrapper_exchange_child.py': '2b0a115d1c1ce816f20cd156c5ea74132a90348327fdf1f7d40d14db9793088f'}
assert set(inputs)==set(source_paths)
raw={n:pinned(source_paths[n],h) for n,h in inputs.items()}
sub={f3[n]:r[n] for n in ('source_map','package_map','delta','role_ledger')};sub[oldcur]=newcur
# Expected source-map etc consumers; descriptor's previous .42 curiosity pin is intentionally excluded.
basekeys={'adaptive_code_transaction_qa.py':('delta',),'adaptive_managed_maintenance_qa.py':('role_ledger',),'adaptive_managed_stage_qa.py':('package_map','delta'),'adaptive_managed_workers_qa.py':('curiosity',),'identity_migration_held.py':('source_map',),'managed_audit_launch_qa.py':('delta',),'normal_audit_launcher_qa.py':('delta',),'normal_audit_scope_qa.py':('delta',),'pdf_binding_qa.py':('source_map','delta')}
keys={n:f3[n] for n in ('source_map','package_map','delta','role_ledger')};keys['curiosity']=oldcur
actual={n:tuple(sorted(k for k,v in keys.items() if v.encode() in b)) for n,b in raw.items()};actual={n:v for n,v in actual.items() if v}
assert actual=={**{n:tuple(sorted(v)) for n,v in basekeys.items()},'adaptive_actual_descriptor_qa.py':('curiosity',)},actual
# Distinct dependency order; actual references checked against the exact names.
order=('adaptive_managed_maintenance_qa.py','adaptive_managed_stage_qa.py','adaptive_code_transaction_qa.py','identity_migration_held.py','pdf_binding_qa.py','adaptive_managed_workers_qa.py','managed_audit_launch_qa.py','normal_audit_scope_qa.py','normal_audit_launcher_qa.py','normal_helper_registry_qa.py','normal_maintenance_entry_qa.py','normal_maintenance_worker_qa.py','normal_maintenance_supervisor_qa.py','normal_old_maintenance_worker_qa.py','normal_old_maintenance_supervisor_qa.py')
refs={'adaptive_managed_workers_qa.py':('adaptive_managed_maintenance_qa.py',),'managed_audit_launch_qa.py':('adaptive_managed_maintenance_qa.py',),'normal_audit_scope_qa.py':('managed_audit_launch_qa.py',),'normal_audit_launcher_qa.py':('normal_audit_scope_qa.py','managed_audit_launch_qa.py'),'normal_helper_registry_qa.py':('adaptive_managed_maintenance_qa.py','adaptive_managed_stage_qa.py','adaptive_code_transaction_qa.py','pdf_binding_qa.py','adaptive_managed_workers_qa.py','managed_audit_launch_qa.py'),'normal_maintenance_entry_qa.py':('normal_audit_launcher_qa.py','adaptive_managed_workers_qa.py'),'normal_maintenance_worker_qa.py':('normal_helper_registry_qa.py',),'normal_maintenance_supervisor_qa.py':('normal_maintenance_entry_qa.py','normal_maintenance_worker_qa.py'),'normal_old_maintenance_worker_qa.py':('normal_helper_registry_qa.py',),'normal_old_maintenance_supervisor_qa.py':('normal_old_maintenance_worker_qa.py',)}
changed={};result=dict(raw)
for n in order:
 b=raw[n];matches={p for p in order if inputs[p].encode() in b};assert matches==set(refs.get(n,())),(n,matches)
 for k in basekeys.get(n,()):
  a=keys[k].encode();assert b.count(a)==1,(n,k);b=b.replace(a,sub[keys[k]].encode())
 for p in refs.get(n,()):
  a=inputs[p].encode();assert p in changed and b.count(a)>=1,(n,p);b=b.replace(a,changed[p].encode())
 assert b!=raw[n];compile(b,n,'exec');changed[n]=sha(b);result[n]=b
# No stale changed helper pins outside explicit transitive closure.
for n,b in result.items():
 assert not any(inputs[p].encode() in b for p in changed),(n,'stale helper')
 if n!='adaptive_actual_descriptor_qa.py':assert not any(k.encode() in b for k in sub),(n,'stale product pin')
assert result['adaptive_actual_descriptor_qa.py']==raw['adaptive_actual_descriptor_qa.py'] and oldcur.encode() in result['adaptive_actual_descriptor_qa.py']
assert changed['adaptive_managed_maintenance_qa.py']=='b8d19d5c2bdb56bb7b36a6a0b2fe50d98834bc374529b6dc8ba0b2e311a5fd7f'
assert changed['adaptive_managed_workers_qa.py']=='572928b9e51cd6d1c464991919310f9ca39a63dc25dcf3667d597776d30cf4f5'
# No behavioral edits: only exact pin strings differ. Verify byte reversibility.
back={v:k for k,v in {**sub,**{inputs[k]:v for k,v in changed.items()}}.items()};assert len(back)==len(sub)+len(changed)
for n in changed:
 b=result[n]
 for a,z in back.items():b=b.replace(a.encode(),z.encode())
 assert b==raw[n],n
out=here/'retarget';out.mkdir(exist_ok=True)
for n,b in result.items():(out/n).write_bytes(b)
for n,k in [('map.json','package_map'),('delta.literal','delta'),('role-ledger.json','role_ledger')]: (out/n).write_bytes(pinned(here/n,r[k]))
patch=''.join(''.join(difflib.unified_diff(raw[n].decode().splitlines(True),result[n].decode().splitlines(True),'a/'+n,'b/'+n)) for n in order);(here/'retarget-closure.patch').write_text(patch)
receipt={'schema':'luna-held-curiosity-pin-retarget-v1','source_map':r['source_map'],'delta':r['delta'],'changed':{n:[inputs[n],changed[n]] for n in order},'patch_sha256':sha(patch.encode()),'previous_descriptor_unchanged':inputs['adaptive_actual_descriptor_qa.py']}
(here/'retarget-receipt.json').write_bytes(canon(receipt));print(json.dumps(receipt,indent=2));print('ALL_15_PIN_ONLY_CONSUMERS_RETARGETED_OLD_DESCRIPTOR_PRESERVED')
