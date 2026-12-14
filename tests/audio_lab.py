"""Windows synthetic speech evaluation. Audio/transcripts stay in RAM only."""
import argparse
import base64
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import wave
from unittest.mock import MagicMock, patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audio_capture import AudioStreamCapture, CaptureSettings
from question_processing import clean_interviewer_text, looks_incomplete
from transcriber import LocalTranscriber

SAMPLES = [
    ('clear', 'What is the difference between a Python list and a tuple?', 0),
    ('fast', 'Explain inheritance and polymorphism in object oriented programming.', 4),
    ('slow', 'How does binary search work?', -3),
    ('short', 'What is SQL?', 0),
    ('long', 'Suppose a sorted array contains duplicate values. How would you find the first occurrence of a target value, and what are the time and space complexity of your approach?', 0),
    ('repeat', 'Can you explain, can you explain how database indexes work?', 0),
    ('partial', 'Can you explain the difference between', 0),
    ('ack', "Yeah, great. Keep going. That's good.", 0),
    ('terms', 'Compare a heap and a stack. What is a queue?', 0),
    ('cpp', 'What is the difference between C plus plus references and pointers?', 0),
    ('pause', 'Explain SQL joins.<break time="550ms"/>How do they differ from unions?', 0),
    ('noise', 'What is the difference between a process and a thread?', 0),
]


def words(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())


def edits(reference, recognized):
    previous = list(range(len(recognized)+1))
    for i, left in enumerate(reference, 1):
        current = [i]
        for j, right in enumerate(recognized, 1):
            current.append(min(current[-1]+1, previous[j]+1, previous[j-1]+(left != right)))
        previous = current
    return previous[-1]


def synthesize():
    script = r'''
Add-Type -AssemblyName System.Speech
$samples = [Console]::In.ReadToEnd() | ConvertFrom-Json
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$result = @()
try {
 foreach ($sample in $samples) {
  $stream = New-Object System.IO.MemoryStream
  $voice.Rate = $sample[2]
  $voice.SetOutputToWaveStream($stream)
  if ($sample[0] -eq 'pause') {
   $voice.SpeakSsml('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">' + $sample[1] + '</speak>')
  } else { $voice.Speak($sample[1]) }
  $voice.SetOutputToNull()
  $result += [Convert]::ToBase64String($stream.ToArray())
  $stream.Dispose()
 }
 $result | ConvertTo-Json -Compress
} finally { $voice.Dispose() }
'''
    encoded = json.loads(subprocess.check_output(['powershell', '-NoProfile', '-Command', script],
                                                  input=json.dumps(SAMPLES), text=True))
    if isinstance(encoded, str):
        encoded = [encoded]
    for data in encoded:
        with wave.open(io.BytesIO(base64.b64decode(data)), 'rb') as source:
            assert source.getsampwidth() == 2
            rate = source.getframerate()
            audio = np.frombuffer(source.readframes(source.getnframes()), dtype='<i2').astype(np.float32)
            audio = audio.reshape(-1, source.getnchannels()).mean(axis=1) / 32768
        yield np.interp(np.arange(round(len(audio)*16000/rate))*rate/16000,
                        np.arange(len(audio)), audio).astype(np.float32)


def segmentation(audio, settings, *, include_audio=False):
    # Replay at a deterministic virtual capture clock, without touching a device.
    chunks = [audio[i:i+1600] for i in range(0, len(audio), 1600)] + [np.zeros(1600, dtype=np.float32)]*12
    chunks = [np.pad(x, (0, 1600-len(x))) for x in chunks]
    finals = []; timings = []; clock = [0.]; index = [0]
    capture = AudioStreamCapture(settings, lambda a, final, uid: finals.append(a) if final else None,
                                 on_metrics=timings.append)
    recorder = MagicMock()
    def record(**kwargs):
        value = chunks[index[0]]; index[0] += 1; clock[0] += .1
        if index[0] == len(chunks): capture._stop.set()
        return value
    recorder.record.side_effect = record
    source = MagicMock(); source.recorder.return_value.__enter__.return_value = recorder
    with patch.object(capture, '_get_source', return_value=source), \
            patch('audio_capture.time.perf_counter', side_effect=lambda: clock[0]):
        capture._run()
    result = dict(final_chunks=len(finals), speech_end=[round(m['speech_end'], 4) for m in timings if 'speech_end' in m])
    if include_audio:
        result['audio_chunks'] = finals
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--review', action='store_true', help='Print synthetic reference/recognition for review only')
    parser.add_argument('--loopback', action='store_true', help='Play one synthetic question through the default speaker and capture it locally')
    parser.add_argument('--hints', default='', help='Optional synthetic vocabulary for a controlled comparison')
    args = parser.parse_args()
    cached = list((Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-base.en/snapshots').glob('*/model.bin'))
    if not cached: raise SystemExit('Existing base.en cache required; this tool does not download models.')
    config = json.loads((ROOT/'config.json').read_text())
    assert config['whisper_model'] == 'base.en', 'Use the configured existing model; update the cache lookup for other names.'
    started = time.perf_counter(); transcriber = LocalTranscriber(str(cached[0].parent)); load = time.perf_counter()-started
    transcriber.vocabulary = args.hints
    settings = CaptureSettings(**{k: v for k,v in config.items() if k in CaptureSettings.__dataclass_fields__})
    if args.loopback:
        import soundcard as sc
        import threading
        chunks=[]; timings=[]; statuses=[]; finished=threading.Event()
        def captured(audio, final, uid):
            if final:
                chunks.append(audio.copy()); finished.set()
        capture=AudioStreamCapture(settings,captured,on_status=statuses.append,on_metrics=timings.append)
        synthetic=next(synthesize())
        try:
            capture.start('system'); time.sleep(.4)
            sc.default_speaker().play(synthetic,samplerate=16000)
            finished.wait(5)
        finally:
            capture.stop()
        started=time.perf_counter()
        recognized=' '.join(transcriber.transcribe(chunk) for chunk in chunks)
        reference=words(SAMPLES[0][1])
        result=dict(kind='real_loopback_synthetic_playback',final_chunks=len(chunks),
                    captured_seconds=sum(len(x) for x in chunks)/16000,
                    stt_seconds=time.perf_counter()-started,reference_words=len(reference),
                    errors=edits(reference,words(recognized)),timings=timings,
                    device_error=any(s.startswith('Audio error:') for s in statuses))
        if args.output: args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result)); return
    rows = []
    for (label, text, rate), audio in zip(SAMPLES, synthesize()):
        if label == 'noise':
            rms = float(np.sqrt(np.mean(audio**2)))
            audio += np.random.default_rng(42).normal(0, rms / 10**(.5), len(audio)).astype(np.float32)
        reference = words(re.sub(r'<[^>]+>', ' ', text))
        started = time.perf_counter(); cpu = time.process_time()
        recognized = transcriber.transcribe(audio)
        seconds = time.perf_counter()-started; cpu = time.process_time()-cpu
        cleaned = clean_interviewer_text(recognized)
        row = dict(label=label, audio_seconds=len(audio)/16000, stt_seconds=seconds, cpu_seconds=cpu,
                   reference_words=len(reference), errors=edits(reference, words(recognized)),
                   decision='reject' if not cleaned else ('defer' if looks_incomplete(cleaned) else 'accept'),
                   **segmentation(audio, settings))
        rows.append(row); print(json.dumps(row), flush=True)
        if args.review:
            print(json.dumps(dict(review_only=True, label=label, reference=text, recognized=recognized)), flush=True)
    silence = np.zeros(32000, dtype=np.float32)
    started = time.perf_counter(); result = transcriber.transcribe(silence)
    totals = dict(kind='synthetic_audio', model_load=load, rows=rows,
                  word_error_rate=sum(r['errors'] for r in rows)/sum(r['reference_words'] for r in rows),
                  silence=dict(stt_seconds=time.perf_counter()-started, raw_nonempty=bool(result.strip()),
                               **segmentation(silence, settings)))
    if args.output: args.output.write_text(json.dumps(totals, indent=2), encoding='utf-8')
    print(json.dumps(totals), flush=True)


if __name__ == '__main__': main()
