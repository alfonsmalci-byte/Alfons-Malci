# HELD — narrowly scoped read-only provenance v2, 2026-12-28

No phone access or action, no user data, no production/package/release. This probe is a morning **private diagnostic only**, not a source of approval. Exact physical recursive manifest digest is not known. V2 checks the locally observed active manifest raw SHA-256 + identity before and after, but does not assert a comparison against an independently known previous physical full digest, or read/validate any recursive manifest entry.

## Pins and scope

- Earlier v1 reference commit `6819e070c20e3ef3e4a416da7e7e9391beb4abd6`, SHA256 `eddb7cea599b7f4d6d689b6fe89eb30f26ed17dc5940bd5f5b62e729aa9c4612`; same pinned public catalogs reused.
- Final v2 script `termux/desarrollo/luna-procedencia-compatibilidad-readonly-v2.py`, commit `69d0463f9c62d3f53674a079b8d5e3f66b21c27f`, SHA256 `c8bb6d541232211c71a897dfc6997396b319f74bd6e6aa8937499f82c196a3c5`; read-back exact.
- Host test `termux/desarrollo/qa/test_provenance_v2_qa.py`, commit `16fb8a43a593f637630bbf2054b599eb5a4a45ce`, SHA256 `32fd8ae825fd5bf08a1bebb2eacb4d723ff0c2dd66c5916160509b87f1b5569c`; read-back exact.
- Synthetic known historical fixture reconstructed in prior public source-only QA; no owner files. For test place exact checker, v1 renamed provenance-v1-original.py, and public test_puente_luna.py from commit `7deb1d87ebcb55922857adc147609b81ceda38cb`, SHA256 `b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3`, renamed public-test-puente.py together. Run test with path to prior synthetic seed. No need to rerun broad native suite.

## Contract

- Existing nonblocking locks; pending transition opaque; safe owner regular metadata, nofollow, bounded SHA only. No imports of Luna, provider, shell execution, writes, nested traversal or unknown recursive content reads.
- `TOP`, `EXTRA_PY`, `EXTRA_SH`, `COLISIONES`, `SOMBRA`: counts only.
- `MANIF_PERFIL`, `TOP_MANIF`: active manifest stability/profile only; explicitly `NO_CERTIFICA_SELLO_RECURSIVO`.
- `VARIANTES`: five pinned public current/seal basename labels V and C independently; unknown content becomes NO_CATALOGADO, not raw hash. Other known baseline bytes checked, not listed.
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

Only host synthetic; no physical phone proof. A safe candidate identifier, if privately supplied with informed owner intent, is only a lookup lead for exact public historical byte provenance and does not authorize file inclusion, execution, replacement, publishing, update or release. No raw owner filename/hash to public issue/branch. If opaque, stop and retain HOLD rather than requesting source, secret or private/path dumps.
