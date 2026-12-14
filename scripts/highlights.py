"""Chấm điểm từng giây của footage và tìm các ĐOẠN NỔI BẬT để cắt ghép.

  python highlights.py video-goc/peel-da          # cả nhóm (thư mục) – xếp hạng chung
  python highlights.py video-goc/a.mp4 --top 8
  python highlights.py --force                    # đo lại từ đầu

Mỗi giây được chấm 0–100 từ: độ nét, độ ổn định (rung tay), độ sáng, chuyển động (có thao tác hay đứng yên),
có khuôn mặt, có lời nói (từ transcript nếu đã phiên âm, nếu chưa thì theo khoảng lặng).
Ghép các giây điểm cao liền nhau thành đoạn (cắt theo điểm đổi cảnh, bám mép từ nói để không cắt giữa chữ).

Kết quả:
  .work/clips/<clip>/highlights.json   số liệu từng giây + các đoạn của clip
  .work/highlights.json                xếp hạng chung + "đoạn nên tránh"
  .work/highlights.jpg                 ảnh lưới: mỗi đoạn một ảnh, ghi hạng, thời gian, điểm, nhãn
Chạy sau analyze.py (dùng điểm đổi cảnh) và nên sau transcribe.py (biết chính xác chỗ có lời).
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import (GOC, ROOT, VIDEO_EXT, WORK, clip_work_dir, ffmpeg, find_font, fmt_t, list_media, probe, resolve, run,
                    tonemap_vf)

SAMPLE_FPS = 4
SMALL = 240          # cạnh ngắn của ảnh dùng để đo
METRIC_VER = 2       # 2: video HDR được chuyển màu trước khi đo


# ---------- đo số liệu thô ----------
def _decode_gray(path: Path, w: int, h: int, tm: str | None = None) -> np.ndarray:
    vf = f"fps={SAMPLE_FPS},scale={w}:{h}," + (f"{tm}," if tm else "") + "format=gray"
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", str(path), "-an",
                        "-vf", vf, "-f", "rawvideo", "-"],
                       capture_output=True)
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    n = buf.size // (w * h)
    return buf[: n * w * h].reshape(n, h, w)


def _laplacian_var(f: np.ndarray) -> float:
    x = f.astype(np.float32)
    lap = -4 * x[1:-1, 1:-1] + x[:-2, 1:-1] + x[2:, 1:-1] + x[1:-1, :-2] + x[1:-1, 2:]
    return float(lap.var())


def _speech_mask(wd: Path, info: dict, n_sec: int) -> tuple[np.ndarray, str]:
    """Tỉ lệ có lời nói của từng giây. Ưu tiên transcript (từng từ), không có thì suy từ khoảng lặng."""
    m = np.zeros(n_sec, dtype=np.float32)
    tj = wd / "transcript.json"
    if tj.exists():
        tr = json.loads(tj.read_text(encoding="utf-8-sig"))
        for seg in tr.get("segments", []):
            for w in seg.get("words") or [{"s": seg["start"], "e": seg["end"]}]:
                s, e = float(w["s"]), float(w["e"])
                for k in range(int(s), min(n_sec, int(np.ceil(e)))):
                    m[k] += max(0.0, min(e, k + 1) - max(s, k))
        return np.clip(m, 0, 1), "transcript"
    if not info.get("has_audio"):
        return m, "khong-co-tieng"
    m[:] = 1.0
    for s, e in info.get("silences") or []:
        e = e if e is not None else n_sec
        for k in range(int(s), min(n_sec, int(np.ceil(e)))):
            m[k] -= max(0.0, min(e, k + 1) - max(s, k))
    return np.clip(m, 0, 1), "khoang-lang"


def measure(path: Path, force: bool = False) -> dict:
    """Số liệu thô theo từng giây (có cache)."""
    wd = clip_work_dir(path)
    cache = wd / "metrics.json"
    if cache.exists() and not force:
        d = json.loads(cache.read_text(encoding="utf-8"))
        if d.get("ver") == METRIC_VER:
            return d
    info = probe(path)
    W, H = info.get("width", 16), info.get("height", 9)
    if W >= H:
        h, w = SMALL, int(round(SMALL * W / H / 2)) * 2
    else:
        w, h = SMALL, int(round(SMALL * H / W / 2)) * 2
    frames = _decode_gray(path, w, h, tonemap_vf(info))
    try:
        import cv2
        det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except Exception:
        cv2, det = None, None
    sharp, bright, motion, shift, face = [], [], [], [], []
    prev = None
    for i, f in enumerate(frames):
        sharp.append(_laplacian_var(f))
        bright.append(float(f.mean()))
        if prev is None:
            motion.append(0.0); shift.append((0.0, 0.0))
        else:
            motion.append(float(np.abs(f.astype(np.int16) - prev.astype(np.int16)).mean()))
            if cv2 is not None:
                (dx, dy), _ = cv2.phaseCorrelate(prev.astype(np.float32), f.astype(np.float32))
                shift.append((dx / w * 100, dy / h * 100))   # % khung hình
            else:
                shift.append((0.0, 0.0))
        face.append(bool(det is not None and i % SAMPLE_FPS == 0 and
                         len(det.detectMultiScale(f, 1.1, 5, minSize=(max(18, w // 12),) * 2))))
        prev = f
    n_sec = max(1, int(np.ceil(len(frames) / SAMPLE_FPS)))
    per = []
    for k in range(n_sec):
        sl = slice(k * SAMPLE_FPS, (k + 1) * SAMPLE_FPS)
        sh = np.array(shift[sl]) if shift[sl] else np.zeros((1, 2))
        per.append({
            "t": k,
            "net": round(float(np.median(sharp[sl])), 1),
            "sang": round(float(np.mean(bright[sl])), 1),
            "dong": round(float(np.mean(motion[sl])), 2),
            # rung = giật qua lại giữa các khung; lia máy đều tay thì dịch chuyển đều -> rung thấp
            "rung": round(float(np.abs(np.diff(sh, axis=0)).sum(axis=1).mean()) if len(sh) > 1 else 0.0, 2),
            "lia": round(float(np.abs(sh).sum(axis=1).mean()), 2),
            "mat": any(face[sl]),
        })
    d = {"ver": METRIC_VER, "file": str(path), "duration": info["duration"], "has_audio": info["has_audio"],
         "fps_mau": SAMPLE_FPS, "giay": per}
    cache.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


# ---------- chấm điểm ----------
def score_clip(path: Path, force: bool = False) -> dict:
    m = measure(path, force)
    wd = clip_work_dir(path)
    info_p = wd / "info.json"
    info = json.loads(info_p.read_text(encoding="utf-8")) if info_p.exists() else probe(path)
    per = m["giay"]
    n = len(per)
    net = np.array([p["net"] for p in per])
    med_net = float(np.median(net)) or 1.0
    speech, speech_src = _speech_mask(wd, {**info, "has_audio": m["has_audio"]}, n)
    rank_net = net.argsort().argsort() / max(1, n - 1) if n > 1 else np.ones(1)
    out = []
    for k, p in enumerate(per):
        tags, bad = [], []
        s_net = 0.6 * rank_net[k] + 0.4 * min(1.0, p["net"] / (med_net * 1.2))
        if p["net"] < 0.4 * med_net or p["net"] < 15:
            bad.append("mờ")
        elif s_net > 0.7:
            tags.append("nét")
        s_on = max(0.0, 1 - p["rung"] / 1.5)
        if p["rung"] > 1.5 and p["sang"] >= 45:   # cảnh quá tối: đo rung không tin cậy
            bad.append("rung")
        elif p["rung"] < 0.5:
            tags.append("ổn định")
        b = p["sang"]
        s_sang = 1.0 if 55 <= b <= 215 else max(0.0, 1 - (55 - b) / 40 if b < 55 else 1 - (b - 215) / 30)
        if b < 45:
            bad.append("tối")
        elif b > 225:
            bad.append("cháy sáng")
        d = p["dong"]
        s_dong = 0.4 if d < 0.6 else 1.0 if d <= 14 else max(0.2, 1 - (d - 14) / 20)
        if d < 0.6:
            tags.append("tĩnh")
        elif d <= 14:
            tags.append("có thao tác")
        if p["lia"] > 3 and p["rung"] <= 1.5:
            tags.append("lia máy")
        if p["mat"]:
            tags.append("có mặt")
        if speech[k] > 0.3:
            tags.append("có lời")
        sc = 100 * (0.30 * s_net + 0.25 * s_on + 0.10 * s_sang + 0.12 * s_dong + 0.08 * p["mat"] + 0.15 * speech[k])
        if bad:
            sc *= 0.55
        out.append({"t": k, "diem": round(float(sc)), "nhan": tags, "loi": bad, "loi_noi": round(float(speech[k]), 2)})
    segs = find_segments(out, info.get("scene_changes") or [], m["duration"], wd)
    res = {"file": str(path), "duration": m["duration"], "nguon_loi_noi": speech_src, "giay": out, "doan": segs,
           "doan_tranh": bad_runs(out, m["duration"])}
    (wd / "highlights.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def _words(wd: Path) -> list[tuple[float, float, str]]:
    tj = wd / "transcript.json"
    if not tj.exists():
        return []
    tr = json.loads(tj.read_text(encoding="utf-8-sig"))
    return [(float(w["s"]), float(w["e"]), w["w"]) for s in tr.get("segments", []) for w in s.get("words") or []]


def find_segments(per: list, cuts: list, dur: float, wd: Path, min_len=1.0, max_len=8.0) -> list:
    sc = np.array([p["diem"] for p in per], dtype=float)
    if not len(sc):
        return []
    smooth = np.convolve(np.pad(sc, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    thr = max(55.0, min(65.0, float(np.percentile(smooth, 55))))   # clip toàn cảnh tốt thì giữ gần hết
    good = smooth >= thr
    runs, k = [], 0
    while k < len(good):
        if good[k]:
            j = k
            while j + 1 < len(good) and (good[j + 1] or (j + 2 < len(good) and good[j + 2])):
                j += 1
            runs.append([float(k), float(min(dur, j + 1))])
            k = j + 1
        else:
            k += 1
    # cắt theo điểm đổi cảnh, rồi chia đoạn quá dài
    words = _words(wd)

    def inside(t):
        return next(((ws, we) for ws, we, _ in words if ws < t < we), None)

    pieces = []
    for s, e in runs:
        # mép ngoài: nới ra để không cắt giữa từ
        if (w := inside(s)):
            s = w[0]
        if (w := inside(e)):
            e = w[1]
        pts = [s] + [c for c in cuts if s + 0.4 < c < e - 0.4] + [e]
        for a, b in zip(pts, pts[1:]):
            k = int(np.ceil((b - a) / max_len))          # đoạn dài -> chia đều thành các đoạn <= max_len
            step = (b - a) / k
            inner = [a + i * step for i in range(1, k)]
            # điểm chia bên trong: dời vào khoảng nghỉ gần nhất giữa hai từ
            inner = [min(w, key=lambda x: abs(x - t)) if (w := inside(t)) else t for t in inner]
            bounds = [a] + inner + [b]
            pieces += [[x, y] for x, y in zip(bounds, bounds[1:])]
    segs = []
    for a, b in pieces:
        a, b = round(max(0.0, a), 2), round(min(dur, b), 2)
        if b - a < min_len:
            continue
        sec = per[int(a):max(int(a) + 1, int(np.ceil(b)))]
        tags = {}
        for p in sec:
            for t in p["nhan"]:
                tags[t] = tags.get(t, 0) + 1
        text = " ".join(w for ws, we, w in words if ws >= a - 0.05 and we <= b + 0.05).strip()
        segs.append({"in": a, "out": b, "diem": round(float(np.mean([p["diem"] for p in sec]))),
                     "nhan": [t for t, c in sorted(tags.items(), key=lambda x: -x[1]) if c >= len(sec) / 2],
                     "loi_noi": text or None})
    segs.sort(key=lambda s: -s["diem"])
    return segs


def bad_runs(per: list, dur: float) -> list:
    out, cur = [], None
    for p in per:
        if p["loi"]:
            if cur and cur["out"] == p["t"] and cur["loi"] & set(p["loi"]):
                cur["out"] = min(dur, p["t"] + 1); cur["loi"] |= set(p["loi"])
            else:
                cur = {"in": p["t"], "out": min(dur, p["t"] + 1), "loi": set(p["loi"])}
                out.append(cur)
    return [{**r, "loi": sorted(r["loi"])} for r in out]


# ---------- ảnh lưới ----------
def make_sheet(items: list, dst: Path) -> None:
    font = find_font(["arialbd", "arial", "segoeuib", "segoeui"])
    f1 = ImageFont.truetype(str(font), 17) if font else ImageFont.load_default()
    f2 = ImageFont.truetype(str(font), 14) if font else ImageFont.load_default()
    tmp = WORK / "_hl"
    tmp.mkdir(parents=True, exist_ok=True)
    thumbs = []
    for i, it in enumerate(items):
        p = tmp / f"{i:02d}.jpg"
        t = (it["in"] + it["out"]) / 2
        tm = tonemap_vf(probe(Path(it["file"])))
        run([ffmpeg(), "-y", "-hide_banner", "-ss", f"{t:.2f}", "-i", it["file"], "-frames:v", "1",
             "-vf", "scale=300:300:force_original_aspect_ratio=decrease:force_divisible_by=2" + (f",{tm}" if tm else ""), "-q:v", "4", p])
        if p.exists():
            thumbs.append((it, Image.open(p).convert("RGB")))
    if not thumbs:
        return
    tw = th = 300           # mỗi ô 300x300, ảnh dọc/ngang đều vừa
    cols = 6
    rows = (len(thumbs) + cols - 1) // cols
    pad, lab, head = 6, 44, 34
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, head + rows * (th + lab + pad) + pad), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 7), "Đoạn nổi bật (xếp theo điểm)", fill=(255, 255, 255), font=f1)
    for k, (it, im) in enumerate(thumbs):
        x = pad + (k % cols) * (tw + pad)
        y = head + pad + (k // cols) * (th + lab + pad)
        d.text((x + 2, y + 1), f"#{it['hang']} {Path(it['file']).stem[:14]} {fmt_t(it['in'])}-{fmt_t(it['out'])}",
               fill=(255, 230, 0), font=f2)
        d.text((x + 2, y + 21), f"{it['diem']}đ · {', '.join(it['nhan'][:3])}", fill=(200, 200, 200), font=f2)
        sheet.paste(im, (x + (tw - im.width) // 2, y + lab + (th - im.height) // 2))
    sheet.save(dst, quality=85)
    for p in tmp.glob("*.jpg"):
        p.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", help="file hoặc thư mục (mặc định video-goc)")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    files = []
    for p in [resolve(x) for x in a.paths] or [GOC]:
        files += list_media(p, VIDEO_EXT, recursive=True) if p.is_dir() else ([p] if p.suffix.lower() in VIDEO_EXT else [])
    if not files:
        print("Không có video (ảnh tĩnh không cần chấm điểm đoạn – xem analyze.py)."); return
    allseg, avoid = [], []
    for f in files:
        print(f"== Chấm điểm {f.relative_to(ROOT) if f.is_relative_to(ROOT) else f} ...", flush=True)
        r = score_clip(f, a.force)
        rel = str(f.relative_to(ROOT)).replace("\\", "/") if f.is_relative_to(ROOT) else str(f)
        allseg += [{"file": str(f), "src": rel, **s} for s in r["doan"]]
        avoid += [{"src": rel, **b} for b in r["doan_tranh"]]
        if r["nguon_loi_noi"] == "khoang-lang":
            print("   (chưa phiên âm – chỗ có lời ước lượng theo khoảng lặng; chạy transcribe.py để chính xác hơn)")
    allseg.sort(key=lambda s: -s["diem"])
    top = allseg[: a.top]
    for i, s in enumerate(top, 1):
        s["hang"] = i
    print(f"\nĐOẠN NỔI BẬT (top {len(top)}/{len(allseg)}):")
    print(" #  điểm  file                      in → out        nhãn / lời nói")
    for s in top:
        txt = f'  "{s["loi_noi"][:60]}"' if s.get("loi_noi") else ""
        print(f"{s['hang']:>2}  {s['diem']:>4}  {s['src'][-24:]:<24}  {fmt_t(s['in'])} → {fmt_t(s['out'])}  "
              f"{', '.join(s['nhan'])}{txt}")
    if avoid:
        print("\nNÊN TRÁNH:")
        for b in avoid[:20]:
            print(f"   {b['src'][-24:]:<24}  {fmt_t(b['in'])} → {fmt_t(b['out'])}  {', '.join(b['loi'])}")
    sheet = WORK / "highlights.jpg"
    make_sheet(top, sheet)
    (WORK / "highlights.json").write_text(json.dumps({"doan": allseg, "nen_tranh": avoid}, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    print(f"\nẢnh lưới đoạn nổi bật: {sheet}\nChi tiết: {WORK / 'highlights.json'}")


if __name__ == "__main__":
    main()
