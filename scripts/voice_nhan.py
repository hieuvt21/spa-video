"""Nhấn vào từ quan trọng trong một bản đọc có sẵn: từ đó chậm hơn, cao hơn và to hơn một chút, chuyển vào ra mượt. Dùng trong voice.py.

Làm theo từng chu kỳ rung của giọng (TD-PSOLA) nên chỗ không nhấn giữ nguyên từng mẫu âm thanh, không bị méo như khi kéo cả câu.
"""
from __future__ import annotations

import numpy as np

SR = 48000
N10 = SR // 100   # 10 ms


def ha16(x: np.ndarray) -> np.ndarray:
    """48 kHz xuống 16 kHz cho máy nghe (lọc trước cho khỏi méo)."""
    k = np.sinc(np.arange(-24, 25) / 3.0) * np.hanning(49)
    return np.convolve(x, k / k.sum(), "same")[::3].astype(np.float32)


def cao_do(y: np.ndarray) -> np.ndarray:
    """Cao độ mỗi 10 ms (tự tương quan, 16 kHz); NaN là chỗ không có giọng."""
    n, h = 640, 160
    m = max(0, (len(y) - n) // h + 1)
    if m < 3:
        return np.full(1, np.nan)
    cua = np.hanning(n)
    fr = np.lib.stride_tricks.sliding_window_view(y, n)[::h][:m] * cua
    r = np.fft.irfft(np.abs(np.fft.rfft(fr, 2048, axis=1)) ** 2, axis=1)[:, :200]
    w = np.fft.irfft(np.abs(np.fft.rfft(cua, 2048)) ** 2)[:200]
    r = r / (r[:, :1] + 1e-9) / (w / w[0])
    a, b = 16000 // 500, 16000 // 120
    i = r[:, a:b].argmax(1)
    e = np.sqrt((fr ** 2).mean(1))
    return np.where((r[np.arange(m), a + i] > 0.55) & (e > e.max() * 0.06), 16000 / (i + a), np.nan)


def _sua_quang(f0: np.ndarray) -> np.ndarray:
    """Máy đo cao độ thỉnh thoảng nhận nhầm một nửa hoặc gấp đôi trong vài khung: đưa về cho khớp với các khung quanh đó."""
    f = np.array(f0, float)
    co = np.isfinite(f)
    if co.sum() < 5:
        return f
    chung = np.nanmedian(f)
    for _ in range(2):
        g = f.copy()
        for i in np.flatnonzero(co):
            q = g[max(0, i - 12):i + 13]
            q = q[np.isfinite(q)]
            giua = np.median(q) if len(q) >= 8 else chung
            giua = giua if 0.6 < giua / chung < 1.7 else chung
            for lan in (2.0, 0.5):
                if abs(np.log2(g[i] * lan / giua)) < 0.25 and abs(np.log2(g[i] / giua)) > 0.7:
                    f[i] = g[i] * lan
    return f


def _moc(x: np.ndarray, f0: np.ndarray) -> list[tuple]:
    """Mốc của từng chu kỳ rung; chỗ không có giọng (hơi, phụ âm) thì cách đều 5 ms. [(vị trí, chu kỳ, có giọng)]
    Mốc sau đặt ở chỗ dạng sóng khớp nhất với chu kỳ liền trước, nên không nhảy qua lại giữa các đỉnh (nhảy là nghe rè)."""
    k = np.sinc(np.arange(-40, 41) * 2 * 2500 / SR) * np.hanning(81)
    y = np.convolve(x, k / k.sum(), "same")          # bỏ phần trên 2500 Hz, chỉ giữ dáng của chu kỳ
    M, t, truoc = [], 0.0, None
    while t < len(x) - 1:
        f = f0[min(len(f0) - 1, int(t / N10))]
        if np.isfinite(f):
            T = SR / f
            if truoc is None:                        # chu kỳ đầu của một đoạn có giọng: bám đỉnh cao nhất
                a, b = max(0, int(t - T * 0.5)), min(len(x), int(t + T * 0.5) + 1)
                t = float(a + int(np.argmax(y[a:b])))
            else:
                n = int(T * 0.9)
                r = int(T * 0.2)
                c, u = int(round(truoc)), int(round(t))
                if c - n >= 0 and u - r - n >= 0 and u + r + n + 1 <= len(x):
                    m = y[c - n:c + n + 1]
                    q = np.lib.stride_tricks.sliding_window_view(y[u - r - n:u + r + n + 1], 2 * n + 1)
                    d = q @ m / (np.sqrt((q ** 2).sum(1)) + 1e-9)
                    d = d - 0.02 * np.abs(np.arange(-r, r + 1)) / r * np.abs(d).max()
                    t = float(u - r + int(np.argmax(d)))
            truoc = t
        else:
            T, truoc = SR * 0.005, None
        if M and t <= M[-1][0]:
            t = M[-1][0] + T * 0.6
            truoc = t if truoc is not None else None
        M.append((t, T, truoc is not None))
        t += T
    return M


def _psola(x: np.ndarray, f0: np.ndarray, cao: np.ndarray, dai: np.ndarray) -> np.ndarray:
    """cao, dai: hệ số cao độ và độ dài theo từng 10 ms của tiếng vào (1 = giữ nguyên)."""
    M = _moc(x, _sua_quang(f0))
    mt = np.array([m[0] for m in M])
    cach = np.diff(mt, append=mt[-1] + M[-1][1])
    vao = np.arange(len(dai) + 1) * N10
    ra = np.concatenate([[0], np.cumsum(dai * N10)])
    n = int(np.interp(len(x), vao, ra)) + 1
    o, w = np.zeros(n + 6000), np.zeros(n + 6000)
    t = float(np.interp(mt[0], vao, ra))
    while t < n:
        tv = np.interp(t, ra, vao)
        j = int(np.searchsorted(mt, tv))
        j = j - 1 if j and (j == len(mt) or tv - mt[j - 1] < mt[j] - tv) else j
        c, co = int(round(mt[j])), M[j][2]
        l0 = max(24, min(700, int(round(mt[j] - mt[j - 1])) if j else int(cach[0])))
        l1 = max(24, min(700, int(round(cach[j]))))
        h = np.concatenate([0.5 - 0.5 * np.cos(np.pi * np.arange(l0) / l0), 0.5 + 0.5 * np.cos(np.pi * np.arange(l1 + 1) / l1)])
        a, b = c - l0, c + l1 + 1
        g = np.zeros(l0 + l1 + 1)
        u, v = max(0, a), min(len(x), b)
        g[u - a:v - a] = x[u:v]
        s = int(round(t)) - l0
        p = max(0, -s)
        o[s + p:s + l0 + l1 + 1] += (g * h)[p:]
        w[s + p:s + l0 + l1 + 1] += h[p:]
        t += cach[j] / (cao[min(len(cao) - 1, int(tv // N10))] if co else 1.0)
    return (o / np.maximum(w, 0.35))[:n].astype(np.float32)


def nhan(x: np.ndarray, f0: np.ndarray, vung: list[tuple], dai: float = 1.22, nua_cung: float = 1.2, db: float = 3.0):
    """x: bản đọc 48 kHz; f0: cao độ mỗi 10 ms (voice.cao_do); vung: [(giây đầu, giây cuối)] các từ cần nhấn.
    Trả về (tiếng đã nhấn, hàm đổi giây trong bản cũ sang giây trong bản mới)."""
    n = len(x) // N10 + 1
    f0 = np.concatenate([np.full(2, np.nan), f0, np.full(max(0, n - len(f0)), np.nan)])[:n]
    m = np.zeros(n)
    for a, b in vung:
        m[max(0, int(a * 100)):int(b * 100) + 1] = 1
    k = np.hanning(11)
    m = np.convolve(m, k / k.sum(), "same")
    D = 1 + (dai - 1) * m
    y = _psola(x, f0, 2 ** (nua_cung * m / 12), D)
    vao, ra = np.arange(n + 1) * N10, np.concatenate([[0], np.cumsum(D * N10)])
    y = y * 10 ** (db * np.interp(np.arange(len(y)), ra[:-1], m) / 20)
    dinh = float(np.abs(y).max())
    return (y / dinh * 0.98 if dinh > 0.98 else y).astype(np.float32), lambda t: float(np.interp(t * SR, vao, ra)) / SR
