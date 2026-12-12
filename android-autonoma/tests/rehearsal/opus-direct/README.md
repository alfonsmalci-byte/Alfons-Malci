# Direct Albanian→Spanish fidelity rehearsal

Internal Linux x86_64 benchmark only. No Android integration, APK, or publication approval. Uses the original Marian archive referenced by [Helsinki-NLP's model card at the pinned revision](https://huggingface.co/Helsinki-NLP/opus-mt-sq-es/resolve/b186ab997aad2929160240848faaacaba89ea77c/README.md). The downloaded original archive's LICENSE is CC BY 4.0; the Hugging Face repack's card says Apache 2.0. Do not treat those packages or their license statements as interchangeable. Respect attribution and review redistribution separately.

On a clean Linux x86_64 directory with CPython 3.12, NumPy and libseccomp.so.2:

```sh
python3 provision.py
python3 -m pip download --only-binary=:all: --no-deps --require-hashes --dest wheels -r wheels-lock.txt
python3 -m pip install --no-index --no-deps --require-hashes --find-links wheels --target deps -r wheels-lock.txt
export PYTHONPATH="$PWD/deps" OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 UCX_VFS_ENABLE=n
python3 convert.py
python3 direct.py float32
python3 direct.py int8
```

Local conversions and inference validate expected hashes, avoid the PyTorch checkpoint, and run only after a positive control confirms socket creation is forbidden. Inputs are synthetic and explicitly Albanian; this is not automatic language identification or support for the other direction. SentencePiece with NFC and CTranslate2 beam size six; not the original shell preprocess script or a full BLEU reproduction. Qualitative gate separate from successful decoding: both formats rendered 12 € as $12. Float32 also corrupted a name and a 24h time. INT8 omitted the second instruction from a two-clause litres/kilos example. Neither is approved for release.
