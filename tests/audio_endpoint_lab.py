"""Windows-only endpoint diagnostics and opt-in audible integration test.

No dependencies beyond the standard library. Vtable order is defined by the
Windows SDK endpointvolume.h/MMDeviceAPI.h. Default mode only reads settings.
Any explicitly requested playback volume and mute change is restored in finally.
"""
import argparse
import ctypes as c
import json
from pathlib import Path
import subprocess
import sys
import uuid


class GUID(c.Structure):
    _fields_ = [('d1', c.c_uint32), ('d2', c.c_uint16), ('d3', c.c_uint16), ('d4', c.c_ubyte * 8)]


def guid(value):
    return GUID.from_buffer_copy(uuid.UUID(value).bytes_le)


def check(hr):
    if hr < 0:
        raise OSError(f'Audio endpoint HRESULT {hr & 0xffffffff:#x}')


def call(ptr, index, types, *args):
    table = c.cast(ptr, c.POINTER(c.POINTER(c.c_void_p))).contents
    return c.WINFUNCTYPE(c.c_long, c.c_void_p, *types)(table[index])(ptr, *args)


def levels(volume):
    scalar, muted = c.c_float(), c.c_int()
    check(call(volume, 9, [c.POINTER(c.c_float)], c.byref(scalar)))
    check(call(volume, 15, [c.POINTER(c.c_int)], c.byref(muted)))
    return dict(volume=scalar.value, muted=bool(muted.value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--speaker-volume', type=float, help='Opt in to temporary audible test, 0 < volume <= 0.7')
    parser.add_argument('--mic-threshold', type=float)
    parser.add_argument('--output', type=Path, default=Path('test-artifacts/intelligence/audible-live.json'))
    args = parser.parse_args()
    if sys.platform != 'win32':
        parser.error('Windows audio endpoints required')
    if args.speaker_volume is not None and not 0 < args.speaker_volume <= .7:
        parser.error('Use a moderate test volume in (0, 0.7]')
    if args.mic_threshold is not None and not 0 < args.mic_threshold < 1:
        parser.error('Microphone threshold must be between 0 and 1')
    if args.speaker_volume is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
    ole = c.OleDLL('ole32')
    check(ole.CoInitialize(None))
    ole.CoCreateInstance.argtypes = [c.POINTER(GUID), c.c_void_p, c.c_ulong, c.POINTER(GUID), c.POINTER(c.c_void_p)]
    enum, dev, volume = c.c_void_p(), c.c_void_p(), c.c_void_p()
    original = None
    exit_code = 0
    try:
        cls = guid('BCDE0395-E52F-467C-8E3D-C4579291692E')
        iid = guid('A95664D2-9614-4F35-A746-DE8DB63617E6')
        vid = guid('5CDF2C82-841E-4546-9722-0CF74078229A')
        check(ole.CoCreateInstance(c.byref(cls), None, 23, c.byref(iid), c.byref(enum)))
        check(call(enum, 4, [c.c_int, c.c_int, c.POINTER(c.c_void_p)], 0, 1, c.byref(dev)))
        check(call(dev, 3, [c.POINTER(GUID), c.c_ulong, c.c_void_p, c.POINTER(c.c_void_p)], c.byref(vid), 23, None, c.byref(volume)))
        original = levels(volume)
        print('Speaker settings:', json.dumps(original), flush=True)
        if args.speaker_volume is not None:
            check(call(volume, 7, [c.c_float, c.c_void_p], args.speaker_volume, None))
            check(call(volume, 14, [c.c_int, c.c_void_p], 0, None))
            command = [sys.executable, str(Path(__file__).with_name('critical_live_lab.py')), '--audio-only', '--audio-mode', 'mic', '--output', str(args.output)]
            if args.mic_threshold is not None:
                command += ['--mic-threshold', str(args.mic_threshold)]
            exit_code = subprocess.run(command).returncode
    finally:
        if original is not None and args.speaker_volume is not None:
            try:
                check(call(volume, 14, [c.c_int, c.c_void_p], int(original['muted']), None))
            finally:
                check(call(volume, 7, [c.c_float, c.c_void_p], original['volume'], None))
            restored = levels(volume)
            print('Restored speaker settings:', json.dumps(restored), flush=True)
            args.output.with_suffix('.settings.json').write_text(json.dumps(dict(original=original, restored=restored), indent=2))
        for pointer in (volume, dev, enum):
            if pointer:
                call(pointer, 2, [])
        ole.CoUninitialize()
    raise SystemExit(exit_code)


if __name__ == '__main__':
    main()
