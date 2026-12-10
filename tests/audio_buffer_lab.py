"""Opt-in Windows buffer probe. Keeps audio in RAM and prints only counters."""
import json
import time
import warnings
import soundcard as sc
from soundcard import mediafoundation as mf

for mode in ('mic', 'system'):
    source = sc.default_microphone() if mode == 'mic' else sc.get_microphone(sc.default_speaker().name, include_loopback=True)
    for buffer in (None, 8000):
        for pause in (0, .05):
            with warnings.catch_warnings(record=True) as logs:
                warnings.simplefilter('always')
                with source.recorder(samplerate=16000, blocksize=buffer) as recorder:
                    positions = []
                    mix = mf._ffi.new('WAVEFORMATEXTENSIBLE**')
                    mf._com.check_error(recorder._ptr[0][0].lpVtbl.GetMixFormat(recorder._ptr[0], mix))
                    native_rate = int(mix[0][0].Format.nSamplesPerSec)
                    mf._ole32.CoTaskMemFree(mix[0])
                    def get_buffer():
                        data = mf._ffi.new('BYTE**')
                        frames = mf._ffi.new('UINT32*')
                        flags = mf._ffi.new('DWORD*')
                        position = mf._ffi.new('UINT64*')
                        stamp = mf._ffi.new('UINT64*')
                        pointer = recorder._ppCaptureClient
                        hr = pointer[0][0].lpVtbl.GetBuffer(pointer[0], data, frames, flags, position, stamp)
                        mf._com.check_error(hr)
                        positions.append((int(position[0]), int(frames[0]), int(flags[0])))
                        return data[0], frames[0], flags[0]
                    recorder._capture_buffer = get_buffer
                    started = time.perf_counter()
                    returned = 0
                    while time.perf_counter() - started < 4:
                        returned += len(recorder.record(numframes=1600))
                        if pause:
                            time.sleep(pause)
                    gaps = [max(0, b[0] - a[0] - a[1] * native_rate / 16000) for a,b in zip(positions,positions[1:]) if not (a[2]|b[2]) & 4]
                    print(json.dumps(dict(mode=mode, buffer_requested=buffer, buffer_actual=recorder.buffersize,
                        injected_stall=pause, seconds=time.perf_counter()-started, returned_frames=returned,
                        discontinuities=sum('discontinuity' in str(w.message) for w in logs),
                        device_position_rate=native_rate, inferred_missing_seconds=sum(gaps)/native_rate, max_gap_seconds=max(gaps, default=0)/native_rate, packets=len(positions))), flush=True)
