---
name: phong-cach-video
description: Tạo phong cách edit video riêng bằng cách phân tích video mẫu (file trong video-mau hoặc link TikTok/YouTube/Facebook); kết quả phân tích được lưu để không phải phân tích lại. Cũng dùng để xem danh sách, xem chi tiết, chạy thử hoặc xoá phong cách tự tạo. Dùng khi người dùng gõ /phong-cach-video hoặc muốn "làm video giống video này".
argument-hint: "[link | ten-file | danh-sach | xem <ten> | thu <ten> | xoa <ten>]"
---

# /phong-cach-video – tạo phong cách từ video mẫu

Trả lời bằng tiếng Việt. `P` = thư mục plugin (hai cấp trên thư mục skill này). Chạy script trong thư mục dự án:
`python "<P>/scripts/style_lab.py" <lệnh>`.

## Lệnh con
- `danh-sach` → `style_lab.py list`, trình bày gọn (video mẫu, trạng thái, phong cách đã tạo), dừng.
- `xem <ten>` → đọc `phong-cach/<ten>/phan-tich.md` + `style.yaml`, tóm tắt, dừng.
- `thu <ten>` → `style_lab.py demo <ten>`, xem ảnh lưới QA, đưa đường dẫn bản nháp, dừng.
- `xoa <ten>` → xác nhận bằng AskUserQuestion (nêu rõ: xoá vĩnh viễn thư mục `phong-cach/<ten>`, không khôi phục được)
  rồi mới xoá. Không xoá dữ liệu phân tích trong `phong-cach/_phan-tich/` (để dùng lại).
- Không có đối số / link / tên file → quy trình tạo mới dưới đây.

## Tạo phong cách mới
1. **Chọn nguồn** – chạy `style_lab.py list`. Nếu đối số chưa chỉ rõ, AskUserQuestion (multiSelect – có thể gộp 2–3 video
   cùng phong cách để kết quả chính xác hơn): tối đa 3 video trong `video-mau` (ưu tiên chưa tạo phong cách; mô tả = trạng thái
   phân tích) + `Dán link video` (người dùng dán link ở "Other"). Link chưa tải trong `links.txt` cũng là lựa chọn.
2. **Tải + phân tích** mỗi video: `style_lab.py analyze <file|url>`.
   - Đã phân tích trước đó → script tự dùng lại (báo người dùng "dùng lại kết quả ngày …"). Chỉ dùng `--force` khi người dùng yêu cầu.
   - Link không tải được → hướng dẫn tải thủ công vào `video-mau` rồi chạy lại.
3. **Quan sát** (bắt buộc xem hết ảnh lưới bằng Read + `profile.json` + `transcript.txt` nếu có). Ghi nhận:
   - Cấu trúc: hook kiểu gì (câu hỏi/kết quả/con số), thân bài, kết, CTA; thời lượng.
   - Nhịp: `nhip.canh_tb`, `khoang_25_75`, `cat_moi_10s` → `nhip.do_dai_canh`; kiểu chuyển cảnh (cắt thẳng / mờ / trượt).
   - Chữ trên màn hình: vị trí, cỡ, hoa/thường, font gần giống (serif / sans đậm / viết tay), màu, viền / hộp nền, hiệu ứng.
   - Phụ đề: có không, karaoke hay cả câu, vị trí.
   - Màu: `goi_y_grade` + mắt nhìn (ấm/lạnh, tươi/nhạt, tương phản) → mục `grade`.
   - Âm thanh: có lời nói (`ti_le_co_tieng`) hay chỉ nhạc; năng lượng nhạc → `music.mood`.
   - Khối đồ hoạ tương đương: title, tag, price, lower-third, step, before-after, cta.
4. **Đặt tên** – AskUserQuestion: 2 tên gợi ý (slug không dấu, vd `review-nhe-nhang`) + "Other". Không trùng tên đã có.
5. **Viết** `phong-cach/<ten>/`:
   - `style.yaml`: `extends:` phong cách có sẵn gần nhất (`<P>/styles/`), chỉ ghi các mục khác biệt; bắt buộc có
     `name`, `mo_ta`, `hop_voi`, `nguon` (file/link + mã), `nhip` (gồm `huong_dan` mô tả cấu trúc để AI dựng theo,
     `khoi_do_hoa`), `grade`, `captions`, `graphics` (font, `motion`: mem-mai|nang-dong, radius), `transition`, `music`.
   - `phan-tich.md`: thẻ phong cách dễ đọc – nguồn, số liệu chính, đặc điểm nhận dạng, cách áp dụng, những gì KHÔNG sao chép
     được (font chính xác, hiệu ứng phức tạp…), đường dẫn ảnh lưới trong `phong-cach/_phan-tich/<ma>/`.
   - (Tuỳ chọn) `blocks/<type>.html`: khi video mẫu có kiểu chữ/khung đặc trưng – sao chép khối gần nhất từ
     `<P>/hyperframes/blocks/` rồi chỉnh CSS/hiệu ứng (giữ nguyên cấu trúc `<template>/<style>/<script>`).
6. **Ghi nhận**: `style_lab.py link <ma> <ten>` cho mỗi video nguồn.
7. **Chạy thử**: `style_lab.py demo <ten>` → xem ảnh lưới QA, chỉnh nếu chữ/màu lệch so với mẫu (tối đa 2 vòng).
8. **Báo** người dùng: tên phong cách, 3–5 đặc điểm chính, đường dẫn bản nháp demo, cách dùng: `/edit-video thu-cong` rồi chọn
   phong cách, hoặc `/edit-video tu-dong <ten>`.

## Quy tắc
- Chỉ học phong cách (nhịp, bố cục, màu, kiểu chữ). Không chép kịch bản, câu chữ đặc trưng, logo, hình ảnh hay nhạc của video mẫu.
- Không sửa/xoá file trong `video-mau` (trừ khi người dùng yêu cầu rõ).
- Phong cách tự tạo nằm trong dự án của máy này (không nằm trong plugin).
