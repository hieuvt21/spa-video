---
name: cai-dat-video
description: Cài đặt và kiểm tra mọi công cụ plugin spa-video cần trên máy Windows (ffmpeg, Python + thư viện, Node.js, HyperFrames, model phiên âm, giọng đọc Trúc Ly, GPU), tạo thư mục dự án video và chạy thử. Dùng khi người dùng gõ /cai-dat-video, khi dùng plugin trên máy mới, hoặc khi hook báo máy còn thiếu công cụ.
argument-hint: "[thư mục dự án, mặc định C:\\video-claude]"
---

# /cai-dat-video – cài đặt trên máy này

Trả lời bằng tiếng Việt. `P` = thư mục plugin (hai cấp trên thư mục skill này).

0. **Cài lại sau khi cập nhật plugin** (hook báo "Plugin vừa được cập nhật và cần cài thêm…"): đọc
   `%LOCALAPPDATA%\spa-video\setup.json` để giữ lựa chọn cũ (`project`, `gpu` → `-Gpu`, `deepfilternet` null → `-NoDenoise`, `giong_doc` khác null → `-Voice`),
   nói ngắn những gì sẽ cài thêm (theo thông báo của hook), rồi chạy thẳng bước 2 với `-SkipTest` – không hỏi lại từ đầu.
   Chỉ hỏi khi bản mới có tuỳ chọn mới mà lần trước chưa chọn.
1. **Hỏi trước khi cài** – một AskUserQuestion:
   - **Thư mục dự án**: `C:\video-claude (Recommended)` · `Thư mục hiện tại` (chỉ khi khác) – hoặc gõ đường dẫn khác ở "Other".
   - **Tuỳ chọn thêm** (multiSelect): `Lọc ồn DeepFilterNet (~26MB) (Recommended)` ·
     `Giọng đọc Trúc Ly để lồng tiếng (~1.4GB ổ đĩa) (Recommended)` · `Tải sẵn model phiên âm (~1.6GB)` ·
     `Dùng card NVIDIA để phiên âm nhanh hơn (~1GB)` (chỉ đưa lựa chọn GPU khi `nvidia-smi` có trên máy).
   Nói rõ sẽ cài bằng winget/pip/npm: ffmpeg, Python 3.12 (nếu chưa có Python 3.10+), thư viện Python
   (faster-whisper, pyyaml, pillow, numpy, opencv 4.x, yt-dlp), Node.js LTS (nếu dưới 22.19), HyperFrames + Chrome để render,
   **tắt gửi dữ liệu thống kê (telemetry) của HyperFrames**, (nếu chọn giọng đọc) cài gói `vieneu` 3.9.1 từ pypi.org vào một Python riêng
   và tải mô hình VieNeu-TTS v3 Turbo từ huggingface.co (Apache-2.0, dùng được cho video quảng cáo, chạy ngay trên máy),
   và (nếu chọn lọc ồn) tải `deep-filter.exe` 0.5.6 từ GitHub chính thức
   của DeepFilterNet vào `%LOCALAPPDATA%\spa-video\bin` – script kiểm tra mã SHA256 cố định, sai thì xoá và bỏ qua.
2. **Chạy** (nền, có thể mất 5–20 phút lần đầu):
   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File "<P>/scripts/setup.ps1" -ProjectDir "<thư mục>" [-Model] [-Gpu] [-Voice] [-NoDenoise]
   ```
   `-NoDenoise` khi người dùng KHÔNG chọn lọc ồn. `-Voice` khi chọn giọng đọc (đã cài rồi thì chỉ kiểm tra lại, không tải nữa).
   Script chạy lại an toàn: phần đã có thì bỏ qua. Cuối cùng nó tạo cấu trúc thư mục dự án (không ghi đè file có sẵn)
   và chạy thử toàn bộ quy trình (`selftest.py`, bản nháp TikTok có đồ hoạ).
3. **Đọc kết quả**: mỗi bước `[OK]` / `[LOI]`. Có lỗi → giải thích ngắn + cách xử lý:
   - winget thiếu → cài "App Installer" từ Microsoft Store.
   - Lỗi quyền / UAC → người dùng chạy lại PowerShell với quyền admin cho riêng bước đó.
   - Node/HyperFrames lỗi → vẫn dựng được video, chỉ mất đồ hoạ động (dùng chữ thường).
   - Giọng đọc lỗi → video vẫn dựng được (nhạc + chữ, hoặc file tự thu âm); thử lại khi mạng ổn định vì phải tải mô hình.
   - Mới cài xong mà vẫn báo thiếu lệnh → mở lại Claude Code (PATH mới).
4. **Hướng dẫn bước tiếp** (ngắn):
   - Sửa `brand/brand.yaml` (tên spa, hotline, địa chỉ, màu), thêm `brand/logo.png` (nền trong suốt).
   - Thêm tên dịch vụ/sản phẩm vào `brand/thuat-ngu.txt`; nhạc có bản quyền vào `nhac-nen` (tên theo mood).
   - Mở Claude Code **tại thư mục dự án** và gõ `/edit-video`. Tạo phong cách riêng: `/phong-cach-video`.
5. Nếu thư mục dự án khác thư mục đang mở: nhắc người dùng mở Claude Code tại thư mục dự án cho các lần sau.
