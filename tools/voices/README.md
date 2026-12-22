# Sung voice bank
The a cappella voices in `index.html` (`window.VOXB`) are made with two scripts:
1. `raw.py` says each syllable with the Kokoro v1.0 text-to-speech voices (Apache-2.0). It needs `kokoro.onnx` and `voices.bin` from the kokoro-onnx GitHub releases.
2. `sing.py` re-pitches them into looping sung notes with WORLD (`pyworld`), makes the beatbox hits, and writes one mp3 per voice plus `man.json` (start, length, loop start, loop length, pitch, consonant lead).

These are generated voices. To use real recordings instead, add files to `vox/` with a `vox/manifest.json`; those always win over the bank. (`vox/` also has to be added to the copy step in `.github/workflows/pages.yml`.)
