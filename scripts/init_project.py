"""Tạo (hoặc bổ sung) cấu trúc thư mục dự án video. Không ghi đè file đã có.

  python init_project.py --dir C:\\video-claude
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

FOLDERS = ["video-goc", "video-mau", "video-sua", "nhac-nen", "brand", "brand/fonts", "phong-cach", ".work"]

FILES = {
    "brand/brand.yaml": """# Thông tin thương hiệu – tự áp vào mọi video (logo, màu, màn kết). Sửa cho đúng spa của bạn.
ten: "Tên Spa Của Bạn"
hotline: "Hotline: 0900 000 000"
dia_chi: "Địa chỉ spa"
slogan: ""

mau_chinh: "#C8A27A"      # màu nhấn (nhãn, nút, highlight)
mau_nen: "#1E1A17"        # màu nền màn kết
mau_chu: "#FFFFFF"

font_tieu_de: null        # null = theo phong cách; hoặc tên font đã cài / đặt file vào brand/fonts
font_chu: null

logo: brand/logo.png      # PNG nền trong suốt; không có file thì bỏ qua logo
logo_vi_tri: top-left     # top-left | top-right | bottom-left | bottom-right (TikTok: tránh cạnh phải)
logo_rong: 0.16
logo_do_dam: 0.9
""",
    "brand/thuat-ngu.txt": """# Mỗi dòng một từ/cụm từ hay bị phiên âm sai: tên spa, dịch vụ, sản phẩm, thương hiệu.
chăm sóc da
nặn mụn
peel da
triệt lông
gội đầu dưỡng sinh
serum
toner
kem chống nắng
""",
    "video-mau/links.txt": """# Dán link video mẫu, mỗi dòng một link (TikTok, YouTube, Facebook...).
# Dùng /phong-cach-video để phân tích thành phong cách riêng.
""",
    "nhac-nen/DOC-TOI.txt": """Đặt nhạc bạn có quyền sử dụng vào đây. Đặt tên theo mood để AI chọn đúng:
  nhe-nhang_*.mp3   (thư giãn, piano, lofi)
  soi-dong_*.mp3    (trend, nhanh)
  sang-trong_*.mp3  (cao cấp)
  vui-tuoi_*.mp3    (khuyến mãi)
""",
    "video-goc/DOC-TOI.txt": """Bỏ footage tự quay vào đây. Có thể chia thư mục con cho từng video, ví dụ:
  video-goc/2026-12-peel-da/
  video-goc/review-serum-c/
""",
    ".gitignore": ".work/\nvideo-goc/\nvideo-sua/\n",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    a = ap.parse_args()
    root = Path(a.dir).resolve()
    for f in FOLDERS:
        (root / f).mkdir(parents=True, exist_ok=True)
    made = []
    for rel, content in FILES.items():
        p = root / rel
        if not p.exists():
            p.write_text(content, encoding="utf-8")
            made.append(rel)
    print(f"   [OK] Dự án: {root}" + (f" (tạo mới: {', '.join(made)})" if made else " (đã có sẵn)"))


if __name__ == "__main__":
    main()
