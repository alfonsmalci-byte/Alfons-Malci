# Normal maintenance native QA — PASS, 2026-12-31

Exact held workflow source: [49072880bd463975e930de23a760bda0aa5d6232](https://github.com/alfonsmalci-byte/Alfons-Malci/commit/49072880bd463975e930de23a760bda0aa5d6232), SHA-256 `8e02dbfe3a2f70d2b4820095197979f5d876e96991399d8659f85bef4d06a5dc`. [Run 53010637617 / job 164139306646](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/53010637617/job/164139306646), guest signed Termux Android 15 x86_64 UID 10209, completed 17:49 UTC. All stages pass, not an installer or release.

## Exact QA delta preservation

Apply the previously pinned seven patches and helper snapshots from the workflow in order, preserving product source map f3 `49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0`. The workflow also requires the exact role ledger (SHA-256 `82a2edb66add8c27db448d9901718299df759218a892ab11e2bfb19fe1948d46`) as the sixth added QA file. Then apply the two files retained here, in this order, without fuzz:

- `normal-safe-diagnostic.patch` SHA-256 `8abf70ee3ceeab5f4c1c466f03f7e60c5742f1c146149c24351df9f0335ab2ab`: bounded exception class/known-source line frame diagnostic, no raw message or private values.
- `normal-native-sibling-scope.patch` SHA-256 `094521ca93d6c1830cbcc200e0d6aef6f49954930976ea4d1ed7055a2fbbf703`: admit three distinct disjoint roots or exactly two direct sibling roots within the authenticated recovery bundle; reject other ancestry. Native `TMPDIR=bundle` caused the previous hold; no weaker receipt or lock checks.

Final exact QA SHA-256:

- `normal_audit_scope_qa.py` `3a717271e2faabea8a51abadd661d0fa7bf284acf55070e0bb1aaeef8bd27778`
- `normal_audit_launcher_qa.py` `040ce55dd9ac89829634c428bb8e1872e0922c8532a08b9fa4f43299461756b9`
- `normal_maintenance_worker_qa.py` `65db8e51c40fbc53ddf8e3852893b8c229f4c7d28a42a87539a433fb7dc67447`
- `normal_maintenance_entry_qa.py` `e3a6e5f274ce35649776e1fe135c4e84a16aedf2156b56034eedda149521b438`
- `normal_maintenance_supervisor_qa.py` `e2c132358b73587c9e7274bc160ba51ef753f82165682f0bc22a25a4cefb83d0`

## Observed actual guest output

- `TERMUX_STAGE_REAL_UID=10209`, `TERMUX_STAGE_GUEST_MAP_PASS`, `TERMUX_NORMAL_AUDIT_NATIVE_EXIT=0`, `TERMUX_STAGE_GUEST_MAP_AFTER_PASS`, host `TERMUX_HOST_NORMAL_SUPERVISED_AUDIT_NATIVE_PASS`.
- Actual interruption/recovery, four locks, old worker reap and second runsv refused; synthetic Telegram two turns/clock and cursor513; actual backup 7 confirmed/0 pending; web/PDF/OCR/memory/calc20; seven Telegram OCR children.
- `NORMAL_MAINTENANCE_ACTUAL_VERIFIER 0 50.747 ... Ran 1305 tests in 49.013s OK (skipped=28)` = 1,277 passed, not 1,305 passes or new checks.
- `NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER 0 0`, `NORMAL_MAINTENANCE_ACTUAL_COORDINATOR_SNAPSHOT_AUDIT_REAP_PASS`, `NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS`, `NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_BOUND 58 2 4 82080`, real worker and both supervisors reaped.

Prior exact diagnostic [53009426101](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/53009426101) identified `normal_audit_scope_qa.py:37`; host exact map reproduced baseline refusal in native topology; candidate passed directed real coordinator/child/reap, rejected base nested under root or deeper grandchild and retained disjoint topology. Both patches and new pins were read back exact and the integrated positive guest supersedes the older hold. **Do not rerun merely for reporting.** Product unchanged; scope includes synthetic data, not owner account or phone. ARM/Redmi, legacy opaque extras/provenance, real Telegram, secure JavaScript, physical voice, original signer and distribution remain HELD. No cost, merge, deployment, release or mobile installation.
