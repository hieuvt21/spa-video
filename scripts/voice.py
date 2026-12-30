"""Lồng giọng đọc tiếng Việt cho video (VieNeu-TTS v3 Turbo, chạy ngay trên máy). Giọng mặc định: Trúc Ly.

  python voice.py kiem-tra                          # đã cài bộ giọng chưa, có những mã giọng nào
  python voice.py thu "Xin chào, đây là Hoa Mai Spa." # đọc thử một câu
  python voice.py soat <loi.txt> [...]              # soát lời: câu dài quá so với hình, chữ máy hay đọc sai
  python voice.py lam <loi.txt> [...]               # đọc, máy nghe lại, chọn bản tốt nhất, xếp đúng giây, trộn, kiểm tra
  python voice.py xem <loi.txt> "chữ"               # xem các bản đọc của câu có chữ đó
  python voice.py chon <loi.txt> "chữ" 3            # ép dùng bản số 3 cho câu đó (0 = để máy tự chọn)
Viết lời theo reference/long-tieng.md. Kết quả của `lam`, đặt cạnh file lời:
  loi.wav            chỉ có giọng, đúng dòng thời gian của video: dùng làm "voiceover" trong edit.json (đã có sẵn phụ đề)
  file ở mục "= ra"  khi lời khai báo "= hinh <video>": video đó thêm giọng, hình giữ nguyên từng điểm ảnh, bản gốc không bị sửa
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import textwrap
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from common import BRAND, WORK, clip_work_dir, ffmpeg, load_yaml, probe, read_json, resolve, run, write_json
from voice_bieu_cam import KHO as KHO_BC, KIEU_BC, bo_lech, co_tho
from voice_nhan import cao_do, ha16, nhan
from voice_text import GIONG, KIEU_DOC, THO, chu_hien, dat_ten, doc_loi, khop, nhip_noi, tieng, tieng_nghe, toc_do, tu_kho, tu_nhien, uoc

SR = 48000
LUFS = -14.0
SO_BAN = 4                                  # số bản đọc đầu tiên của mỗi dòng: bản nào lên xuống rõ, đúng chữ thì được chọn (trên 4 bản lợi thêm rất ít)
BAN_NGHE = 4                                # đổi cách nghe và đo thì tăng số này để nghe lại các bản cũ
TOI_DA = 10                                 # chưa có bản đạt thì đọc thêm, tối đa chừng này bản
# nen: mức nền khi không có lời (dB, lời ở mức -17,8); ha: nền nhỏ đi bao nhiêu khi có lời;
# truoc/len: nhỏ đi trước lời, lớn lại sau lời (giây); gop: khoảng hở ngắn hơn thì giữ nền nhỏ luôn cho khỏi phập phồng
KIEU = {"phim": dict(nen=-21.5, ha=12.5, truoc=0.16, len=0.42, gop=0.32),   # nền có nhạc và tiếng động
        "dai": dict(nen=-26.5, ha=9, truoc=0.4, len=0.9, gop=1.7),          # nền là nhạc nhẹ
        "ngan": dict(nen=-26.5, ha=9, truoc=0.3, len=0.7, gop=1.2)}


# ---------------------------------------------------------------- bộ giọng đã cài
def nha() -> Path | None:
    """Thư mục bộ giọng (moi-truong = Python riêng, mo-hinh = mô hình đã tải)."""
    app = Path(os.environ.get("LOCALAPPDATA", "")) / "spa-video"
    for d in (os.environ.get("SPA_VIDEO_GIONG"), WORK / "giong-doc", app / "giong-doc",
              (read_json(app / "setup.json", {}) or {}).get("giong_doc")):
        if d and (Path(d) / "moi-truong" / "Scripts" / "python.exe").exists():
            return Path(d)
    return None


def available() -> bool:
    return nha() is not None


def moi_truong(d: Path) -> dict:
    return {**os.environ, "HF_HOME": str(d / "mo-hinh"), "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
            "GRADIO_ANALYTICS_ENABLED": "False", "PYTHONUTF8": "1"}


class MayDoc:
    """Nhóm máy đọc chạy nền, nhận việc qua viec.json."""

    def __init__(self, noi: Path, so_may: int):
        d = nha()
        if not d:
            raise SystemExit("Máy chưa cài giọng đọc. Gõ /cai-dat-video và chọn 'Giọng đọc Trúc Ly'.")
        noi.mkdir(parents=True, exist_ok=True)
        self.f, self.viec, self.may = noi / "viec.json", [], []
        for k in noi.glob("*.lam"):
            k.unlink(missing_ok=True)
        self.giao([])
        for i in range(so_may):
            log = open(noi / f"may-doc-{i + 1}.log", "w", encoding="utf-8")
            self.may.append(subprocess.Popen([str(d / "moi-truong" / "Scripts" / "python.exe"),
                                              str(Path(__file__).with_name("voice_worker.py")), str(self.f), "2"],
                                             stdout=log, stderr=subprocess.STDOUT, env=moi_truong(d), cwd=noi))

    def giao(self, viec: list, het: bool = False):
        self.viec = viec
        tam = self.f.with_suffix(".tam")
        tam.write_text(json.dumps({"viec": viec, "het": het}, ensure_ascii=False), encoding="utf-8")
        os.replace(tam, self.f)

    def nhac(self):
        """Báo cho máy đọc biết voice.py còn đang chạy; máy đọc chết hết thì dừng và in lý do."""
        os.utime(self.f)
        if self.may and all(m.poll() is not None for m in self.may):
            log = (self.f.parent / "may-doc-1.log").read_text(encoding="utf-8", errors="replace")
            raise SystemExit("Máy đọc dừng giữa chừng:\n" + log[-1500:])

    def dong(self):
        self.giao(self.viec, het=True)
        for m in self.may:
            try:
                m.wait(60)
            except subprocess.TimeoutExpired:
                m.kill()


# ---------------------------------------------------------------- âm thanh
def doc_wav(f: Path) -> np.ndarray:
    w = wave.open(str(f), "rb")
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    c = w.getnchannels()
    w.close()
    return x.reshape(-1, c).mean(1) if c > 1 else x


def ghi_wav(f: Path, x: np.ndarray):
    x = x if x.ndim == 2 else np.repeat(x[:, None], 2, 1)
    w = wave.open(str(f), "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    w.close()


def giai_ma(f: Path, loc: str = "", kenh: int = 2, sr: int = SR) -> np.ndarray:
    p = subprocess.run([ffmpeg(), "-hide_banner", "-v", "error", "-i", str(f), "-vn"] + (["-af", loc] if loc else []) +
                       ["-ac", str(kenh), "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    if p.returncode:
        raise SystemExit(f"Không đọc được âm thanh {f}: {p.stderr.decode('utf-8', 'replace')[-300:]}")
    x = np.frombuffer(p.stdout, np.float32)
    return x.reshape(-1, kenh) if kenh > 1 else x


def muc(x) -> float:
    return 20 * np.log10(np.sqrt(float((np.asarray(x, np.float64) ** 2).mean())) + 1e-9)


def bao(x: np.ndarray) -> np.ndarray:
    return np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, "same"))


# ---------------------------------------------------------------- máy nghe lại từng bản đọc
def nghe(model, y: np.ndarray, **k) -> list[tuple]:
    segs, _ = model.transcribe(y, language="vi", word_timestamps=True, condition_on_previous_text=False, **k)
    return [(w.word.strip(), w.start, w.end, w.probability) for s in segs for w in (s.words or [])]


def cham(doan: dict, f: Path, model) -> dict:
    """Nghe lại một bản đọc: mốc giây từng khúc, tiếng sai, chỗ nghỉ, cao độ. Là căn cứ để chọn bản và cắt đúng chỗ nghỉ."""
    x = doc_wav(f)
    y, dai = ha16(x), len(x) / SR
    goc = tieng(doan["chu"])
    tu = nghe(model, np.concatenate([np.zeros(4800, np.float32), y, np.zeros(8000, np.float32)]), beam_size=4)
    T = []
    for (_, a, b, p), ts in zip(tu, tieng_nghe([w[0] for w in tu], goc)):
        T += [(t, a - 0.3 + (b - a) * i / len(ts), a - 0.3 + (b - a) * (i + 1) / len(ts), p) for i, t in enumerate(ts)]
    ops, m = khop(goc, [t[0] for t in T])
    ops = bo_lech(ops, doan["kieu"])
    n10 = SR // 100
    e = np.sqrt((x[:len(x) // n10 * n10].reshape(-1, n10) ** 2).mean(1) + 1e-12)
    db, f0 = 20 * np.log10(e / e.max()), cao_do(y)
    lang = db < -33
    vung, vt = [], 0
    for k in doan["khuc"]:
        n = len(tieng(k["chu"]))
        vung.append((vt, vt + n))
        vt += n
    # chỗ cắt giữa hai khúc: khoảng lặng dài nhất quanh ranh giới chữ; không có khoảng lặng thì chỗ nhỏ tiếng nhất
    cat, nghi = [(0.0, 0.0)], []
    for i in range(1, len(vung)):
        k = vung[i][0]
        tr = [m[j] for j in range(max(0, k - 3), k) if j in m]
        sa = [m[j] for j in range(k, min(len(goc), k + 3)) if j in m]
        a = T[tr[-1]][2] if tr else cat[-1][1] + 0.3
        b = T[sa[0]][1] if sa else a + 0.3
        a, b = min(a, b), max(a, b)
        i0, i1 = max(0, int((a - 0.22) * 100)), min(len(db), int((b + 0.22) * 100) + 1)
        q, dai_nhat, j = lang[i0:i1], (0, 0), 0
        while j < len(q):
            l = j
            while l < len(q) and q[l]:
                l += 1
            dai_nhat = max(dai_nhat, (l - j, -j))
            j = l + 1
        if dai_nhat[0] >= 4:
            s = i0 - dai_nhat[1]
            cat.append((s / 100, (s + dai_nhat[0]) / 100))
            nghi.append(dai_nhat[0] / 100)
        else:
            c = (i0 + int(np.argmin(db[i0:i1])) if i1 > i0 else int(a * 100)) / 100
            cat.append((c, c))
            nghi.append(0.0)
    co = np.flatnonzero(db > -36)
    dau, het = (co[0] / 100, (co[-1] + 1) / 100) if len(co) else (0, dai)
    giua, nen_to = np.nanmedian(f0) if np.isfinite(f0).any() else 0, float(np.median(db[db > -25])) if (db > -25).any() else 0

    def tieng_thu(j):
        """[tiếng, giây đầu, giây cuối, to hơn cả bản mấy dB, đỉnh cao hơn mấy nửa cung]"""
        if j not in m:
            return [goc[j], None, None, None, None]
        s, t = T[m[j]][1], T[m[j]][2]
        i0, i1 = max(0, int(s * 100)), max(int(s * 100) + 3, int(t * 100))
        f, d = f0[i0:i1], db[i0:i1]
        f = f[np.isfinite(f)]
        return [goc[j], round(s, 3), round(t, 3), round(float(np.percentile(d, 80)) - nen_to, 1) if len(d) else None,
                round(float(12 * np.log2(np.percentile(f, 90) / giua)), 1) if len(f) > 2 and giua else None]
    kq = []
    for i, (a, b) in enumerate(vung):
        s, t = dau if i == 0 else cat[i][1], het if i == len(vung) - 1 else cat[i + 1][0]
        sai, cho = 0, []
        for loai, i0, i1, j0, j1 in ops:
            if loai == "equal":
                continue
            u, v = max(i0, a), min(i1, b)
            if (a <= i0 < b or i0 == b == len(goc)) if i0 == i1 else u < v:
                ra = [q[0] for q in T[j0:j1]]
                sai += max(v - u, j1 - j0 if i0 == i1 else 0, 0) + (5 if THO & set(ra) else 0)
                cho.append(" ".join(goc[i0:i1]) + "→" + " ".join(ra))
        F = f0[int(max(0, s) * 100):int(t * 100)]
        F = F[np.isfinite(F)]
        xs = [T[m[j]][3] for j in range(a, b) if j in m]
        ln = l = 0
        for q in lang[int(s * 100):int(t * 100)]:
            l = l + 1 if q else 0
            ln = max(ln, l)
        kq.append({"s": round(float(s), 3), "e": round(float(t), 3), "sai": sai, "cho": cho,
                   "cao": round(float(np.median(F)), 1) if len(F) > 4 else 0,
                   "len_xuong": round(float((12 * np.log2(F / np.median(F))).std()), 2) if len(F) > 4 else 0,
                   "p": round(float(np.mean(xs)), 3) if xs else 0, "lang": ln / 100, "nghi": nghi[i] if i < len(nghi) else 0,
                   "tu": [tieng_thu(j) for j in range(a, b)]})
    return {"ban": BAN_NGHE, "dai": round(dai, 2), "nghe": " ".join(w[0] for w in tu), "khuc": kq}


# ---------------------------------------------------------------- một file lời
class Loi:
    def __init__(self, f: Path):
        self.f = f
        self.o = doc_loi(f)
        self.loai = str(self.o.get("loai", "ngan"))
        if self.loai not in KIEU:
            raise SystemExit(f"{f.name}: '= loai {self.loai}' không có. Dùng: {', '.join(KIEU)}")
        self.noi = f.parent / "giong-doc"
        self.noi.mkdir(exist_ok=True)
        self.duoi = "" if f.stem == "loi" else f"-{f.stem}"          # nhiều file lời chung thư mục: lịch, lưới hình của mỗi file một tên
        self.hinh = resolve(self.o["hinh"]) if self.o.get("hinh") else None
        if self.hinh and not self.hinh.exists():
            raise SystemExit(f"{f.name}: không thấy video {self.o['hinh']}")
        cuoi = max(k["t"] + uoc(k["chu"]) for d in self.o["doan"] for k in d["khuc"])
        self.dai = self.o.get("dai") or (probe(self.hinh)["duration"] if self.hinh else round(cuoi + 1.5, 2))
        ks = [k for d in self.o["doan"] for k in d["khuc"]]
        for a, b in zip(ks, ks[1:] + [None]):   # thời gian tối đa của từng khúc: tới mốc kế tiếp
            a["cs"] = (a["han"] or (b["t"] if b else self.dai)) - a["t"]
        self.ban0 = int(self.o.get("ban", SO_BAN))
        self.tay = read_json(self.noi / "chon-tay.json", {}) or {}   # {mã dòng: bản người dùng ép dùng}
        self.ro = read_json(self.noi / f"ban-ro{self.duoi}.json", {}) or {}      # {mã dòng: {nhịp thứ mấy: bản nghe rõ hơn khi có nhạc}}

        for d in self.o["doan"]:
            if d["san"] and not (w := self.noi / f"{d['khoa']}-1.wav").exists():
                shutil.copy(KHO_BC / f"{d['kieu']}.wav", w)

    def ban_doc(self, d: dict) -> list[tuple[int, dict]]:
        """Các bản đã đọc và đã nghe của một dòng: [(số bản, kết quả nghe)]."""
        dau, ra = "|".join(k["chu"] for k in d["khuc"]), []
        for j in self.noi.glob(f"{d['khoa']}-*.json"):
            r = read_json(j)
            if r.get("dau") == dau and r.get("ban") == BAN_NGHE:
                ra.append((int(j.stem.rsplit("-", 1)[1]), r))
        return sorted(ra, key=lambda x: x[0])

    def can(self, d: dict) -> int:
        """Số bản cần có của dòng này: đủ bản cơ bản rồi mà còn khúc chưa có bản đúng chữ và vừa giờ thì đọc thêm 2 bản."""
        if d["san"]:
            return 1                                              # câu mẫu đã được chọn sẵn: dùng đúng bản đó
        R = self.ban_doc(d)
        if len(R) < self.ban0:
            return self.ban0
        thieu = any(not any(r["khuc"][i]["sai"] == 0 and (r["khuc"][i]["e"] - r["khuc"][i]["s"]) / 1.06 <= max(k["cs"], 0.8) + 0.15
                            for _, r in R) for i, k in enumerate(d["khuc"]))
        return min(TOI_DA, len(R) + 2) if thieu else len(R)


def doc_va_nghe(ds: list[Loi], so_may: int):
    """Vừa đọc vừa nghe lại cho tới khi mọi câu có bản đạt (hoặc đã đọc tối đa số bản)."""
    def tinh():
        return [(L, d, h, L.noi / f"{d['khoa']}-{h}.wav") for L in ds for d in L.o["doan"] for h in range(1, L.can(d) + 1)]

    def cho_nghe(v):
        o = []
        for L, d, h, w in v:
            r = read_json(w.with_suffix(".json")) if w.exists() else None
            if w.exists() and (not r or r.get("ban") != BAN_NGHE or r.get("dau") != "|".join(k["chu"] for k in d["khuc"])):
                o.append((L, d, h, w))
        return o

    viec = tinh()
    if all(w.exists() for *_, w in viec) and not cho_nghe(viec):
        return
    from transcribe import load_model
    may = MayDoc(ds[0].noi, so_may)
    t0 = t_in = time.time()
    try:
        may.giao([{"chu": d["chu"], "ten": d["ten"], "hat": h, "ra": str(w), "kieu": d["kieu"]} for _, d, h, w in viec])
        model, _ = load_model("large-v3-turbo")
        while True:
            moi = cho_nghe(viec)
            for L, d, h, w in moi:
                r = cham(d, w, model)
                r["dau"] = "|".join(k["chu"] for k in d["khuc"])
                write_json(w.with_suffix(".json"), r)
                may.nhac()
            sau = tinh()
            if len(sau) != len(viec):
                viec = sau
                may.giao([{"chu": d["chu"], "ten": d["ten"], "hat": h, "ra": str(w), "kieu": d["kieu"]} for _, d, h, w in viec])
            con = sum(not w.exists() for *_, w in viec)
            if not con and not cho_nghe(viec):
                break
            if time.time() - t_in > 60:
                t_in = time.time()
                print(f"   đã đọc {len(viec) - con}/{len(viec)} bản ({(t_in - t0) / 60:.0f} phút)", flush=True)
            may.nhac()
            time.sleep(0.5 if not moi else 0)
    finally:
        may.dong()


# ---------------------------------------------------------------- chọn bản đọc và xếp giờ
def cao_thuong(ds: list[Loi]) -> dict:
    """Cao độ thường ngày của từng giọng (giữa của mọi bản đã đọc), để tránh chọn bản lên giọng lạ."""
    v: dict[str, list] = {}
    for L in ds:
        for d in L.o["doan"]:
            for _, r in L.ban_doc(d) if not d["kieu"] else ():
                v.setdefault(d["ten"], []).extend(k["cao"] for k in r["khuc"] if k["cao"])
    return {g: float(np.median(x)) for g, x in v.items() if x}


def chon(L: Loi, d: dict, chuan: float) -> list[tuple]:
    """Chọn bản cho từng khúc (quy hoạch động): đúng chữ trước hết, rồi vừa nhịp, nhấn nhá, liền hơi với khúc trước.
    Cùng một câu mà các bản đọc khác nhau nhiều về ngữ điệu, nên chọn bản lên xuống rõ và nhấn đúng *từ cần nhấn* là cách làm giọng hay hơn nhiều nhất."""
    R, tay, ro = L.ban_doc(d), L.tay.get(d["khoa"]), L.ro.get(d["khoa"], {})
    n = len(d["khuc"])
    C = np.zeros((n, len(R)))
    TB = [float(np.median([r["khuc"][i]["len_xuong"] for _, r in R])) for i in range(n)]
    for i, k in enumerate(d["khuc"]):
        it, nt = min(r["khuc"][i]["sai"] for _, r in R), len(tieng(k["chu"]))
        for j, (h, r) in enumerate(R):
            q = r["khuc"][i]
            dl = q["e"] - q["s"]
            td = nt / max(dl, 0.1)
            c = 10 * (q["sai"] - it) + 3 * it + 9 * max(0, dl / 1.06 - max(k["cs"], 0.7) - 0.1)
            c += 0.55 * max(0, abs(12 * np.log2(q["cao"] / chuan)) - 0.6) if chuan and q["cao"] else 0
            c += 5 * max(0, 0.82 - q["p"]) + 3 * max(0, q["lang"] - 0.55) + 0.5 * max(0, 1.6 - q["len_xuong"])
            c -= 0.7 * (min(q["len_xuong"], TB[i] + 1.2) - TB[i])
            noi_ro = [0.12 * x[3] + 0.1 * x[4] for a, b in k["nhan"] for x in q["tu"][a:b] if x[3] is not None and x[4] is not None]
            c -= 1.2 * max(-1.0, min(1.0, float(np.mean(noi_ro)))) if noi_ro else 0
            if i == 0 and co_tho(d["kieu"]) and q["tu"][0][2] is not None:   # phải nghe ra tiếng thở trước chữ đầu, mà không lê thê
                tho = q["tu"][0][2] - q["s"]
                c += 6 * max(0, 0.65 - tho) + 3 * max(0, tho - 1.5)
                td = nt / max(dl - max(0, tho - 0.25), 0.1)
            C[i, j] = c + 2.5 * max(0, td - 6.6) + 2 * max(0, 3.4 - td) - (1000 if tay == h else 500 if ro.get(str(i)) == h else 0)

    def noi(i, a, b):   # giá nối khúc i-1 của bản a với khúc i của bản b
        qa, qb = R[a][1]["khuc"][i - 1], R[b][1]["khuc"][i]
        ho = d["khuc"][i]["t"] - d["khuc"][i - 1]["t"] - (qa["e"] - qa["s"])
        if a == b:
            return 0 if qa["nghi"] or ho < 0.45 else 1.8
        return 0.7 + 0.25 * abs(12 * np.log2(max(qa["cao"], 1) / max(qb["cao"], 1))) + \
            (0 if qa["nghi"] else 1.5) + (0 if R[b][1]["khuc"][i - 1]["nghi"] else 1.5)
    F, V = C[0].copy(), []
    for i in range(1, n):
        M = np.array([[F[a] + noi(i, a, b) for a in range(len(R))] for b in range(len(R))])
        V.append(M.argmin(1))
        F = M.min(1) + C[i]
    w = [int(F.argmin())]
    for v in V[::-1]:
        w.append(int(v[w[-1]]))
    return [(R[j][0], R[j][1]["khuc"][i]) for i, j in enumerate(w[::-1])]


def nhan_dong(L: Loi, d: dict, w: list[tuple]) -> list[tuple]:
    """Nhấn các *từ cần nhấn* trên những bản đã chọn. Trả về [(số bản, kết quả nghe đã đổi giây, file tiếng)]."""
    vung: dict[int, list] = {h: [] for h, _ in w}
    dai, cung, db = KIEU_DOC[L.o["doc"]][1:]
    for k, (h, q) in zip(d["khuc"], w):
        for a, b in k["nhan"]:
            t = [x for x in q["tu"][a:b] if x[1] is not None]
            if t:
                vung[h].append((max(q["s"], t[0][1] - 0.02), min(q["e"], t[-1][2])))
    F, doi = {}, {}
    for h, v in vung.items():
        F[h], doi[h] = L.noi / f"{d['khoa']}-{h}.wav", lambda t: t
        if v:
            x = doc_wav(F[h])
            y, doi[h] = nhan(x, cao_do(ha16(x)), v, dai, cung, db)
            F[h] = L.noi / f"{d['khoa']}-{h}-nhan.wav"
            ghi_wav(F[h], y)
    o = []
    for h, q in w:
        g = doi[h]
        o.append((h, {**q, "s": g(q["s"]), "e": g(q["e"]), "nghi": g(q["e"] + q["nghi"]) - g(q["e"]),
                      "tu": [[x[0], g(x[1]), g(x[2])] if x[1] is not None else [x[0], None, None] for x in q["tu"]]}, F[h]))
    return o


def xep(L: Loi, chuan: dict) -> list[dict]:
    """Đặt từng khúc vào đúng giây. Trả về danh sách miếng tiếng: {f, cat, t, dl, nhanh, chu, giong, co}."""
    phim, K = L.loai == "phim", []
    for d in L.o["doan"]:
        w = nhan_dong(L, d, chon(L, d, 0 if d["kieu"] else chuan.get(d["ten"], 0)))
        for i, (k, (h, q, wav)) in enumerate(zip(d["khuc"], w)):
            cuoi, lien = i == len(d["khuc"]) - 1, i and w[i - 1][0] == h
            a = q["s"] - min(0.06, w[i - 1][1]["nghi"] * 0.4 if lien else 0.06)
            b = q["e"] + (0.12 if cuoi else min(0.12, q["nghi"] * 0.5))
            K.append({"chu": k["chu"], "goc": k["goc"], "giong": d["giong"], "f": str(wav), "ban": h, "cat": [max(0, a), b],
                      "moc": k["t"], "han": k["han"], "dau_doan": i == 0, "sai": q["sai"], "cho": q["cho"], "nghi": q["nghi"],
                      "tu_den": [q["s"], q["e"]], "tu": q["tu"], "khoa": d["khoa"], "so": i, "kieu": d["kieu"] if i == 0 else ""})
    het = lambda s: bool(re.search(r"[.!?]$", s))
    dung = -0.2
    for i, k in enumerate(K):
        nn, p = toc_do(L.o["doc"], k["giong"]), K[i - 1] if i else None
        noi = p and not k["dau_doan"] and p["giong"] == k["giong"]
        s = max(k["moc"] + (0.05 if phim else 0.1), dung + ((0.10 if not het(p["chu"]) else 0.24) if noi else 0.16))
        han = (k["han"] or (K[i + 1]["moc"] if i + 1 < len(K) else L.dai - 0.25)) + (0.12 if phim else 0.2)
        dl, t = (k["cat"][1] - k["cat"][0]) / nn, 1.0
        if dl > han - s:
            t = min(1.1, dl / max(0.3, han - s))          # chật giờ: đọc nhanh hơn tối đa 10%
        elif not phim and L.o["doc"] != "vui" and dl / 0.955 < han - s - 0.35:
            t = 0.955                                     # rộng giờ: đọc thong thả hơn một chút
        k["nhanh"], k["t"], k["dl"] = t * nn, s, dl / t
        dung = s + dl / t
    for k, p in zip(K[1:], K) if not phim else []:        # các vế của cùng một câu đứng gần nhau, không hở lâu giữa câu
        ho = k["t"] - (p["t"] + p["dl"])
        if not k["dau_doan"] and not het(p["chu"]) and ho > 0.5:
            som = min(0.75, ho - 0.42)
            k["t"] -= som
            if ho - som > 0.55:
                p["t"] += min(0.55, ho - som - 0.45)
    for k, p in zip(K[1:], K):                            # hai khúc đọc dính liền trong một bản: giữ nguyên hơi, không cắt giữa chừng
        if k["dau_doan"] or k["f"] != p["f"] or p["nghi"]:
            continue
        ho, tn = k["t"] - (p["t"] + p["dl"]), max(0.0, k["tu_den"][0] - p["tu_den"][1]) / p["nhanh"]
        if ho - tn > 0.85:
            k["cat_dinh"] = True
            continue
        if not p.get("lien"):
            p["t"] += min(0.45, max(0, ho - tn - 0.4))
        p["cat"][1] = k["cat"][0] = (p["tu_den"][1] + k["tu_den"][0]) / 2
        k["nhanh"] = p["nhanh"]
        p["dl"], k["dl"] = ((q["cat"][1] - q["cat"][0]) / q["nhanh"] for q in (p, k))
        k["t"], k["lien"] = p["t"] + p["dl"], True
    cu, tr = K[-1], K[-2] if len(K) > 1 else None          # câu cuối sát hết video thì vào sớm hơn, miễn là còn chỗ sau câu trước
    if not phim and not cu.get("lien"):
        cu["t"] -= max(0, min(0.5, 0.4 - (L.dai - cu["t"] - cu["dl"]), cu["t"] - (tr["t"] + tr["dl"] + 0.24 if tr else 0)))
    for i, k in enumerate(K):
        e, sau, co = k["t"] + k["dl"], K[i + 1]["t"] if i + 1 < len(K) else L.dai, []
        if k["t"] - k["moc"] > (0.6 if phim else 0.95):
            co.append(f"vào muộn {k['t'] - k['moc']:.1f}s")
        if e > L.dai - 0.15:
            co.append("sát hết video: đặt câu này sớm hơn hoặc rút lời")
        elif e > sau + 0.02:
            co.append("đè câu sau")
        if k.get("cat_dinh"):
            co.append("hình cần nghỉ mà giọng đọc liền")
        if k["sai"]:
            co.append(f"máy nghe ra khác: {'; '.join(k['cho'])}")
        if k["nhanh"] / toc_do(L.o["doc"], k["giong"]) > 1.085:
            co.append("phải đọc nhanh, nên rút lời")
        k["co"] = co
    return K


# ---------------------------------------------------------------- trộn
def mot_loi(c: dict) -> np.ndarray:
    """Cắt, chỉnh nhanh chậm và cao thấp, lọc nhẹ, đưa mọi câu về cùng một mức."""
    loc = ["highpass=f=85", "equalizer=f=3400:t=q:w=1.1:g=1.5", "acompressor=threshold=-21dB:ratio=2.4:attack=6:release=120:makeup=1.6",
           "deesser=i=0.25"]
    nc, nh = GIONG[c["giong"]][1], c["nhanh"]
    if abs(nh - 1) > 0.004 or nc:
        loc.insert(0, f"rubberband=tempo={nh:.4f}:pitch={2 ** (nc / 12):.5f}:pitchq=quality:formant={'shifted' if nc else 'preserved'}")
    x = giai_ma(Path(c["f"]), ",".join([f"atrim=start={c['cat'][0]:.3f}:end={c['cat'][1]:.3f}", "asetpts=PTS-STARTPTS"] + loc), 1).astype(np.float64)
    e = bao(x)
    co = np.flatnonzero(e > e.max() * 0.02)
    x = x[max(0, co[0] - 700):co[-1] + 2400].copy()
    x[:240] *= np.linspace(0, 1, 240)
    k = min(1400, len(x) // 3)
    x[-k:] *= np.linspace(1, 0, k) ** 1.5
    e = bao(x)
    return x * 10 ** (-20 / 20) / np.sqrt((x[e > e.max() * 0.12] ** 2).mean()) * 1.45


def nhun(b: np.ndarray, k: dict) -> np.ndarray:
    """Đường nhỏ dần của nền (0 = bình thường, 1 = nhỏ hẳn) theo chỗ có lời."""
    b = b.copy()
    d = np.flatnonzero(np.diff(np.concatenate([[0], b, [0]])))
    for s, e in zip(d[1:-1:2], d[2::2]):
        if e - s < k["gop"] * SR:
            b[s:e] = 1
    i, idx = np.flatnonzero(b), np.arange(len(b))
    sau = np.searchsorted(i, idx)
    den = np.where(sau < len(i), i[np.minimum(sau, len(i) - 1)] - idx, 10 ** 9)
    tu = np.where(sau > 0, idx - i[np.maximum(sau - 1, 0)], 10 ** 9)
    r = np.maximum(np.clip(1 - den / (k["truoc"] * SR), 0, 1), np.clip(1 - tu / (k["len"] * SR), 0, 1))
    return (r * r * (3 - 2 * r)).astype(np.float32)


def do_to(f: Path) -> tuple[float, str]:
    """Bộ lọc âm lượng để đạt đúng LUFS, đỉnh dưới -1,5 dB."""
    g, i2 = 0.0, 0.0
    for _ in range(6):
        af = f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=4:release=60:level=false,aresample=48000"
        r = run([ffmpeg(), "-hide_banner", "-nostats", "-i", f, "-af", af + ",ebur128=peak=true:framelog=quiet", "-f", "null", "-"]).stderr
        i2 = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        if abs(i2 - LUFS) < 0.15:
            break
        g += LUFS - i2
    return i2, af


def tron(L: Loi, K: list[dict]) -> dict:
    """Ghi loi.wav (chỉ có giọng) và phụ đề; có '= hinh' thì trộn với nền rồi ghép vào video."""
    N = int(round(L.dai * SR))
    G: list[dict] = []
    for k in K:   # gộp các khúc đọc liền hơi thành một miếng tiếng
        if k.get("lien"):
            G[-1]["cat"] = [G[-1]["cat"][0], k["cat"][1]]
        else:
            G.append(dict(k, cat=list(k["cat"])))
    with ThreadPoolExecutor(4) as p:
        X = list(p.map(mot_loi, G))
    loi, co = np.zeros(N, np.float32), np.zeros(N, np.int8)
    for c, x in zip(G, X):
        i = int(c["t"] * SR)
        n = max(0, min(len(x), N - i))
        loi[i:i + n] += x[:n].astype(np.float32)
        co[i:i + n] = 1
    wav = L.f.with_suffix(".wav")
    ghi_wav(wav, loi * 0.98 / max(1.0, float(np.abs(loi).max())))
    write_json(clip_work_dir(wav) / "transcript.json", phu_de(wav, K))
    kq = {"wav": wav}
    if not L.hinh:
        return kq
    nen = resolve(L.o["nen"]) if isinstance(L.o.get("nen"), str) else (L.hinh if probe(L.hinh)["has_audio"] else None)
    tr = np.repeat(loi[:, None], 2, 1)
    if nen and L.o.get("nen") != "khong":
        k, x = KIEU[L.loai], giai_ma(nen)
        n = min(N, len(x))
        y = np.zeros((N, 2), np.float32)
        y[:n] = x[:n]
        if muc(y) > -70:
            y *= 10 ** ((k["nen"] - muc(y)) / 20)
            y *= (10 ** (-k["ha"] * nhun(co, k) / 20))[:, None]
            q = int(0.3 * SR)
            y[-q:] *= (np.cos(np.linspace(0, np.pi / 2, q)) ** 2)[:, None].astype(np.float32)   # cuối bài chỉ nền nhỏ dần, không đụng tới lời
            kq["hon_nen"] = min(muc(loi[int(c["t"] * SR):int((c["t"] + c["dl"]) * SR)]) - muc(y[int(c["t"] * SR):int((c["t"] + c["dl"]) * SR)]) for c in G)
            tr, kq["nen"] = tr + y, y.mean(1)
    tr[-480:] *= np.linspace(1, 0, 480, dtype=np.float32)[:, None]
    tam = L.noi / "tron.wav"
    ghi_wav(tam, tr * 0.98 / max(0.98, float(np.abs(tr).max())))
    kq["lufs"], af = do_to(tam)
    ra = resolve(L.o["ra"]) if L.o.get("ra") else L.hinh.parent / "co-giong-doc" / L.hinh.name
    if ra.resolve() == L.hinh.resolve():
        raise SystemExit("'= ra' trùng với video gốc: phải ghi ra file khác")
    ra.parent.mkdir(parents=True, exist_ok=True)
    moi = ra.with_name(ra.stem + ".tam.mp4")
    run([ffmpeg(), "-y", "-hide_banner", "-i", L.hinh, "-i", tam, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", af,
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", moi])
    os.replace(moi, ra)
    kq["ra"] = ra
    return kq


def phu_de(wav: Path, K: list[dict]) -> dict:
    """transcript.json đúng định dạng của transcribe.py: chữ lấy từ lời (không sai chính tả), giây lấy từ máy nghe."""
    segs = []
    for k in K:
        w, t = chu_hien(k["goc"]), k["tu"]
        a, dl = k["t"], k["dl"]
        doi = lambda s: a + (s - k["cat"][0]) / k["nhanh"]
        moc, i = [], 0
        for _, x in w:   # mỗi từ trong lời ứng với một hoặc nhiều tiếng đọc
            n = len(tieng(x))
            c = [q for q in t[i:i + n] if q[1] is not None]
            moc.append((doi(c[0][1]), doi(c[-1][2])) if c else None)
            i += n
        ws = []
        for j, (x, _) in enumerate(w):
            s, e = moc[j] or (a + dl * j / len(w), a + dl * (j + 1) / len(w))
            s = max(s, ws[-1]["e"] if ws else a)
            e = max(s + 0.05, min(e, a + dl + 0.1))
            tu = x.split()
            for h, y in enumerate(tu):   # cụm đổi cách viết ("SPF 50") chia đều quãng giờ của nó
                ws.append({"w": y, "s": round(s + (e - s) * h / len(tu), 2), "e": round(s + (e - s) * (h + 1) / len(tu), 2), "p": 1})
        segs.append({"start": ws[0]["s"], "end": ws[-1]["e"], "text": " ".join(x for x, _ in w), "words": ws})
    return {"file": str(wav), "language": "vi", "nguon": "voice.py", "segments": segs}


# ---------------------------------------------------------------- kiểm tra bản cuối
def md5_hinh(f: Path) -> str:
    return run([ffmpeg(), "-v", "error", "-i", f, "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"]).stdout.strip()


def nghe_cau(model, y: np.ndarray, goc: list[str], kieu: str = "", **k) -> tuple[int, str]:
    """Nghe riêng một câu ngắn (16 kHz): số tiếng sai, và nghe ra khác ở đâu."""
    y = np.concatenate([np.zeros(4800, np.float32), y.astype(np.float32), np.zeros(8000, np.float32)])
    ra = [t for ts in tieng_nghe([w[0] for w in nghe(model, y, **k)], goc) for t in ts]
    lech = [o for o in bo_lech(khop(goc, ra)[0], kieu) if o[0] != "equal"]
    return (sum(max(i1 - i0, j1 - j0) for _, i0, i1, j0, j1 in lech) + (5 if THO & set(ra) else 0),
            "; ".join(" ".join(goc[i0:i1]) + "→" + " ".join(ra[j0:j1]) for _, i0, i1, j0, j1 in lech))


def kiem(L: Loi, K: list[dict], kq: dict, model) -> list[str]:
    """Máy nghe lại bản đã trộn (có nhạc) như người xem; so hình với video gốc. Các nhịp nghe chưa rõ ghi vào kq["chua_ro"]."""
    loi, kq["chua_ro"] = [], []
    f = kq.get("ra") or kq["wav"]
    if kq.get("ra"):
        if md5_hinh(L.hinh) != md5_hinh(f):
            loi.append("HÌNH KHÁC BẢN GỐC")
        a, b = probe(L.hinh)["duration"], probe(f)["duration"]
        if abs(a - b) > 0.06:
            loi.append(f"độ dài lệch: {a:.2f}s và {b:.2f}s")
        if kq.get("hon_nen", 99) < 9:
            loi.append(f"nền còn lớn (lời chỉ hơn nền {kq['hon_nen']:.0f} dB)")
    y, goc = giai_ma(f, kenh=1, sr=16000), [t for k in K for t in tieng(k["chu"])]
    cua = [i for i, k in enumerate(K) for _ in tieng(k["chu"])]   # tiếng thứ mấy thuộc nhịp nào
    tu = nghe(model, y, beam_size=5, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=700, speech_pad_ms=300))
    ops, _ = khop(goc, [t for ts in tieng_nghe([w[0] for w in tu], goc) for t in ts])
    dung, nghi = sum(i1 - i0 for l, i0, i1, *_ in ops if l == "equal"), {}
    for l, i0, i1, *_ in ops:
        for q in range(i0, max(i1, i0 + 1)) if l != "equal" else ():
            n = cua[min(q, len(cua) - 1)]
            nghi[n] = nghi.get(n, 0) + (q < i1)
    for n, thieu in sorted(nghi.items()):   # nghe cả bài thì máy hay bỏ sót: nghe riêng câu đó rồi mới kết luận
        k = K[n]
        sai, cho = nghe_cau(model, y[int(max(0, k["t"] - 0.3) * 16000):int((k["t"] + k["dl"] + 0.3) * 16000)], tieng(k["chu"]), k["kieu"], beam_size=5)
        if sai:
            kq["chua_ro"].append(n)
            print(f"   {k['t']:7.2f}s  {k['chu']}  << khi có nhạc máy nghe ra: {cho}")
        else:
            dung += thieu
    ty_le = 100 * dung / max(1, len(goc))
    print(f"   máy nghe lại bản cuối: khớp {ty_le:.1f}% của {len(goc)} tiếng")
    if ty_le < 90:
        loi.append("máy nghe lại khớp dưới 90%: nghe thử kỹ")
    return loi


def doi_ban(L: Loi, K: list[dict], kq: dict, model) -> int:
    """Câu nghe chưa rõ khi có nhạc: đặt từng bản đọc khác lên đúng đoạn nhạc đó rồi nghe, bản nào rõ hơn thì nhớ để dùng. Trả về số câu đã đổi."""
    D, doi = {d["khoa"]: d for d in L.o["doan"]}, 0
    for n in kq["chua_ro"]:
        k = K[n]
        d, i = D[k["khoa"]], k["so"]
        R, thu = L.ban_doc(d), []
        it = min(r["khuc"][i]["sai"] for _, r in R)
        for h, r in R if not L.tay.get(k["khoa"]) else ():
            q = r["khuc"][i]
            ho_truoc, ho_sau = not i or r["khuc"][i - 1]["nghi"], i == len(d["khuc"]) - 1 or q["nghi"]   # hai đầu có chỗ nghỉ thì mới cắt rời được
            if q["sai"] > it or (h != k["ban"] and not (ho_truoc and ho_sau and (q["e"] - q["s"]) / 1.06 <= max(d["khuc"][i]["cs"], 0.8) + 0.15)):
                continue
            x = mot_loi({**k, "f": str(L.noi / f"{k['khoa']}-{h}.wav"), "cat": [max(0, q["s"] - 0.06), q["e"] + 0.08]}).astype(np.float32)
            dem, a = int(0.3 * SR), max(0, int((k["t"] - 0.3) * SR))
            y = np.zeros(len(x) + 2 * dem, np.float32)
            y[dem:dem + len(x)] = x
            if "nen" in kq:
                m = kq["nen"][a:a + len(y)]
                y[:len(m)] += m
            y = ha16(y / max(1.0, float(np.abs(y).max())) * 0.9)
            thu.append((sum(nghe_cau(model, y, tieng(k["chu"]), k["kieu"], beam_size=b)[0] for b in (5, 1)), h != k["ban"], h))   # nghe hai kiểu cho đỡ hên xui
        if thu and min(thu)[2] != k["ban"]:
            L.ro.setdefault(k["khoa"], {})[str(i)] = min(thu)[2]
            doi += 1
    if doi:
        write_json(L.noi / f"ban-ro{L.duoi}.json", L.ro)
    return doi


def luoi(L: Loi, K: list[dict]) -> Path:
    """Lưới khung hình lúc từng câu đang đọc, để soát lời có đúng cảnh không."""
    from PIL import Image, ImageDraw, ImageFont
    chu, dam = (ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / n), 15) for n in ("arial.ttf", "arialbd.ttf"))

    def khung(k):
        p = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{k['t'] + k['dl'] / 2:.2f}", "-i", str(L.hinh), "-frames:v", "1",
                            "-vf", "scale=300:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
        return Image.open(io.BytesIO(p)).convert("RGB")
    with ThreadPoolExecutor(6) as p:
        H = list(p.map(khung, K))
    h, cot = H[0].height, 6
    im = Image.new("RGB", (cot * 306, -(-len(H) // cot) * (h + 64)), "white")
    d = ImageDraw.Draw(im)
    for i, (x, k) in enumerate(zip(H, K)):
        X, Y = i % cot * 306, i // cot * (h + 64)
        im.paste(x, (X, Y))
        d.text((X + 3, Y + h + 2), f"{k['t']:.1f}s {k['giong']}", font=dam, fill="#b00")
        d.multiline_text((X + 78, Y + h + 2), "\n".join(textwrap.wrap(k["chu"], 29)[:3]), font=chu, fill="black", spacing=2)
    ra = L.noi / f"luoi{L.duoi}.png"
    im.save(ra)
    return ra


# ---------------------------------------------------------------- lệnh
def lenh_soat(files: list[Path]) -> bool:
    on = True
    for f in files:
        L = Loi(f)
        ks = [(d, k) for d in L.o["doan"] for k in d["khuc"]]
        tong = sum(uoc(k["chu"]) for _, k in ks)
        print(f"== {f}: {len(L.o['doan'])} lần đọc, {len(ks)} nhịp, lời khoảng {tong:.0f}s trên {L.dai:.0f}s ({100 * tong / L.dai:.0f}%)")
        tre = 0.0
        for d, k in ks:
            u = uoc(k["chu"]) / toc_do(L.o["doc"], d["giong"]) + (0.7 if co_tho(d["kieu"]) and k is d["khuc"][0] else 0)
            tre = max(0.0, tre + u - k["cs"])
            ly = ([f"dài quá: cần {u:.1f}s, chỉ có {k['cs']:.1f}s, muộn dần {tre:.1f}s"] if tre > 0.35 else []) + tu_kho(k["chu"])
            if ly:
                on = False
                print(f"   {k['t']:7.2f}s  {k['chu']}\n            → {'; '.join(ly)}")
        for d in L.o["doan"]:
            for x in tu_nhien(d["chu"]):
                on = False
                print(f"   dòng {d['dong']}: {x}")
            if len(d["chu"]) > 230:
                on = False
                print(f"   dòng {d['dong']}: {len(d['chu'])} chữ cái, nên tách thành hai dòng (dưới 230)")
        bc = [d["kieu"] for d in L.o["doan"] if d["kieu"]]
        if bc:
            print(f"   biểu cảm: {', '.join(bc)}" + ("  → hơi dày: khoảng 10 giây một chỗ, đừng lặp một kiểu" if len(bc) > max(3, L.dai / 9) or len(set(bc)) < len(bc) else ""))
        for x in nhip_noi([k for _, k in ks], L.dai):
            print(f"   {x}")
        if tong / L.dai > 0.8:
            print("   lời chiếm trên 80% video: người xem dễ mệt, nên bớt lời")
    print("Lời ổn, chạy tiếp: voice.py lam ..." if on else "Sửa các chỗ trên rồi soát lại (câu nào chấp nhận được thì bỏ qua).")
    return on


def lenh_lam(files: list[Path], so_may: int, nghe_lai: bool):
    ds = [Loi(f) for f in files]
    t0 = time.time()
    doc_va_nghe(ds, so_may)
    chuan = cao_thuong(ds)
    model = None
    for L in ds:
        for lan in (1, 2):
            K = xep(L, chuan)
            kq = tron(L, K)
            write_json(L.noi / f"lich{L.duoi}.json", {"dai": L.dai, "loi": [{k: v for k, v in c.items() if k != "tu"} for c in K]})
            print(f"\n== {L.f}: {len(K)} nhịp, lời {sum(k['dl'] for k in K):.0f}s / {L.dai:.0f}s")
            for k in K:
                if k["co"]:
                    print(f"   {k['t']:7.2f}s  {k['chu']}  << {', '.join(k['co'])}")
            if not nghe_lai:
                break
            if model is None:
                from transcribe import load_model
                model, _ = load_model("large-v3-turbo")
            for x in kiem(L, K, kq, model):
                print(f"   CẢNH BÁO: {x}")
            n = doi_ban(L, K, kq, model) if lan == 1 and kq["chua_ro"] else 0
            if not n:
                break
            print(f"   đổi {n} câu sang bản đọc rõ hơn, ghép lại...")
        print(f"   giọng: {kq['wav']}")
        if kq.get("ra"):
            print(f"   video có giọng: {kq['ra']}  ({kq['lufs']:.1f} LUFS" + (f", lời hơn nền {kq['hon_nen']:.0f} dB)" if "hon_nen" in kq else ")"))
            print(f"   lưới hình soát lời (xem bằng Read): {luoi(L, K)}")
    print(f"\nXONG sau {(time.time() - t0) / 60:.1f} phút.")


def lenh_xem(L: Loi, chu: str):
    for d in L.o["doan"]:
        if chu.lower() not in d["chu"].lower():
            continue
        print(f"[{d['khoa']}] {d['ten']}: {d['chu']}" + (f"   (đang ép dùng bản {L.tay[d['khoa']]})" if L.tay.get(d["khoa"]) else ""))
        for h, r in L.ban_doc(d):
            print(f"   bản {h}: {r['dai']:.1f}s  sai {sum(k['sai'] for k in r['khuc'])}  nghe ra: {r['nghe']}")
            print(f"           {L.noi / (d['khoa'] + f'-{h}.wav')}")


def lenh_chon(L: Loi, chu: str, ban: int):
    ds = [d for d in L.o["doan"] if chu.lower() in d["chu"].lower()]
    if len(ds) != 1:
        raise SystemExit(f"Có {len(ds)} câu chứa '{chu}', cần ghi rõ hơn để còn đúng một câu.")
    d = ds[0]
    if ban and ban not in [h for h, _ in L.ban_doc(d)]:
        raise SystemExit(f"Câu này chưa có bản {ban}. Xem: voice.py xem {L.f} \"{chu}\"")
    L.tay = {**L.tay, d["khoa"]: ban} if ban else {k: v for k, v in L.tay.items() if k != d["khoa"]}
    write_json(L.noi / "chon-tay.json", L.tay)
    print(f"Đã ghi nhớ. Chạy lại `voice.py lam {L.f}` để ghép.")


def lenh_thu(cau: str, ma: str):
    noi = WORK / "giong-doc" / "thu"
    ra = noi / f"thu-{ma}-{int(time.time())}.wav"
    may = MayDoc(noi, 1)
    try:
        may.giao([{"chu": cau, "ten": GIONG[ma][0], "hat": 1, "ra": str(ra)}])
        while not ra.exists():
            may.nhac()
            time.sleep(0.3)
    finally:
        may.dong()
    print(f"Đọc thử giọng {GIONG[ma][0]}: {ra}")


def main():
    ap = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    sp = ap.add_subparsers(dest="lenh", required=True)
    sp.add_parser("kiem-tra")
    p = sp.add_parser("thu"); p.add_argument("cau"); p.add_argument("--giong", default="TL", choices=list(GIONG))
    p = sp.add_parser("soat"); p.add_argument("loi", nargs="+")
    p = sp.add_parser("lam"); p.add_argument("loi", nargs="+"); p.add_argument("--may", type=int, default=max(1, min(3, (os.cpu_count() or 4) // 2 - 1)), help="số máy đọc chạy cùng lúc")
    p.add_argument("--khong-nghe-lai", action="store_true", help="bỏ bước máy nghe lại bản cuối")
    p = sp.add_parser("xem"); p.add_argument("loi"); p.add_argument("chu")
    p = sp.add_parser("chon"); p.add_argument("loi"); p.add_argument("chu"); p.add_argument("ban", type=int)
    a = ap.parse_args()
    tn = BRAND / "thuat-ngu.txt"
    dat_ten([str(load_yaml(BRAND / "brand.yaml").get("ten") or "")] +
            ([x for x in tn.read_text(encoding="utf-8-sig").splitlines() if x[:1] != "#"] if tn.exists() else []))
    if a.lenh == "kiem-tra":
        d = nha()
        print(f"Giọng đọc: {'đã cài tại ' + str(d) if d else 'CHƯA CÀI (gõ /cai-dat-video, chọn Giọng đọc Trúc Ly)'}")
        print("Biểu cảm (~tên: trước mốc giây): " + ", ".join(f"{t} = {b[4]}" for t, b in KIEU_BC.items()))
        print("Mã giọng: " + ", ".join(f"{m} = {g[0]}" + (" (mặc định)" if m == "TL" else "") for m, g in GIONG.items()))
    elif a.lenh == "thu":
        lenh_thu(a.cau, a.giong)
    elif a.lenh == "soat":
        lenh_soat([resolve(x) for x in a.loi])
    elif a.lenh == "lam":
        lenh_lam([resolve(x) for x in a.loi], a.may, not a.khong_nghe_lai)
    elif a.lenh == "xem":
        lenh_xem(Loi(resolve(a.loi)), a.chu)
    else:
        lenh_chon(Loi(resolve(a.loi)), a.chu, a.ban)


if __name__ == "__main__":
    main()
