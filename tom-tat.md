# Tóm tắt plugin spa-video

Plugin Claude Code dựng video ngắn cho Spa / làm đẹp / mỹ phẩm, chạy trên Windows.
Xuất cho TikTok / Reels / Shorts (9:16) và Facebook (4:5). Mỗi máy có thư mục dự án riêng (mặc định `C:\video-claude`).
GitHub: https://github.com/hieuvt21/spa-video

## Lệnh
| Lệnh | Việc |
|---|---|
| `/edit-video` | Dựng video từ video hoặc ảnh – Tự động (AI chọn, bạn duyệt tóm tắt) hoặc Thủ công |
| `/edit-video long-tieng <video>` | Lồng giọng đọc Trúc Ly cho video đã có, giữ nguyên hình và bản gốc |
| `/phong-cach-video` | Tạo / xem / sửa / thử / xoá phong cách (từ video mẫu hoặc link) |
| `/xu-huong-video` | Tìm kiểu edit đang hot trên mạng, chọn để thêm thành phong cách |
| `/brand-video` | Sửa tên spa, hotline, logo, màu, font, từ điển thuật ngữ |
| `/huong-dan-video` | Hướng dẫn mọi lệnh |
| `/cai-dat-video` | Cài / kiểm tra công cụ trên máy |

## Quy trình dựng
Phân tích (ảnh lưới, phiên âm tiếng Việt, đo ồn, nhận diện HDR) → chấm điểm từng giây tìm đoạn nổi bật → chọn phong cách →
viết bản dựng `edit.json` (và lời đọc `loi.txt` khi video không có người nói) → duyệt → tạo giọng đọc → render ffmpeg + đồ hoạ HyperFrames → kiểm tra (độ to −14 LUFS, ảnh lưới) → giao file.

## Lịch sử thay đổi
- **0.8.0** (27/12/2026) – Giọng đọc tự nhiên hơn (chủ dự án nghe so sánh và chọn cách mới)
  - Viết lời như nói chuyện là yếu tố lớn nhất: `reference/long-tieng.md` mục 5 viết lại (bớt dấu phẩy, từ đệm, câu dài ngắn xen kẽ, cách nhấn), mục 9 là số đo.
  - Dấu `*từ khoá*` trong lời: máy ưu tiên bản đọc nhấn đúng chỗ, rồi làm từ đó chậm, cao, to hơn một chút (`scripts/voice_nhan.py`).
  - Chọn bản đọc có thêm tiêu chí lên xuống giọng; mặc định đọc 4 bản. Câu dưới 5 tiếng giữ được ngữ điệu "!" và "?".
  - `soat` nhắc chỗ ngắt vụn, nhấn quá ít hoặc quá dày, câu nào cũng kết một chữ.
  - Thêm vai cho phim bằng `= vai <MÃ> <giọng> [nửa cung] [tốc độ]`. Nhiều file lời để chung thư mục không ghi đè lịch và ảnh lưới của nhau.
  - Thẻ [cười], [thở dài] có sẵn của bộ giọng nghe gượng (chủ dự án nghe 5 kiểu), không dùng. Thay bằng 14 biểu cảm bên dưới.
  - Phụ đề chỉ hiện lời nói: tự bỏ chữ tả biểu cảm như "(thở dài)", "[cười]", "[âm nhạc]" (`bo_bieu_cam`, dùng trong `render.py`).
  - (28/12/2026) Sửa `voice_nhan.py`: nhấn hoặc kéo dài một chữ không còn bị rè ở nguyên âm "a", không nhầm cao độ một nửa. Đo trên 12 câu, câu nào cũng trong hơn cách cũ.
  - (28/12/2026) Thêm **14 biểu cảm** chủ dự án đã nghe và chọn: ghi `~tên:` đầu dòng trong file lời (`scripts/voice_bieu_cam.py`, tiếng mẫu ở `giong/bieu-cam/`, bảng tên ở `reference/long-tieng.md` mục 5b). Bỏ mọi tiếng cười và giọng thì thầm.
  - (30/12/2026) **Mặc định đọc tươi vui, nhanh** theo yêu cầu của chủ dự án: kiểu đọc `vui` (nhanh hơn 10%, từ nhấn rõ hơn). Khai báo `= doc vua` hoặc `= doc nhe` để đổi.
    Bảng `KIEU_DOC` ở `scripts/voice_text.py`; giọng hạ trầm giữ tốc độ riêng. Thêm nguyên tắc 13 ở `reference/long-tieng.md`.
- **0.7.0** (26/12/2026) – Lồng tiếng
  - Giọng đọc tiếng Việt chạy tại máy (VieNeu-TTS v3 Turbo, Apache-2.0). Giọng mặc định **Trúc Ly**, do chủ dự án nghe thử và chọn;
    thay quyết định bỏ giọng AI ở 0.6.1. Phim nhiều nhân vật có bảng mã giọng.
  - `reference/long-tieng.md`: nguyên tắc lồng tiếng (video nào cần lồng, cách viết lời, chữ khó, đúng lúc nhân vật mở miệng, mức nhạc, quyền dùng, nhãn AI).
  - `scripts/voice.py` (`kiem-tra`, `thu`, `soat`, `lam`, `xem`, `chon`): đọc mỗi câu nhiều bản, máy nghe lại, chọn bản đúng chữ, xếp đúng giây,
    trộn, nghe lại bản cuối. Hai cách dùng: tạo `loi.wav` có sẵn phụ đề cho `edit.json`, hoặc lồng thẳng vào video đã xuất (ghi vào `co-giong-doc/`).
    `voice_worker.py` là máy đọc chạy bằng Python riêng; `voice_text.py` đổi số ra chữ và so lời.
  - Câu nào máy nghe chưa rõ khi đã có nhạc thì tự thử các bản đọc khác trên đúng đoạn nhạc đó và đổi sang bản rõ hơn. Bản đọc nghe ra chữ thô tục thì bị loại.
  - Câu cuối tự vào sớm hơn khi sát hết video; nhạc nhỏ dần cuối bài không làm nhỏ lời.
  - `soat` nhắc các chữ giọng đọc hay sai (đo trên khoảng 1.900 bản đọc) kèm chữ thay thế. Tên spa lấy từ `brand/brand.yaml` và `brand/thuat-ngu.txt`.
  - `/edit-video`: câu hỏi "Lời đọc", mục 2c, lệnh `long-tieng <video>`.
  - `/cai-dat-video`: tuỳ chọn `-Voice` (~1,4GB ổ đĩa), `rev` 4.
  - Sửa phần mô tả bị hỏng dấu tiếng Việt trong `plugin.json`.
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
