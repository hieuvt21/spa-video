---
name: brand-video
description: Xem và sửa thương hiệu (brand) dùng trong mọi video của plugin spa-video – tên spa, hotline, địa chỉ, slogan, màu, font, logo (kể cả xoá nền logo, lấy màu từ logo), từ điển thuật ngữ cho phụ đề; xem thử và khôi phục bản cũ. Dùng khi người dùng gõ /brand-video hoặc muốn đổi logo, màu, hotline, tên spa, font.
argument-hint: "[xem | logo <file> | mau | font <file> | thuat-ngu <từ...> | xem-thu | khoi-phuc | hoặc mô tả thay đổi]"
---

# /brand-video – thương hiệu của spa

Trả lời bằng tiếng Việt. `P` = thư mục plugin (hai cấp trên thư mục skill này). Chạy trong thư mục dự án:
`python "<P>/scripts/brand.py" <lệnh>`. Đây là lệnh **duy nhất** được sửa thư mục `brand/`; mọi thay đổi brand.yaml/logo
đều được script lưu bản cũ vào `brand/_cu/` trước.

Brand tự áp vào **mọi video xuất sau này**: logo góc khung, màu nhấn của đồ hoạ/phụ đề, màn kết (tên, hotline, địa chỉ),
ảnh bìa, font. Video đã xuất trước đó không tự đổi – muốn cập nhật thì `/edit-video sua <ten>`.

## Có đối số → làm ngay
- `xem` → `brand.py xem`, trình bày bảng gọn, nêu mục chưa điền. Dừng.
- Mô tả thay đổi bằng lời (vd "đổi hotline thành 0912 345 678", "màu vàng đồng", "logo sang phải") → tự chuyển thành
  `brand.py dat khoa=gia_tri ...` (màu nói bằng lời → chọn mã hex hợp lý và nói rõ mã đã chọn). Xong → báo thay đổi.
- `logo <file>` → `brand.py logo <file>`; nếu báo "còn nền đặc" → hỏi có xoá nền không (`--xoa-nen`), rồi Read `brand/logo.png`
  để kiểm tra (chữ/nét không bị khoét). Sau đó đề xuất `mau-tu-logo`.
- `mau` → `brand.py mau-tu-logo`, đề xuất 2–3 phối màu (mau_chinh / mau_nen / mau_chu) bằng AskUserQuestion, đặt theo lựa chọn.
  Chọn màu chữ tương phản đủ với nền (chữ trắng trên nền tối hoặc ngược lại).
- `font <file>` → hỏi dùng cho tiêu đề / chữ thường / cả hai → `brand.py font <file> --dung-cho ...`.
  Nhắc kiểm tra dấu tiếng Việt ở bản xem thử.
- `thuat-ngu <từ...>` → `brand.py thuat-ngu ...` (tên spa, dịch vụ, sản phẩm hay bị phiên âm sai).
- `xem-thu` → mục "Xem thử" bên dưới.
- `khoi-phuc` → `brand.py lich-su`, hỏi chọn bản (AskUserQuestion, tối đa 4 bản mới nhất), `brand.py khoi-phuc <file>`.

## Không có đối số → menu
1. `brand.py xem` → tóm tắt brand hiện tại (3–5 dòng, nêu mục chưa điền / logo thiếu hoặc chưa trong suốt).
2. AskUserQuestion "Muốn sửa gì?" (multiSelect):
   `Thông tin (tên, hotline, địa chỉ, slogan)` · `Logo` · `Màu & font` · `Xem thử với brand hiện tại`.
   Từ điển thuật ngữ / khôi phục bản cũ: gõ ở "Other".
3. Theo lựa chọn:
   - **Thông tin**: hỏi bằng lời trong chat (một tin nhắn, liệt kê giá trị hiện tại) – người dùng trả lời các mục cần đổi
     → `brand.py dat ...`. Hotline nên ghi kèm chữ, vd `"Hotline: 0912 345 678"`.
   - **Logo**: hỏi đường dẫn file (PNG nền trong suốt là tốt nhất; JPG nền trắng → `--xoa-nen`). Sau đó AskUserQuestion
     vị trí: `Trên trái (Recommended cho TikTok)` · `Trên phải` · `Dưới trái` · `Dưới phải`, và cỡ (`Nhỏ 0.12` · `Vừa 0.16` · `Lớn 0.22`).
     TikTok: cạnh phải có nút tim/bình luận, dưới có caption → khuyên trên trái.
   - **Màu & font**: như `mau` và `font` ở trên.
4. Cuối cùng hỏi `Xem thử (Recommended)` · `Xong`.

## Xem thử
`python "<P>/scripts/style_lab.py" demo <phong-cach>` (phong cách hay dùng nhất, mặc định `sang-trong`) – bản nháp ~10s
có tiêu đề, logo, màn kết theo brand mới, ~30–60 giây. Read ảnh lưới QA in ra, kiểm tra: logo đúng góc, không che chữ,
màu đọc rõ, chữ có dấu hiển thị đúng font. Đưa đường dẫn bản nháp cho người dùng.

## Quy tắc
- Không tự đặt hotline/địa chỉ/tên spa khi người dùng chưa nói – chỉ dùng thông tin người dùng cung cấp.
- Không xoá file trong `brand/_cu/` (đó là bản lưu để khôi phục).
- Ảnh logo người dùng đưa nằm ngoài dự án: chỉ đọc và chép vào `brand/`, không sửa file gốc.
