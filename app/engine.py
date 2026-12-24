"""Thin wrapper around quran-muaalem. The model is pinned by revision and runs on CPU."""

from __future__ import annotations

import logging

import numpy as np

from .config import SAMPLE_RATE, Settings

log = logging.getLogger("muaalem.engine")


class MuaalemEngine:
    def __init__(self, settings: Settings):
        import torch
        from huggingface_hub import snapshot_download
        from quran_muaalem import Muaalem

        torch.set_num_threads(settings.threads)
        # Download (or reuse the cache) at the pinned commit, then load from the local folder.
        try:
            # Use the local cache first, so a restart does not wait on the network.
            local_dir = snapshot_download(repo_id=settings.model_id, revision=settings.model_revision,
                                          local_files_only=True)
        except Exception:
            local_dir = snapshot_download(repo_id=settings.model_id, revision=settings.model_revision)
        self._model = Muaalem(model_name_or_path=local_dir, device="cpu")
        self.model_id = settings.model_id
        self.model_revision = settings.model_revision
        log.info("model loaded revision=%s", settings.model_revision)

    def recognise(self, samples: np.ndarray, script) -> tuple[str, list[float]]:
        """Return (predicted phonetic script, per-character probabilities).

        `script` is the reference output of quran_transcript.quran_phonetizer.
        The caller must not log either return value.
        """
        out = self._model([samples.astype(np.float32)], [script], sampling_rate=SAMPLE_RATE)[0]
        pred_text = out.phonemes.text
        probs = [float(p) for p in out.phonemes.probs]
        return pred_text, probs
