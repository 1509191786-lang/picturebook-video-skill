#!/usr/bin/env python3
"""生成一段 3/4 拍的音乐盒配乐（本地合成，无需素材）。

    python make_music.py --seconds 70 --melody 1 --out audio/music.wav

- 每集换一套旋律（1/2/3），别连着重用同一套。
- 输出单声道 44.1k WAV；音量在 Concat 里再压到 0.22。
"""

import argparse
import math
import os
import wave

import numpy as np
from scipy.signal import fftconvolve

SR = 44100
BPM = 60
BEAT = 60.0 / BPM
BAR = BEAT * 3

MELODIES = {
    # 小调起、大调收；上行→停顿的呼吸感
    1: [
        ["A4", "C5", "E5"], ["D5", "C5", "A4"], ["E5", "D5", "C5"], ["A4", None, None],
        ["C5", "E5", "G5"], ["A5", "G5", "E5"], ["D5", "E5", "G5"], ["C5", None, None],
        ["E5", "G5", "A5"], ["G5", "E5", "D5"], ["C5", "D5", "E5"], ["C5", None, None],
    ],
    # D 大调摇篮曲，整体下行，更适合讲"安慰"
    2: [
        ["D5", "F#5", "A5"], ["A5", "G5", "F#5"], ["E5", "D5", "E5"], ["D5", None, None],
        ["B4", "D5", "F#5"], ["A5", "F#5", "D5"], ["E5", "F#5", "G5"], ["F#5", None, None],
        ["A5", "B5", "A5"], ["F#5", "E5", "D5"], ["E5", "D5", "B4"], ["D5", None, None],
    ],
    # C 大调，缓慢上行，适合结尾往上抬一句
    3: [
        ["C5", "E5", "G5"], ["G5", "E5", "C5"], ["A4", "C5", "E5"], ["D5", None, None],
        ["F5", "E5", "D5"], ["C5", "D5", "E5"], ["G5", "F5", "E5"], ["C5", None, None],
        ["E5", "G5", "C6"], ["A5", "G5", "E5"], ["F5", "E5", "D5"], ["C5", None, None],
    ],
}


def freq(name):
    """'C#5' / 'Bb4' -> Hz。"""
    names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    semi = names[name[0].upper()]
    rest = name[1:]
    while rest and rest[0] in "#b":
        semi += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    midi = 12 * (int(rest) + 1) + semi
    return 440.0 * 2 ** ((midi - 69) / 12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=70.0)
    ap.add_argument("--melody", type=int, default=1, choices=[1, 2, 3])
    ap.add_argument("--out", default="audio/music.wav")
    ap.add_argument("--seed", type=int, default=47)
    args = ap.parse_args()

    bars = MELODIES[args.melody]
    total = args.seconds
    loop = len(bars) * BAR
    reps = int(math.ceil(total / loop)) + 1
    buf = np.zeros(int(SR * (loop * reps + 4)))

    def note(f, start, dur, amp, decay=0.65):
        i0 = int(start * SR)
        if i0 >= len(buf):
            return
        t = np.arange(int(dur * SR)) / SR
        env = np.exp(-t / decay) * (1 - np.exp(-t / 0.005))
        sig = (np.sin(2 * np.pi * f * t)
               + np.sin(2 * np.pi * f * 2.0 * t) * 0.24
               + np.sin(2 * np.pi * f * 3.01 * t) * 0.09)
        end = min(len(buf), i0 + len(t))
        buf[i0:end] += (sig * env * amp)[: end - i0]

    for r in range(reps):
        t0 = r * loop
        for bi, notes in enumerate(bars):
            for k, name in enumerate(notes):
                if name:
                    note(freq(name), t0 + bi * BAR + k * BEAT, 2.5, 0.14)
            root = [n for n in notes if n][0]
            note(freq(root) / 4.0, t0 + bi * BAR, 3.3, 0.045, decay=1.7)

    ir_len = int(2.1 * SR)
    rng = np.random.default_rng(args.seed)
    ir = rng.normal(0, 1, ir_len) * np.exp(-np.arange(ir_len) / (0.52 * SR))
    ir[: int(0.012 * SR)] = 0
    ir /= np.max(np.abs(ir)) + 1e-9
    wet = fftconvolve(buf, ir[: int(1.25 * SR)], mode="full")[: len(buf)]

    mix = (buf + 0.29 * wet)[: int(total * SR)]
    mix = np.tanh(mix * 1.12) * 0.5
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.30

    fi, fo = int(1.5 * SR), int(2.0 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)
    mix[-fo:] *= np.linspace(1, 0, fo)

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print(f"{out}  {total:.0f}s  melody {args.melody}")


if __name__ == "__main__":
    main()
