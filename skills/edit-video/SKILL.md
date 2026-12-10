---
name: edit-video
description: Dựng video ngắn hoàn chỉnh cho Spa / làm đẹp / mỹ phẩm từ footage tự quay hoặc từ ẢNH (video-goc) – chế độ Tự động hoặc Thủ công, phụ đề tiếng Việt, nhạc, phong cách, đồ hoạ HyperFrames, xuất cho TikTok/Reels và Facebook. Dùng khi người dùng gõ /edit-video hoặc muốn edit, dựng, cắt ghép video từ footage.
argument-hint: "[tu-dong|thu-cong|sua <ten>] [nen-tang] [phong-cach]"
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
tên phong cách; `sua <ten>` = sửa video đã dựng (xem mục 6).

## 1. Menu đầu tiên – một hộp AskUserQuestion
Hỏi trong **một** lần gọi (bỏ câu đã có đối số / câu thừa):
1. **Chế độ** (header "Chế độ"): `Tự động (Recommended)` – AI tự chọn mọi thứ, bạn duyệt bản tóm tắt trước khi render · `Thủ công` – bạn chọn phong cách, thời lượng, nhạc, phụ đề và duyệt từng bước.
2. **Nền tảng** (header "Xuất cho", multiSelect): `TikTok / Reels / Shorts – dọc 9:16 (Recommended)` · `Facebook bảng tin – 4:5` · `Vuông 1:1` · `Ngang 16:9 (YouTube)`.
   Chỉ render đúng các nền tảng được chọn. Map: tiktok, facebook-feed, vuong, ngang.
3. **Footage** (chỉ khi có >1 nhóm): tối đa 4 nhóm, ưu tiên nhóm **chưa xuất**; mô tả = số video/ảnh + tổng giây. Nhóm khác: gõ ở "Other".
4. **Âm thanh** (CHỈ khi nhóm footage là ảnh – `loai` = `anh` trong overview, hoặc ảnh + video không lời; header "Âm thanh"):
   `Giọng đọc AI + nhạc (Recommended)` – AI viết kịch bản, đọc bằng giọng tiếng Việt, phụ đề khớp giọng ·
   `Chỉ nhạc + chữ` · `Tôi có file thu âm` (file .mp3/.m4a/.wav để trong cùng thư mục ảnh). Xem mục 2b.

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
  - *Giọng đọc AI*: viết kịch bản 1 câu / 1 ý, câu ngắn (≤ 15 chữ), văn nói, có hook ở câu đầu và CTA ở câu cuối; theo quy tắc
    quảng cáo (không "trị dứt điểm", "100%"…). Đưa kịch bản vào bản tóm tắt để duyệt. Tạo giọng:
    `python "<P>/scripts/tts.py" --ten <ten> --giong nu|nam --toc +8% --file .work/projects/<ten>/kich-ban.txt`
    (viết kịch bản vào file đó trước; mỗi dòng một câu). Lệnh in **mốc từng câu** → chia `duration` ảnh để mỗi câu rơi vào ảnh
    minh hoạ đúng ý; tổng thời lượng ảnh ≥ giọng đọc + 0.5s. Đặt `"voiceover": {"file": "<đường dẫn in ra>", "start": 0.2}`.
    Phụ đề tạo tự động từ kịch bản (đúng chính tả). Cần Internet; kịch bản được gửi đến dịch vụ đọc của Microsoft.
    Lỗi kết nối → thử lại, đổi giọng, hoặc chuyển sang "Chỉ nhạc + chữ".
  - *Tự thu âm*: `transcribe.py <file-thu-âm>` (có lọc ồn như video) → sửa chính tả transcript → `"voiceover": {"file": ..., "start": 0}`
    (thêm `"denoise": "vua"` nếu ồn; `in`/`out` để cắt bớt đầu/cuối).
  - *Chỉ nhạc + chữ*: không có phụ đề lời nói → ý chính truyền bằng đồ hoạ (`title`, `tag`, `step`, `price`, `cta`) – mỗi ảnh 1 dòng chữ ngắn,
    không quá 3–4 khối chữ trong 15s.
  - Luôn có nhạc nền (nhạc tự giảm khi có giọng đọc).
- Ảnh xen video: dùng chung `clips`; cảnh video vẫn chọn theo highlights như mục 2.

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
   - Xuất: TikTok 9:16 (+ Facebook 4:5) · thời lượng ~XXs · nhạc: <file> (vì ...) · phụ đề: <kiểu>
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
   - Dựng từ ảnh + giọng đọc AI: thay câu **Phụ đề** bằng **Giọng đọc**: `Giọng nữ, tốc độ vừa (Recommended)` · `Giọng nữ, nhanh (+15%)` ·
     `Giọng nam, tốc độ vừa` · `Giọng nam, nhanh (+15%)`. Sau phân tích, thêm **điểm duyệt kịch bản** (hiện kịch bản từng câu +
     ảnh minh hoạ cho mỗi câu; `Đồng ý (Recommended)` · sửa ở "Other") trước điểm duyệt 1.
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

## Quy tắc
- **Không bao giờ** sửa/xoá file trong `video-goc`, `video-mau`, `nhac-nen`, `brand` (brand chỉ sửa qua `/brand-video`; phong cách qua `/phong-cach-video sua`).
- Rà nội dung theo `<P>/reference/quang-cao-my-pham.md`; cảnh báo ở bản tóm tắt, không tự ý giữ câu rủi ro.
- Khách lộ mặt: hỏi đã có đồng ý chưa (một lần, trong bản tóm tắt).
- Thời gian clip (`in`/`out`) theo file gốc; thời gian `graphics`/`texts` theo video thành phẩm (dựa vào `--plan`).
- Video 9:16 là chuẩn; khi xuất thêm 4:5 dùng cùng edit.json (render tự cắt khung theo `focus_x/focus_y`).
  Cảnh chỉ hợp 1 nền tảng: `"only": ["tiktok"]`.
- Lỗi script: đọc stderr; đồ thị ffmpeg ở `.work/render/<ten>/<nen-tang>/graph.txt`, đồ hoạ ở `.../hf/index.html`.
