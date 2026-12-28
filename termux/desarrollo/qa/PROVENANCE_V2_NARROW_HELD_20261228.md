# HELD — narrowly scoped read-only provenance v2, 2026-12-28

No phone access or action, no user data, no production/package/release. This probe is a morning **private diagnostic only**, not a source of approval. Exact physical recursive manifest digest is not known. V2 checks the locally observed active manifest raw SHA-256 + identity before and after, but does not assert a comparison against an independently known previous physical full digest, or read/validate any recursive manifest entry.

## Pins and scope

- Earlier v1 reference commit `6819e070c20e3ef3e4a416da7e7e9391beb4abd6`, SHA256 `eddb7cea599b7f4d6d689b6fe89eb30f26ed17dc5940bd5f5b62e729aa9c4612`; same pinned public catalogs reused.
- Final v2 script `termux/desarrollo/luna-procedencia-compatibilidad-readonly-v2.py`, commit `85b52d6c61c9664f72d54ae417ee0d550462ab2c`, SHA256 `fba1c28f1fab4d25823097245a5d8374ae3ded222f2aefc4f290660277f7571f`; read-back exact.
- Host test `termux/desarrollo/qa/test_provenance_v2_qa.py`, commit `d78b3defd77fa21046db16d5b3662355af592085`, SHA256 `d6b40409dd06f0af0321a5ae56bff569de46f5757319629661a13bf71f9761d2`; read-back exact.
- Synthetic known historical fixture reconstructed in prior public source-only QA; no owner files. For test place exact checker, v1 renamed provenance-v1-original.py, and public test_puente_luna.py from commit `7deb1d87ebcb55922857adc147609b81ceda38cb`, SHA256 `b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3`, renamed public-test-puente.py together. Run test with path to prior synthetic seed. No need to rerun broad native suite.

## Contract

- Existing nonblocking locks; pending transition opaque; safe owner regular metadata, nofollow, bounded SHA only. No imports of Luna, provider, shell execution, writes, nested traversal or unknown recursive content reads.
- `TOP`, `EXTRA_PY`, `EXTRA_SH`, `COLISIONES`, `SOMBRA`: counts only.
- `MANIF_PERFIL`, `TOP_MANIF`: active manifest stability/profile only; explicitly `NO_CERTIFICA_SELLO_RECURSIVO`.
- `VARIANTES`: five pinned public current/seal basename labels V and C independently; for only these five pinned public basenames, a noncatalogued hash may appear as OTRA_<sha> only when live+seal+manifest bytes match; otherwise NO_CATALOGADO and no unknown hash. This is a private provenance lead, not approval. Other known baseline bytes checked, not listed.
- `PUBLICOS_COINCIDENTES`: exact matching public extra basename/catalog labels only; `NO_CATALOGADOS`, `BASE_112` counts/classification.
- `COLISIONES_DESTINO`: already-known public target names, NO_LEIDO; no unknown names.
- `MAPA_VIVO`: canonical aggregate digest only when all 123 top files exactly identified and checked; otherwise PARCIAL.
- `CANDIDATO_SH`: OPACO unless exact 112 approved historical baseline variants, 8 exact public extra Python files, two exact public extra shell files, a single additional conservative Luna project-shaped shell, total 123 top, 196 manifest (166 Python, 24 shell, 6 other), version 8.0.43, manifest listing and live+seal+manifest hashes equal, stable file/manifest/lock identity, no collisions, shadows or pending state. Only then prints basename and local SHA256, explicitly NO_AUTORIZA. Unknown arbitrary/private names are not read and not shown; no .py candidate identifier. No source bytes, personal paths, private names, keys or contents in output.
- `PROCESO_BITS`, `ELF`: own executable header check only, no production loader/device capability claim.

## Observed host QA

`V1_OPAQUE_V2_ONE_SAFE_SHELL_PASS 123`: v1 opaque; v2 only one synthetic safe name/hash, exactly 123 distinct flat names read twice, only root and active seal directories opened. 
`PRIVATE_OR_ARBITRARY_BASENAME_NEVER_OPENED_PASS 5`: private/non-project arbitrary synthetic names omitted, no SHA/name/content output, never opened.
`OPAQUE_FAIL_CLOSED_CASES_PASS 12; NO_RECURSIVE_DIR_OPEN_OR_RAW_OUTPUT`: live mismatch, seal mismatch, symlink, hardlink, unsafe mode, pending, lock busy, shadow, manifest mutation, unlisted, target collision, unknown extra Python. All opaque.
`SEPARATE_PUBLIC_CURRENT_SEAL_LABELS_PASS`: current LF2 vs seal LF1 classification correctly separate, unknown shell remains opaque.
`ONLY_MATCHED_KNOWN_BASENAME_OTHER_HASH_PASS`: exact matched live/seal/manifest of known public basename emits OTRA digest only, unknown shell opaque and synthetic raw marker absent; changing live to a different unknown hash causes NO_CATALOGADO for both, neither digest emitted.

Only host synthetic; no physical phone proof. A safe candidate identifier, if privately supplied with informed owner intent, is only a lookup lead for exact public historical byte provenance and does not authorize file inclusion, execution, replacement, publishing, update or release. No raw owner filename/hash to public issue/branch. If opaque, stop and retain HOLD rather than requesting source, secret or private/path dumps.

Final command should pin final script SHA and commit, `umask 077`, `curl --max-filesize 65536`, remove only temporary checker; do not send before owner-notification window or publicly publish private diagnostic output.

## Final startup-only hardening: supersedes prior probe pin

Exact script commit `f0c9170a55c9cd5140d8ee7e539de7713c680d41`, SHA256 `17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879`, blob `67a54afb0ffa0160c4b7f83d7e69ce6b89eff97b`, 42963 UTF-8 bytes (42962 Unicode chars). Read-back exact. Single-line change: require actual `sys.flags.no_site` alongside prior isolated and dont_write_bytecode. Nothing else changed: same public catalogs, top-only reading, output schema, no raw source or private names, same candidate shell gates and no recursive proof. `-I` alone does not suppress system `site`/`.pth` startup; the approved invocation must include `-S` so the flag is established before script execution. No observed owner adversarial startup hooks; no claim of physical signed interpreter/native loader identity or protection from arbitrary prior interpreter execution.

Focused host proof: re-created exact previous old 112+11 flat /196 manifest synthetic seed from only the two pinned public historical .42/.43 inputs and descriptor/extras, not newer candidate or prior broad matrix. Builder `build_previous_seed.py` commit `30e004c9339b7221304907e562fcc480570ebec8`, SHA256 `e2bad6d3aac55d7b96528992264e1d57c38d58eb3851a8af650cdbd25ad3a780`; exact no-site test `test_provenance_v2_nosite_qa.py` commit `ccc11d2703d345d7a8ea00c782a4c9a7fb8e3c60`, SHA256 `ea6cbf93078c14947eb694631f8764c260286a7a2ee58ceebd90240b5cc599d8`, both read-back exact. Test under actual `/usr/bin/python3 -I -S -B`, synthetic private-only fixture: `EXACT_PREVIOUS_OUTPUT_PARITY_NOSITE_PASS` (actual previous versus new `examine` byte-identical), `V1_OPAQUE_V2_ONE_SAFE_SHELL_PASS 123`, `PRIVATE_OR_ARBITRARY_BASENAME_NEVER_OPENED_PASS 5`, `OPAQUE_FAIL_CLOSED_CASES_PASS 12; NO_RECURSIVE_DIR_OPEN_OR_RAW_OUTPUT`, `SEPARATE_PUBLIC_CURRENT_SEAL_LABELS_PASS`, `ONLY_MATCHED_KNOWN_BASENAME_OTHER_HASH_PASS`. Actual child process with real `-I -B` (no_site false), all other initial guard predicates synthetically true: `NO_SITE_FALSE_REJECTED_BEFORE_FILESYSTEM_PROBE_PASS`, exact output TERMUX=NO_COMPROBADO and Path/examine sentinel never reached. No phone/native probe run; no duplicate emulator because separate signed runtime startup contrast already handled by peer.

Final temporary checker command must use the above commit and SHA, `umask 077`, `curl --max-filesize 65536`, literal `/data/data/com.termux/files/usr/bin/python -I -S -B`. This canonical Termux prefix is consistent with prior owner Termux paths and working `python` command, but actual physical binary bytes/identity are unverified; if absent fail closed, no PATH fallback. Do not execute user instruction prior to notification window; private output only, no raw source/key/path/file disclosure, no release.

## Command-only bytecode-cache isolation (no probe source/pin change)

Final probe remains exact `f0c9170a55c9cd5140d8ee7e539de7713c680d41` / SHA256 `17cfe7f7a9fccacaf24c5e744722c172ecfaceb59a5f77957b08e8f1fca1f879`. CPython `-B` alone prevents writing bytecode, not reads of existing source-backed __pycache__ files. Small command-only hardening: retain `-I -S -B`, add `-X pycache_prefix=<new private absolute empty mktemp -d directory>` so normal source-backed cache lookup is redirected; `-B` still prevents writes. This is not a claim of arbitrary sourceless .pyc/native loader/interpreter integrity or malicious owner hooks. No new script pin, output scope, or physical update.

Focused host proof only, exact prior public-derived 123-top/196 synthetic seed rebuilt from the prior old-source fixture builder, no full privacy/broad matrix rerun: `test_provenance_cache_prefix_qa.py` commit `dc1df1fc3ec24935d9c9da239b0da1c12713f607`, SHA256 `2733d7005ebe6b76eeb382b2fb0957cee83395fc15723b342fc791992217d6ff`, exact readback blob `830103a803df437d481b0201c5555c6b9a4f0388`. Actual Python `-I -S -B` versus `-I -S -B -X pycache_prefix=<private absolute cache>` positive exact pinned `examine` output byte-identical; `sys.pycache_prefix` exact and cache owner/mode0700/empty checked before/after; probe SHA unchanged; no raw synthetic marker. Markers `EXACT_PIN_CURRENT_POSITIVE_OUTPUT_PARITY_PYCACHE_PREFIX_PASS`, `PRIVATE_ABSOLUTE_CACHE_EMPTY_AND_PROBE_HASH_UNCHANGED_PASS`, `EXACT_EMPTY_CACHE_RMDIR_CLEANUP_PASS`. No owner data/device/native emulator.

Final one-line command uses existing exact HOME/PREFIX guards before temp creation, umask077, exact pinned download bounded to 65536 bytes, literal canonical Termux Python, `-I -S -B -X "pycache_prefix=$c"`; EXIT trap removes only exact temporary checker via `rm -f -- "$f"`, and exact empty cache via `rmdir -- "$c"`. No recursive deletion, no fallback on missing interpreter. Unexpected nonempty cache retained (rmdir failure). Private diagnostic output only; no owner authorization inferred.
