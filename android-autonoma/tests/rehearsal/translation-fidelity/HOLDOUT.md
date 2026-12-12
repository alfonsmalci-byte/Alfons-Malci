# Prespecified 35-case audit of the shadow fidelity checker

Run `python3 evaluate_holdout.py` with the unchanged checker from `654cf18406907b55149608d43390972b987fd67c`. These are authored synthetic contrasts and manually labeled examples, not model outputs, statistical estimates, or a bilingual corpus. Do not tune against this set and then call it independent.

| Human label | Preserved detected values | Mismatch | Review | Not applicable |
|---|---:|---:|---:|---:|
| Faithful | 9 | 1 | 4 | 1 |
| Corrupted | 4 | 5 | 6 | 1 |
| Ambiguous | 0 | 0 | 4 | 0 |

A preserved-values result still occurred for a changed recipient, before/after reversal, removal of a condition, and per-item changed to total. These are not four parser arithmetic bugs: they are translation meaning outside its coverage. Keep the tool diagnostic-only. It is not a translation approval banner, an automatic permission decision, or justification to publish a new app. Faithful joining or reordering of phrases and a time/range can also require review or cause a mismatch. Preserve the source text.
