# Optional translation (M7)

The plan asks for optional translation and says to confirm a free tool first.

**Measured 11 Dec 2026:** `argostranslate` is free but pulls PyTorch and the CUDA libraries: `pip download` came to
3.1 GB of wheels. Rejected. The engine is now **CTranslate2 + sentencepiece** (~30 MB) with the same free Argos
Arabic-to-English model (81,869,670 bytes). Total first download: about 112 MB, once.

## Rules set by Amir through main, 11 Dec 2026
- Nothing large goes in the repo. The language models are **not** shipped and not committed: no hundreds of megabytes
  for anyone who just wants to try the editor.
- The models download on the **first request only**, and never on install or on startup.
- Before the download starts, the user is told the size and asked to go ahead.
- The download runs in the background while the editor stays usable.
- After that it works offline.

## Built in v0.60.0
The panel, the size readout, the yes-first flow and the background download are in. Check: `scripts/check_translation.py`.

## Shape of the work
1. `o1montage/translate.py`: `available()` (is the package and the model there), `size_bytes(from, to)` (what the
   download costs), `install(from, to, progress=...)` (background download), `translate(texts, from, to)`.
2. The panel shows the cost and asks first: no download without a yes.
3. Translation applies to the reviewed transcript words, so the Arabic captions stay the source of truth and the
   translation is a second set of words, never a replacement.
4. A check script that proves: no model file in the repo, the size is reported before the download, the editor keeps
   answering during the download, and the result is offline afterwards.
