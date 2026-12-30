---
name: huong-dan-video
description: Hiển thị hướng dẫn sử dụng plugin spa-video – danh sách mọi lệnh (dựng video, sửa video, phong cách, brand, cài đặt), cách dùng thư mục dự án, mẹo quay footage và trạng thái hiện tại của dự án. Dùng khi người dùng gõ /huong-dan-video, hỏi "plugin dùng thế nào", "có những lệnh gì", "làm sao để đổi brand/phong cách".
argument-hint: "[chủ đề: lenh | dung-video | tu-anh | long-tieng | phong-cach | brand | thu-muc | quay | loi]"
---

# /huong-dan-video – hướng dẫn plugin spa-video

Trả lời bằng tiếng Việt, trình bày gọn bằng bảng/markdown. `P` = thư mục plugin (hai cấp trên thư mục skill này).
**Chỉ hiển thị hướng dẫn – không chạy dựng video, không sửa file.**

## Không có đối số
1. Nếu đang ở thư mục dự án (có `video-goc`): chạy `python "<P>/scripts/overview.py"` để lấy trạng thái.
   Không phải thư mục dự án → bỏ qua bước này, nhắc mở Claude Code tại thư mục dự án (mặc định `C:\video-claude`).
2. In **bảng lệnh** dưới đây (nguyên văn, có thể rút gọn mô tả), rồi 2–4 dòng **"Trạng thái dự án"** từ overview
   (số nhóm footage chưa xuất, nhạc, brand đã điền chưa/logo, số phong cách tự tạo) kèm **gợi ý việc nên làm tiếp**
   (vd brand chưa điền → `/brand-video`; nhac-nen trống → thêm nhạc; có footage chưa xuất → `/edit-video`).
3. Kết thúc bằng một dòng: "Xem chi tiết: `/huong-dan-video <chủ đề>` – lenh, dung-video, tu-anh, long-tieng, phong-cach, brand, thu-muc, quay, loi".

### Bảng lệnh
| Lệnh | Việc |
|---|---|
| `/edit-video` | Dựng video mới. Hỏi: Tự động / Thủ công, nền tảng (TikTok 9:16, Facebook 4:5…), nhóm footage |
| `/edit-video tu-dong tiktok` | Dựng tự động cho TikTok, bỏ qua menu (đối số: `tu-dong`/`thu-cong`, `tiktok`/`facebook`/`ca-hai`/`vuong`/`ngang`, tên phong cách) |
| `/edit-video sua <ten>` | Sửa video đã dựng: đổi cảnh, chữ, nhạc, phong cách… rồi xuất lại |
| `/edit-video` (thư mục chỉ có ảnh) | Dựng video từ ảnh: chuyển động zoom/trượt, chữ, nhạc, lời bằng giọng đọc Trúc Ly hoặc file tự thu âm |
| `/edit-video long-tieng <video>` | Lồng giọng đọc Trúc Ly cho video đã có (một video hoặc cả thư mục), giữ nguyên hình và bản gốc |
| `/phong-cach-video` | Tạo phong cách mới từ video mẫu (file trong `video-mau` hoặc dán link) |
| `/phong-cach-video danh-sach` | Xem các phong cách và video mẫu đã phân tích |
| `/phong-cach-video xem <ten>` | Xem chi tiết một phong cách |
| `/phong-cach-video sua <ten> [mô tả]` | Sửa phong cách (kể cả phong cách có sẵn), vd `sua sang-trong cắt nhanh hơn, màu ấm hơn` |
| `/phong-cach-video thu <ten>` | Dựng bản nháp ~10s để xem thử phong cách |
| `/phong-cach-video xoa <ten>` | Xoá phong cách tự tạo (có hỏi xác nhận) |
| `/xu-huong-video` | Tìm các kiểu edit đang hot trên mạng, tổng hợp, hỏi chọn rồi thêm thành phong cách mới |
| `/brand-video` | Menu sửa thương hiệu: thông tin, logo, màu & font, xem thử |
| `/brand-video xem` | Xem brand hiện tại |
| `/brand-video <mô tả>` | Sửa nhanh, vd `/brand-video đổi hotline thành 0912 345 678` |
| `/brand-video logo <file>` | Đặt logo (tự xoá nền trắng nếu cần) |
| `/brand-video mau` · `font <file>` | Lấy màu từ logo · thêm font riêng |
| `/brand-video thuat-ngu <từ…>` | Thêm tên dịch vụ/sản phẩm để phụ đề viết đúng |
| `/brand-video khoi-phuc` | Quay lại brand/logo trước đó |
| `/cai-dat-video` | Cài / kiểm tra công cụ trên máy (máy mới, hoặc khi báo thiếu) |
| `/huong-dan-video` | Hướng dẫn này |

Ngoài lệnh, có thể nói tự nhiên: "dựng video peel da cho TikTok 30 giây", "làm video giống link này", "đổi logo sang góc phải", "lồng giọng cho video này".

## Có đối số → chỉ in phần tương ứng (ngắn gọn)
- `lenh` → bảng lệnh.
- `dung-video` → quy trình `/edit-video`:
  1. Chọn chế độ + nền tảng + nhóm footage.
  2. Plugin phân tích: ảnh lưới khung hình, phiên âm lời nói, **chấm điểm từng giây** (nét, rung, sáng, thao tác, mặt, lời) →
     danh sách **đoạn nổi bật** và đoạn nên tránh; đo tiếng ồn → gợi ý lọc ồn.
  3. Tự động: hỏi cách chọn phong cách (AI phân tích footage rồi chọn – có thể tạo phong cách riêng – hoặc bạn tự chọn),
     AI chọn hook, cảnh, nhạc, đồ hoạ → **bản tóm tắt để duyệt** → render.
     Thủ công: bạn chọn phong cách, thời lượng, nhạc, phụ đề; duyệt hook → bảng cảnh → bản nháp.
  4. Render (~1–2 phút/nền tảng), kiểm tra chất lượng, giao file trong `video-sua/<ten>/`
     (video từng nền tảng, `.srt`, ảnh bìa, `dang-bai.txt` caption + hashtag, `ban-dung.json`).
- `tu-anh` → dựng video khi không có video gốc, chỉ có ảnh:
  1. Bỏ ảnh (jpg, png, heic của iPhone, webp) vào một thư mục con của `video-goc`, vd `video-goc/khuyen-mai-t12/`. Video 15–30s
     cần ~8–15 ảnh, rộng ≥ 1080px, nét, đủ sáng. Có file thu âm giọng (.m4a/.mp3) thì để chung thư mục.
  2. `/edit-video` → chọn thư mục đó → chọn lời: giọng đọc Trúc Ly (AI viết lời, bạn duyệt), file thu âm (nếu có), hoặc chỉ nhạc + chữ.
  3. Mỗi ảnh được "làm động": phóng to/thu nhỏ chậm về mặt hoặc sản phẩm, trượt ngang/dọc; ảnh ngang trong khung dọc được giữ
     trọn trên nền mờ; ảnh sản phẩm nền trắng đặt trên nền màu; cặp ảnh trước/sau chia đôi khung hoặc vuốt chuyển.
  4. Có lời: phụ đề khớp lời, nhạc tự nhỏ lại khi nói. Đồ hoạ giá, % giảm, CTA, logo, màn kết như video thường.
  Muốn dùng giọng của chính mình: thu âm bằng điện thoại (nói chậm, rõ, chỗ yên tĩnh). Có thể trộn ảnh với vài đoạn video ngắn.
- `long-tieng` → giọng đọc tiếng Việt:
  1. Giọng mặc định là **Trúc Ly** (nữ miền Bắc), đọc tươi vui, nhanh; muốn đọc vừa phải hoặc nhẹ, chậm thì nói với AI. Phim nhiều nhân vật thì mỗi vai một giọng (nhân viên, bà, nam, nhân vật tí hon…).
  2. Video mới không có người nói → chọn "Giọng đọc Trúc Ly" trong `/edit-video`; video đã có → `/edit-video long-tieng <video>`.
  3. AI viết lời như đang nói chuyện, khớp từng giây với hình, nhấn vào từ quan trọng; máy đọc nhiều bản, tự nghe lại để bắt chữ sai rồi chọn bản hay nhất;
     nhạc tự nhỏ khi có lời. Có 14 biểu cảm như thở dài, ngạc nhiên, xuýt xoa; không có tiếng cười do máy làm (nghe gượng).
  4. Bản có giọng để trong thư mục `co-giong-doc`, bản gốc giữ nguyên. Muốn chèn nhạc trend thì xuất bản có giọng, không nhạc.
  5. Nên lồng: video giải thích, mẹo ngắn, phim có thoại. Không cần: footage đã có người nói, video hài câm, cảnh thư giãn, video chạy theo nhạc trend.
  6. Cài một lần bằng `/cai-dat-video` (~1,4GB ổ đĩa), chạy ngay trên máy, dùng được cho quảng cáo. Nên xem quy định gắn nhãn nội dung AI trước khi đăng.
- `phong-cach` → 7 phong cách có sẵn (`sang-trong`, `trend-tiktok`, `truoc-sau`, `quy-trinh`, `review-san-pham`,
  `khuyen-mai`, `cam-nhan-khach` – lấy mô tả từ overview) + cách tạo/sửa/thử/xoá; `/xu-huong-video` thêm phong cách từ trend đang hot. Phong cách tự tạo và bản đã chỉnh
  nằm trong `phong-cach/` của dự án; kết quả phân tích video mẫu lưu trong `video-mau/da-phan-tich.json` (không phân tích lại).
- `brand` → brand gồm: tên spa, hotline, địa chỉ, slogan, màu nhấn/nền/chữ, font tiêu đề/chữ, logo (vị trí, cỡ, độ đậm),
  từ điển thuật ngữ. Áp tự động vào logo trên video, đồ hoạ, phụ đề, màn kết, ảnh bìa. Sửa bằng `/brand-video`
  (mỗi lần sửa có lưu bản cũ trong `brand/_cu/`). Có thể sửa tay `brand/brand.yaml`. Video đã xuất không tự đổi → `/edit-video sua <ten>`.
- `thu-muc` → cây thư mục dự án:
  `video-goc` (footage, chia thư mục con theo video) · `video-mau` (video mẫu + `links.txt`) · `video-sua` (thành phẩm) ·
  `nhac-nen` (nhạc có bản quyền, tên theo mood: `nhe-nhang_`, `soi-dong_`, `sang-trong_`, `vui-tuoi_`) ·
  `brand` (brand.yaml, logo.png, fonts/, thuat-ngu.txt) · `phong-cach` (phong cách riêng) · `.work` (bộ nhớ tạm, xoá được; riêng `.work/giong-doc` nếu có là bộ giọng đọc, xoá thì phải cài lại).
  Plugin không bao giờ sửa/xoá footage, video mẫu, nhạc.
- `quay` → mẹo quay để AI dựng tốt: quay dọc 9:16; giữ máy chắc/tripod (cảnh rung bị chấm điểm thấp); đủ sáng;
  mỗi cảnh 3–10s; nói rõ, gần mic, tắt máy xông/quạt nếu được (có lọc ồn nhưng nguồn sạch vẫn tốt hơn); quay cận
  sản phẩm/texture/tay thao tác; cảnh trước–sau cùng góc, cùng ánh sáng; xin đồng ý khi quay mặt khách.
  iPhone: nên tắt Cài đặt → Camera → Quay video → "Video HDR" (plugin vẫn tự chuyển màu video HDR nhưng quay thường sẽ đẹp và
  dựng nhanh hơn). Video HEVC/H.265 dùng bình thường.
  Chụp ảnh: chụp dọc, chụp thêm vài ảnh cận chi tiết (da, texture, sản phẩm), để khoảng trống quanh chủ thể (để zoom/trượt).
- `loi` → xử lý sự cố: hook báo thiếu công cụ → `/cai-dat-video`; "đồ hoạ: dùng chữ thường" → HyperFrames lỗi, video
  vẫn dùng được, chạy lại `/cai-dat-video`; phụ đề sai tên riêng → `/brand-video thuat-ngu`; giọng đọc sai một chữ → nói chữ đó, AI đổi cách viết hoặc chọn bản đọc khác; tiếng ồn → lọc ồn trong
  `/edit-video` (mức nhẹ/vừa/mạnh); giọng bị méo sau lọc → hạ mức; render chậm → bình thường ~1–2 phút/nền tảng;
  cập nhật plugin → `/plugin` → Marketplaces → cập nhật.
