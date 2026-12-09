"""Tạo ảnh bìa (cover) từ 1 khung hình của video + tiêu đề lớn.

  python thumbnail.py video-sua/abc/abc_tiktok.mp4 --t 3.2 --title "DA SÁNG HƠN\nSAU 1 BUỔI?"
Kết quả: cùng thư mục, tên <video>_cover.jpg.
"""
from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import BRAND, ffmpeg, find_font, load_yaml, resolve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--t", type=float, default=1.0, help="giây lấy khung hình")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    v = resolve(a.video)
    br = load_yaml(BRAND / "brand.yaml")
    with tempfile.TemporaryDirectory() as td:
        fr = Path(td) / "f.png"
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", str(a.t), "-i", str(v), "-frames:v", "1", str(fr)], check=True)
        img = Image.open(fr).convert("RGB")
    W, H = img.size
    title = a.title.replace("\\n", "\n")
    if title:
        shade = Image.new("L", (1, 256))
        for y in range(256):
            shade.putpixel((0, y), int(max(0, (y - 110)) * 1.4))
        shade = shade.resize((W, H))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, shade.point(lambda p: min(p, 190)))
        font = find_font([br.get("font_tieu_de") or "", "seguibl", "arialbd", "segoeuib"])
        size = int(H * 0.065)
        f = ImageFont.truetype(str(font), size) if font else ImageFont.load_default()
        d = ImageDraw.Draw(img)
        lines = title.split("\n")
        y = H * 0.70 - len(lines) * size * 0.6
        accent = br.get("mau_chinh", "#FFE14D")
        for i, line in enumerate(lines):
            w = d.textlength(line, font=f)
            d.text(((W - w) / 2, y), line, font=f, fill=accent if i == len(lines) - 1 else "white",
                   stroke_width=max(2, size // 14), stroke_fill="black")
            y += size * 1.15
    out = v.with_name(v.stem + "_cover.jpg")
    img.save(out, quality=92)
    print(f"Ảnh bìa: {out}")


if __name__ == "__main__":
    main()
