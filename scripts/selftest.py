"""Chạy thử toàn bộ quy trình bằng clip giả lập (không cần footage thật, không cần model phiên âm).

  python selftest.py            # bản nháp TikTok (nhanh, dùng khi cài đặt)
  python selftest.py --full     # bản chính TikTok + Facebook
Kết quả nằm trong .work/selftest và .work/render/selftest (không đụng tới video-sua khi chạy nháp).
"""
from __future__ import annotations

import argparse
import subprocess
import sys

from common import PLUGIN, WORK, clip_work_dir, ffmpeg, read_json, run, write_json


def make_clips():
    d = WORK / "selftest"
    d.mkdir(parents=True, exist_ok=True)
    a_clip, b_clip, c_clip, music = d / "ngang.mp4", d / "doc.mp4", d / "doc2.mp4", d / "nhac.mp3"
    if not a_clip.exists():
        run([ffmpeg(), "-y", "-hide_banner", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=8", "-f", "lavfi",
             "-i", "sine=f=440:d=8", "-af", "volume=0.3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", a_clip])
        run([ffmpeg(), "-y", "-hide_banner", "-f", "lavfi", "-i", "mandelbrot=s=1080x1920:r=30", "-t", "5",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", b_clip])
        run([ffmpeg(), "-y", "-hide_banner", "-f", "lavfi", "-i", "smptehdbars=s=1080x1920:r=30:d=5",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", c_clip])
        run([ffmpeg(), "-y", "-hide_banner", "-f", "lavfi", "-i", "sine=f=220:d=10", "-c:a", "libmp3lame", music])
    # transcript giả để thử phụ đề
    words = "Chào mừng bạn đến với spa hôm nay mình thử liệu trình chăm sóc da mới".split()
    write_json(clip_work_dir(a_clip) / "transcript.json", {"segments": [{"start": 0.3, "end": 6.5, "text": " ".join(words), "words": [
        {"w": w, "s": round(0.3 + i * 0.45, 2), "e": round(0.3 + i * 0.45 + 0.4, 2), "p": 1} for i, w in enumerate(words)]}]})
    return a_clip, b_clip, c_clip, music


def rel(p) -> str:
    return str(p.relative_to(WORK.parent)).replace("\\", "/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--no-graphics", action="store_true")
    a = ap.parse_args()
    a_clip, b_clip, c_clip, music = make_clips()
    edit = {
        "name": "selftest", "style": "trend-tiktok", "targets": ["tiktok", "facebook-feed"],
        "clips": [
            {"src": rel(a_clip), "in": 0, "out": 3.5, "zoom": "punch", "focus_x": 0.4},
            {"src": rel(b_clip), "in": 0, "out": 2.5, "split": {"src": rel(c_clip), "in": 0}, "audio": False,
             "transition": "wipeleft"},
            {"src": rel(a_clip), "in": 3.5, "out": 7.0, "zoom": "in"},
        ],
        "graphics": [
            {"type": "title", "start": 0.0, "duration": 2.5, "pos": "top", "vars": {"text": "DA SÁNG HƠN\nSAU 1 BUỔI?"}},
            {"type": "before-after", "start": 3.5, "duration": 2.4, "vars": {"label1": "TRƯỚC", "label2": "SAU",
                                                                              "note": "Kết quả tuỳ cơ địa"}},
            {"type": "price", "start": 6.0, "duration": 2.5, "pos": "center", "vars": {"title": "Peel da sinh học", "price": "299K", "note": "Chỉ tháng này"}},
        ],
        "music": {"file": rel(music), "volume": 0.2},
        "end_card": {"duration": 2.5, "lines": ["Hotline: 0900 000 000", "Đặt lịch qua Inbox"], "headline": "ĐẶT LỊCH NGAY"},
    }
    ep = WORK / "projects" / "selftest" / "edit.json"
    write_json(ep, edit)
    scripts = PLUGIN / "scripts"
    cmd = [sys.executable, str(scripts / "render.py"), str(ep)] + ([] if a.full else ["--preview"]) + \
          (["--no-graphics"] if a.no_graphics else [])
    if subprocess.run(cmd).returncode != 0:
        print("CHẠY THỬ THẤT BẠI ở bước render"); sys.exit(1)
    if subprocess.run([sys.executable, str(scripts / "qa.py"), "--frames", "8"]).returncode != 0:
        print("CHẠY THỬ THẤT BẠI ở bước QA"); sys.exit(1)
    last = read_json(WORK / "last_render.json")
    print("CHẠY THỬ OK:", ", ".join(o["output"] for o in last["outputs"]),
          "| đồ hoạ HyperFrames:", "có" if all(o["graphics"] for o in last["outputs"]) else "KHÔNG (dùng chữ thường)")


if __name__ == "__main__":
    main()
