# Cấu trúc edit.json

Đặt tại `.work/projects/<ten-video>/edit.json`. Đường dẫn tương đối tính từ thư mục dự án.
Thời gian của **clip** (`in`, `out`) tính theo **file gốc**. Thời gian của **graphics** và **texts** tính theo **video thành phẩm**
(chạy `render.py --plan` để xem mỗi cảnh bắt đầu ở giây nào).

```json
{
  "name": "peel-da-thang-12",
  "style": "truoc-sau",
  "targets": ["tiktok", "facebook-feed"],

  "clips": [
    {"src": "video-goc/peel-da/IMG_0012.MOV", "in": 3.2, "out": 6.1, "zoom": "punch"},
    {"src": "video-goc/peel-da/IMG_0013.MOV", "in": 0.0, "out": 2.5, "audio": false,
     "split": {"src": "video-goc/peel-da/IMG_0020.MOV", "in": 1.0}},
    {"src": "video-goc/peel-da/IMG_0015.MOV", "in": 0.5, "out": 2.5, "speed": 0.7, "audio": false,
     "focus_x": 0.3, "transition": "smoothleft", "only": ["tiktok"]}
  ],

  "graphics": [
    {"type": "title", "start": 0.0, "duration": 2.8, "pos": "top", "vars": {"text": "DA SÁNG HƠN\nSAU 1 BUỔI?"}},
    {"type": "before-after", "start": 2.9, "duration": 2.5, "vars": {"label1": "TRƯỚC", "label2": "SAU", "note": "Kết quả tuỳ cơ địa"}},
    {"type": "price", "start": 6.0, "duration": 2.5, "pos": "center", "vars": {"title": "Peel da sinh học", "price": "299K", "note": "Đến 31/12"}}
  ],

  "captions": {"enabled": true},
  "music": {"file": "nhac-nen/soi-dong_01.mp3", "start": 0, "volume": 0.22, "duck": true},
  "logo": true,
  "end_card": {"duration": 2.5, "headline": "ĐẶT LỊCH NGAY", "lines": ["Hotline: 0900 000 000", "123 Lê Lợi, Q1"]}
}
```

## Mục chung
| Trường | Mặc định | Ý nghĩa |
|---|---|---|
| `name` | tên thư mục | tên video, dùng đặt tên file trong `video-sua/<name>/` |
| `style` | sang-trong | phong cách có sẵn (`styles/`) hoặc tự tạo (`phong-cach/<ten>/`) |
| `targets` | `["tiktok"]` | `tiktok` (9:16 – TikTok/Reels/Shorts), `facebook-feed` (4:5), `vuong` (1:1), `ngang` (16:9) |
| `fps` | 30 | |
| `style_override` | – | ghi đè mục bất kỳ của phong cách, vd `{"grade": {"warmth": 0.06}}` |
| `denoise` | false | lọc ồn nền (DeepFilterNet) cho mọi clip có tiếng: `nhe` (−12 dB, tự nhiên), `vua` (−20 dB), `manh` (lọc tối đa), hoặc số dB. Clip có thể ghi đè bằng `denoise` riêng (`false` để tắt). Lấy theo `goi_y_loc_on` của analyze. Thiếu DeepFilterNet → tự bỏ qua |

## Trường của mỗi clip
| Trường | Mặc định | Ý nghĩa |
|---|---|---|
| `src` | – | file nguồn |
| `in`, `out` | 0, hết file | giây bắt đầu/kết thúc trong file gốc |
| `speed` | 1.0 | 0.5 = chậm 2 lần, 2.0 = nhanh 2 lần (cả âm thanh) |
| `zoom` | theo style | `in` (zoom vào chậm), `out`, `punch` (phóng to tĩnh, tạo nhịp), `none` |
| `scale` | 1.0 | phóng to tĩnh tuỳ ý (vd 1.2 để cắt bớt viền/đồ bừa bộn) |
| `focus_x`, `focus_y` | 0.5 | điểm giữ lại khi cắt khung (0 = trái/trên, 1 = phải/dưới) – xem `mat_nguoi` trong kết quả analyze |
| `audio` | true | false = tắt tiếng clip (B-roll chỉ có nhạc) |
| `volume` | 1.0 | âm lượng tiếng gốc |
| `denoise` | theo mục chung | lọc ồn riêng cho clip này: `nhe` / `vua` / `manh` / `false` |
| `captions` | true | false = không hiện phụ đề cho đoạn này |
| `split` | – | chia đôi khung: `{"src", "in", "focus_x", "focus_y", "scale"}`; dọc → clip chính ở trên, split ở dưới; ngang → trái/phải. Dùng với khối `before-after` |
| `transition` | theo style | chuyển cảnh **sang clip kế tiếp**: `none`, `fade`, `dissolve`, `fadeblack`, `fadewhite`, `smoothleft`, `smoothup`, `slideleft`, `wipeleft`, `circleopen`, `zoomin`… |
| `transition_duration` | theo style | giây |
| `only` | mọi nền tảng | chỉ dùng clip này cho các nền tảng liệt kê, vd `["tiktok"]` |

## graphics – đồ hoạ động HyperFrames
Mỗi mục: `type`, `start`, `duration`, `pos` (`top`, `upper`, `center`, `lower`, `bottom`), `vars`.

| type | vars | Dùng cho |
|---|---|---|
| `title` | `text` (xuống dòng `\n`) | hook 3 giây đầu, tiêu đề đoạn |
| `tag` | `text` | nhãn ngắn: công dụng, "Mới", "Hot" |
| `price` | `title`, `price`, `note` | giá, % giảm, thời hạn ưu đãi |
| `lower-third` | `name`, `sub` | tên liệu trình / sản phẩm / kỹ thuật viên |
| `step` | `num` ("BƯỚC 1"), `text` | video quy trình |
| `before-after` | `label1`, `label2`, `note` | phủ cảnh `split` (bỏ qua `pos`) |
| `cta` | `text`, `sub` | kêu gọi hành động giữa/cuối video |

Màn kết (`end-card`) tự thêm từ `end_card` + brand.yaml. Màu/font lấy từ brand.yaml rồi tới mục `graphics` của phong cách.
Không có HyperFrames → tự đổi thành chữ thường (ASS). Có thể thêm khối riêng: `phong-cach/<ten>/blocks/<type>.html`.

## texts – chữ thường (ASS, render nhanh, không hiệu ứng phức tạp)
`{"text", "start", "end", "pos", "style": "title|tag|cta", "size"}`. Dùng khi cần chữ đơn giản hoặc nhiều chữ.

## captions (ghi đè phong cách)
`enabled`, `mode` (`karaoke`|`line`), `max_words`, `size`, `uppercase`, `box`, `color`, `highlight`, `margin_bottom`.
Vị trí phụ đề luôn được đẩy lên trên vùng bị giao diện app che.

## Khác
- `music`: bỏ nếu không dùng nhạc. `start` = giây bắt đầu trong file nhạc. `duck` = tự giảm nhạc khi có tiếng nói. Nhạc tự lặp.
- `logo`: false để ẩn. Logo tự ẩn ở màn kết.
- `end_card`: `false` để bỏ; `headline` (mặc định tên spa), `lines` (mặc định hotline + địa chỉ), `duration`, `color`.
