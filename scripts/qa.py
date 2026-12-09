"""Kiểm tra video thành phẩm: thông số, độ to (LUFS), ảnh lưới khung hình để Claude soát lỗi.

Dùng:
  python qa.py                      # mọi file của lần render gần nhất
  python qa.py video-sua/abc/abc_tiktok.mp4
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image

from analyze import frame_scores, grab_frame, make_sheets
from common import WORK, ffmpeg, probe, read_json, resolve, run

EXPECT = {"tiktok": (1080, 1920), "facebook-feed": (1080, 1350), "vuong": (1080, 1080), "ngang": (1920, 1080)}


def loudness(path: Path) -> dict:
    r = run([ffmpeg(), "-hide_banner", "-i", path, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
             "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    j = json.loads(m.group(0)) if m else {}
    return {"LUFS": float(j.get("input_i", "nan")), "true_peak": float(j.get("input_tp", "nan"))}


def check(f: Path, n: int, target: str | None) -> bool:
    info = probe(f)
    qd = WORK / "qa" / f.stem
    qd.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(n):
        t = info["duration"] * (i + 0.5) / n
        dst = qd / f"q_{i:02d}.jpg"
        grab_frame(f, t, dst, info["height"] >= info["width"])
        frames.append((round(t, 2), dst, frame_scores(Image.open(dst))))
    sheets = make_sheets(frames, qd, "QA " + f.name)
    ok = True
    print(f"\nFile: {f}")
    print(f"  {info['width']}x{info['height']}  {info['duration']:.1f}s  {info['fps']}fps  {info.get('codec')}  "
          f"audio={'có' if info['has_audio'] else 'KHÔNG'}")
    if target in EXPECT and (info["width"], info["height"]) != EXPECT[target]:
        print(f"  CẢNH BÁO: kích thước khác chuẩn {EXPECT[target]} cho {target}"); ok = False
    if info["has_audio"]:
        loud = loudness(f)
        good = abs(loud["LUFS"] + 14) <= 1.5
        ok &= good
        print(f"  Độ to: {loud['LUFS']:.1f} LUFS (mục tiêu -14) {'OK' if good else 'CẦN XEM LẠI'}; đỉnh {loud['true_peak']:.1f} dBTP")
    print(f"  Dung lượng: {f.stat().st_size / 1e6:.1f} MB")
    for s in sheets:
        print(f"  ảnh lưới QA: {s}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--frames", type=int, default=12)
    a = ap.parse_args()
    if a.file:
        jobs = [(resolve(a.file), None)]
    else:
        last = read_json(WORK / "last_render.json")
        if not last:
            raise SystemExit("Chưa có video nào được render.")
        jobs = [(Path(o["output"]), None if last.get("preview") else o["target"]) for o in last["outputs"]]
    all_ok = all([check(f, a.frames, t) for f, t in jobs])
    print("\nHãy xem ảnh lưới: chữ có tràn/che mặt/sai chính tả không, chữ có nằm trong vùng an toàn (không bị nút của app che),"
          " màu có ổn không, logo có che nội dung không.")
    print("KẾT QUẢ:", "OK" if all_ok else "CÓ MỤC CẦN XEM LẠI")


if __name__ == "__main__":
    main()
