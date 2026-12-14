# Tóm tắt plugin spa-video

Plugin Claude Code dựng video ngắn cho Spa / làm đẹp / mỹ phẩm, chạy trên Windows.
Xuất cho TikTok / Reels / Shorts (9:16) và Facebook (4:5). Mỗi máy có thư mục dự án riêng (mặc định `C:\video-claude`).
GitHub: https://github.com/hieuvt21/spa-video

## Lệnh
| Lệnh | Việc |
|---|---|
| `/edit-video` | Dựng video từ video hoặc ảnh – Tự động (AI chọn, bạn duyệt tóm tắt) hoặc Thủ công |
| `/phong-cach-video` | Tạo / xem / sửa / thử / xoá phong cách (từ video mẫu hoặc link) |
| `/xu-huong-video` | Tìm kiểu edit đang hot trên mạng, chọn để thêm thành phong cách |
| `/brand-video` | Sửa tên spa, hotline, logo, màu, font, từ điển thuật ngữ |
| `/huong-dan-video` | Hướng dẫn mọi lệnh |
| `/cai-dat-video` | Cài / kiểm tra công cụ trên máy |

## Quy trình dựng
Phân tích (ảnh lưới, phiên âm tiếng Việt, đo ồn, nhận diện HDR) → chấm điểm từng giây tìm đoạn nổi bật → chọn phong cách →
viết bản dựng `edit.json` → duyệt → render ffmpeg + đồ hoạ HyperFrames → kiểm tra (độ to −14 LUFS, ảnh lưới) → giao file.

## Lịch sử thay đổi
- **0.6.2** (14/12/2026)
  - Video HDR của iPhone (HLG / Dolby Vision / PQ) tự chuyển sang màu thường: trước đây video xuất ra bị nhạt, xám.
    Dùng bảng màu 3D tạo một lần (`%LOCALAPPDATA%\spa-video\lut`), nhanh ~10 lần so với chuyển từng khung.
    Áp dụng cả lúc phân tích (ảnh lưới, chấm điểm) để AI nhìn đúng màu.
  - Sửa lỗi: `analyze.py` / `transcribe.py` báo lỗi khi truyền đường dẫn thư mục (skill gọi theo cách này).
  - Sửa lỗi: ảnh lưới đoạn nổi bật lỗi với một số kích thước khung lẻ.
  - Hướng dẫn quay: mẹo tắt "Video HDR" trên iPhone. Video HEVC/H.265 đọc được bình thường.
- **0.6.1** – Bỏ giọng đọc AI (giọng máy không tự nhiên). Video từ ảnh dùng nhạc + chữ, hoặc lời từ file tự thu âm.
- **0.6.0** – Dựng video từ ảnh (jpg/png/heic): zoom/trượt mượt, nền mờ, nền màu cho ảnh sản phẩm, trước/sau; lời từ file thu âm.
- **0.5.0** – `/xu-huong-video`; chế độ Tự động hỏi cách chọn phong cách (AI phân tích hoặc tự chọn); danh sách phong cách đầy đủ.
- **0.4.1** – Hook nhắc chạy lại `/cai-dat-video` khi bản cập nhật cần cài thêm công cụ.
- **0.4.0** – Chấm điểm đoạn nổi bật, `/brand-video`, `/huong-dan-video`, sửa phong cách.
- **0.3.0** – Lọc ồn DeepFilterNet.
- **0.2.0** – Bản đầu: `/edit-video`, `/phong-cach-video`, `/cai-dat-video`.

## Ghi chú bảo trì
- Mỗi lần đẩy lên GitHub: tăng `version` trong `.claude-plugin/plugin.json`.
- Khi `setup.ps1` cài thêm / đổi công cụ: tăng `rev` trong `scripts/setup-rev.json` (hook sẽ nhắc máy khác cài lại).
- Cập nhật file này sau mỗi thay đổi.
