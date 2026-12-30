---
name: edit-video
description: Dựng video ngắn hoàn chỉnh cho Spa / làm đẹp / mỹ phẩm từ footage tự quay hoặc từ ẢNH (video-goc) – chế độ Tự động hoặc Thủ công, phụ đề tiếng Việt, giọng đọc tiếng Việt (Trúc Ly), nhạc, phong cách, đồ hoạ HyperFrames, xuất cho TikTok/Reels và Facebook. Cũng dùng để lồng tiếng cho video đã có. Dùng khi người dùng gõ /edit-video, muốn edit, dựng, cắt ghép video từ footage, hoặc muốn lồng tiếng, lồng giọng, thêm giọng đọc, thuyết minh cho video.
argument-hint: "[tu-dong|thu-cong|sua <ten>|long-tieng <video>] [nen-tang] [phong-cach]"
---

# /edit-video – dựng video Spa

Luôn trả lời bằng **tiếng Việt**, ngắn gọn, dễ hiểu với người không chuyên.

## 0. Chuẩn bị (không hỏi người dùng)
- `P` = thư mục plugin = hai cấp trên thư mục của skill này (thư mục chứa `scripts/`, `styles/`, `reference/`).
  Mọi script: `python "<P>/scripts/<ten>.py" ...`, chạy **trong thư mục dự án** (thư mục có `video-goc`).
- Nếu thư mục hiện tại không phải dự án video, hoặc hook báo máy còn thiếu công cụ → nói người dùng chạy `/cai-dat-video` rồi dừng.
- Chạy `python "<P>/scripts/overview.py"` để biết: nhóm footage, nhạc, phong cách (có sẵn + tự tạo), brand.
- `video-goc` trống → hướng dẫn bỏ footage vào (có thể chia thư mục con cho từng video) rồi dừng.
- Brand chưa điền → nhắc **một lần** (không chặn): gõ `/brand-video` để điền tên, hotline, logo, màu.

**Đối số** (bỏ qua câu hỏi tương ứng nếu đã có): `tu-dong` / `thu-cong`; nền tảng `tiktok`, `facebook`, `ca-hai`, `vuong`, `ngang`;
tên phong cách; `sua <ten>` = sửa video đã dựng (xem mục 6); `long-tieng <video|thư mục>` = lồng giọng đọc cho video đã xuất (xem mục 7, bỏ qua menu).

## 1. Menu đầu tiên – một hộp AskUserQuestion
Hỏi trong **một** lần gọi (bỏ câu đã có đối số / câu thừa):
1. **Chế độ** (header "Chế độ"): `Tự động (Recommended)` – AI tự chọn mọi thứ, bạn duyệt bản tóm tắt trước khi render · `Thủ công` – bạn chọn phong cách, thời lượng, nhạc, phụ đề và duyệt từng bước.
2. **Nền tảng** (header "Xuất cho", multiSelect): `TikTok / Reels / Shorts – dọc 9:16 (Recommended)` · `Facebook bảng tin – 4:5` · `Vuông 1:1` · `Ngang 16:9 (YouTube)`.
   Chỉ render đúng các nền tảng được chọn. Map: tiktok, facebook-feed, vuong, ngang.
3. **Footage** (chỉ khi có >1 nhóm): tối đa 4 nhóm, ưu tiên nhóm **chưa xuất**; mô tả = số video/ảnh + tổng giây. Nhóm khác: gõ ở "Other".
4. **Lời đọc** (CHỈ khi footage không có người nói: nhóm ảnh – `loai` = `anh` trong overview – hoặc cảnh quay không lời; header "Lời đọc"):
   `Giọng đọc Trúc Ly (Recommended)` – viết lời, máy đọc giọng nữ miền Bắc, có phụ đề · `Chỉ nhạc + chữ`.
   Nhóm có file thu âm (`so_thu_am` > 0) → thêm `Dùng file thu âm làm lời (Recommended)` lên đầu (giọng thật luôn được ưu tiên).
   Chưa biết footage có lời hay không → hỏi sau mục 2. Footage có người nói → giữ tiếng gốc, không hỏi.
   Máy chưa cài giọng đọc (`voice.py kiem-tra`) → vẫn đưa lựa chọn, nói rõ cần cài một lần bằng `/cai-dat-video`; người dùng chưa muốn cài thì làm nhạc + chữ.
   Nguyên tắc lồng tiếng: `<P>/reference/long-tieng.md` (đọc trước khi viết lời).

Tên video (`<ten>`): slug không dấu từ tên nhóm footage (vd `peel-da-thang-12`).

### 1b. Chọn cách chọn phong cách (chỉ chế độ TỰ ĐỘNG; bỏ qua nếu đối số đã có tên phong cách)
Ngay sau menu 1, một AskUserQuestion (header "Phong cách"):
- `AI phân tích footage rồi chọn (Recommended)` – xem footage trước, rồi chọn phong cách hợp nhất trong tất cả phong cách
  (có sẵn, tự tạo, từ xu hướng); nếu không có cái nào thật sự hợp thì tạo phong cách riêng cho video này.
- `Tôi chọn trong danh sách` – hỏi tiếp ngay (trước khi phân tích) một AskUserQuestion: 4 phong cách (ưu tiên phong cách
  tự tạo / xu hướng mới nhất, rồi `sang-trong`, `trend-tiktok`, `truoc-sau`; description = `mo_ta`), trong câu hỏi liệt kê
  **tên mọi phong cách còn lại** để gõ ở "Other". Phong cách đã chọn được giữ cố định ở 3A.

## 2. Phân tích footage (cả hai chế độ)
```
python "<P>/scripts/analyze.py" <thư-mục-nhóm>
python "<P>/scripts/transcribe.py" <thư-mục-nhóm>      # tổng > 2 phút: chạy nền, làm việc khác trong lúc chờ
python "<P>/scripts/highlights.py" <thư-mục-nhóm>      # SAU transcribe: chấm điểm từng giây, tìm đoạn nổi bật
```
- **Chọn cảnh bắt đầu từ danh sách ĐOẠN NỔI BẬT** (in ra + ảnh `.work/highlights.jpg` – xem bằng Read; chi tiết
  `.work/highlights.json`). Mỗi đoạn có `in`/`out` đã bám mép từ, điểm 0–100, nhãn (nét, ổn định, có thao tác, có mặt,
  có lời, lia máy, tĩnh) và lời nói trong đoạn → dùng làm `clips[].in/out` (được phép rút ngắn/nới nhẹ).
  - Hook 3s đầu: ưu tiên đoạn điểm cao có "có thao tác"/"có mặt", hoặc câu nói mạnh nhất.
  - Câu nói quan trọng nằm trong đoạn điểm thấp (vd hơi rung) vẫn có thể dùng – nêu lý do trong tóm tắt.
  - **NÊN TRÁNH** (mờ, rung, tối, cháy sáng): không dùng, trừ khi không còn cảnh thay thế (khi đó nói rõ trong tóm tắt).
  - Footage không lời (B-roll): chọn gần như hoàn toàn theo điểm + ảnh lưới; cắt đoạn 1.5–3s theo nhịp nhạc.
  - Trong bảng cảnh của bản tóm tắt, ghi điểm đoạn đã chọn (vd "84đ") để người dùng thấy lý do.
- **Xem mọi ảnh lưới** in ra (Read) để hiểu nội dung (điểm số không biết cảnh nào "đẹp" về thẩm mỹ hay đúng chủ đề). Ô ghi `mm:ss`, `S` = độ sáng, `N` = độ nét. Ghi chú: cảnh đẹp, cảnh lỗi (mờ N thấp, tối S<50, rung, bừa bộn), cảnh lộ mặt khách.
- Đọc `transcript.txt` (đường dẫn trong `work_dir` của `.work/analysis.json`). Sửa lỗi chính tả trong `transcript.json` (trường `w`) trước khi render.
- **Tiếng ồn**: analyze in `ồn nền … dB → nên lọc ồn mức '<muc>'` (máy xông, quạt, điều hoà). Clip có gợi ý → đặt
  `"denoise": "<muc>"` cho clip đó (nhiều clip cùng ồn → đặt ở mục chung) và nêu trong bản tóm tắt ("Lọc ồn: vừa – có tiếng máy xông").
  transcribe.py tự phiên âm trên bản đã lọc. Nghe thử: `python "<P>/scripts/denoise.py" <clip> --nghe 5 10` (đưa người dùng 2 file trước/sau).
  Giọng nghe "khô/méo" → hạ mức (`manh` → `vua` → `nhe`). Lọc ồn không xử lý được tiếng người khác nói chen.
- Clip có `HDR-HLG`/`HDR-PQ` (iPhone quay HDR): plugin tự chuyển sang màu thường khi phân tích và dựng – không cần làm gì;
  ghi một dòng trong bản tóm tắt ("Video HDR – đã tự chuyển màu") và nhắc mẹo tắt Video HDR trên iPhone (một lần).
- Footage ngang nhưng xuất dọc: dùng `mat_nguoi.focus_x/focus_y` gợi ý để giữ mặt/sản phẩm trong khung.
- Nhạc đã chọn + phong cách nhịp nhanh → `python "<P>/scripts/beats.py" <file-nhạc>` và đặt điểm cắt gần phách.

## 2b. Dựng từ ẢNH (nhóm chỉ có ảnh, hoặc ảnh xen video)
- `analyze.py` nhận ảnh jpg/png/webp/heic (ảnh iPhone), tự xoay theo EXIF. Ảnh lưới chung: `.work/anh_sheet_XX.jpg` (ô ghi `#số tên-file`)
  → **xem bằng Read** để hiểu từng ảnh (trước/sau? sản phẩm? không gian? khách?). Dòng in ra có kích thước, `ẢNH NHỎ` (<1080px – tránh zoom mạnh,
  ưu tiên `fit: "nen"`/`blur`), vị trí mặt người (`focus_x/focus_y`). Không chạy `highlights.py` cho ảnh.
- **Cảnh ảnh** trong `clips`: `{"src": "video-goc/nhom/a.jpg", "duration": 2.5, "motion": "zoom-in", "focus_x": .., "focus_y": ..}` –
  chi tiết `reference/edit-json.md`. Quy tắc chọn:
  - Thời lượng mỗi ảnh: nhịp nhanh 1.2–2s, sang trọng 2.5–4s; 15–30s cần ~8–15 ảnh. Ít ảnh → mỗi ảnh lâu hơn + đổi kiểu chuyển động; không lặp ảnh liền nhau.
  - `motion`: đổi luân phiên giữa các cảnh (zoom-in → pan → zoom-out…); ảnh có mặt người / chi tiết da → `zoom-in` với focus vào mặt;
    ảnh không gian spa → `pan-left/right`; ảnh chữ/bảng giá → `none`. `auto` = tự xoay vòng.
  - `fit`: `auto` (mặc định – ảnh gần tỉ lệ khung thì phủ kín, ảnh ngang trong khung dọc thì giữ trọn ảnh trên nền mờ);
    ảnh sản phẩm nền trắng / PNG trong suốt → `"fit": "nen", "nen": "#FFFFFF"` (hoặc `"brand"` = màu nền brand).
  - **Trước / sau**: cặp ảnh → một cảnh có `split` (chia đôi khung) + đồ hoạ `before-after`, HOẶC hai cảnh liền nhau với
    `"transition": "wipeleft"` (vuốt chuyển) + nhãn TRƯỚC / SAU. Ảnh trước/sau phải cùng góc chụp – không cùng thì báo người dùng.
  - Chuyển cảnh giữa ảnh: `fade`/`smoothleft`/`wipeleft`/`zoomin` (xfade) hoặc `cut` theo phách nhạc (`beats.py`).
- **Âm thanh** (theo câu hỏi 4 ở menu):
  - *Giọng đọc Trúc Ly*: làm theo mục 2c.
  - *File thu âm*: chạy `transcribe.py <file-thu-âm>` (có lọc ồn như video) → đọc transcript, sửa chính tả
    → `"voiceover": {"file": ..., "start": 0.2}` (thêm `"denoise": "vua"` nếu ồn; `in`/`out` để bỏ khoảng lặng/câu vấp đầu-cuối).
    Chia `duration` ảnh theo mốc từng câu trong transcript để mỗi câu rơi vào ảnh minh hoạ đúng ý; tổng thời lượng ảnh ≥ lời + 0.5s.
  - *Chỉ nhạc + chữ*: không có phụ đề lời nói → ý chính truyền bằng đồ hoạ (`title`, `tag`, `step`, `price`, `cta`) – mỗi ảnh 1 dòng chữ ngắn,
    không quá 3–4 khối chữ trong 15s.
  - Luôn có nhạc nền (nhạc tự giảm khi có lời).
- Ảnh xen video: dùng chung `clips`; cảnh video vẫn chọn theo highlights như mục 2.

## 2c. Giọng đọc Trúc Ly (video không có người nói)
Đọc `<P>/reference/long-tieng.md` trước. Tóm tắt:
1. Xếp cảnh và chữ trên màn hình trước, rồi viết `.work/projects/<ten>/loi.txt`: mỗi nhịp một mốc `[giây]` trùng lúc chữ hoặc hình đó hiện.
   **Ưu tiên giọng tươi vui, nhanh** (kiểu đọc `vui`, đã là mặc định): lời viết vui, hỏi rồi đáp, câu ngắn.
   Lời viết như đang nói chuyện (ít dấu phẩy, có từ đệm, dấu `*từ khoá*` ở chỗ cần nhấn), không đọc y nguyên chữ trên hình,
   không thêm ý mới về y khoa; lời chiếm khoảng 40–70% thời lượng. Biểu cảm chỉ dùng 14 kiểu `~tên:` ở mục 5b của `long-tieng.md`, 2–3 chỗ mỗi video, không chèn tiếng cười.
2. `voice.py soat <loi.txt>` → sửa câu dài quá, chữ khó, chỗ ngắt vụn, chỗ nhấn. Bản tóm tắt để duyệt (3A) hoặc bảng cảnh (3B) phải có cột lời đọc.
3. Được duyệt → `voice.py lam <loi.txt>` (chạy nền). Xử lý các nhịp máy báo cần xem (mục 7 của tài liệu).
4. `edit.json`: `"voiceover": {"file": ".work/projects/<ten>/loi.wav", "start": 0}`; chỉnh độ dài cảnh theo giây thật trong
   `giong-doc/lich.json`. Phụ đề và việc hạ nhạc tự chạy. Không đặt `denoise` cho giọng này.

## 3A. Chế độ TỰ ĐỘNG
0. **Phong cách**:
   - Người dùng đã chọn ở 1b → dùng đúng phong cách đó.
   - "AI phân tích footage rồi chọn" → sau mục 2, làm **phân tích phong cách**:
     1. Nhận định footage: loại nội dung (không gian / liệu trình / trước–sau / review sản phẩm / khuyến mãi / cảm nhận khách /
        quy trình), có lời hay chỉ hình, lượng đoạn nổi bật và độ dài trung bình (nhịp tự nhiên), có cảnh trước–sau cùng góc,
        màu & ánh sáng footage (ấm/lạnh, sáng/tối – từ ảnh lưới), năng lượng (thao tác nhanh hay chậm, thư giãn).
     2. Đọc mọi phong cách (`overview.py` + file style của từng cái, kể cả `phong-cach/*/style.yaml` có `nguon.loai: xu-huong`)
        và chấm mức hợp 0–10 theo `hop_voi`, `nhip.do_dai_canh`/`tong_thoi_luong` so với footage, `huong_dan` có dựng được
        với footage này không (vd `truoc-sau` cần cảnh trước & sau; `cam-nhan-khach` cần lời nói).
     3. Điểm cao nhất ≥ 7 → dùng phong cách đó. Không có cái nào ≥ 7 → **tạo phong cách riêng** `phong-cach/<ten>-ai/style.yaml`
        (`extends` phong cách điểm cao nhất, chỉnh `nhip`, `grade` cho hợp màu footage, `captions`, `huong_dan`; theo
        `<P>/reference/style-yaml.md`; `mo_ta` nêu "tạo tự động cho video <ten>").
     4. Trong bản tóm tắt ghi: phong cách đã chọn + điểm + lý do, 2 phong cách xếp sau (điểm) và vì sao không chọn;
        nếu tạo mới thì nói rõ khác phong cách gốc ở đâu. Nút "Đổi phong cách" ở bước duyệt vẫn dùng được.
1. AI tự chọn (dựa trên nội dung footage + mục `hop_voi`, `nhip`, `huong_dan` của phong cách đã chọn – đọc file style):
   thời lượng (TikTok 15–35s; Facebook 20–60s; nằm trong `nhip.tong_thoi_luong`) · hook 3 giây đầu ·
   thứ tự cảnh · câu giữ/bỏ · khối đồ hoạ (`khoi_do_hoa`) · nhạc theo `music.mood` (tiền tố tên file trong `nhac-nen`) · CTA.
2. Viết `.work/projects/<ten>/edit.json` (xem `<P>/reference/edit-json.md`), `targets` = các nền tảng đã chọn.
   Chạy `render.py <edit.json> --plan` để kiểm tra thời lượng.
3. **Hiện bản tóm tắt để duyệt** (bắt buộc, trước khi render):
   ```
   ## Bản dựng đề xuất: <ten>
   - Phong cách: <ten> (<điểm>/10) – vì <lý do ngắn>; đã cân nhắc: <ten2> (<điểm>), <ten3> (<điểm>)
   - Xuất: TikTok 9:16 (+ Facebook 4:5) · thời lượng ~XXs · nhạc: <file> (vì ...) · phụ đề: <kiểu> · lời: <giọng đọc Trúc Ly | tiếng gốc | file thu âm | không>
   - Hook 3s đầu: "<chữ trên màn hình>" + cảnh <mô tả>
   | # | Thời điểm | Cảnh (clip, giây gốc) | Nội dung / lời nói | Đồ hoạ |
   - Đã bỏ: <câu vấp / cảnh mờ ...>
   - CTA cuối: ...
   - ⚠ Lưu ý: <từ ngữ rủi ro / lộ mặt khách / nhạc ...> (nếu có)
   ```
   Rồi AskUserQuestion "Duyệt bản dựng?": `Render luôn (Recommended)` · `Xem bản nháp trước` · `Đổi phong cách`
   (góp ý khác: gõ ở "Other"). Có góp ý → sửa edit.json → hiện lại tóm tắt (chỉ phần thay đổi).
4. Được duyệt → **chạy thẳng đến hết, không hỏi thêm**: mục 4 → 5.

## 3B. Chế độ THỦ CÔNG
1. **Hộp 2** – một AskUserQuestion, 4 câu:
   - **Phong cách**: `Để AI chọn (Recommended)` + 3 phong cách hợp nhất với footage (mô tả ngắn). Trong câu hỏi liệt kê
     tên mọi phong cách khác (kể cả tự tạo) để người dùng gõ ở "Other".
   - **Thời lượng**: `~15 giây` · `~30 giây (Recommended cho TikTok)` · `~60 giây` · `AI chọn theo nội dung`.
   - **Nhạc**: `AI chọn theo phong cách (Recommended)` · `Không dùng nhạc` · tối đa 2 file cụ thể trong `nhac-nen`.
     (Nếu `nhac-nen` trống: `Không dùng nhạc` · `Tôi sẽ thêm nhạc sau`.)
   - **Phụ đề**: `Theo phong cách (Recommended)` · `Karaoke từng từ` · `Cả câu` · `Không phụ đề`.
2. Phân tích (mục 2, và 2b nếu có ảnh).
3. **Điểm duyệt 1 – Hook**: AskUserQuestion với 3 phương án mở đầu (label ngắn; mô tả = chữ trên màn hình + cảnh dùng).
4. **Điểm duyệt 2 – Bảng cảnh**: hiện bảng như mẫu ở 3A, hỏi `Đồng ý (Recommended)` · `Xem bản nháp` · (sửa: "Other").
5. **Điểm duyệt 3 – Bản nháp**: `render.py <edit.json> --preview` → đưa đường dẫn file nháp
   (`.work/render/<ten>/<nen-tang>-nhap/...`) + xem ảnh lưới `qa.py` của bản nháp; hỏi `Xuất bản chính (Recommended)` · sửa ("Other").
6. Xuất bản chính: mục 4 → 5.

## 4. Render + kiểm tra
```
python "<P>/scripts/render.py" .work/projects/<ten>/edit.json      # mọi nền tảng trong targets
python "<P>/scripts/qa.py"                                         # kiểm tra mọi file vừa xuất
```
- Render mất ~1–2 phút mỗi nền tảng cho video 30s (đồ hoạ HyperFrames chiếm phần lớn) → chạy nền nếu dài.
- **Xem ảnh lưới QA**: chữ tràn/che mặt/sai chính tả, chữ trong vùng an toàn (TikTok: tránh 22% dưới và cạnh phải),
  màu, logo. Lỗi → sửa edit.json → render lại nền tảng đó (`--targets`). Không quá 2 vòng tự sửa; còn lỗi thì báo người dùng.
- Dòng `[đồ hoạ: dùng chữ thường]` = HyperFrames lỗi, video vẫn dùng được; báo người dùng và gợi ý `/cai-dat-video`.

## 5. Bàn giao (thư mục `video-sua/<ten>/`)
1. Ảnh bìa: `python "<P>/scripts/thumbnail.py" video-sua/<ten>/<ten>_tiktok.mp4 --t <giây khung đẹp nhất> --title "<hook>"`.
2. Ghi `video-sua/<ten>/dang-bai.txt`:
   - **TikTok/Reels**: 1 câu caption ngắn có hook + 3–5 hashtag (#spa #chamsocda #lamdep + hashtag địa phương/dịch vụ).
   - **Facebook**: 3–5 câu, lợi ích, ưu đãi (nếu có), CTA + hotline/địa chỉ từ brand.yaml, 2–3 hashtag.
   - Không dùng từ ngữ rủi ro (xem `<P>/reference/quang-cao-my-pham.md`).
3. Sao chép `edit.json` vào `video-sua/<ten>/ban-dung.json` (để sửa lại sau).
4. Báo người dùng: danh sách file (đường dẫn), thời lượng, phong cách, nhạc, các lưu ý. Gợi ý: sửa bằng `/edit-video sua <ten>`.

## 6. Sửa video đã dựng: `/edit-video sua <ten>`
Đọc `.work/projects/<ten>/edit.json` (hoặc `video-sua/<ten>/ban-dung.json`), hỏi cần sửa gì (nếu chưa nói),
sửa, hiện phần thay đổi, render lại đúng nền tảng cần, QA, cập nhật bàn giao.

## 7. Lồng tiếng cho video đã xuất: `/edit-video long-tieng <video|thư mục>`
Làm theo `<P>/reference/long-tieng.md`:
1. Xem từng video (ảnh lưới + chữ trên hình; có `ban-dung.json`/mã nguồn thì lấy mốc giây từ đó). Thư mục nhiều video → tự chọn video cần lồng
   theo bảng "Video nào cần lồng", báo người dùng video nào bỏ qua và vì sao.
2. Viết `loi.txt` cho mỗi video (có `= hinh <video>`), `voice.py soat`, rồi `voice.py lam` (truyền chung nhiều file, chạy nền).
3. Xem `giong-doc/luoi-<tên file lời>.png` của từng video: lời đúng cảnh, đúng người nói. Sửa các nhịp máy báo, chạy lại (chỉ câu đổi mới đọc lại).
4. Bản có giọng nằm trong `co-giong-doc/` cạnh video gốc; bản gốc giữ nguyên. Video có người nói sẵn thì không lồng đè.

## Quy tắc
- **Không bao giờ** sửa/xoá file trong `video-goc`, `video-mau`, `nhac-nen`, `brand` (brand chỉ sửa qua `/brand-video`; phong cách qua `/phong-cach-video sua`).
- Rà nội dung theo `<P>/reference/quang-cao-my-pham.md`; cảnh báo ở bản tóm tắt, không tự ý giữ câu rủi ro.
- Khách lộ mặt: hỏi đã có đồng ý chưa (một lần, trong bản tóm tắt).
- Giọng đọc mặc định là **Trúc Ly, đọc tươi vui, nhanh**, dùng cho mọi video cần lời mà không có người nói; phim nhiều nhân vật thì mỗi vai một giọng.
  Không nhân bản giọng người thật khi chưa có đồng ý. Khi giao, nhắc một lần việc gắn nhãn nội dung AI.
- Thời gian clip (`in`/`out`) theo file gốc; thời gian `graphics`/`texts` theo video thành phẩm (dựa vào `--plan`).
- Video 9:16 là chuẩn; khi xuất thêm 4:5 dùng cùng edit.json (render tự cắt khung theo `focus_x/focus_y`).
  Cảnh chỉ hợp 1 nền tảng: `"only": ["tiktok"]`.
- Lỗi script: đọc stderr; đồ thị ffmpeg ở `.work/render/<ten>/<nen-tang>/graph.txt`, đồ hoạ ở `.../hf/index.html`.
