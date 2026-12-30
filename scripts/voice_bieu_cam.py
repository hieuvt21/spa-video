"""Các biểu cảm của giọng Trúc Ly mà chủ dự án đã nghe và chọn (28/12/2026): thở dài, ngạc nhiên, xuýt xoa... Dùng trong voice.py và voice_worker.py.

Trong file lời, ghi ~tên trước dấu hai chấm:   ~can-ngan: [1.9] Ối, khoan đã! Đừng có nặn!
Cách làm: đổi "đoạn nghe mẫu" của máy đọc sang đoạn Trúc Ly đang có tâm trạng đó (giong/bieu-cam/<ref>.npy), rồi chỉnh nhẹ chữ đầu câu nếu cần.
Câu trùng với câu mẫu thì dùng luôn bản đã được chọn (giong/bieu-cam/<tên>.wav). Tiếng cười và giọng thì thầm đã bị loại, không thêm lại.
Chỉ cần numpy, vì chạy trong cả Python của bộ giọng đọc.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from voice_nhan import N10, SR, _psola, _sua_quang, cao_do, ha16

KHO = Path(__file__).resolve().parent.parent / "giong" / "bieu-cam"
# tên: (số trong video nghe thử, đoạn nghe mẫu, có tiếng thở trước lời, chữ đầu phải là thán từ nào, dùng khi nào, câu mẫu đã được chọn)
KIEU_BC = {
    "mim-cuoi": (1, "", False, "", "giọng như đang mỉm cười: lời mời, câu kết", "Ai hay liếm môi điểm danh nào!"),
    "tho-dai": (8, "tho", True, "", "thở dài rồi mới nói: than phiền, tiếc", "Bôi kem đủ cả rồi mà da vẫn cứ khô."),
    "chan-nan": (9, "tho", True, "", "'Hài...' chán nản", "Lại mọc thêm một nốt nữa rồi."),
    "tho-phao": (10, "", True, "Phù", "thổi phù nhẹ nhõm", "Phù, may quá! Da đỡ rát hẳn rồi."),
    "khoan-khoai": (11, "khoai", True, "Ôi", "thở ra dễ chịu: gội đầu, mát-xa", "Ôi, dễ chịu quá đi mất."),
    "ngac-nhien": (12, "vui", False, "Hả", "ngạc nhiên", "Hả, thật á? Mình cứ tưởng ngược lại cơ!"),
    "vo-le": (13, "vui", False, "À", "vỡ lẽ", "À, ra là thế! Bảo sao bôi mãi mà da vẫn khô."),
    "nghi-ngoi": (14, "", False, "Ừm", "đang nghĩ", "Ừm, để mình nghĩ xem nào. Hình như là câu số hai."),
    "xuyt-xoa": (15, "", True, "Ui", "hít hà vì rát, vì lạnh", "Ui da! Rát quá, rát quá!"),
    "can-ngan": (16, "", False, "Ối", "can ngăn", "Ối, khoan đã! Đừng có nặn!"),
    "thich-thu": (17, "vui", False, "Á", "thích thú", "Á, thích quá! Da mịn thế này cơ mà!"),
    "keu-troi": (19, "", False, "Trời ơi", "kêu trời", "Trời ơi, sao giờ mới nói cho mình biết!"),
    "rung-minh": (20, "vui", False, "Eo ơi", "rùng mình", "Eo ơi, nghe thôi đã thấy ghê rồi!"),
    "hon-doi": (21, "vui", False, "Hứ", "hờn dỗi, không tin", "Hứ, chả tin đâu! Lần nào cũng nói thế."),
}


def co_tho(kieu: str) -> bool:
    return bool(kieu) and KIEU_BC[kieu][2]


def bo_lech(ops: list, kieu: str) -> list:
    """Máy nghe hay ghi tiếng thở thành chữ, và nghe thán từ ('Hả', 'Ối') mỗi lần một kiểu: hai thứ này không tính là đọc sai."""
    if not kieu:
        return ops
    o, than = [], len(KIEU_BC[kieu][3].split())
    for loai, i0, i1, j0, j1 in ops:
        if loai != "equal" and i0 < max(1, than) and (than or i0 == i1):
            if i1 <= than or i0 == i1:
                continue
            j0, i0 = min(j1, j0 + than - i0), than
        o.append((loai, i0, i1, j0, j1))
    return o


# ---------------------------------------------------------------- chỉnh tiếng
def _db(v):
    return 10 ** (v / 20)


def _to(x, muc):
    """Đưa phần nghe rõ nhất (30 ms, mức 90%) về muc dB."""
    n = len(x) // 1440
    if n < 1:
        return x
    e = np.sqrt((x[:n * 1440].reshape(-1, 1440) ** 2).mean(1))
    return x * _db(muc) / (np.percentile(e, 90) + 1e-9)


def _f0(x):
    f, n = cao_do(ha16(np.asarray(x, np.float32))), len(x) // N10 + 1
    return _sua_quang(np.concatenate([np.full(2, np.nan), f, np.full(max(0, n - len(f)), np.nan)])[:n])


def _muot(v, n):
    k = np.hanning(n)
    return np.convolve(np.pad(v, n // 2, "edge"), k / k.sum(), "valid")


def _dau_cau(F, toi_da=0.32):
    """Đoạn có giọng đầu tiên (thán từ mở câu): (khung đầu, khung cuối), mỗi khung 10 ms."""
    v = np.isfinite(F).astype(int)
    v[1:-1] |= v[:-2] & v[2:]
    d = np.flatnonzero(np.diff(np.concatenate([[0], v, [0]])))
    for a, b in zip(d[::2], d[1::2]):
        if b - a >= 5:
            return a, min(b, a + int(toi_da * 100))
    return None


def _keo_dau(x, lan, nua):
    """Kéo dài thán từ đầu câu lên `lan` lần, cao độ đi theo đường `nua` (nửa cung); phần sau giữ nguyên."""
    F = _f0(x)
    dau = _dau_cau(F)
    if not dau:
        return x
    n, (i, j) = len(F), dau
    D, C = np.ones(n), np.zeros(n)
    D[i:j] = lan
    C[i:j] = np.interp(np.linspace(0, 1, j - i), np.linspace(0, 1, len(nua)), nua)
    return _psola(np.asarray(x, np.float32), F, 2 ** (_muot(C, 9) / 12), _muot(D, 9))


def _mim(x, hinh=1.045, nua=0.7):
    """Giọng mỉm cười: khoé miệng kéo ra làm các vùng vang nhích cao lên, giọng sáng hơn một chút."""
    t = np.arange(int(len(x) / hinh)) * hinh
    i = np.minimum(t.astype(int), len(x) - 2)
    y = (x[i] * (1 - (t - i)) + x[i + 1] * (t - i)).astype(np.float32)
    F = _f0(y)
    return _psola(y, F, np.full(len(F), 2 ** ((nua - 12 * np.log2(hinh)) / 12)), np.full(len(F), hinh))


def _hao_hung(x, rong=0.3, len_=1.0):
    """Lên xuống mạnh hơn và cao hơn một chút."""
    F = _f0(x)
    ok = np.isfinite(F)
    if not ok.any():
        return x
    f = np.interp(np.arange(len(F)), np.flatnonzero(ok), F[ok])
    return _psola(np.asarray(x, np.float32), F, 2 ** ((np.clip(12 * np.log2(f / np.median(f)) * rong, -3, 5) + len_) / 12), np.ones(len(F)))


def _ghep_hoi(hoi, muc, x):
    """Đặt tiếng hơi (thổi phù, hít hà) trước lời."""
    x = np.array(_to(x, -20), np.float64)
    k = min(len(x), 480)
    x[:k] *= np.linspace(0, 1, k)
    return np.concatenate([_to(hoi, muc), np.zeros(int(0.02 * SR)), x])


def _tach_tho(x):
    """Bản đọc có tiếng thở mở đầu: chỗ lặng giữa tiếng thở và lời (mẫu âm thanh thứ mấy). Không tìm được thì None."""
    dau = _dau_cau(_f0(x), 1.0)
    if not dau:
        return None
    m = len(x) // N10
    e = 20 * np.log10(np.sqrt((x[:m * N10].reshape(-1, N10) ** 2).mean(1)) / np.abs(x).max() + 1e-6)
    i = dau[1]
    while i < min(m - 6, 130):
        if (e[i:i + 5] < -36).all():
            j = i
            while j < m and e[j] < -36:
                j += 1
            return max(i, j - 4) * N10
        i += 1
    return None


def hau_ky(kieu: str, x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, np.float64)
    if kieu == "mim-cuoi":
        x = _mim(x)
    elif kieu == "vo-le":
        x = _keo_dau(x, 1.7, [-1.5, 1.0, 1.4, 0, -1.6])
    elif kieu == "nghi-ngoi":
        x = _keo_dau(x, 2.3, [0, -0.3, -0.6, -0.6, -1.2])
    elif kieu == "can-ngan":
        x = _hao_hung(_keo_dau(x, 1.15, [0.5, 1.5, 2.2]))
    elif kieu == "xuyt-xoa":
        co = np.flatnonzero(np.abs(x) > 0.02 * np.abs(x).max())
        x = _ghep_hoi(np.load(KHO / "hoi-xuyt.npy"), -31, x[max(0, co[0] - 480):])
    elif kieu in ("tho-dai", "chan-nan", "khoan-khoai") and (k := _tach_tho(x)):
        loi = _to(x[k:], -20)
        if kieu == "tho-dai":       # tiếng thở máy đọc ra ngắn và to như đang nói: thay bằng tiếng thở dài đã được chọn
            x = _ghep_hoi(np.load(KHO / "hoi-dai.npy"), -29.5, loi)
        else:                       # tiếng thở nhỏ hơn lời một chút như người thật
            tho = x[:k]
            x = np.concatenate([_to(tho, -26) if kieu == "chan-nan" else tho * min(1.0, float(np.abs(_to(tho, -24)).max() / (np.abs(tho).max() + 1e-9))), loi])
    elif kieu == "tho-phao":        # chữ "Phù" máy đọc thành lời: thay bằng tiếng thổi hơi thật nhẹ
        dau = _dau_cau(_f0(x), 0.5)
        x = _ghep_hoi(np.load(KHO / "hoi-phu.npy"), -28, x[(dau[1] + 1) * N10 if dau else 0:])
    dinh = float(np.abs(x).max())
    return (x / dinh * 0.95 if dinh > 0.95 else x).astype(np.float32)
