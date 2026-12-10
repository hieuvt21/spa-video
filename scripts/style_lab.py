"""Phòng thí nghiệm phong cách: phân tích video mẫu (có bộ nhớ) và chạy thử phong cách tự tạo.

  python style_lab.py list                         # video mẫu + trạng thái phân tích + phong cách tự tạo
  python style_lab.py download <url>               # tải video mẫu về video-mau (yt-dlp), nhớ link
  python style_lab.py analyze <file|url> [--force] [--no-transcribe] [--model small]
  python style_lab.py link <ma> <ten-phong-cach>   # ghi nhận phong cách được tạo từ video mẫu <ma>
  python style_lab.py demo <ten-phong-cach>        # render nháp 1 video thử bằng clip giả lập
Bộ nhớ: video-mau/da-phan-tich.json (theo mã nội dung file + link). Kết quả lâu dài: phong-cach/_phan-tich/<ma>/.
Video mẫu chỉ dùng để học phong cách (nhịp, bố cục, màu, kiểu chữ), không đưa nội dung của người khác vào video.
"""
from __future__ import annotations

import argparse
import shutil
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageStat

from analyze import analyze
from common import (CUSTOM_STYLES, MAU, PLUGIN, VIDEO_EXT, WORK, all_styles, clip_work_dir, file_key, list_media, read_json,
                    resolve, write_json)

CACHE = MAU / "da-phan-tich.json"
STORE = CUSTOM_STYLES / "_phan-tich"


def load_cache() -> dict:
    return read_json(CACHE, {}) or {}


def save_cache(c: dict) -> None:
    write_json(CACHE, c)


def find_by_url(c: dict, url: str) -> str | None:
    return next((k for k, v in c.items() if v.get("url") == url), None)


def download(url: str) -> Path:
    c = load_cache()
    k = find_by_url(c, url)
    if k and resolve(c[k]["file"]).exists():
        print(f"Link đã tải trước đó: {c[k]['file']}")
        return resolve(c[k]["file"])
    MAU.mkdir(exist_ok=True)
    print(f"Tải {url} ...", flush=True)
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "mp4/bv*+ba/b", "--merge-output-format", "mp4", "--no-playlist",
                        "--restrict-filenames", "-o", str(MAU / "%(extractor)s_%(id)s.%(ext)s"), "--print", "after_move:filepath",
                        url], capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if r.returncode != 0 or not lines:
        raise SystemExit("Không tải được video (link riêng tư, cần đăng nhập hoặc nền tảng chặn). Hãy tải thủ công vào video-mau.\n"
                         + r.stderr[-800:])
    p = Path(lines[-1].strip())
    links = MAU / "links.txt"
    old = links.read_text(encoding="utf-8") if links.exists() else ""
    if url not in old:
        links.write_text(old.rstrip("\n") + f"\n{url}\n", encoding="utf-8")
    _remember_url(p, url)
    print(f"Đã lưu: {p}")
    return p


def _remember_url(p: Path, url: str) -> None:
    c = load_cache()
    k = file_key(p)
    c.setdefault(k, {"file": str(p.relative_to(MAU.parent)).replace("\\", "/")})["url"] = url
    save_cache(c)


def color_stats(frames: list[dict]) -> dict:
    sats, lums, warm, contr = [], [], [], []
    for f in frames:
        img = Image.open(f["file"]).convert("RGB").resize((96, 170))
        st = ImageStat.Stat(img)
        r, g, b = st.mean
        lums.append(0.299 * r + 0.587 * g + 0.114 * b)
        warm.append(r - b)
        contr.append(ImageStat.Stat(img.convert("L")).stddev[0])
        arr = np.asarray(img, dtype=np.float32) / 255
        mx, mn = arr.max(axis=2), arr.min(axis=2)
        sats.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0))))
    m = lambda xs: round(statistics.mean(xs), 3) if xs else None
    return {"do_sang_tb": m(lums), "do_bao_hoa_tb": m(sats), "do_am_R_tru_B": m(warm), "tuong_phan_tb": m(contr)}


def grade_hint(cs: dict) -> dict:
    """Gợi ý thông số chỉnh màu (thô) để footage gần với màu video mẫu. Claude cân nhắc thêm khi viết style."""
    clamp = lambda x, a, b: round(max(a, min(b, x)), 3)
    return {
        "saturation": clamp((cs["do_bao_hoa_tb"] or 0.3) / 0.30, 0.85, 1.3),
        "brightness": clamp(((cs["do_sang_tb"] or 120) - 120) / 255 * 0.25, -0.05, 0.06),
        "contrast": clamp((cs["tuong_phan_tb"] or 55) / 55, 0.9, 1.15),
        "warmth": clamp((cs["do_am_R_tru_B"] or 0) / 255 * 0.4, -0.04, 0.07),
    }


def do_analyze(target: str, force: bool, transcribe: bool, model: str) -> None:
    p = download(target) if target.startswith("http") else resolve(target)
    if not p.exists():
        cand = [f for f in list_media(MAU, VIDEO_EXT, True) if f.name == target or f.stem == target]
        if not cand:
            raise SystemExit(f"Không thấy video mẫu: {target}")
        p = cand[0]
    k = file_key(p)
    c = load_cache()
    d = STORE / k
    if not force and k in c and (d / "profile.json").exists():
        print(f"ĐÃ PHÂN TÍCH TRƯỚC ĐÓ ({c[k].get('ngay')}) – dùng lại, không phân tích lại.")
        print(f"Hồ sơ: {d / 'profile.json'}")
        for s in sorted(d.glob("sheet_*.jpg")):
            print(f"ảnh lưới: {s}")
        if (d / "transcript.txt").exists():
            print(f"lời thoại: {d / 'transcript.txt'}")
        if c[k].get("phong_cach"):
            print(f"Phong cách đã tạo từ video này: {', '.join(c[k]['phong_cach'])}")
        return
    print(f"== Phân tích {p.name} (mã {k}) ...", flush=True)
    info = analyze(p, 36, True, force=True)
    cuts = [0.0] + (info["scene_changes"] or []) + [info["duration"]]
    shots = sorted(round(b - a, 2) for a, b in zip(cuts, cuts[1:]) if b - a > 0.1)
    q = lambda frac: shots[min(len(shots) - 1, int(len(shots) * frac))] if shots else None
    silent = sum((e or info["duration"]) - s for s, e in info["silences"])
    cs = color_stats(info["frames"])
    prof = {
        "ma": k, "file": str(p), "url": c.get(k, {}).get("url"), "thoi_luong": info["duration"],
        "kich_thuoc": [info.get("width"), info.get("height")], "huong": info.get("orientation"), "fps": info.get("fps"),
        "co_am_thanh": info["has_audio"],
        "nhip": {"so_canh": len(shots), "canh_tb": round(statistics.mean(shots), 2) if shots else None,
                 "canh_trung_vi": q(0.5), "khoang_25_75": [q(0.25), q(0.75)],
                 "cat_moi_10s": round(len(shots) / info["duration"] * 10, 1) if info["duration"] else None,
                 "diem_cat": info["scene_changes"]},
        "ti_le_co_tieng": round(1 - silent / info["duration"], 2) if info["has_audio"] and info["duration"] else 0,
        "mau": cs, "goi_y_grade": grade_hint(cs),
        "mat_nguoi": info.get("mat_nguoi"),
    }
    d.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(info["sheets"], 1):
        shutil.copy(s, d / f"sheet_{i:02d}.jpg")
    if transcribe and info["has_audio"]:
        r = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "transcribe.py"), str(p), "--model", model],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        wd = clip_work_dir(p)
        if (wd / "transcript.txt").exists():
            shutil.copy(wd / "transcript.txt", d / "transcript.txt")
            shutil.copy(wd / "transcript.json", d / "transcript.json")
        elif r.returncode:
            print("   (không phiên âm được, bỏ qua)")
    write_json(d / "profile.json", prof)
    c = load_cache()
    e = c.setdefault(k, {})
    e.update({"file": str(p.relative_to(MAU.parent)).replace("\\", "/") if p.is_relative_to(MAU.parent) else str(p),
              "ngay": datetime.now().strftime("%Y-%m-%d %H:%M"), "thu_muc": str(d.relative_to(MAU.parent)).replace("\\", "/"),
              "tom_tat": f"{prof['thoi_luong']:.0f}s, {prof['nhip']['so_canh']} cảnh, TB {prof['nhip']['canh_tb']}s/cảnh, "
                         f"có tiếng {int(prof['ti_le_co_tieng'] * 100)}%"})
    e.setdefault("phong_cach", [])
    save_cache(c)
    n = prof["nhip"]
    print(f"   {prof['thoi_luong']:.1f}s {prof['kich_thuoc'][0]}x{prof['kich_thuoc'][1]} | {n['so_canh']} cảnh, TB {n['canh_tb']}s, "
          f"{n['cat_moi_10s']} lần cắt/10s | có tiếng {int(prof['ti_le_co_tieng'] * 100)}%")
    print(f"   Màu: sáng {cs['do_sang_tb']}, bão hoà {cs['do_bao_hoa_tb']}, ấm {cs['do_am_R_tru_B']} → gợi ý grade {prof['goi_y_grade']}")
    print(f"Hồ sơ: {d / 'profile.json'}")
    for s in sorted(d.glob("sheet_*.jpg")):
        print(f"ảnh lưới: {s}")
    if (d / "transcript.txt").exists():
        print(f"lời thoại: {d / 'transcript.txt'}")


def do_list() -> None:
    c = load_cache()
    files = list_media(MAU, VIDEO_EXT, True)
    print("Video mẫu trong video-mau:")
    for f in files:
        k = file_key(f)
        e = c.get(k)
        st = f"đã phân tích {e['ngay']} – {e.get('tom_tat', '')}" if e and e.get("ngay") else "chưa phân tích"
        made = f" → phong cách: {', '.join(e['phong_cach'])}" if e and e.get("phong_cach") else ""
        print(f"  - {f.name} [{k}] {st}{made}")
    if not files:
        print("  (trống)")
    links = MAU / "links.txt"
    urls = [u.strip() for u in links.read_text(encoding="utf-8").splitlines()
            if u.strip().startswith("http")] if links.exists() else []
    todo = [u for u in urls if not find_by_url(c, u)]
    if todo:
        print("Link chưa tải (links.txt):")
        for u in todo:
            print(f"  - {u}")
    styles = all_styles()
    print("Phong cách có sẵn (đi kèm plugin):")
    for s in styles:
        if s["loai"].startswith("có sẵn"):
            print(f"  - {s['ten']}{' [đã chỉnh trên máy này]' if s['loai'] != 'có sẵn' else ''}: {s['mo_ta']}")
    print("Phong cách tự tạo / thêm từ xu hướng (phong-cach/):")
    mine = [s for s in styles if s["loai"] == "tự tạo"]
    for s in mine:
        src = s.get("nguon") or {}
        tag = " [xu hướng]" if isinstance(src, dict) and src.get("loai") == "xu-huong" else ""
        print(f"  - {s['ten']}{tag}: {s['mo_ta']}")
    if not mine:
        print("  (chưa có – tạo bằng /phong-cach-video hoặc /xu-huong-video)")


def do_link(key: str, style: str) -> None:
    c = load_cache()
    if key not in c:
        raise SystemExit(f"Không có mã {key} trong bộ nhớ")
    if style not in c[key].setdefault("phong_cach", []):
        c[key]["phong_cach"].append(style)
    save_cache(c)
    print(f"Đã ghi nhận: {style} ← {c[key]['file']}")


def do_demo(style: str) -> None:
    from selftest import make_clips, rel
    a, b, c, music = make_clips()
    edit = {
        "name": f"demo-{style}", "style": style, "targets": ["tiktok"],
        "clips": [{"src": rel(a), "in": 0, "out": 3}, {"src": rel(b), "in": 0, "out": 2, "audio": False},
                  {"src": rel(a), "in": 3, "out": 6}],
        "graphics": [{"type": "title", "start": 0, "duration": 2.5, "pos": "top", "vars": {"text": "Phong cách\n" + style}},
                     {"type": "tag", "start": 3.2, "duration": 1.8, "pos": "upper", "vars": {"text": "Nhãn mẫu"}},
                     {"type": "cta", "start": 5.2, "duration": 1.8, "pos": "center", "vars": {"text": "ĐẶT LỊCH", "sub": "Hotline"}}],
        "music": {"file": rel(music), "volume": 0.2}, "end_card": {"duration": 2},
    }
    ep = WORK / "projects" / f"demo-{style}" / "edit.json"
    write_json(ep, edit)
    subprocess.run([sys.executable, str(PLUGIN / "scripts" / "render.py"), str(ep), "--preview"], check=True)
    subprocess.run([sys.executable, str(PLUGIN / "scripts" / "qa.py"), "--frames", "6"], check=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("download"); s.add_argument("url")
    s = sub.add_parser("analyze"); s.add_argument("target"); s.add_argument("--force", action="store_true")
    s.add_argument("--no-transcribe", action="store_true"); s.add_argument("--model", default="small")
    s = sub.add_parser("link"); s.add_argument("key"); s.add_argument("style")
    s = sub.add_parser("demo"); s.add_argument("style")
    a = ap.parse_args()
    if a.cmd == "list":
        do_list()
    elif a.cmd == "download":
        download(a.url)
    elif a.cmd == "analyze":
        do_analyze(a.target, a.force, not a.no_transcribe, a.model)
    elif a.cmd == "link":
        do_link(a.key, a.style)
    elif a.cmd == "demo":
        do_demo(a.style)


if __name__ == "__main__":
    main()
