# Bergamot language fidelity rehearsal (isolated Linux only)

Not a Luna integration, APK, or release approval. Uses the [Mozilla registry](https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json) snapshot dated 2026-12-12, [Firefox bindings](https://github.com/mozilla-firefox/firefox/blob/2c8de06acae0a9edcbd1e0e49f951a0cbfe427a2/toolkit/components/translations/bergamot-translator/bergamot-translator.js) paired with the v0.6.0+1de4a085d wasm artifact and public released assets only. Model digests were supplied by the registry; the smaller companion assets' observed digests are pinned as well. This folder contains no external binaries. Request conditions, attribution and [weight license clarification](https://github.com/mozilla/translations/issues/1434) should be reviewed again before any distribution.

From a new disposable Linux folder with the four files, Python 3, Node 24 and libseccomp.so.2:

```sh
python3 provision.py
python3 offline_exec.py es
python3 offline_exec.py sq
```

The first command downloads and checks known public bytes. The latter commands assert a socket block, use only those staged bytes, and translate synthetic fixed-direction inputs. Compare `pivotOutput` (Bergamot's native pivot) to `english` and `output` (two separate steps) to find which translation altered a detail. Linux timings and process max RSS are not Android measurements.

Acceptance is semantic, not output count. Preserve names, numbers, negations, and units. In this experiment Bergamot got the greeting examples right, but the Albanian→English step silently replaced euros with dollars in a two-sentence case; both routes propagated it. **Not approved for release.** Source identification is deliberately excluded; a separate evaluation must check abstention on garbled text rather than guessing a source language.
