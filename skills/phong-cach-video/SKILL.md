---
name: phong-cach-video
description: Tạo phong cách edit video riêng bằng cách phân tích video mẫu (file trong video-mau hoặc link TikTok/YouTube/Facebook); kết quả phân tích được lưu để không phải phân tích lại. Cũng dùng để xem danh sách, xem chi tiết, sửa (nhịp, màu, chữ, phụ đề, nhạc – kể cả phong cách có sẵn), chạy thử hoặc xoá phong cách. Dùng khi người dùng gõ /phong-cach-video hoặc muốn "làm video giống video này", "sửa phong cách".
argument-hint: "[link | ten-file | danh-sach | xem <ten> | sua <ten> [mô tả] | thu <ten> | xoa <ten>]"
---

# /phong-cach-video – tạo phong cách từ video mẫu

Trả lời bằng tiếng Việt. `P` = thư mục plugin (hai cấp trên thư mục skill này). Chạy script trong thư mục dự án:
`python "<P>/scripts/style_lab.py" <lệnh>`.

## Lệnh con
- `danh-sach` → `style_lab.py list`, trình bày gọn: phong cách có sẵn (7), phong cách tự tạo / từ xu hướng, video mẫu và trạng thái phân tích. Dừng.
- `xem <ten>` → đọc `phong-cach/<ten>/phan-tich.md` + `style.yaml`, tóm tắt, dừng.
- `thu <ten>` → `style_lab.py demo <ten>`, xem ảnh lưới QA, đưa đường dẫn bản nháp, dừng.
- `sua <ten> [mô tả]` → sửa một phong cách (mục "Sửa phong cách" bên dưới).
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

## Sửa phong cách: `sua <ten> [mô tả]`
1. Xác định file: phong cách tự tạo → `phong-cach/<ten>/style.yaml`. Phong cách **có sẵn** (trong `<P>/styles/`) thì KHÔNG sửa
   file của plugin (bị ghi đè khi cập nhật) → tạo bản riêng `phong-cach/<ten>/style.yaml` chỉ gồm
   `extends: <ten>` + các mục thay đổi. Phong cách tự tạo cùng tên được ưu tiên hơn bản có sẵn, nên `/edit-video` tự dùng bản đã sửa.
   Hỏi trước: giữ tên cũ (ghi đè bản có sẵn trên máy này) hay đặt tên mới (vd `sang-trong-cua-toi`).
2. Chưa có mô tả → AskUserQuestion "Muốn chỉnh gì?" (multiSelect): `Nhịp cắt (nhanh/chậm hơn)` · `Màu (ấm/lạnh, tươi/nhạt)` ·
   `Chữ & phụ đề (font, cỡ, karaoke/cả câu, viết hoa)` · `Chuyển cảnh, zoom, nhạc` – chi tiết người dùng gõ ở "Other" hoặc trả lời tiếp.
3. Đổi lời nói thành giá trị (đọc file style và phong cách gốc để biết giá trị hiện tại; giữ trong khoảng hợp lý):
   - nhanh hơn → giảm `nhip.do_dai_canh` (~30%), `transition.duration`; chậm hơn → ngược lại.
   - ấm hơn → `grade.warmth` +0.02–0.03; tươi hơn → `grade.saturation` +0.05–0.1; sáng hơn → `grade.brightness` +0.02.
   - phụ đề: `captions.mode` (line|karaoke), `size`, `font`, `uppercase`, `box`, `color`; chữ tiêu đề: `texts.*`, `graphics.font_title`.
   - chuyển cảnh: `transition.type` (fade, dissolve, fadeblack, smoothleft, slideleft, wipeleft, circleopen, zoomin, none).
   - nhạc: `music.mood` (tiền tố tên file trong `nhac-nen`), `music.volume` (0.15–0.35).
   - cấu trúc/cách dựng: sửa `nhip.huong_dan`, `nhip.khoi_do_hoa`.
4. Ghi file (giữ chú thích, chỉ đổi các mục cần), hiện bảng "trước → sau", rồi hỏi `Chạy thử (Recommended)` · `Xong`;
   chạy thử = `style_lab.py demo <ten>` và xem ảnh lưới QA.
5. Hoàn tác: phong cách tự tạo → trước khi sửa, chép `style.yaml` thành `style.yaml.bak` (ghi đè bản .bak cũ); người dùng muốn
   quay lại → chép ngược.

## Quy tắc
- Chỉ học phong cách (nhịp, bố cục, màu, kiểu chữ). Không chép kịch bản, câu chữ đặc trưng, logo, hình ảnh hay nhạc của video mẫu.
- Không sửa/xoá file trong `video-mau` (trừ khi người dùng yêu cầu rõ).
- Phong cách tự tạo nằm trong dự án của máy này (không nằm trong plugin).
