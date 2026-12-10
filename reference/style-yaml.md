# style.yaml – cấu trúc một phong cách

Phong cách có sẵn: `<P>/styles/<ten>.yaml`. Phong cách tự tạo / từ xu hướng: `phong-cach/<ten>/style.yaml` trong dự án
(ưu tiên hơn bản có sẵn cùng tên). Nên dùng `extends: <phong cách gần nhất>` và chỉ ghi các mục khác biệt.
Xem ví dụ đầy đủ: `<P>/styles/trend-tiktok.yaml` (nhanh) và `<P>/styles/sang-trong.yaml` (chậm).

| Mục | Ý nghĩa / giá trị |
|---|---|
| `extends` | tên phong cách gốc để kế thừa |
| `name`, `mo_ta` | tên (slug không dấu), mô tả 1 câu – hiện trong menu |
| `hop_voi` | danh sách loại nội dung hợp: `khong-gian-spa`, `lieu-trinh`, `san-pham-cao-cap`, `gioi-thieu-dich-vu`, `ban-hang`, `viral`, `ket-qua`, `tri-mun`, `review`, `khuyen-mai`, `cam-nhan`, `quy-trinh`… (dùng để AI chọn phong cách) |
| `nguon` | nơi phong cách đến từ: `{file, ma}` (video mẫu) hoặc `{loai: xu-huong, ngay, link: [...]}` |
| `nhip.do_dai_canh` | `[min, max]` giây mỗi cảnh (nhanh 0.5–1.8; vừa 1.5–3; chậm 2.5–5) |
| `nhip.tong_thoi_luong` | `[min, max]` giây cả video |
| `nhip.huong_dan` | **quan trọng nhất**: mô tả cấu trúc để AI dựng theo – hook 3s đầu, thân, kết, cách cắt, cách dùng chữ |
| `nhip.khoi_do_hoa` | khối đồ hoạ nên dùng: `title`, `tag`, `price`, `lower-third`, `step`, `before-after`, `cta` |
| `transition` | `{type, duration}` – type: `none` (cắt thẳng), `fade`, `dissolve`, `fadeblack`, `fadewhite`, `smoothleft`, `smoothup`, `slideleft`, `wipeleft`, `circleopen`, `zoomin`… (mọi xfade của ffmpeg) |
| `zoom` | `default`: `none`/`in`/`out`/`punch`; `amount` (độ zoom chậm, 0.04–0.12); `punch` (phóng to tĩnh, 1.08–1.2) |
| `grade` | `contrast` (0.95–1.15), `brightness` (−0.05–0.05), `saturation` (0.8–1.25), `gamma`, `warmth` (−0.05 lạnh … 0.07 ấm), `vignette` true/false, `lut` (file .cube) |
| `graphics` | `font_title`, `font_body`, `radius` (bo góc), `motion`: `mem-mai` (chậm, mượt) / `nang-dong` (bật, nảy) |
| `captions` | `enabled`, `mode` (`line` cả câu / `karaoke` từng từ), `max_words`, `size` (0.035–0.05 chiều cao khung), `font`, `color`, `highlight` (màu từ đang nói), `bold`, `box` (hộp nền), `uppercase`, `pop` (từ nảy lên), `margin_bottom` |
| `texts` | chữ thường (khi không có HyperFrames): `font`, `title_size`, `title_color`, `title_outline`, `tag_size`, `cta_size` |
| `music` | `mood`: tiền tố tên file trong `nhac-nen` (`nhe-nhang`, `soi-dong`, `sang-trong`, `vui-tuoi`); `volume` (0.15–0.35) |
| `end_card` | `{enabled, duration, transition}` |
| `denoise` | mặc định lọc ồn cho phong cách (`nhe`/`vua`/`manh`/false) |
| `anh` | cảnh từ ảnh tĩnh: `duration` (giây mỗi ảnh), `motion` (`auto`/`zoom-in`/`zoom-out`/`pan-*`/`none`), `zoom` (0.12), `pan` (0.14), `fit` (`auto`/`cover`/`blur`/`nen`), `blur` (độ mờ nền, 40), `dim` (độ sáng nền mờ, 0.55) |

Khối đồ hoạ riêng (tuỳ chọn): `phong-cach/<ten>/blocks/<type>.html` – chép từ `<P>/hyperframes/blocks/` rồi sửa CSS/hiệu ứng,
giữ cấu trúc `<template>/<style>/<script>`.

**Plugin làm được:** cắt ghép theo nhịp/phách, zoom chậm/punch, chuyển cảnh xfade, chia đôi màn hình, chỉnh màu, vignette, LUT,
phụ đề karaoke/cả câu, chữ & đồ hoạ động HTML (HyperFrames), logo, màn kết, nhạc + giảm nhạc khi nói, lọc ồn, tốc độ nhanh/chậm,
dựng từ ảnh tĩnh (zoom/trượt kiểu Ken Burns, nền mờ, trước/sau) + giọng đọc AI tiếng Việt.
**Chưa làm được** (ghi rõ "chỉ tái hiện gần đúng" nếu xu hướng cần): tách nền/green screen, che mặt tự động, hiệu ứng AI
(đổi mặt, làm đẹp da AI), theo dõi chuyển động (chữ bám vật), speed-ramp mượt theo đường cong, chuyển cảnh 3D phức tạp.
