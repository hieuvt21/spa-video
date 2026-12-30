# Lồng tiếng: nguyên tắc và cách làm

Giọng đọc tiếng Việt chạy ngay trên máy (VieNeu-TTS v3 Turbo), không gửi lời đi đâu. Công cụ: `<P>/scripts/voice.py`.
Bộ nguyên tắc này rút ra từ loạt 53 video đã lồng tiếng tháng 12/2026 (làm hai lượt, lượt sau theo cách nói tự nhiên ở mục 5).

## 1. Mười ba nguyên tắc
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
11. **Viết như đang nói chuyện** (mục 5). Lời viết quyết định phần lớn việc giọng nghe giống người hay giống máy.
12. **Chỉ dùng 14 biểu cảm chủ dự án đã nghe và chọn** (mục 5b). Tiếng cười các kiểu, "hì hì", giọng thì thầm, hắng giọng do máy làm đều đã bị loại vì nghe gượng: không dùng.
    Cảm xúc vẫn chủ yếu nằm ở lời, chỗ nhấn và nhịp nghỉ.
    **Phụ đề chỉ hiện lời nói**, không hiện chữ tả biểu cảm hay tiếng động như "(thở dài)", "[cười]". Công cụ tự bỏ các chữ này, kể cả khi máy phiên âm ghi ra.
13. **Ưu tiên giọng tươi vui, nhanh** cho mọi video. Đây là kiểu đọc mặc định `vui`, không cần khai báo, không cần hỏi lại.
    Lời cũng phải viết vui: hỏi rồi đáp, câu ngắn, có chỗ nhấn mạnh. Chỉ đổi sang `= doc vua` hoặc `= doc nhe` khi người dùng yêu cầu.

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
Phim cần thêm vai: `= vai <MÃ> <tên giọng> [nửa cung] [tốc độ]`, mã 2 đến 4 chữ hoa. Ví dụ `= vai RIA Thiện Minh -1 0.97` rồi viết `RIA: [5.4] Xin chào quý cô!`

## 4. File lời `.work/projects/<ten>/loi.txt`
Mỗi dòng là **một hơi đọc** (dưới 230 chữ cái, 1–4 câu liền ý), có mốc `[giây]` trước mỗi nhịp. Máy đọc liền cả dòng cho tự nhiên,
rồi tự cắt ở chỗ nghỉ và đặt từng nhịp vào đúng giây.
```
= loai ngan
= hinh video-sua/video-ngan/03-nan-mot-cai.mp4
[0.1] Cứ nặn một cái là xong chứ gì? [2.6] Khoan, dừng tay đã nào!
[5.0] Càng nặn thì ổ viêm càng bị đẩy *xuống sâu hơn* đấy. [9.2] Thế là mụn sưng to rồi *để lại thâm* luôn.
LA: [13.0] Chị ơi, đắp khăn lạnh cho đỡ đau nhé!
[24.0>27.5] Hoa Mai Spa ở số hai hai mốt Nguyễn Trãi.
```
| Khai báo | Ý nghĩa |
|---|---|
| `= loai` | `ngan` (mặc định), `dai` (video dài, nhạc nhẹ), `phim` (nhiều nhân vật, có tiếng động): quyết định cách hạ nhạc |
| `= doc` | kiểu đọc: `vui` (mặc định: tươi vui, nhanh hơn 10%, nhấn rõ), `vua` (vừa phải), `nhe` (nhẹ, chậm). Giọng hạ trầm (`BA`, `ONG`, `XAU`) giữ tốc độ riêng vì đọc nhanh dễ nuốt chữ |
| `= hinh <video>` | lồng vào video đã xuất. Bỏ dòng này khi chỉ cần file giọng để dựng video mới |
| `= nen <file>` | nhạc/tiếng nền để trộn (mặc định là tiếng của video ở `= hinh`; `khong` = bỏ tiếng gốc) |
| `= ra <file>` | nơi ghi (mặc định: thư mục `co-giong-doc/` cạnh video gốc, cùng tên) |
| `= dai <giây>` | độ dài dòng thời gian khi không có `= hinh` |
| `= ban <số>` | số bản đọc ban đầu mỗi dòng (mặc định 4). Video ngắn, phim nên 6 đến 8; quá 8 gần như không lợi thêm |
| `= vai ...` | thêm một vai có giọng riêng (mục 3) |

`[24.0>27.5]`: vào ở giây 24, phải xong trước 27,5. Không ghi thì hạn là mốc kế tiếp. Đổi mốc giây không phải đọc lại; đổi chữ thì chỉ dòng đó đọc lại.
`*từ khoá*`: chỗ cần nhấn (mục 5). Phụ đề không hiện dấu sao.

**Lấy mốc giây:** từ `edit.json`/`--plan` (video mới), từ mã nguồn hoạt hình, hoặc xem lưới khung hình của video (video đã xuất).

## 5. Viết lời cho dễ nghe
**Viết như đang nói chuyện** (yếu tố lớn nhất; chỉnh thông số của máy đọc gần như không đổi được gì)
- Chỉ đặt dấu phẩy ở chỗ người thật dừng lấy hơi, mỗi hơi khoảng 6 tiếng. Không đặt trước "là, thì, mà, và, với, hay, hoặc, có, để" khi một trong hai vế ngắn.
  Đừng viết "Da rất khô, thì chọn kem đặc." Nên viết "Da rất khô thì chọn *kem đặc* nhé."
- Có từ đệm như lúc nói: nhé, đấy, nhỉ, mà, luôn, cứ, thế là, cơ, thôi. Mỗi câu một từ là đủ, và đổi luân phiên, đừng câu nào cũng "nhé".
- Câu dài câu ngắn xen kẽ. Giọng miền Bắc dùng từ miền Bắc: nhé, này, thế, đấy, ạ, mãi (không dùng nha, nè, vậy, đó, hoài).
- Câu cảm thán, câu hỏi dưới 5 tiếng cần vút lên ("Úi, mát quá!") thì để riêng một dòng, giữ dấu "!" hoặc "?". Tiếng đệm 1–2 tiếng ("Ơ!", "Khoan!") đặt chung dòng với câu bên cạnh.
- Không dùng "..." (đọc bị lửng). Viết HOA, kéo dài chữ ("rấttt"), gõ "ha ha ha", thêm "!" ở câu dài đều không có tác dụng.

**Nhấn vào từ quan trọng**, khoảng 5 đến 8 giây một chỗ, mỗi nhịp tối đa một chỗ
1. Hỏi rồi đáp: "Còn ra ngoài trời thì sao? Son có ét pê ép *ba mươi* nhé!" Đây là cách mạnh nhất.
2. Tách từ khoá thành câu ngắn: "Son làm môi rát à? *Bỏ ngay* nhé!"
3. Lặp lại: "từng sợi, từng sợi một".
4. Dấu sao: `Càng liếm *càng nứt* đấy!` Máy ưu tiên bản đọc nhấn đúng chỗ đó, rồi làm từ đó chậm, cao và to hơn một chút.

### 5b. Biểu cảm (chỉ giọng Trúc Ly)
Ghi `~tên:` ở đầu dòng, trước mốc giây. Mỗi câu có biểu cảm là một dòng riêng, câu sau xuống dòng mới.
```
~can-ngan: [1.9] Ối, khoan đã! Đừng có nặn!
~tho-dai: [8.0] Thế là mụn vừa đau hơn vừa lộ rõ hơn.
```
| Tên | Nghe như | Câu mở đầu bằng | Câu mẫu đã được chọn |
|---|---|---|---|
| `mim-cuoi` | giọng đang mỉm cười, hợp lời mời, câu kết | tuỳ ý | Ai hay liếm môi điểm danh nào! |
| `tho-dai` | thở dài rồi mới nói | tuỳ ý | Bôi kem đủ cả rồi mà da vẫn cứ khô. |
| `chan-nan` | "Hài..." chán nản | tuỳ ý | Lại mọc thêm một nốt nữa rồi. |
| `tho-phao` | thổi phù nhẹ nhõm | Phù | Phù, may quá! Da đỡ rát hẳn rồi. |
| `khoan-khoai` | thở ra dễ chịu | Ôi | Ôi, dễ chịu quá đi mất. |
| `ngac-nhien` | ngạc nhiên | Hả | Hả, thật á? Mình cứ tưởng ngược lại cơ! |
| `vo-le` | vỡ lẽ | À | À, ra là thế! Bảo sao bôi mãi mà da vẫn khô. |
| `nghi-ngoi` | đang nghĩ | Ừm | Ừm, để mình nghĩ xem nào. Hình như là câu số hai. |
| `xuyt-xoa` | hít hà vì rát, vì lạnh | Ui | Ui da! Rát quá, rát quá! |
| `can-ngan` | can ngăn | Ối | Ối, khoan đã! Đừng có nặn! |
| `thich-thu` | thích thú | Á | Á, thích quá! Da mịn thế này cơ mà! |
| `keu-troi` | kêu trời | Trời ơi | Trời ơi, sao giờ mới nói cho mình biết! |
| `rung-minh` | rùng mình | Eo ơi | Eo ơi, nghe thôi đã thấy ghê rồi! |
| `hon-doi` | hờn dỗi, không tin | Hứ | Hứ, chả tin đâu! Lần nào cũng nói thế. |

- Câu trùng câu mẫu thì công cụ dùng đúng bản đã được chọn. Câu khác thì máy đọc mới theo tâm trạng đó.
- Đặt đúng cảnh: mặt nhân vật đang nhăn, đang ngạc nhiên, đang lim dim. Khoảng 10 giây một chỗ, mỗi video 2 đến 3 chỗ, không lặp một kiểu.
- Không ghi "[thở dài]", "(cười)" vào lời. Phụ đề không hiện tên biểu cảm.

**Độ dài và chỗ đặt**
- Trúc Ly đọc khoảng 5,5 tiếng mỗi giây ở kiểu `vui` (5 tiếng ở kiểu `vua`), thêm 0,2 giây cho mỗi dấu phẩy và 0,4 giây khi hết câu. Nhịp 3 giây viết khoảng 13–15 tiếng.
- Mở đầu 3 giây là câu hỏi hoặc điều bất ngờ. Kết: tên spa, địa chỉ hoặc số điện thoại, một lời mời nhẹ; không đọc hết cả ba nếu chật giờ.
  Câu cuối phải đọc xong trước khi hết video khoảng 0,3–0,5 giây (công cụ tự cho vào sớm hơn khi còn chỗ), không để hình tắt giữa câu.
- Câu địa chỉ cuối bài: đổi cách nói giữa các video trong một loạt ("Hoa Mai Spa ở Nguyễn Trãi nhé!", "Còn phân vân gì thì cứ nhắn Hoa Mai Spa!").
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
| ria, rạn, quầng, nhuộm, chừa, nang, phồng | 5 đến 8/10, khó thay chữ | giữ lại nhưng tăng số bản đọc (`= ban 8`), chọn bản rõ |
| nặn, sạm, sờ, rủ, nám, retinol ở **đầu câu** | chữ đầu câu hay bị nuốt | thêm chữ phía trước: càng nặn, da sạm đi, vết nám |

Bản đọc nào bị máy nghe ra chữ thô tục thì tự bị loại. Mọi bản đều sai cùng một chữ thì đổi chữ, đừng đọc thêm.

## 6. Các bước
```
python "<P>/scripts/voice.py" kiem-tra                    # máy đã cài bộ giọng chưa
python "<P>/scripts/voice.py" soat <loi.txt>              # sửa câu "dài quá", chữ khó, chỗ ngắt vụn, chỗ nhấn trước khi đọc
python "<P>/scripts/voice.py" lam <loi.txt> [...]         # chạy nền: đọc, nghe lại, chọn, xếp giờ, trộn, kiểm tra
```
Máy 4 nhân đời cũ mất khoảng 3–4 phút cho 30 giây lời, video dài 3 phút khoảng 10–15 phút. Nhiều file truyền chung một lệnh thì nhanh hơn chạy lẻ.

**Video mới** (dựng bằng `render.py`): bỏ `= hinh`, thêm `= dai`. Kết quả `loi.wav` đã có sẵn phụ đề đúng từng chữ, chỉ cần ghi vào `edit.json`:
```json
"voiceover": {"file": ".work/projects/<ten>/loi.wav", "start": 0}
```
Nhạc tự nhỏ khi có lời. Giây thật của từng nhịp nằm trong `giong-doc/lich.json` (`t`, `dl`; file lời tên khác `loi.txt` thì là `lich-<tên>.json`): chỉnh độ dài cảnh theo đó, không bắt lời chạy theo cảnh.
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
- Xem `giong-doc/luoi.png` (hoặc `luoi-<tên>.png`) bằng Read: từng câu có đúng cảnh, đúng người nói không.
- `khớp dưới 90%`: không giao, tìm câu sai. Bình thường 95–100%.

Nói thật với người dùng: phần này máy tự soát phát âm và thời điểm, còn nghe có tự nhiên hay không thì cần tai người nghe.

## 8. Khi giao
- Nói rõ: giọng nào, nhạc gì, bản nào không nhạc, bản không giọng còn ở đâu.
- Quyền dùng: bộ giọng VieNeu-TTS v3 Turbo dùng được cho video quảng cáo và kiếm tiền, không mất phí
  (Apache-2.0, https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo). Không dùng bản 0.3B (cấm thương mại).
- Giọng do máy tạo: nhắc người dùng một lần nên xem quy định gắn nhãn nội dung AI (Nghị định 142/2026) và mục "nội dung do AI tạo" của
  TikTok, Facebook, YouTube trước khi đăng.

## 9. Số đo làm căn cứ (Trúc Ly, khoảng 700 bản đọc thử, 12/2026)
| Thử | Độ lên xuống của giọng (nửa cung) |
|---|---|
| Nhiệt độ 0,6 / 0,8 / 1,0 / 1,2 | 3,5 / 3,4 / 3,4 / 3,5: như nhau |
| Kiểu đọc ẩn "kể chuyện", "tin tức"; đổi đoạn mẫu của giọng | 3,2 đến 3,5: như nhau |
| Đọc 1, 2, 4, 8 bản rồi chọn | 3,4 → 3,6 → 3,7 → 3,8 |
| Cùng nội dung, viết lại theo mục 5 | 3,0 → 3,4; quãng giọng 9,7 → 11,1 |
| Câu ngắn "Úi, mát quá!" giữ dấu "!" | cao hơn 1,7 nửa cung, cuối câu vút lên |
| Thẻ [cười], [thở dài] có sẵn của bộ giọng | có ra tiếng, nhưng người nghe thấy gượng: không dùng |
| Cho máy nghe đoạn Trúc Ly đang có tâm trạng đó rồi đọc cả câu | thở dài, thán từ nghe được (chọn 14 trên 21 mẫu); tiếng cười vẫn gượng |
