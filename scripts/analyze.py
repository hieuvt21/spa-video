"""Phân tích footage: thông số, khung hình mẫu (contact sheet), đổi cảnh, khoảng lặng.

Dùng:
  python analyze.py                 # mọi video trong video-goc
  python analyze.py video-goc/a.mp4 # một hoặc vài file
  python analyze.py --folder video-mau
Kết quả: .work/clips/<ten>/info.json và sheet_XX.jpg (ảnh lưới có mốc thời gian để Claude xem).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

from common import GOC, ROOT, VIDEO_EXT, WORK, clip_work_dir, ffmpeg, find_font, fmt_t, list_media, probe, resolve, run

THUMB_LONG = 320  # cạnh dài của ảnh thu nhỏ
PER_SHEET = 24


def scene_changes(path: Path, thresh: float = 0.3) -> list[float]:
    r = run([ffmpeg(), "-hide_banner", "-i", path, "-an", "-vf",
             f"scale=240:-2,select='gt(scene,{thresh})',showinfo", "-f", "null", "-"])
    return [round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def silences(path: Path) -> list[list[float]]:
    r = run([ffmpeg(), "-hide_banner", "-i", path, "-vn", "-af", "silencedetect=n=-35dB:d=0.6", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        out.append([round(s, 2), round(e, 2) if e else None])
    return out


def grab_frame(path: Path, t: float, dst: Path, portrait: bool) -> None:
    scale = f"scale=-2:{THUMB_LONG}" if portrait else f"scale={THUMB_LONG}:-2"
    run([ffmpeg(), "-y", "-hide_banner", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", scale, "-q:v", "4", dst])


def frame_scores(img: Image.Image) -> dict:
    g = img.convert("L")
    bright = ImageStat.Stat(g).mean[0]
    sharp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).var[0] ** 0.5
    return {"sang": round(bright), "net": round(sharp, 1)}


def make_sheets(frames: list[tuple[float, Path, dict]], out_dir: Path, title: str) -> list[str]:
    font = find_font(["arialbd", "arial", "segoeuib", "segoeui"])
    f_small = ImageFont.truetype(str(font), 16) if font else ImageFont.load_default()
    f_title = ImageFont.truetype(str(font), 20) if font else ImageFont.load_default()
    sheets = []
    for si in range(0, len(frames), PER_SHEET):
        chunk = frames[si:si + PER_SHEET]
        imgs = [Image.open(p) for _, p, _ in chunk]
        tw = max(i.width for i in imgs)
        th = max(i.height for i in imgs)
        cols = 6 if tw < th else 4
        rows = (len(imgs) + cols - 1) // cols
        pad, head, lab = 6, 34, 22
        sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad + head), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        d.text((pad, 6), f"{title}  (ảnh {si + 1}-{si + len(imgs)})", fill=(255, 255, 255), font=f_title)
        for k, (img, (t, _, sc)) in enumerate(zip(imgs, chunk)):
            x = pad + (k % cols) * (tw + pad)
            y = head + pad + (k // cols) * (th + lab + pad)
            label = f"{fmt_t(t)}  S{sc['sang']} N{sc['net']:.0f}"
            d.text((x + 2, y + 2), label, fill=(255, 230, 0), font=f_small)
            sheet.paste(img, (x, y + lab))
        name = out_dir / f"sheet_{si // PER_SHEET + 1:02d}.jpg"
        sheet.save(name, quality=85)
        sheets.append(str(name))
    return sheets


def face_focus(frames: list) -> dict | None:
    """Gợi ý focus_x/focus_y (0..1) từ vị trí khuôn mặt – dùng khi cắt khung ngang -> dọc. Cần opencv (tuỳ chọn)."""
    try:
        import cv2
        det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except Exception:  # thiếu opencv hoặc opencv 5.x (đã bỏ Haar) -> bỏ qua gợi ý
        return None
    xs, ys, hit = [], [], 0
    for t, p, _ in frames:
        img = cv2.imread(str(p))
        if img is None:
            continue
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = det.detectMultiScale(g, 1.1, 5, minSize=(max(20, g.shape[1] // 14),) * 2)
        if len(faces):
            hit += 1
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            xs.append((x + w / 2) / g.shape[1])
            ys.append((y + h / 2) / g.shape[0])
    if not hit:
        return {"so_khung_co_mat": 0}
    xs.sort(); ys.sort()
    return {"so_khung_co_mat": hit, "focus_x": round(xs[len(xs) // 2], 2), "focus_y": round(ys[len(ys) // 2], 2)}


def analyze(path: Path, n_max: int, do_scenes: bool, force: bool = False) -> dict:
    wd = clip_work_dir(path)
    cached = wd / "info.json"
    if cached.exists() and not force:
        return json.loads(cached.read_text(encoding="utf-8"))
    info = probe(path)
    dur = info["duration"]
    portrait = info.get("height", 0) >= info.get("width", 1)
    n = int(min(n_max, max(6, dur // 1.0)))
    step = dur / n
    fdir = wd / "frames"
    fdir.mkdir(exist_ok=True)
    for old in fdir.glob("*.jpg"):
        old.unlink()
    frames = []
    for i in range(n):
        t = min(dur - 0.05, step * (i + 0.5))
        dst = fdir / f"f_{i:03d}.jpg"
        grab_frame(path, t, dst, portrait)
        if dst.exists():
            frames.append((round(t, 2), dst, frame_scores(Image.open(dst))))
    info["frames"] = [{"t": t, "file": str(p), **sc} for t, p, sc in frames]
    info["sheets"] = make_sheets(frames, wd, path.name)
    info["scene_changes"] = scene_changes(path) if do_scenes else None
    info["silences"] = silences(path) if info["has_audio"] else []
    info["mat_nguoi"] = face_focus(frames)
    if info["has_audio"]:
        from denoise import noise_floor
        nf = noise_floor(path)
        info["on_nen_db"] = nf
        info["goi_y_loc_on"] = None if nf is None else ("manh" if nf > -38 else "vua" if nf > -48 else "nhe" if nf > -56 else None)
    info["work_dir"] = str(wd)
    cached.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--folder", default=None, help="mặc định video-goc")
    ap.add_argument("--frames", type=int, default=48, help="số khung hình tối đa mỗi clip")
    ap.add_argument("--no-scenes", action="store_true", help="bỏ dò đổi cảnh (nhanh hơn)")
    ap.add_argument("--force", action="store_true", help="phân tích lại dù đã có kết quả")
    a = ap.parse_args()
    files = [resolve(f) for f in a.files] or list_media(resolve(a.folder) if a.folder else GOC, VIDEO_EXT, recursive=True)
    if not files:
        print("Không có video nào để phân tích.")
        return
    summary = []
    for f in files:
        print(f"== Phân tích {f.relative_to(ROOT) if f.is_relative_to(ROOT) else f} ...", flush=True)
        info = analyze(f, a.frames, not a.no_scenes, a.force)
        sc = info["scene_changes"]
        mat = info.get("mat_nguoi") or {}
        print(f"   {info['duration']:.1f}s  {info.get('width')}x{info.get('height')} ({info.get('orientation')})  "
              f"{info.get('fps')}fps  audio={'có' if info['has_audio'] else 'không'}  "
              f"đổi cảnh={len(sc) if sc is not None else '-'}  khoảng lặng={len(info['silences'])}"
              + (f"  mặt người: {mat['so_khung_co_mat']} khung, focus ({mat.get('focus_x')},{mat.get('focus_y')})"
                 if mat.get("so_khung_co_mat") else "")
              + (f"  ồn nền {info.get('on_nen_db')} dB" + (f" → nên lọc ồn mức '{info['goi_y_loc_on']}'"
                                                         if info.get("goi_y_loc_on") else " (sạch)")
                 if info.get("on_nen_db") is not None else ""))
        for s in info["sheets"]:
            print(f"   ảnh lưới: {s}")
        summary.append({k: info[k] for k in ("file", "duration", "width", "height", "orientation", "fps", "has_audio",
                                              "scene_changes", "silences", "mat_nguoi", "on_nen_db", "goi_y_loc_on",
                                              "sheets", "work_dir") if k in info})
    (WORK / "analysis.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tổng hợp: {WORK / 'analysis.json'}")


if __name__ == "__main__":
    main()
