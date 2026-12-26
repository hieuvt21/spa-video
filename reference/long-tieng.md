# Lồng tiếng: nguyên tắc và cách làm

Giọng đọc tiếng Việt chạy ngay trên máy (VieNeu-TTS v3 Turbo), không gửi lời đi đâu. Công cụ: `<P>/scripts/voice.py`.
Bộ nguyên tắc này rút ra từ loạt 53 video đã lồng tiếng tháng 12/2026.

## 1. Mười nguyên tắc
1. **Giọng mặc định là Trúc Ly** (nữ miền Bắc) cho mọi video: người dẫn chuyện và nhân vật nữ chính. Chỉ đổi khi người dùng yêu cầu.
2. **Phim nhiều nhân vật thì mỗi vai một giọng**, dùng bảng mã giọng ở mục 3. Một nhân vật giữ đúng một giọng trong cả loạt phim.
   Video dài, video ngắn chỉ dùng Trúc Ly.
3. **Có giọng người thật thì ưu tiên giọng thật**: footage có lời nói, hoặc người dùng đã thu âm. Không lồng đè lên lời khách, lời nhân viên.
4. **Lời đọc không thay chữ trên màn hình.** Chữ là ý chính, lời nói thành câu trọn vẹn cho dễ nghe, có từ nối. Không đọc y nguyên từng gạch đầu dòng.
5. **Lời không thêm ý mới** so với chữ trên hình hoặc tài liệu nguồn, nhất là về y khoa. Từ ngữ rủi ro theo `quang-cao-my-pham.md`.
6. **Đúng lúc, đúng cảnh.** Lời vào khi chữ hoặc hình của ý đó hiện ra; lời thoại vào đúng lúc nhân vật mở miệng hoặc bong bóng thoại hiện.
   Thà bớt chữ chứ không đọc dồn: lời chiếm khoảng 40–70% thời lượng.
7. **Mỗi câu đọc nhiều bản, máy nghe lại từng bản**, chọn bản đúng chữ trước, rồi tới nhịp và nhấn nhá. Trộn xong thì nghe lại cả bản có nhạc,
   câu nào chưa rõ thì đổi bản khác. Không giao câu chỉ đọc một lần.
8. **Nhạc nhỏ hẳn khi có lời** (lời hơn nền từ 9 dB trở lên), lớn lại từ từ khi hết lời.
9. **Giữ bản gốc.** Bản có giọng ghi ra file riêng, hình giữ nguyên, bản không giọng vẫn còn để dùng khi cần.
10. **Không nhân bản giọng người thật** khi chưa có đồng ý của họ. Chỉ dùng giọng có sẵn của bộ giọng.

## 2. Video nào cần lồng
| Loại video | Lồng tiếng? |
|---|---|
| Video dài, giải thích, hướng dẫn, quy trình, hỏi đáp | Có, Trúc Ly dẫn cả bài |
| Video ngắn chạy chữ (mẹo, đúng hay sai, 3 việc cần làm) | Có. Muốn chèn nhạc trend trong app thì xuất bản có giọng, **không nhạc** |
| Phim hoạt hình có bong bóng thoại | Có, mỗi vai một giọng |
| Video dựng từ ảnh | Nên có; không thì nhạc và chữ |
| Footage có người nói | Không, giữ tiếng gốc |
| Video không cần lời: hài câm, cảnh spa thư giãn, trước và sau 10–15 giây, video chạy theo nhạc trend | Không |

Chưa rõ thì lồng thử và giữ cả bản không giọng, nói rõ trong bản tóm tắt.

## 3. Mã giọng
| Mã | Giọng | Dùng cho |
|---|---|---|
| (không ghi) hoặc `TL` | Trúc Ly | người dẫn, nhân vật nữ chính |
| `LA` | Ngọc Huyền | nhân viên spa, chuyên viên tư vấn |
| `BAN` | Quỳnh Anh | bạn bè, khách nữ |
| `BA` | Đoan Trang, hạ giọng | bà lớn tuổi |
| `AN` | Hải Đăng | nam trẻ |
| `ONG` | Phạm Tuyên | ông lớn tuổi |
| `NHI` | Quỳnh Anh, nâng giọng | nhân vật tí hon, vui nhộn (sợi lông, giọt nước, chim) |
| `XAU` | Minh Đức, hạ giọng | quái vật, tin đồn, nốt mụn |
| `MAY` | Mai Anh | máy chỉ đường, loa thông báo |

Người dùng muốn giọng chính khác: thêm dòng `= giong <tên giọng>` trong file lời.

## 4. File lời `.work/projects/<ten>/loi.txt`
Mỗi dòng là **một hơi đọc** (dưới 230 chữ cái, 1–4 câu liền ý), có mốc `[giây]` trước mỗi nhịp. Máy đọc liền cả dòng cho tự nhiên,
rồi tự cắt ở chỗ nghỉ và đặt từng nhịp vào đúng giây.
```
= loai ngan
= hinh video-sua/video-ngan/03-nan-mot-cai.mp4
[0.1] Nặn một cái là xong? [2.4] Khoan, dừng tay đã!
[5.0] Khi nặn, phần viêm có thể bị đẩy xuống sâu hơn, [9.2] mụn sưng to, và dễ để lại thâm.
LA: [13.0] Chị ơi, đắp khăn lạnh cho đỡ đau nhé!
[24.0>27.5] Hoa Mai Spa, số hai hai mốt, đường Nguyễn Trãi.
```
| Khai báo | Ý nghĩa |
|---|---|
| `= loai` | `ngan` (mặc định), `dai` (video dài, nhạc nhẹ), `phim` (nhiều nhân vật, có tiếng động): quyết định số bản đọc và cách hạ nhạc |
| `= hinh <video>` | lồng vào video đã xuất. Bỏ dòng này khi chỉ cần file giọng để dựng video mới |
| `= nen <file>` | nhạc/tiếng nền để trộn (mặc định là tiếng của video ở `= hinh`; `khong` = bỏ tiếng gốc) |
| `= ra <file>` | nơi ghi (mặc định: thư mục `co-giong-doc/` cạnh video gốc, cùng tên) |
| `= dai <giây>` | độ dài dòng thời gian khi không có `= hinh` |
| `= ban <số>` | số bản đọc ban đầu mỗi dòng (mặc định 2, phim 4) |

`[24.0>27.5]`: vào ở giây 24, phải xong trước 27,5. Không ghi thì hạn là mốc kế tiếp. Đổi mốc giây không phải đọc lại; đổi chữ thì chỉ dòng đó đọc lại.

**Lấy mốc giây:** từ `edit.json`/`--plan` (video mới), từ mã nguồn hoạt hình, hoặc xem lưới khung hình của video (video đã xuất).

## 5. Viết lời cho dễ nghe
- Trúc Ly đọc khoảng 5 tiếng mỗi giây, thêm 0,2 giây cho mỗi dấu phẩy và 0,4 giây khi hết câu. Nhịp 3 giây viết khoảng 12–14 tiếng.
- Câu ngắn, một ý. Ngắt bằng dấu phẩy, dấu chấm; hỏi và cảm thán để có nhấn nhá. Không dùng "..." (đọc bị lửng).
- Câu 1–3 tiếng ("Ơ!", "Khoan!") đặt chung dòng với câu bên cạnh; đứng một mình dễ bị đọc lạ.
- Giọng miền Bắc nên dùng từ miền Bắc: nhé, này, thế, đấy, ạ, mãi (không dùng nha, nè, vậy, đó, hoài).
- Mở đầu 3 giây là câu hỏi hoặc điều bất ngờ. Kết: tên spa, địa chỉ hoặc số điện thoại, một lời mời nhẹ; không đọc hết cả ba nếu chật giờ.
  Câu cuối phải đọc xong trước khi hết video khoảng 0,3–0,5 giây (công cụ tự cho vào sớm hơn khi còn chỗ), không để hình tắt giữa câu.
- Hai câu trái nghĩa với hình (hình ghi "Đi đi!" mà lời nói "Khoan!") là lỗi hay gặp nhất: luôn soát bằng lưới hình.

**Viết theo cách đọc** (`voice.py soat` tự nhắc):
| Trên màn hình | Trong lời |
|---|---|
| Mimi Spa (tên viết liền) | Mi Mi Spa |
| 0912.34.56.78 | không chín một hai, ba bốn, năm sáu, bảy tám |
| 221 Nguyễn Trãi | số hai hai mốt, đường Nguyễn Trãi |
| 70%, 2–3 tuần | bảy mươi phần trăm, hai đến ba tuần |
| SPF 50+, UVA, PA+++ | ét pê ép năm mươi, u vê a, pê a ba cộng |
| vitamin C, BHA, axit, urê, oxit | vitamin xê, bê hát a, a xít, u rê, ô xít |
| retinol, glycerin, laser, wax, peel, serum | để nguyên |

Phụ đề của video mới tự hiện lại chữ quen thuộc (tên spa trong brand, SPF 50, vitamin C, 70%, 500 ml, số điện thoại). Chữ khác muốn hiện một kiểu mà đọc một kiểu
thì ghi `{chữ hiện|cách đọc}`: `số {221|hai hai mốt}, đường Nguyễn Trãi`.

**Chữ hay bị đọc sai dù viết đúng.** Đo trên khoảng 1.900 bản đọc của Trúc Ly: cả bài chỉ khoảng 4% số tiếng bị nghe sai, nhưng dồn vào một số chữ.
Gặp các chữ này thì đổi từ ngay lúc viết, nhanh hơn đọc đi đọc lại (`soat` cũng tự nhắc):
| Chữ | Số lần sai | Đổi thành |
|---|---|---|
| chườm, thìa, tuýp, day | gần như lần nào cũng sai | đắp khăn lạnh; chừng này; kem; xoa nắn |
| hằn, trĩ, già, nheo (và nhíu), trông | khoảng 8/10 | sâu; bệnh trĩ; lão hoá, thêm tuổi; nhăn mắt lại; nhìn |
| dởm, xẹp, sần sùi, choáng | khoảng 7/10 | kém; lặn, bớt; thô, không mịn; chóng mặt |
| quấn, xuôi chiều, lác đác, hõm, soi gương | 5 đến 8/10 | lấy khăn thấm; theo chiều; rải rác; chỗ sâu; nhìn gương |
| bít (lỗ chân lông) | khoảng 4/10, dễ nghe thành chữ thô | tắc lỗ chân lông, lấp kín chân lông |
| ria, rạn, quầng, nhuộm, chừa, nang, phồng | 5 đến 8/10, khó thay chữ | giữ lại nhưng tăng số bản đọc (`= ban 5`), chọn bản rõ |
| nặn, sạm, sờ, rủ, nám, retinol ở **đầu câu** | chữ đầu câu hay bị nuốt | thêm chữ phía trước: càng nặn, da sạm đi, vết nám |

Bản đọc nào bị máy nghe ra chữ thô tục thì tự bị loại. Mọi bản đều sai cùng một chữ thì đổi chữ, đừng đọc thêm.

## 6. Các bước
```
python "<P>/scripts/voice.py" kiem-tra                    # máy đã cài bộ giọng chưa
python "<P>/scripts/voice.py" soat <loi.txt>              # sửa hết câu "dài quá" và chữ khó trước khi đọc
python "<P>/scripts/voice.py" lam <loi.txt> [...]         # chạy nền: đọc, nghe lại, chọn, xếp giờ, trộn, kiểm tra
```
Máy 4 nhân đời cũ mất khoảng 3–4 phút cho 30 giây lời, video dài 3 phút khoảng 10–15 phút. Nhiều file truyền chung một lệnh thì nhanh hơn chạy lẻ.

**Video mới** (dựng bằng `render.py`): bỏ `= hinh`, thêm `= dai`. Kết quả `loi.wav` đã có sẵn phụ đề đúng từng chữ, chỉ cần ghi vào `edit.json`:
```json
"voiceover": {"file": ".work/projects/<ten>/loi.wav", "start": 0}
```
Nhạc tự nhỏ khi có lời. Giây thật của từng nhịp nằm trong `giong-doc/lich.json` (`t`, `dl`): chỉnh độ dài cảnh theo đó, không bắt lời chạy theo cảnh.
Lời dài hơn cảnh thì kéo dài cảnh trước, rút lời sau.

**Video đã xuất**: có `= hinh`. Kết quả nằm trong `co-giong-doc/`, hình giữ nguyên từng điểm ảnh, tiếng chuẩn −14 LUFS.

## 7. Đọc kết quả và sửa
`lam` in các nhịp cần xem:
- **máy nghe ra khác: a→b**: `voice.py xem <loi.txt> "vài chữ"` xem các bản. Sai chính tả gần âm (triệt→chịt, dưỡng→giữ) thường là do máy nghe,
  bản khác nghe đúng thì `voice.py chon <loi.txt> "vài chữ" <số bản>`. Mọi bản đều sai cùng một chữ là do giọng đọc: **đổi chữ**.
- **khi có nhạc máy nghe ra: a→b**: câu nghe riêng thì rõ nhưng lẫn vào nhạc. `lam` đã tự thử các bản đọc khác và đổi sang bản rõ hơn (in "đổi N câu…", rồi ghép lại).
  Còn báo ở lần ghép thứ hai thì đổi chữ của câu đó, hoặc bỏ qua nếu chỉ khác dấu nhẹ (viền→viển, chà→trà).
- **phải đọc nhanh / vào muộn / đè câu sau / sát hết video**: rút lời hoặc dời mốc 0,2–0,5 giây.
- **hình cần nghỉ mà giọng đọc liền**: tách thành hai dòng.
- Xem `giong-doc/luoi.png` bằng Read: từng câu có đúng cảnh, đúng người nói không.
- `khớp dưới 90%`: không giao, tìm câu sai. Bình thường 95–100%.

Nói thật với người dùng: phần này máy tự soát phát âm và thời điểm, còn nghe có tự nhiên hay không thì cần tai người nghe.

## 8. Khi giao
- Nói rõ: giọng nào, nhạc gì, bản nào không nhạc, bản không giọng còn ở đâu.
- Quyền dùng: bộ giọng VieNeu-TTS v3 Turbo dùng được cho video quảng cáo và kiếm tiền, không mất phí
  (Apache-2.0, https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo). Không dùng bản 0.3B (cấm thương mại).
- Giọng do máy tạo: nhắc người dùng một lần nên xem quy định gắn nhãn nội dung AI (Nghị định 142/2026) và mục "nội dung do AI tạo" của
  TikTok, Facebook, YouTube trước khi đăng.
