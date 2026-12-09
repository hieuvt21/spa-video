"""Lớp đồ hoạ động (HyperFrames): dựng 1 composition HTML nền trong suốt cho cả video rồi render ra WebM có alpha.

Mỗi khối đồ hoạ là 1 file hyperframes/blocks/<loai>.html gồm 3 phần:
  <template> ... markup, dùng {{bien}} (tự escape) và {{id}} ... </template>
  <style> ... CSS, dùng biến --u (1% chiều cao khung), --accent, --ink, --font-title, --font-body ... </style>
  <script> ... hiệu ứng GSAP: dùng tl, el (selector của khối), S (giây bắt đầu), D (thời lượng), M (nhịp chuyển động) ... </script>
Phong cách tự tạo có thể thêm/ghi đè khối trong phong-cach/<ten>/blocks/.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

from common import BRAND, CUSTOM_STYLES, HF_BLOCKS, HF_VERSION, npx, resolve

GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
POS_TOP = {"top": None, "upper": 0.30, "center": 0.5, "lower": 0.62, "bottom": None}   # None = theo vùng an toàn
MOTION = {
    "mem-mai":   {"in": 0.7, "out": 0.5, "ease": "power2.out", "pop": "power2.out"},
    "nang-dong": {"in": 0.35, "out": 0.25, "ease": "power3.out", "pop": "back.out(2)"},
}


def available() -> bool:
    return npx() is not None


def _block_dirs(style_name: str | None) -> list[Path]:
    dirs = []
    if style_name:
        dirs.append(CUSTOM_STYLES / style_name / "blocks")
    dirs.append(HF_BLOCKS)
    return dirs


def load_block(kind: str, style_name: str | None) -> dict:
    for d in _block_dirs(style_name):
        p = d / f"{kind}.html"
        if p.exists():
            src = p.read_text(encoding="utf-8-sig")
            part = lambda tag: (re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", src, re.S) or [None, ""])[1].strip()
            return {"markup": part("template"), "css": part("style"), "js": part("script")}
    raise SystemExit(f"Không có khối đồ hoạ '{kind}'. Có: {', '.join(p.stem for p in HF_BLOCKS.glob('*.html'))}")


def _fill(tpl: str, vars_: dict) -> str:
    def rep(m):
        k = m.group(1)
        v = vars_.get(k, vars_.get(k[:-5], "") if k.endswith("_html") else "")
        if k.endswith("_html"):          # {{x_html}} = biến x, cho phép xuống dòng bằng \n
            return "<br>".join(html.escape(str(x)) for x in str(v).split("\n"))
        return html.escape(str(v))
    return re.sub(r"\{\{(\w+)\}\}", rep, tpl)


def theme_from(style: dict, brand: dict) -> dict:
    g = style.get("graphics", {})
    return {
        "accent": brand.get("mau_chinh") or g.get("accent", "#C8A27A"),
        "ink": brand.get("mau_chu") or g.get("ink", "#FFFFFF"),
        "dark": brand.get("mau_nen") or g.get("dark", "#1E1A17"),
        "font_title": brand.get("font_tieu_de") or g.get("font_title", "Segoe UI"),
        "font_body": brand.get("font_chu") or g.get("font_body", "Segoe UI"),
        "radius": g.get("radius", 2.2),
        "motion": g.get("motion", "nang-dong"),
    }


def build(items: list[dict], W: int, H: int, total: float, theme: dict, safe: dict, style_name: str | None,
          out_dir: Path) -> Path:
    """Ghi composition vào out_dir/index.html. items: [{type, start, duration, pos, vars}]"""
    out_dir.mkdir(parents=True, exist_ok=True)
    assets = out_dir / "assets"
    assets.mkdir(exist_ok=True)
    font_css = ""
    fdir = BRAND / "fonts"
    if fdir.exists():
        for f in fdir.iterdir():
            if f.suffix.lower() in (".ttf", ".otf", ".woff2", ".woff"):
                shutil.copy(f, assets / f.name)
                font_css += f'@font-face{{font-family:"{f.stem}";src:url("assets/{f.name}");}}\n'
    logo = resolve(brand_logo()) if brand_logo() else None
    has_logo = bool(logo and logo.exists())
    if has_logo:
        shutil.copy(logo, assets / "logo.png")

    mo = MOTION.get(theme["motion"], MOTION["nang-dong"])
    css_seen, css, markup, js = set(), [], [], []
    for i, it in enumerate(items):
        kind = it["type"]
        b = load_block(kind, style_name)
        bid = f"g{i}"
        v = dict(it.get("vars", {}))
        v.setdefault("logo_display", "block" if has_logo else "none")
        v["id"] = bid
        top = POS_TOP.get(it.get("pos", "top"), None)
        if it.get("pos", "top") == "top":
            top_css = f"top:{(safe.get('top', 0.08) + 0.02) * 100:.1f}%;"
        elif it.get("pos") == "bottom":
            top_css = f"bottom:{(safe.get('bottom', 0.15) + 0.06) * 100:.1f}%;"
        elif top is not None:
            top_css = f"top:{top * 100:.1f}%;transform:translateY(-50%);"
        else:
            top_css = ""
        s, d = float(it["start"]), float(it["duration"])
        markup.append(f'<div id="{bid}" class="clip blk blk-{kind}" data-start="{s:.3f}" data-duration="{d:.3f}" '
                      f'data-track-index="{i}" style="{top_css}">{_fill(b["markup"], v)}</div>')
        if kind not in css_seen:
            css.append(b["css"])
            css_seen.add(kind)
        js.append(f"(function(tl, el, S, D, M){{\n{b['js']}\n}})(tl, '#{bid}', {s:.3f}, {d:.3f}, M);")

    doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="{GSAP}"></script>
<style>
{font_css}
:root {{ --u:{H / 100:.3f}px; --W:{W}px; --H:{H}px; --accent:{theme['accent']}; --ink:{theme['ink']}; --dark:{theme['dark']};
  --font-title:"{theme['font_title']}", "Segoe UI", Arial, sans-serif; --font-body:"{theme['font_body']}", "Segoe UI", Arial, sans-serif;
  --r:calc(var(--u) * {theme['radius']}); --safe-right:{safe.get('right', 0.05) * 100:.1f}%; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:transparent; }}
#root {{ position:relative; width:100%; height:100%; font-family:var(--font-body); color:var(--ink); }}
.blk {{ position:absolute; left:0; right:0; display:flex; justify-content:center; opacity:0; }}
{chr(10).join(css)}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(markup)}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
const M = {json.dumps(mo)};
{chr(10).join(js)}
tl.set({{}}, {{}}, {total:.3f});
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body></html>"""
    (out_dir / "index.html").write_text(doc, encoding="utf-8")
    (out_dir / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}), encoding="utf-8")
    (out_dir / "meta.json").write_text(json.dumps({"id": "spa-video-gfx", "name": "spa-video graphics"}), encoding="utf-8")
    return out_dir / "index.html"


_BRAND_LOGO: list = []


def set_brand_logo(path: str | None) -> None:
    _BRAND_LOGO[:] = [path]


def brand_logo() -> str | None:
    return _BRAND_LOGO[0] if _BRAND_LOGO else None


def render(comp_dir: Path, out: Path, fps: int = 30) -> Path | None:
    """Render composition -> WebM alpha. Dùng lại kết quả cũ nếu composition không đổi. Trả về None nếu lỗi."""
    h = hashlib.sha1()
    for p in sorted(comp_dir.rglob("*")):
        if p.is_file():
            h.update(p.name.encode()); h.update(p.read_bytes())
    h.update(f"{fps}{HF_VERSION}".encode())
    cached = out.with_name(f"{out.stem}_{h.hexdigest()[:10]}.webm")
    if cached.exists():
        print(f"   Đồ hoạ không đổi, dùng lại {cached.name}")
        return cached
    exe = npx()
    if not exe:
        print("   Không có Node/npx -> bỏ qua đồ hoạ HyperFrames")
        return None
    print("   Render đồ hoạ HyperFrames ...", flush=True)
    r = subprocess.run([exe, "--yes", f"hyperframes@{HF_VERSION}", "render", str(comp_dir), "--format", "webm",
                        "--fps", str(fps), "--output", str(cached)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not cached.exists():
        print("   CẢNH BÁO: render đồ hoạ lỗi, dùng chữ thường thay thế.\n" + (r.stderr or r.stdout)[-1500:])
        return None
    return cached
