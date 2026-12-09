"""Xem / sửa thương hiệu (brand) của dự án: tên, hotline, địa chỉ, màu, font, logo, từ điển thuật ngữ.

  python brand.py xem [--json]
  python brand.py dat ten="Mộc Spa" hotline="Hotline: 0912 345 678" mau_chinh=#B8860B logo_vi_tri=top-right
  python brand.py logo D:/anh/logo.png [--xoa-nen]     # chép vào brand/logo.png (logo cũ được cất vào brand/_cu)
  python brand.py mau-tu-logo                          # gợi ý màu chủ đạo lấy từ logo
  python brand.py font D:/fonts/Playfair.ttf [--dung-cho tieu-de|chu|ca-hai]
  python brand.py thuat-ngu "Peel thảo dược" "Mộc Spa"  # thêm từ cho phiên âm đúng
  python brand.py lich-su | khoi-phuc <ten-file>       # các bản brand.yaml cũ / khôi phục

Mỗi lần sửa brand.yaml đều lưu bản cũ vào brand/_cu/ trước (khôi phục được). Giữ nguyên chú thích trong file.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import time
from pathlib import Path

from PIL import Image, ImageFont

from common import BRAND, ROOT, load_yaml

YAML = BRAND / "brand.yaml"
OLD = BRAND / "_cu"
FIELDS = {
    "ten": "Tên spa (tiêu đề màn kết, ảnh bìa)",
    "hotline": "Hotline (màn kết)",
    "dia_chi": "Địa chỉ (màn kết)",
    "slogan": "Slogan",
    "mau_chinh": "Màu nhấn – nhãn, nút, chữ nổi bật (#RRGGBB)",
    "mau_nen": "Màu nền màn kết (#RRGGBB)",
    "mau_chu": "Màu chữ (#RRGGBB)",
    "font_tieu_de": "Font tiêu đề (null = theo phong cách)",
    "font_chu": "Font chữ thường / phụ đề (null = theo phong cách)",
    "logo": "File logo",
    "logo_vi_tri": "Vị trí logo: top-left | top-right | bottom-left | bottom-right",
    "logo_rong": "Độ rộng logo so với khung (0.05–0.4)",
    "logo_do_dam": "Độ đậm logo (0.1–1)",
}
POS = {"top-left", "top-right", "bottom-left", "bottom-right"}


# ---------- đọc / ghi giữ chú thích ----------
def _split_comment(rest: str) -> tuple[str, str]:
    q = None
    for i, ch in enumerate(rest):
        if ch in "\"'" and q in (None, ch):
            q = None if q else ch
        elif ch == "#" and q is None and (i == 0 or rest[i - 1] in " \t"):
            return rest[:i].rstrip(), "  " + rest[i:].strip()
    return rest.rstrip(), ""


def _fmt(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    return json.dumps(str(v), ensure_ascii=False)


def validate(key: str, raw: str):
    if key not in FIELDS:
        raise SystemExit(f"Không có mục '{key}'. Các mục: {', '.join(FIELDS)}")
    v = raw.strip()
    if v.lower() in ("null", "none", "", "mac-dinh"):
        return None
    if key.startswith("mau_"):
        if not re.fullmatch(r"#?[0-9a-fA-F]{6}", v):
            raise SystemExit(f"{key}: màu phải dạng #RRGGBB (vd #C8A27A), nhận được '{v}'")
        return "#" + v.lstrip("#").upper()
    if key == "logo_vi_tri":
        if v not in POS:
            raise SystemExit(f"logo_vi_tri phải là một trong: {', '.join(sorted(POS))}")
        return v
    if key in ("logo_rong", "logo_do_dam"):
        x = float(v.replace(",", "."))
        lo, hi = (0.05, 0.4) if key == "logo_rong" else (0.1, 1.0)
        if not lo <= x <= hi:
            raise SystemExit(f"{key} phải trong khoảng {lo}–{hi}")
        return x
    return v


def backup() -> Path | None:
    if not YAML.exists():
        return None
    OLD.mkdir(parents=True, exist_ok=True)
    dst = OLD / f"brand_{time.strftime('%Y%m%d-%H%M%S')}.yaml"
    shutil.copy2(YAML, dst)
    return dst


def set_values(vals: dict) -> None:
    lines = YAML.read_text(encoding="utf-8-sig").splitlines() if YAML.exists() else []
    done = set()
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Za-z_]+):(\s*)(.*)$", line)
        if m and m.group(1) in vals:
            _, comment = _split_comment(m.group(3))
            lines[i] = f"{m.group(1)}: {_fmt(vals[m.group(1)])}{comment}"
            done.add(m.group(1))
    lines += [f"{k}: {_fmt(v)}" for k, v in vals.items() if k not in done]
    b = backup()
    YAML.write_text("\n".join(lines) + "\n", encoding="utf-8")
    load_yaml(YAML)  # kiểm tra file vẫn đọc được
    for k, v in vals.items():
        print(f"   {k}: {_fmt(v)}")
    if b:
        print(f"(bản cũ: {b.relative_to(ROOT)})")


# ---------- lệnh ----------
def logo_info(p: Path) -> dict:
    im = Image.open(p)
    alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
    trong = False
    if alpha:
        a = im.convert("RGBA").getchannel("A")
        trong = a.getextrema()[0] < 20
    return {"file": str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p), "kich_thuoc": f"{im.width}x{im.height}",
            "nen_trong_suot": trong}


def cmd_xem(as_json: bool) -> None:
    br = load_yaml(YAML)
    lp = ROOT / (br.get("logo") or "brand/logo.png")
    fonts = sorted(p.name for p in (BRAND / "fonts").glob("*.[ot]tf")) if (BRAND / "fonts").exists() else []
    tn = BRAND / "thuat-ngu.txt"
    terms = [l for l in tn.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.startswith("#")] \
        if tn.exists() else []
    data = {"brand": {k: br.get(k) for k in FIELDS}, "logo": logo_info(lp) if lp.exists() else None,
            "fonts": fonts, "thuat_ngu": len(terms),
            "chua_dien": [k for k in ("ten", "hotline", "dia_chi")
                          if not br.get(k) or br.get(k) in ("Tên Spa Của Bạn", "Hotline: 0900 000 000", "Địa chỉ spa")]}
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=1)); return
    print(f"Brand: {YAML}")
    for k, label in FIELDS.items():
        print(f"  {k:<13} = {_fmt(br.get(k)):<28} {label}")
    lg = data["logo"]
    print(f"  Logo: {lg['file']} {lg['kich_thuoc']}, nền trong suốt: {'có' if lg['nen_trong_suot'] else 'KHÔNG (nên dùng PNG nền trong suốt)'}"
          if lg else "  Logo: CHƯA CÓ (brand/logo.png)")
    print(f"  Font riêng (brand/fonts): {', '.join(fonts) or '(không có)'}")
    print(f"  Từ điển thuật ngữ: {len(terms)} từ")
    if data["chua_dien"]:
        print(f"  ⚠ Chưa điền: {', '.join(data['chua_dien'])}")


def remove_bg(im: Image.Image, tol: int = 28) -> Image.Image:
    """Xoá nền đồng màu (lấy màu 4 góc) – hợp logo trên nền trắng/đơn sắc."""
    im = im.convert("RGBA")
    px = im.load()
    W, H = im.size
    corners = [px[0, 0], px[W - 1, 0], px[0, H - 1], px[W - 1, H - 1]]
    bg = tuple(sorted(c[i] for c in corners)[1] for i in range(3))
    from collections import deque
    seen = bytearray(W * H)
    dq = deque([(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)])
    close = lambda c: abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) <= tol * 3
    while dq:  # chỉ xoá vùng nền nối liền với viền, không đục lỗ chữ cùng màu bên trong
        x, y = dq.pop()
        if not (0 <= x < W and 0 <= y < H) or seen[y * W + x]:
            continue
        seen[y * W + x] = 1
        c = px[x, y]
        if not close(c):
            continue
        px[x, y] = (c[0], c[1], c[2], 0)
        dq.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    bbox = im.getchannel("A").getbbox()
    return im.crop(bbox) if bbox else im


def cmd_logo(src: str, xoa_nen: bool) -> None:
    sp = Path(src)
    if not sp.is_absolute():
        sp = (ROOT / sp) if (ROOT / sp).exists() else sp.resolve()
    if not sp.exists():
        raise SystemExit(f"Không thấy file {src}")
    im = Image.open(sp)
    if xoa_nen:
        im = remove_bg(im)
    im = im.convert("RGBA")
    if max(im.size) > 1200:
        im.thumbnail((1200, 1200))
    dst = BRAND / "logo.png"
    if dst.exists():
        OLD.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst, OLD / f"logo_{time.strftime('%Y%m%d-%H%M%S')}.png")
    im.save(dst)
    info = logo_info(dst)
    print(f"Đã đặt logo: {info['file']} {info['kich_thuoc']}, nền trong suốt: {'có' if info['nen_trong_suot'] else 'không'}")
    if not info["nen_trong_suot"]:
        print("⚠ Logo còn nền đặc – sẽ thành ô vuông trên video. Thử thêm --xoa-nen (hợp với logo trên nền trắng/đơn sắc).")
    if load_yaml(YAML).get("logo") not in ("brand/logo.png", None):
        set_values({"logo": "brand/logo.png"})


def cmd_mau_tu_logo() -> None:
    p = ROOT / (load_yaml(YAML).get("logo") or "brand/logo.png")
    if not p.exists():
        raise SystemExit("Chưa có logo.")
    im = Image.open(p).convert("RGBA")
    im.thumbnail((200, 200))
    import numpy as np
    arr = np.asarray(im).reshape(-1, 4).astype(int)
    keep = (arr[:, 3] > 128) & (arr[:, :3].max(1) - arr[:, :3].min(1) > 25)   # bỏ trong suốt + xám/trắng/đen
    px = [tuple(c) for c in arr[keep, :3]]
    if not px:
        print("Logo chủ yếu đen/trắng/xám – không có màu nổi bật để gợi ý."); return
    q = Image.new("RGB", (len(px), 1)); q.putdata(px)
    pal = q.quantize(colors=4)
    counts = sorted(pal.getcolors(), reverse=True)
    colors = pal.getpalette()
    print("Màu chủ đạo trong logo (nhiều → ít):")
    for n, idx in counts:
        r, g, b = colors[idx * 3: idx * 3 + 3]
        print(f"   #{r:02X}{g:02X}{b:02X}   {100 * n / len(px):.0f}%")


def font_family(p: Path) -> str:
    f = ImageFont.truetype(str(p), 20)
    return f.getname()[0]


def cmd_font(src: str, dung_cho: str | None) -> None:
    sp = Path(src).resolve()
    if not sp.exists() or sp.suffix.lower() not in (".ttf", ".otf"):
        raise SystemExit("Cần file font .ttf hoặc .otf")
    (BRAND / "fonts").mkdir(parents=True, exist_ok=True)
    dst = BRAND / "fonts" / sp.name
    if sp != dst:
        shutil.copy2(sp, dst)
    fam = font_family(dst)
    print(f"Đã thêm font: {dst.relative_to(ROOT)} (tên font: {fam})")
    vals = {}
    if dung_cho in ("tieu-de", "ca-hai"):
        vals["font_tieu_de"] = fam
    if dung_cho in ("chu", "ca-hai"):
        vals["font_chu"] = fam
    if vals:
        set_values(vals)
    print("Lưu ý: font phải có đủ dấu tiếng Việt (thử chữ 'Ặ ữ ỹ ợ' trong bản nháp).")


def cmd_thuat_ngu(words: list[str]) -> None:
    tn = BRAND / "thuat-ngu.txt"
    have = tn.read_text(encoding="utf-8-sig").splitlines() if tn.exists() else []
    low = {l.strip().lower() for l in have}
    new = [w.strip() for w in words if w.strip() and w.strip().lower() not in low]
    if new:
        tn.write_text("\n".join(have + new) + "\n", encoding="utf-8")
    print(f"Đã thêm {len(new)} từ: {', '.join(new) or '(đã có sẵn)'}")
    if new:
        print("Footage đã phiên âm trước đó: chạy lại transcribe.py --force để áp dụng.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("xem"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("dat"); s.add_argument("pairs", nargs="+", help='khoa=gia_tri, vd ten="Mộc Spa"')
    s = sub.add_parser("logo"); s.add_argument("file"); s.add_argument("--xoa-nen", action="store_true")
    sub.add_parser("mau-tu-logo")
    s = sub.add_parser("font"); s.add_argument("file"); s.add_argument("--dung-cho", choices=["tieu-de", "chu", "ca-hai"])
    s = sub.add_parser("thuat-ngu"); s.add_argument("words", nargs="+")
    sub.add_parser("lich-su")
    s = sub.add_parser("khoi-phuc"); s.add_argument("ten")
    a = ap.parse_args()
    if a.cmd == "xem":
        cmd_xem(a.json)
    elif a.cmd == "dat":
        vals = {}
        for p in a.pairs:
            if "=" not in p:
                raise SystemExit(f"'{p}' sai dạng – dùng khoa=gia_tri")
            k, v = p.split("=", 1)
            vals[k.strip()] = validate(k.strip(), v)
        print("Đã cập nhật brand:")
        set_values(vals)
    elif a.cmd == "logo":
        cmd_logo(a.file, a.xoa_nen)
    elif a.cmd == "mau-tu-logo":
        cmd_mau_tu_logo()
    elif a.cmd == "font":
        cmd_font(a.file, a.dung_cho)
    elif a.cmd == "thuat-ngu":
        cmd_thuat_ngu(a.words)
    elif a.cmd == "lich-su":
        files = sorted(OLD.glob("*")) if OLD.exists() else []
        print("\n".join(f"   {p.name}" for p in files[-20:]) or "Chưa có bản cũ.")
    elif a.cmd == "khoi-phuc":
        src = OLD / a.ten
        if not src.exists():
            raise SystemExit(f"Không có {src}")
        dst = BRAND / ("logo.png" if src.suffix == ".png" else "brand.yaml")
        if src.suffix == ".png" and dst.exists():
            shutil.copy2(dst, OLD / f"logo_{time.strftime('%Y%m%d-%H%M%S')}.png")
        elif dst.exists():
            backup()
        shutil.copy2(src, dst)
        print(f"Đã khôi phục {dst.relative_to(ROOT)} từ {src.name}")


if __name__ == "__main__":
    main()
