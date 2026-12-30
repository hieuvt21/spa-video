# spa-video – plugin Claude Code dựng video Spa / làm đẹp / mỹ phẩm

Dựng video ngắn hoàn chỉnh từ footage tự quay: cắt ghép theo lời nói, phụ đề tiếng Việt, giọng đọc tiếng Việt, nhạc nền tự giảm khi nói,
chỉnh màu theo phong cách, đồ hoạ động (HyperFrames), xuất chuẩn cho **TikTok / Reels / Shorts (9:16)** và **Facebook (4:5)**.
Chỉ hỗ trợ Windows.

## Cài trên một máy mới
1. Cài [Claude Code](https://claude.com/claude-code) và Git.
2. Trong Claude Code:
   ```
   /plugin marketplace add hieuvt21/spa-video
   /plugin install spa-video@spa-video
   ```
3. Mở lại Claude Code, gõ `/cai-dat-video` – tự cài ffmpeg, Python + thư viện, Node.js, HyperFrames, tạo thư mục dự án
   (mặc định `C:\video-claude`) và chạy thử.
4. Mở Claude Code **tại thư mục dự án** và gõ `/edit-video`.

Cập nhật plugin: `/plugin` → Marketplaces → `spa-video` → bật auto-update (hoặc `/plugin marketplace update spa-video`),
rồi mở lại Claude Code. Nếu bản mới cần thêm công cụ, khi mở Claude Code sẽ có thông báo nhắc chạy lại `/cai-dat-video`.

**Khi sửa plugin (người bảo trì):** tăng `version` trong `.claude-plugin/plugin.json` mỗi lần đẩy lên (các máy dựa vào số này
để nhận bản mới). Nếu `setup.ps1` cài thêm/đổi công cụ, tăng thêm `rev` trong `scripts/setup-rev.json` và ghi một dòng
vào `lich_su` – máy đã cài với `rev` cũ sẽ được nhắc cài lại.

## Lệnh
| Lệnh | Việc |
|---|---|
| `/edit-video` | Dựng video: chọn **Tự động** (chọn phong cách: AI phân tích footage rồi chọn/tạo phong cách hợp nhất, hoặc bạn tự chọn; bạn duyệt bản tóm tắt rồi render) hoặc **Thủ công** (chọn phong cách, thời lượng, nhạc, phụ đề, duyệt hook / bảng cảnh / bản nháp). Chọn nền tảng xuất trước. `/edit-video sua <ten>` để sửa video đã dựng. Không có video, chỉ có **ảnh** → vẫn dựng được (zoom/trượt ảnh, nền mờ, trước/sau, lời bằng giọng đọc Trúc Ly hoặc file tự thu âm). `/edit-video long-tieng <video>` lồng giọng đọc cho video đã có. |
| `/phong-cach-video` | Tạo phong cách riêng từ video mẫu (file trong `video-mau` hoặc link). Kết quả phân tích được nhớ, không phân tích lại. `danh-sach`, `xem`, `sua` (kể cả phong cách có sẵn), `thu`, `xoa`. |
| `/xu-huong-video` | Tìm các kiểu edit video đang hot (TikTok, Reels, Facebook), tổng hợp, hỏi chọn rồi thêm thành phong cách mới. |
| `/brand-video` | Xem / sửa thương hiệu: tên, hotline, địa chỉ, màu, font, logo (xoá nền, lấy màu từ logo), từ điển thuật ngữ, khôi phục bản cũ. |
| `/huong-dan-video` | Bảng lệnh, quy trình, mẹo quay, xử lý lỗi + trạng thái dự án. |
| `/cai-dat-video` | Cài / kiểm tra công cụ trên máy này. |

Khi dựng, plugin **chấm điểm từng giây** footage (độ nét, rung, sáng, có thao tác, có mặt, có lời) để tìm đoạn nổi bật
và loại đoạn mờ/rung/tối trước khi AI chọn cảnh.

## Lồng tiếng
Giọng mặc định là **Trúc Ly** (nữ miền Bắc), đọc tươi vui, nhanh, dùng cho mọi video cần lời mà không có người nói; phim nhiều nhân vật thì mỗi vai một giọng.
Lời viết như đang nói chuyện, đánh dấu chỗ cần nhấn; có 14 biểu cảm để dùng khi hợp cảnh (thở dài, ngạc nhiên, xuýt xoa...), không có tiếng cười do máy làm.
Mỗi câu được đọc nhiều bản, máy nghe lại để bắt chữ sai, chọn bản đúng chữ và có nhấn nhá, đặt đúng giây rồi hạ nhạc khi có lời. Hình và bản gốc giữ nguyên.
Nguyên tắc đầy đủ (video nào cần lồng, cách viết lời, chữ khó, mức trộn, quyền dùng): [reference/long-tieng.md](reference/long-tieng.md).
Bộ giọng là phần cài thêm tuỳ chọn trong `/cai-dat-video` (~1,4GB ổ đĩa), chạy ngay trên máy.

## Thư mục dự án (mỗi máy tự quản lý)
```
video-claude/
├─ video-goc/     footage tự quay hoặc ảnh (jpg/png/heic), file thu âm; chia thư mục con cho từng video
├─ video-mau/     video mẫu + links.txt; da-phan-tich.json = bộ nhớ phân tích
├─ video-sua/     thành phẩm: <ten>/<ten>_tiktok.mp4, _facebook-feed.mp4, .srt, ảnh bìa, dang-bai.txt
├─ nhac-nen/      nhạc có bản quyền, tên theo mood: nhe-nhang_*, soi-dong_*, sang-trong_*, vui-tuoi_*
├─ brand/         brand.yaml (tên, hotline, màu, font), logo.png, fonts/, thuat-ngu.txt
├─ phong-cach/    phong cách tự tạo + _phan-tich/ (kết quả phân tích video mẫu)
└─ .work/         bộ nhớ tạm (xoá thoải mái, trừ .work/giong-doc nếu có: đó là bộ giọng đọc)
```

## Phong cách có sẵn
`sang-trong`, `trend-tiktok`, `truoc-sau`, `quy-trinh`, `review-san-pham`, `khuyen-mai`, `cam-nhan-khach`.

## Cấu trúc plugin
```
.claude-plugin/   plugin.json, marketplace.json
skills/           edit-video, phong-cach-video, cai-dat-video
hooks/            kiểm tra máy khi mở phiên (không tự cài gì)
scripts/          analyze, transcribe, highlights, denoise, render, voice (lồng tiếng), graphics, qa, style_lab, brand, beats, thumbnail, overview, setup.ps1 ...
styles/           phong cách có sẵn (YAML)
hyperframes/blocks/  khối đồ hoạ: title, tag, price, lower-third, step, before-after, cta, end-card
reference/        edit-json.md, long-tieng.md, style-yaml.md, quang-cao-my-pham.md
```

## Công nghệ
ffmpeg · faster-whisper (phiên âm tại máy) · VieNeu-TTS v3 Turbo (giọng đọc tiếng Việt tại máy, Apache-2.0, gói `vieneu` 3.9.1, tuỳ chọn) · pillow-heif (ảnh iPhone) · HyperFrames 0.10.28 (HTML → video, telemetry tắt) · OpenCV 4.x · yt-dlp ·
Video HEVC/H.265 và HDR của iPhone (HLG, Dolby Vision, PQ) được tự chuyển sang màu thường bằng bảng màu 3D tạo sẵn ·
DeepFilterNet 0.5.6 (lọc tiếng máy xông, quạt, điều hoà – tuỳ chọn, mặc định có; tải từ GitHub chính thức, kiểm tra SHA256).
Không gửi footage lên dịch vụ nào; mọi xử lý chạy trên máy (trừ tải video mẫu từ link và tải thư viện khi cài).
