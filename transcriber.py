from __future__ import annotations

import numpy as np
from faster_whisper import WhisperModel


class LocalTranscriber:
    """Fast CPU transcription for already-segmented speech."""

    def __init__(
        self,
        model_name: str = "base.en",
        language: str = "en",
    ):
        self.model_name = model_name
        self.language = language
        self.vocabulary = ''
        self.last_confidence = {}

        self.model = WhisperModel(
            model_name,
            device="cpu",
            compute_type="int8",
            cpu_threads=0,
            num_workers=1,
        )

    def transcribe(
        self,
        audio: np.ndarray,
        *,
        is_final: bool = True,
    ) -> str:
        if audio is None:
            return ""

        audio = np.asarray(audio, dtype=np.float32).reshape(-1)
        if len(audio) == 0:
            return ""

        segments, _ = self.model.transcribe(
            audio,
            language=self.language,
            beam_size=1,
            best_of=1,
            temperature=0.0,
            vad_filter=False,
            condition_on_previous_text=False,
            word_timestamps=False,
            without_timestamps=True,
            hotwords=self.vocabulary or None,
        )

        segments = list(segments)
        self.last_confidence = {
            'mean_log_probability': sum(s.avg_logprob for s in segments) / len(segments) if segments else None,
            'max_no_speech_probability': max((s.no_speech_prob for s in segments), default=None),
        }
        text = " ".join(s.text.strip() for s in segments if s.text.strip())

        return " ".join(text.split()).strip()
