"""Tổng quan dự án để dựng menu /edit-video: nhóm footage, nhạc, phong cách, brand, video mẫu đã phân tích.

  python overview.py          # in dạng dễ đọc
  python overview.py --json
"""
from __future__ import annotations

import argparse
import json

from common import (AUDIO_EXT, BRAND, GOC, IMAGE_EXT, MAU, NHAC, ROOT, SUA, VIDEO_EXT, all_styles, list_media, load_yaml, probe,
                    read_json)


def footage_groups() -> list[dict]:
    """Nhóm footage: video, ảnh và file thu âm (giọng đọc) trong video-goc hoặc từng thư mục con."""
    exts = VIDEO_EXT | IMAGE_EXT | AUDIO_EXT
    groups = []
    loose = list_media(GOC, exts)
    if loose:
        groups.append({"nhom": "(thư mục gốc video-goc)", "path": "video-goc", "files": loose})
    for d in sorted(p for p in GOC.iterdir() if p.is_dir()) if GOC.exists() else []:
        fs = list_media(d, exts, recursive=True)
        if fs:
            groups.append({"nhom": d.name, "path": f"video-goc/{d.name}", "files": fs})
    out = []
    for g in groups:
        vids = [f for f in g["files"] if f.suffix.lower() in VIDEO_EXT]
        imgs = [f for f in g["files"] if f.suffix.lower() in IMAGE_EXT]
        auds = [f for f in g["files"] if f.suffix.lower() in AUDIO_EXT]
        dur = sum(probe(f)["duration"] for f in vids)
        done = (SUA / g["nhom"]).exists()
        loai = "anh" if imgs and not vids else ("video" if vids and not imgs else "tron")
        out.append({"nhom": g["nhom"], "path": g["path"], "so_file": len(vids), "so_anh": len(imgs), "so_thu_am": len(auds),
                    "loai": loai, "tong_giay": round(dur, 1), "da_xuat": done})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    br = load_yaml(BRAND / "brand.yaml")
    brand_ok = br.get("ten") not in (None, "", "Tên Spa Của Bạn")
    music = [p.name for p in list_media(NHAC, AUDIO_EXT)]
    cache = read_json(MAU / "da-phan-tich.json", {}) or {}
    data = {
        "du_an": str(ROOT),
        "footage": footage_groups(),
        "nhac": music,
        "phong_cach": all_styles(),
        "brand": {"da_dien": brand_ok, "logo": (BRAND / "logo.png").exists(), "ten": br.get("ten")},
        "video_mau_da_phan_tich": len(cache),
    }
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(f"Dự án: {data['du_an']}")
    print("Footage:")
    for g in data["footage"] or [{"nhom": "(trống)", "so_file": 0, "tong_giay": 0, "da_xuat": False, "path": ""}]:
        parts = [f"{g['so_file']} video, {g['tong_giay']}s"] if g["so_file"] else []
        parts += [f"{g['so_anh']} ảnh"] if g.get("so_anh") else []
        parts += [f"{g['so_thu_am']} file thu âm"] if g.get("so_thu_am") else []
        print(f"  - {g['nhom']}: {', '.join(parts) or '0 file'}" + ("  [đã có bản xuất]" if g["da_xuat"] else ""))
    print(f"Nhạc nền ({len(music)}): " + (", ".join(music) if music else "chưa có"))
    print("Phong cách:")
    for s in data["phong_cach"]:
        xh = isinstance(s.get('nguon'), dict) and s['nguon'].get('loai') == 'xu-huong'
        print(f"  - {s['ten']} ({'xu hướng' if xh else s['loai']}): {s['mo_ta']}")
    print(f"Brand: {'đã điền' if brand_ok else 'CHƯA ĐIỀN (gõ /brand-video)'}; logo: {'có' if data['brand']['logo'] else 'chưa có'}")
    print(f"Video mẫu đã phân tích: {data['video_mau_da_phan_tich']}")


if __name__ == "__main__":
    main()
