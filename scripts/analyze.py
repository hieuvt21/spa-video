"""Phân tích footage: thông số, khung hình mẫu (contact sheet), đổi cảnh, khoảng lặng.

Dùng:
  python analyze.py                 # mọi video trong video-goc
  python analyze.py video-goc/a.mp4 # một hoặc vài file
  python analyze.py --folder video-mau
Kết quả: .work/clips/<ten>/info.json và sheet_XX.jpg (ảnh lưới có mốc thời gian để Claude xem).
Ảnh (jpg/png/heic/webp...) trong video-goc cũng được phân tích: kích thước, độ sáng/nét, vị trí khuôn mặt;
mọi ảnh của một lần chạy được ghép chung vào .work/anh_sheet_XX.jpg (đánh số #1, #2... theo thứ tự tên file).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

from common import (GOC, MEDIA_EXT, ROOT, WORK, clip_work_dir, ffmpeg, find_font, fmt_t, is_image, list_media, open_image,
                    probe, resolve, run, tonemap_vf, expand_paths)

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


def grab_frame(path: Path, t: float, dst: Path, portrait: bool, tm: str | None = None) -> None:
    scale = f"scale=-2:{THUMB_LONG}" if portrait else f"scale={THUMB_LONG}:-2"
    vf = f"{scale},{tm}" if tm else scale   # HDR: xem khung hình đúng màu như bản dựng
    run([ffmpeg(), "-y", "-hide_banner", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", vf, "-q:v", "4", dst])


def frame_scores(img: Image.Image) -> dict:
    g = img.convert("L")
    bright = ImageStat.Stat(g).mean[0]
    sharp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).var[0] ** 0.5
    return {"sang": round(bright), "net": round(sharp, 1)}


def make_sheets(frames: list[tuple[float, Path, dict]], out_dir: Path, title: str, labels: list[str] | None = None,
                prefix: str = "sheet") -> list[str]:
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
            label = (labels[si + k] if labels else fmt_t(t)) + f"  S{sc['sang']} N{sc['net']:.0f}"
            d.text((x + 2, y + 2), label, fill=(255, 230, 0), font=f_small)
            sheet.paste(img, (x, y + lab))
        name = out_dir / f"{prefix}_{si // PER_SHEET + 1:02d}.jpg"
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
        import numpy as np
        img = cv2.imdecode(np.fromfile(str(p), dtype=np.uint8), cv2.IMREAD_COLOR)  # imread không đọc được đường dẫn có dấu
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


def analyze_image(path: Path, force: bool = False) -> dict:
    """Ảnh tĩnh: kích thước, độ sáng/nét, vị trí mặt người (để chọn điểm nhấn khi zoom/cắt khung)."""
    wd = clip_work_dir(path)
    cached = wd / "info.json"
    if cached.exists() and not force:
        return json.loads(cached.read_text(encoding="utf-8"))
    img = open_image(path)
    w, h = img.size
    det = img.copy()
    det.thumbnail((900, 900))
    det_p = wd / "detect.jpg"
    det.save(det_p, quality=90)
    th = img.copy()
    th.thumbnail((THUMB_LONG, THUMB_LONG))
    th_p = wd / "thumb.jpg"
    th.save(th_p, quality=85)
    sc = frame_scores(det)
    info = {"file": str(path), "loai": "anh", "image": True, "duration": 0.0, "has_audio": False, "width": w, "height": h,
            "orientation": "doc" if h > w else ("ngang" if w > h else "vuong"), "megapixel": round(w * h / 1e6, 1),
            "nho": max(w, h) < 1080, **sc, "thumb": str(th_p), "mat_nguoi": face_focus([(0, det_p, sc)]),
            "work_dir": str(wd)}
    cached.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def analyze(path: Path, n_max: int, do_scenes: bool, force: bool = False) -> dict:
    if is_image(path):
        return analyze_image(path, force)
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
        grab_frame(path, t, dst, portrait, tonemap_vf(info))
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
    files = expand_paths(a.files, MEDIA_EXT) or list_media(resolve(a.folder) if a.folder else GOC, MEDIA_EXT, recursive=True)
    if not files:
        print("Không có video hay ảnh nào để phân tích.")
        return
    summary, images = [], []
    for f in files:
        rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
        if is_image(f):
            info = analyze(f, a.frames, False, a.force)
            images.append(info)
            mat = info.get("mat_nguoi") or {}
            print(f"== Ảnh #{len(images)} {rel}: {info['width']}x{info['height']} ({info['orientation']})  "
                  f"sáng {info['sang']} nét {info['net']}" + ("  ẢNH NHỎ (<1080px), có thể bị mờ khi phóng" if info["nho"] else "")
                  + (f"  mặt người tại ({mat.get('focus_x')},{mat.get('focus_y')})" if mat.get("so_khung_co_mat") else ""),
                  flush=True)
            summary.append({"so": len(images), **{k: info[k] for k in ("file", "loai", "width", "height", "orientation",
                                                                         "sang", "net", "nho", "mat_nguoi", "work_dir")}})
            continue
        print(f"== Phân tích {rel} ...", flush=True)
        info = analyze(f, a.frames, not a.no_scenes, a.force)
        sc = info["scene_changes"]
        mat = info.get("mat_nguoi") or {}
        print(f"   {info['duration']:.1f}s  {info.get('width')}x{info.get('height')} ({info.get('orientation')})  "
              f"{info.get('fps')}fps  {info.get('codec', '')}"
              + (f" HDR-{info['hdr']} (tự chuyển sang màu thường khi dựng)" if info.get("hdr") else "")
              + f"  audio={'có' if info['has_audio'] else 'không'}  "
              f"đổi cảnh={len(sc) if sc is not None else '-'}  khoảng lặng={len(info['silences'])}"
              + (f"  mặt người: {mat['so_khung_co_mat']} khung, focus ({mat.get('focus_x')},{mat.get('focus_y')})"
                 if mat.get("so_khung_co_mat") else "")
              + (f"  ồn nền {info.get('on_nen_db')} dB" + (f" → nên lọc ồn mức '{info['goi_y_loc_on']}'"
                                                         if info.get("goi_y_loc_on") else " (sạch)")
                 if info.get("on_nen_db") is not None else ""))
        for s in info["sheets"]:
            print(f"   ảnh lưới: {s}")
        summary.append({k: info[k] for k in ("file", "duration", "width", "height", "orientation", "fps", "codec", "hdr", "has_audio",
                                              "scene_changes", "silences", "mat_nguoi", "on_nen_db", "goi_y_loc_on",
                                              "sheets", "work_dir") if k in info})
    if images:
        for old in WORK.glob("anh_sheet_*.jpg"):
            old.unlink()
        sheets = make_sheets([(0, Path(i["thumb"]), {"sang": i["sang"], "net": i["net"]}) for i in images], WORK,
                             f"{len(images)} ảnh", [f"#{k + 1} {Path(i['file']).name[:18]}" for k, i in enumerate(images)],
                             prefix="anh_sheet")
        for s_ in sheets:
            print(f"   ảnh lưới (mọi ảnh): {s_}")
    (WORK / "analysis.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tổng hợp: {WORK / 'analysis.json'}")


if __name__ == "__main__":
    main()
