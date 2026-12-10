from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np
import soundcard as sc


@dataclass
class CaptureSettings:
    sample_rate: int = 16000
    chunk_ms: int = 100
    rms_threshold: float = 0.012
    end_silence_seconds: float = 0.60
    min_utterance_seconds: float = 0.25
    max_utterance_seconds: float = 45.0
    partial_interval_seconds: float = 1.25
    partial_window_seconds: float = 4.5
    pre_roll_ms: int = 180
    # WASAPI's default device-period buffer is too small for occasional Python stalls.
    buffer_seconds: float = 0.5


class AudioStreamCapture:
    """
    Low-latency Windows audio capture.

    Partial callbacks contain a recent rolling speech window for live preview.
    Final callbacks contain the ENTIRE utterance so the question used for
    answering is transcribed cleanly in one pass.
    """

    def __init__(
        self,
        settings: CaptureSettings,
        on_audio: Callable[[np.ndarray, bool, int], None],
        on_speech_start: Optional[Callable[[int], None]] = None,
        on_status: Optional[Callable[[str], None]] = None,
        on_metrics: Optional[Callable[[dict[str, float]], None]] = None,
        on_discontinuity: Optional[Callable[[], None]] = None,
    ):
        self.settings = settings
        self.on_audio = on_audio
        self.on_speech_start = on_speech_start or (lambda _utterance_id: None)
        self.on_status = on_status or (lambda _status: None)
        self.on_metrics = on_metrics or (lambda _metrics: None)
        self.on_discontinuity = on_discontinuity or (lambda: None)
        self.metrics = {}

        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self.mode = "system"
        self.is_speaking = False
        self.current_utterance_id = 0

    def start(self, mode: str = "system") -> None:
        if self._thread and self._thread.is_alive():
            return

        self.mode = mode
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.is_speaking = False
        # Give the recorder time to close before opening another device/mode.
        if self._thread and self._thread.is_alive() and self._thread != threading.current_thread():
            self._thread.join(timeout=1.5)

    def _get_source(self):
        if self.mode == "mic":
            mic = sc.default_microphone()
            if mic is None:
                raise RuntimeError("No default microphone found.")
            return mic

        speaker = sc.default_speaker()
        if speaker is None:
            raise RuntimeError("No default speaker found.")

        loopback = sc.get_microphone(
            speaker.name,
            include_loopback=True,
        )
        if loopback is None:
            raise RuntimeError(
                "Could not open Windows loopback capture for the default speaker."
            )
        return loopback

    @staticmethod
    def _mono(data: np.ndarray) -> np.ndarray:
        audio = np.asarray(data, dtype=np.float32)
        if audio.ndim == 1:
            return audio
        return audio.mean(axis=1)

    def _run(self) -> None:
        s = self.settings

        frames_per_chunk = max(256, int(s.sample_rate * s.chunk_ms / 1000))
        silence_chunks_needed = max(
            1,
            int(round(s.end_silence_seconds * 1000 / s.chunk_ms)),
        )

        min_samples = int(s.min_utterance_seconds * s.sample_rate)
        max_samples = int(s.max_utterance_seconds * s.sample_rate)
        partial_interval_samples = int(s.partial_interval_seconds * s.sample_rate)
        partial_window_samples = int(s.partial_window_seconds * s.sample_rate)
        pre_roll_chunks = max(1, int(round(s.pre_roll_ms / s.chunk_ms)))

        pre_roll = deque(maxlen=pre_roll_chunks)

        try:
            source = self._get_source()
            source_name = "system audio" if self.mode == "system" else "microphone"
            self.on_status(f"Listening ({source_name})")

            active = False
            silence_chunks = 0
            utterance_frames: list[np.ndarray] = []
            total_samples = 0
            samples_since_partial = 0
            speech_started_at = last_speech_at = time.perf_counter()
            damaged = False
            self.metrics = dict(audio_discontinuities=0, audio_frames=0,
                                audio_damaged_utterances=0, audio_max_read_seconds=0)
            last_metrics = time.perf_counter()

            with source.recorder(samplerate=s.sample_rate,
                                 blocksize=max(frames_per_chunk, int(s.sample_rate * s.buffer_seconds))) as recorder:
                # Observe native flags without filtering SoundCard warnings or changing its data.
                # This small adapter is specific to SoundCard's Windows WASAPI backend.
                capture_buffer = getattr(recorder, '_capture_buffer', None)
                if callable(capture_buffer):
                    def monitored_buffer():
                        data, frames, flags = capture_buffer()
                        if flags & 1 and not getattr(recorder, '_is_first_frame', False):
                            self.metrics['audio_discontinuities'] += 1
                        return data, frames, flags
                    recorder._capture_buffer = monitored_buffer
                self.metrics['audio_gap_monitor_available'] = int(callable(capture_buffer))
                self.metrics['audio_buffer_seconds'] = s.buffer_seconds
                while not self._stop.is_set():
                    before = self.metrics['audio_discontinuities']
                    read_started = time.perf_counter()
                    data = recorder.record(numframes=frames_per_chunk)
                    mono = self._mono(data)
                    self.metrics['audio_frames'] += len(mono)
                    self.metrics['audio_max_read_seconds'] = max(self.metrics['audio_max_read_seconds'], time.perf_counter() - read_started)
                    gap = self.metrics['audio_discontinuities'] > before
                    if gap:
                        damaged = True
                        self.on_discontinuity()
                        self.on_status('Audio gap detected. Repeat or type the question.')
                    if time.perf_counter() - last_metrics >= 1 or gap:
                        self.on_metrics(dict(self.metrics))
                        last_metrics = time.perf_counter()

                    rms = float(
                        np.sqrt(np.mean(np.square(mono)) + 1e-12)
                    )
                    speaking = rms >= s.rms_threshold

                    if not active:
                        pre_roll.append(mono.copy())

                    if speaking:
                        last_speech_at = time.perf_counter()
                        if not active:
                            damaged = gap
                            speech_started_at = last_speech_at
                            active = True
                            self.is_speaking = True
                            self.current_utterance_id += 1
                            silence_chunks = 0

                            utterance_frames = [frame.copy() for frame in pre_roll]
                            total_samples = sum(len(frame) for frame in utterance_frames)
                            samples_since_partial = 0

                            self.on_speech_start(self.current_utterance_id)
                            self.on_status("Hearing speech…")
                        else:
                            utterance_frames.append(mono.copy())
                            total_samples += len(mono)

                        samples_since_partial += len(mono)
                        silence_chunks = 0

                        if (
                            samples_since_partial >= partial_interval_samples
                            and utterance_frames
                        ):
                            whole = np.concatenate(utterance_frames)
                            partial = (
                                whole[-partial_window_samples:].copy()
                                if len(whole) > partial_window_samples
                                else whole.copy()
                            )

                            self.on_audio(
                                partial,
                                False,
                                self.current_utterance_id,
                            )
                            samples_since_partial = 0

                    elif active:
                        utterance_frames.append(mono.copy())
                        total_samples += len(mono)
                        silence_chunks += 1

                    force_end = active and total_samples >= max_samples
                    normal_end = active and silence_chunks >= silence_chunks_needed

                    if force_end or normal_end:
                        ended_at = time.perf_counter()
                        self.on_metrics({'capture': ended_at - speech_started_at,
                                         'speech_end': ended_at - last_speech_at})
                        full_audio = (
                            np.concatenate(utterance_frames)
                            if utterance_frames
                            else np.array([], dtype=np.float32)
                        )
                        utterance_id = self.current_utterance_id

                        active = False
                        self.is_speaking = False
                        silence_chunks = 0
                        utterance_frames = []
                        total_samples = 0
                        samples_since_partial = 0
                        pre_roll.clear()

                        if damaged:
                            self.metrics['audio_damaged_utterances'] += 1
                            self.on_metrics(dict(self.metrics))
                            self.on_audio(np.array([], dtype=np.float32), True, utterance_id)
                        elif len(full_audio) >= min_samples:
                            self.on_audio(full_audio, True, utterance_id)
                        else:
                            # A short trigger may have cancelled the previous
                            # question's finalize timer. Notify the app so it
                            # can resume finalization without inventing text.
                            self.on_audio(np.array([], dtype=np.float32), True, utterance_id)

                        self.on_status("Listening…")

        except Exception as exc:
            self.is_speaking = False
            self.on_status(f"Audio error: {type(exc).__name__}: {exc}")
        finally:
            self.on_metrics(dict(self.metrics))
