"""Bắt nhịp nhạc (BPM + thời điểm phách) để cắt cảnh đúng nhịp.

  python beats.py nhac-nen/soi-dong_01.mp3            # in BPM và các phách trong 60s đầu
  python beats.py nhac-nen/x.mp3 --start 12 --len 30  # đoạn nhạc bắt đầu từ giây 12 (khớp music.start trong edit.json)
Kết quả cũng lưu .work/beats/<ten>.json. Thời gian in ra tính từ music.start (tức là thời gian trên video).
"""
from __future__ import annotations

import argparse
import subprocess

import numpy as np

from common import WORK, ffmpeg, resolve, write_json

SR, HOP = 22050, 512


def onset_envelope(x: np.ndarray) -> np.ndarray:
    n = 2048
    win = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, n)), n)[::HOP] * win
    mag = np.log1p(np.abs(np.fft.rfft(frames, axis=1)))
    flux = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, mode="same")
    return np.maximum(flux, 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--len", type=float, default=60)
    a = ap.parse_args()
    f = resolve(a.file)
    raw = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", str(a.start), "-t", str(a.len), "-i", str(f),
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    env = onset_envelope(x)
    fps = SR / HOP
    # tempo: tự tương quan trong khoảng 70–180 BPM
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    lags = np.arange(len(ac))
    bpm_all = 60 * fps / np.maximum(lags, 1)
    mask = (bpm_all >= 70) & (bpm_all <= 180)
    lag = lags[mask][np.argmax(ac[mask])]
    bpm = 60 * fps / lag
    # pha: chọn điểm bắt đầu có tổng onset lớn nhất trên lưới phách
    phase = max(range(int(lag)), key=lambda p: env[p::int(lag)].sum())
    beats = [round((phase + k * lag) / fps, 3) for k in range(int((len(env) - phase) / lag) + 1)]
    strong = beats[::4]
    write_json(WORK / "beats" / f"{f.stem}.json", {"file": str(f), "start": a.start, "bpm": round(bpm, 1), "beats": beats,
                                                   "phach_manh": strong})
    print(f"{f.name}: ~{bpm:.0f} BPM, mỗi phách {60 / bpm:.2f}s")
    print("Phách (giây trên video): " + ", ".join(f"{b:.2f}" for b in beats[:40]) + (" ..." if len(beats) > 40 else ""))
    print("Phách mạnh (mỗi 4 phách, nên đặt điểm cắt chính): " + ", ".join(f"{b:.2f}" for b in strong[:15]))


if __name__ == "__main__":
    main()
