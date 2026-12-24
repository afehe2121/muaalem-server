# Notices and third-party licences

## This server

The licence of this server's own code is not chosen yet. The owner must pick one before any
public release. Until then, the code is not licensed for reuse by others.

## Model: obadx/muaalem-model-v3_2

- Revision used (pinned): 5e1a7220bb4ff2f2db9072f4053cf2894c4255d3
- Licence finding (checked 2026-12-24):
  - The LICENSE file in the model repository is "QURAN MUAALEM LICENSE (QML) Version 1.0".
  - The model card front matter says `license: other`, `license_name: qml-1.0`, `license_link: LICENSE`.
  - So the licence is QML-1.0. The Hugging Face metadata label "other" is a labelling
    inconsistency upstream, not a different licence. We rely on the LICENSE file.
- The model is built on facebook/w2v-bert-2.0 (base model). Its Hugging Face model card shows
  the MIT licence (checked 2026-12-24, rendered page; the upstream repo file was not read).
- QML-1.0 conditions include: use must follow Sharia-based principles, no advertising or ad
  tracking, the AI notice must be shown to users, and a free path must exist if any fee is
  charged. Read the full LICENSE text before any public use. This summary is not legal advice.

## Software: quran-muaalem 0.4.6

- Licence: QML-1.0 (LICENSE file in the upstream repository, tag v0.4.6). Used as an installed
  library, unmodified. Installed with --no-deps (its declared dependencies were not needed).

## Quran text: quran-transcript and Tanzil

- The reference words come from the Tanzil Quran Text (Uthmani, Version 1.1), via quran-transcript.
- Licence: Creative Commons Attribution 3.0 (CC BY 3.0), Tanzil Project (http://tanzil.net).
- The Quran text is used unchanged. Its source is credited in /v1/about and in the README.
- quran-transcript (software): MIT licence.

## Other open-source libraries

FastAPI, Starlette, Uvicorn, python-multipart, NumPy, SciPy, SoundFile (libsndfile), PyTorch,
Transformers, huggingface_hub, diff-match-patch. Each keeps its own licence; see the package
metadata installed with the server. The Docker image also installs ffmpeg (decoding MP3, M4A
and similar files), which has its own licence terms.

## AI notice (required by the model licence)

هذا المعلّم القرآني نموذج ذكاء اصطناعي قد يخطئ؛ فهو للإعانة فقط ولا يُعتمد عليه، وليس بديلاً عن معلّمٍ مُتقِنٍ مُجاز؛ لأنّ القرآن لا يُؤخذ إلا بالمشافهة.

This Quranic teacher is an artificial-intelligence model that may make mistakes. It is for
assistance only and must not be relied on. It does not replace a proficient, certified teacher.
