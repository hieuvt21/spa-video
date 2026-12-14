"""Tiện ích dùng chung cho plugin spa-video."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Windows console mặc định không phải UTF-8 -> ép UTF-8 để in tiếng Việt
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

PLUGIN = Path(__file__).resolve().parent.parent      # thư mục plugin (code, phong cách có sẵn, mẫu đồ hoạ)
BUILTIN_STYLES = PLUGIN / "styles"
HF_BLOCKS = PLUGIN / "hyperframes" / "blocks"
HF_VERSION = "0.10.28"                                # ghim phiên bản HyperFrames để render ổn định


def _find_project() -> Path:
    """Thư mục dự án video (chứa video-goc). Ưu tiên biến môi trường SPA_VIDEO_PROJECT, sau đó dò từ thư mục hiện tại."""
    env = os.environ.get("SPA_VIDEO_PROJECT")
    if env and (Path(env) / "video-goc").exists():
        return Path(env).resolve()
    here = Path.cwd().resolve()
    for d in [here, *here.parents]:
        if (d / "video-goc").exists():
            return d
    return here  # init_project.py sẽ tạo cấu trúc tại đây


ROOT = _find_project()
GOC = ROOT / "video-goc"
MAU = ROOT / "video-mau"
SUA = ROOT / "video-sua"
NHAC = ROOT / "nhac-nen"
BRAND = ROOT / "brand"
CUSTOM_STYLES = ROOT / "phong-cach"
WORK = ROOT / ".work"

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".3gp"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff"}
MEDIA_EXT = VIDEO_EXT | IMAGE_EXT


def is_image(path: str | Path) -> bool:
    return Path(path).suffix.lower() in IMAGE_EXT


def open_image(path: Path):
    """Mở ảnh bằng Pillow: tự xoay theo EXIF (ảnh chụp điện thoại), hỗ trợ HEIC của iPhone (cần pillow-heif), trả về RGB."""
    from PIL import Image, ImageOps
    if path.suffix.lower() in (".heic", ".heif"):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            sys.exit("Ảnh HEIC cần thư viện pillow-heif. Chạy lại /cai-dat-video.")
    img = ImageOps.exif_transpose(Image.open(path))
    if img.mode in ("RGBA", "LA", "P"):   # ảnh PNG trong suốt -> nền trắng
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img.convert("RGB")

# Nền tảng đăng -> thông số xuất. safe = vùng bị giao diện app che (tỉ lệ khung hình)
TARGETS = {
    "tiktok":        {"aspect": "9:16", "label": "TikTok / Reels / Shorts", "safe": {"top": 0.10, "bottom": 0.22, "right": 0.14}},
    "facebook-feed": {"aspect": "4:5",  "label": "Facebook bảng tin",      "safe": {"top": 0.05, "bottom": 0.10, "right": 0.05}},
    "vuong":         {"aspect": "1:1",  "label": "Vuông 1:1",              "safe": {"top": 0.05, "bottom": 0.10, "right": 0.05}},
    "ngang":         {"aspect": "16:9", "label": "Ngang 16:9",             "safe": {"top": 0.06, "bottom": 0.12, "right": 0.05}},
}
TARGET_ALIASES = {"reels": "tiktok", "shorts": "tiktok", "9:16": "tiktok", "facebook": "facebook-feed", "4:5": "facebook-feed",
                  "1:1": "vuong", "16:9": "ngang", "youtube": "ngang"}


def target_spec(name: str) -> tuple[str, dict]:
    key = TARGET_ALIASES.get(name, name)
    if key not in TARGETS:
        raise SystemExit(f"Nền tảng không hợp lệ: {name}. Dùng: {', '.join(TARGETS)}")
    return key, TARGETS[key]


def _find_tool(name: str) -> str:
    p = shutil.which(name)
    if p:
        return p
    # winget cài Gyan.FFmpeg nhưng PATH có thể chưa cập nhật trong phiên hiện tại
    for base in (Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
                 Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"):
        if base.exists():
            for cand in base.glob(f"**/{name}.exe"):
                return str(cand)
    sys.exit(f"Không tìm thấy {name}. Chạy /cai-dat-video để cài.")


_TOOLS: dict = {}


def ffmpeg() -> str:
    if "ffmpeg" not in _TOOLS:
        _TOOLS["ffmpeg"] = _find_tool("ffmpeg")
    return _TOOLS["ffmpeg"]


def ffprobe() -> str:
    if "ffprobe" not in _TOOLS:
        _TOOLS["ffprobe"] = _find_tool("ffprobe")
    return _TOOLS["ffprobe"]


def npx() -> str | None:
    return shutil.which("npx.cmd") or shutil.which("npx")


def run(cmd: list, cwd: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.stderr.write("LỆNH LỖI: " + " ".join(cmd) + "\n" + r.stderr[-4000:] + "\n" + r.stdout[-2000:] + "\n")
        raise SystemExit(r.returncode or 1)
    return r


def probe(path: Path) -> dict:
    """Thông tin cơ bản: thời lượng, kích thước hiển thị (đã tính xoay), fps, có audio. Ảnh: thời lượng 0, không audio."""
    if is_image(path):
        w, h = open_image(Path(path)).size
        return {"file": str(path), "duration": 0.0, "has_audio": False, "image": True, "width": w, "height": h,
                "orientation": "doc" if h > w else ("ngang" if w > h else "vuong")}
    r = run([ffprobe(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"].get("duration") or (v or {}).get("duration") or 0)
    out = {"file": str(path), "duration": round(dur, 3), "has_audio": a is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        rot = rot or int((v.get("tags") or {}).get("rotate", 0))
        if abs(rot) % 180 == 90:
            w, h = h, w
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = float(num) / float(den) if float(den) else 0
        out.update(width=w, height=h, rotation=rot, fps=round(fps, 3), codec=v.get("codec_name"),
                   orientation="doc" if h > w else ("ngang" if w > h else "vuong"))
        trc = v.get("color_transfer")
        if trc in HDR_TRC:   # iPhone quay HDR (HLG / Dolby Vision) hoặc PQ -> cần chuyển sang màu thường khi dựng
            out["hdr"] = HDR_TRC[trc]
            out["color"] = {"trc": trc, "prim": v.get("color_primaries") or "bt2020",
                            "matrix": v.get("color_space") or "bt2020nc"}
    return out


HDR_TRC = {"arib-std-b67": "HLG", "smpte2084": "PQ"}


LUT_VER = 1


def hdr_lut(trc: str) -> Path:
    """Bảng màu 3D (64³) chuyển HDR (HLG/PQ, BT.2020) -> SDR BT.709, tạo một lần rồi dùng lại.
    Tính bằng zscale + tonemap mobius ở 100 nit (giữ màu da & tương phản gần bản gốc nhất – đã so với hable/reinhard);
    áp bằng lut3d nhanh ~10 lần so với chạy zscale trên từng khung."""
    import numpy as np
    d = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "spa-video" / "lut"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{trc}_sdr_v{LUT_VER}.cube"
    if out.exists():
        return out
    raw = d / f"_{trc}.raw"
    run([ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "haldclutsrc=level=8", "-frames:v", "1",
         "-vf", f"format=gbrpf32le,setparams=color_primaries=bt2020:color_trc={trc}:colorspace=gbr:range=pc,"
                "zscale=t=linear:npl=100,zscale=p=bt709,tonemap=tonemap=mobius:desat=0,zscale=t=bt709:r=pc,format=rgb48le",
         "-f", "rawvideo", raw])
    a = np.fromfile(raw, dtype="<u2").reshape(-1, 3) / 65535.0
    raw.unlink()
    tmp = out.with_suffix(".tmp")
    tmp.write_text("LUT_3D_SIZE 64\n" + "\n".join(f"{r:.5f} {g:.5f} {b:.5f}" for r, g, b in a) + "\n", encoding="ascii")
    tmp.replace(out)
    return out


def tonemap_vf(info: dict) -> str | None:
    """Bộ lọc chuyển video HDR sang màu thường (SDR) – tránh video bị nhạt, xám khi đăng. Không phụ thuộc thông tin màu
    trong luồng nên đặt được ở bất kỳ đâu (nên đặt sau bước thu nhỏ khung để nhanh)."""
    if not info.get("hdr"):
        return None
    lut = hdr_lut((info.get("color") or {}).get("trc", "arib-std-b67")).as_posix().replace(":", "\\:")
    return (f"scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,"
            f"lut3d=file='{lut}':interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
            "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")


def list_media(folder: Path, exts: set, recursive: bool = False) -> list[Path]:
    if not folder.exists():
        return []
    it = folder.rglob("*") if recursive else folder.iterdir()
    return sorted(p for p in it if p.is_file() and p.suffix.lower() in exts)


def expand_paths(items: list, exts: set) -> list[Path]:
    """Đối số dòng lệnh: file giữ nguyên, thư mục -> mọi file có đuôi trong exts (kể cả thư mục con)."""
    out = []
    for x in items:
        p = resolve(x)
        out += list_media(p, exts, recursive=True) if p.is_dir() else [p]
    return out


def file_key(path: Path) -> str:
    """Mã nhận diện nội dung file (nhanh: kích thước + 1MB đầu + 1MB cuối) để nhớ kết quả phân tích."""
    h = hashlib.sha1()
    size = path.stat().st_size
    h.update(str(size).encode())
    with open(path, "rb") as f:
        h.update(f.read(1 << 20))
        if size > 2 << 20:
            f.seek(-(1 << 20), 2)
            h.update(f.read(1 << 20))
    return h.hexdigest()[:16]


def clip_work_dir(path: Path) -> Path:
    d = WORK / "clips" / f"{path.stem}_{file_key(path)[:6]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_yaml(path: Path) -> dict:
    import yaml
    if not path.exists():
        return {}
    with open(path, encoding="utf-8-sig") as f:
        return yaml.safe_load(f) or {}


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def deep_merge(a: dict, b: dict) -> dict:
    out = dict(a or {})
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def style_path(name: str) -> Path | None:
    for p in (CUSTOM_STYLES / name / "style.yaml", BUILTIN_STYLES / f"{name}.yaml"):
        if p.exists():
            return p
    return None


def load_style(name: str, _depth: int = 0, builtin_only: bool = False) -> dict:
    """Phong cách tự tạo (phong-cach/<ten>/style.yaml) ưu tiên hơn phong cách có sẵn; hỗ trợ 'extends'.
    Bản tự tạo trùng tên có `extends: <chính tên đó>` = chỉnh sửa bản có sẵn (kế thừa từ file trong plugin)."""
    p = BUILTIN_STYLES / f"{name}.yaml" if builtin_only else style_path(name)
    if not p or not p.exists():
        raise SystemExit(f"Không thấy phong cách '{name}'. Xem danh sách: python overview.py")
    st = load_yaml(p)
    base = st.get("extends")
    if base and _depth < 5:
        self_ref = base == name and p.parent.parent == CUSTOM_STYLES
        st = deep_merge(load_style(base, _depth + 1, builtin_only=self_ref), {k: v for k, v in st.items() if k != "extends"})
    st["_path"] = str(p)
    return st


def all_styles() -> list[dict]:
    out = []
    custom = {p.parent.name: p for p in sorted(CUSTOM_STYLES.glob("*/style.yaml"))} if CUSTOM_STYLES.exists() else {}
    for p in sorted(BUILTIN_STYLES.glob("*.yaml")):
        y = load_yaml(p)
        if p.stem in custom:   # bản có sẵn đã được chỉnh trên máy này
            c = load_yaml(custom.pop(p.stem))
            out.append({"ten": p.stem, "loai": "có sẵn, đã chỉnh", "mo_ta": c.get("mo_ta") or y.get("mo_ta", "")})
        else:
            out.append({"ten": p.stem, "loai": "có sẵn", "mo_ta": y.get("mo_ta", "")})
    for name, p in custom.items():
        y = load_yaml(p)
        out.append({"ten": name, "loai": "tự tạo", "mo_ta": y.get("mo_ta", ""), "nguon": y.get("nguon")})
    return out


def resolve(p: str | Path) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def fmt_t(sec: float) -> str:
    m, s = divmod(max(sec, 0), 60)
    return f"{int(m):02d}:{s:05.2f}"


def find_font(names: list[str]) -> Path | None:
    dirs = [BRAND / "fonts", Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"]
    for n in names:
        for d in dirs:
            for cand in (d / n, d / f"{n}.ttf", d / f"{n}.otf"):
                if cand.exists():
                    return cand
    return None
