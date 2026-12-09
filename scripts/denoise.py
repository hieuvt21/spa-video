"""Lọc tiếng ồn nền (máy xông, quạt, điều hoà, tiếng xe) bằng DeepFilterNet – giữ giọng nói.

  python denoise.py video-goc/a.mp4               # mức vừa, in đường dẫn file WAV đã lọc
  python denoise.py video-goc/a.mp4 --muc manh
  python denoise.py video-goc/a.mp4 --nghe 5 10   # xuất đoạn 5–10s trước/sau để nghe thử
Mức lọc: nhe (giảm tối đa 12 dB, tự nhiên nhất) · vua (20 dB, mặc định) · manh (giảm tối đa, có thể làm giọng hơi "khô").
Render tự dùng khi edit.json có "denoise" (toàn video) hoặc clip có "denoise". Kết quả lưu ở .work/clips/<clip>/.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
from pathlib import Path

from common import clip_work_dir, ffmpeg, probe, resolve, run

LEVELS = {"nhe": 12, "vua": 20, "manh": 100}
DF_VERSION = "0.5.6"


def deep_filter_exe() -> str | None:
    p = Path(os.environ.get("LOCALAPPDATA", "")) / "spa-video" / "bin" / "deep-filter.exe"
    if p.exists():
        return str(p)
    return shutil.which("deep-filter")


def available() -> bool:
    return deep_filter_exe() is not None


def level_db(level) -> int:
    if level is True or level is None:
        level = "vua"
    if isinstance(level, (int, float)):
        return int(level)
    return LEVELS.get(str(level), LEVELS["vua"])


def denoise(src: Path, level="vua") -> Path | None:
    """Trả về WAV 48kHz đã lọc (toàn bộ clip, cùng mốc thời gian với file gốc). None nếu không làm được."""
    exe = deep_filter_exe()
    if not exe or not probe(src)["has_audio"]:
        return None
    db = level_db(level)
    wd = clip_work_dir(src)
    out = wd / f"denoise_{db}db.wav"
    if out.exists():
        return out
    tmp = wd / "_df"
    tmp.mkdir(exist_ok=True)
    raw = tmp / "goc.wav"
    run([ffmpeg(), "-y", "-hide_banner", "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", raw])
    print(f"   Lọc ồn {src.name} (mức {db} dB) ...", flush=True)
    r = subprocess.run([exe, "-D", "-a", str(db), "-o", str(tmp / "out"), str(raw)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    res = tmp / "out" / raw.name
    if r.returncode != 0 or not res.exists():
        print("   CẢNH BÁO: lọc ồn lỗi, dùng âm thanh gốc.\n" + (r.stderr or r.stdout)[-600:])
        return None
    shutil.move(str(res), out)
    shutil.rmtree(tmp, ignore_errors=True)
    return out


def noise_floor(path: Path, start: float = 0, dur: float | None = None) -> float | None:
    """Mức ồn nền (dB) – càng gần 0 càng ồn. Dưới -60 là rất sạch, trên -45 nên lọc."""
    cmd = [ffmpeg(), "-hide_banner", "-ss", str(start)] + (["-t", str(dur)] if dur else []) + \
          ["-i", path, "-vn", "-af", "astats=measure_overall=Noise_floor:measure_perchannel=none", "-f", "null", "-"]
    r = run(cmd)
    m = re.findall(r"Noise floor dB:\s*(-?[\d.]+|-inf)", r.stderr)
    return None if not m or m[-1] == "-inf" else round(float(m[-1]), 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--muc", default="vua", choices=list(LEVELS))
    ap.add_argument("--nghe", nargs=2, type=float, metavar=("TU", "DEN"), help="xuất đoạn nghe thử trước/sau")
    a = ap.parse_args()
    if not available():
        raise SystemExit("Chưa cài DeepFilterNet. Chạy /cai-dat-video (bước lọc ồn).")
    src = resolve(a.file)
    out = denoise(src, a.muc)
    if not out:
        raise SystemExit("Không lọc được (clip không có âm thanh?)")
    print(f"Ồn nền: trước {noise_floor(src)} dB → sau {noise_floor(out)} dB")
    print(f"File đã lọc: {out}")
    if a.nghe:
        t0, t1 = a.nghe
        for tag, p in (("truoc", src), ("sau", out)):
            o = out.parent / f"nghe-thu_{tag}.wav"
            run([ffmpeg(), "-y", "-hide_banner", "-ss", str(t0), "-t", str(t1 - t0), "-i", p, "-vn", "-ac", "1", o])
            print(f"Nghe thử {tag}: {o}")


if __name__ == "__main__":
    main()
