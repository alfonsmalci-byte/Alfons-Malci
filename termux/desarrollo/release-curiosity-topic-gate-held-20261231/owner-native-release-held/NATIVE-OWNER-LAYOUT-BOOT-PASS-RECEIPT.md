# Owner-runtime layout and boot supervisor: native lab PASS, release HELD

Date: 2027-01-01 01:50 UTC. Exact product map 206: `eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2`. No product changes, production signing, installation, external provider or private owner data.

## Actual Android native evidence

[53071192635 / job 164338844265](https://github.com/alfonsmalci-byte/Alfons-Malci/actions/runs/53071192635/job/164338844265), SUCCESS; QA head `79a8a9eb51f95ecbaa4ee673dbb74324051c1610`, workflow SHA-256 `50dd1af8ce50c8b4cb94c0c3f7bdddd76472f0b0496cbac9520c823b73692ba3`. Fresh signed Termux SDK35 x86_64, actual app UID 10209. No network forwarding accepted. Actual log evidence:

```
TERMUX_OWNER_NATIVE_LAYOUT_EXIT=0
OWNER_NATIVE_ANDROID_BUILD_RUNTIME_API 24 35
OWNER_NATIVE_LAYOUT_MODES 0o771 0o700 0o700 APP_UID_GID_MATCH True
OWNER_NATIVE_X86_PRODUCTION_GATE_REFUSED
OWNER_NATIVE_SHARED_HOME_TEN_REAL_PATHS_PHOTO_DEDUP_PRESERVED_PASS
TERMUX_OWNER_NATIVE_BOOT_EXIT=0
BOOT_NATIVE_V1_ACTUAL_RUNSV_CONSUMER_BYPASS_REPRODUCED
BOOT_NATIVE_NEW_GUARD_PERSISTENT_DOWN_AFTER_REAL_RUNSVDIR_RESPAWN_PASS
BOOT_NATIVE_OWNER_ENABLE_EXACT_ONE_NEW_CHILD_PASS
BOOT_NATIVE_LAB_RUNSVDIR_ENDED 111
TERMUX_STAGE_GUEST_MAP_AFTER_PASS
TERMUX_OWNER_NATIVE_BOOT_PASS
TERMUX_HOST_OWNER_NATIVE_BOOT_PASS
```

The previous native checks rejected the actual environment at the SDK check (build API 24 versus runtime 35) then at the real app-owned parent mode 0771. The corrected layout obtains the runtime API using Bionic, permits 0771 solely on the exact Android app parent with matching real/effective app UID/GID and binds its inode/GID. Other paths remain strict. Host ten routes and six negative controls, then actual native nine imports/ten paths, valid synthetic PNG dedup and preserved external HOME configuration. The production ARM gate still rejected x86_64.

The actual old public boot hook (503 bytes SHA `e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611`) and previous guarded v1 unconditionally removed down and raised a synthetic consumer despite the newer durable gate/journal. The candidate boot bytes SHA `c137477b88b640a61185882ff11e4a8829ab485364c3a8f387bdcd0f7b7c3df7` remove that unconditional enable. Real runsvdir/respawn, closed gate and owner disable preserved; explicit synthetic owner enable starts exactly one new child. Supervisor shutdown 111 is expected in controlled SIGHUP teardown. No real Telegram or owner Boot companion was started or modified.

## Additional host-only contrasts

- Read-only boot admission: exact original, known guarded v1/v2 only with exact original backup and manifest; unknown hooks rejected before content read. No mutation.
- Wrapper bank: four known historical role patterns including updates; six negative path/grammar/environment controls. Pinned private launcher bootstrap executed a synthetic child and rejected altered/symlink launcher. Actual owner wrapper identities/environment/role names remain unverified; no real service changed.
- OCR parent: actual prior descriptor rejected stale auditor pin `HELD_OCR_RUNTIME`; updated exact map auditor pin, independent bounded helper and entry, strict child allowlist (actual CPython posix_spawn) and exact synthetic uniform control. Actual host Tesseract 5.5.0 parent/child passed AUTO3, LINE7, FALLBACK11, ENG_PIN, UNIFORM_NO_OCR. Existing sources unchanged. Android end-to-end admission of this new parent overlay remains pending.
- Scripts under this directory are held QA components, not installation instructions. The child OCR test requires the exact map206 product stage and previous hashed helper registry; the original/native boot checks use only disposable fixtures.

## Next acceptance boundary

Unify proven owner layout, boot/down protection, and authenticated four-role wrappers with actual owner-local durable receipt and transaction, without weakening opaque extra/shell provenance, prior recursive seal, signing, drain/reap or rollback. The physical Redmi ARM runtime (variant .43) has not accepted this release, and actual service names, JS isolation, voice and delivery remain pending. No APK, no ZIP publication, no installation and no expense.
