"""Lời đọc cho video: đọc file lời có mốc giây, đổi số ra chữ, so lời với tiếng máy nghe được. Dùng chung trong voice.py.

File lời (loi.txt): mỗi dòng là MỘT hơi đọc (dưới 230 chữ cái, 1–4 câu liền ý), đặt mốc [giây] trước mỗi nhịp:
  [0.4] Cứ tẩy tế bào chết mỗi ngày? [3.1] Da bạn đang kêu cứu đấy!
  LA: [6.0] Chị ơi, để em xem nào.        <- lời nhân vật khác, mã giọng ở bảng GIONG; không ghi mã = giọng chính
  [8.5>11] ...                            <- hạn chót phải đọc xong (không ghi thì hạn là mốc kế tiếp)
  {SPF 50|ét pê ép năm mươi}              <- phụ đề hiện vế trái, máy đọc vế phải (chữ thông dụng tự đổi, xem HIEN)
  ~can-ngan: [1.9] Ối, khoan đã!           <- câu có biểu cảm, tên ở bảng KIEU_BC (voice_bieu_cam.py); phụ đề không hiện tên biểu cảm
  Càng liếm là *càng nứt* đấy!            <- *từ cần nhấn*: đọc chậm, cao và to hơn một chút, phụ đề bỏ dấu sao
Dòng bắt đầu bằng "=" là khai báo (loai, doc, hinh, nen, ra, dai, giong, ban, vai), "#" là ghi chú. Chi tiết: reference/long-tieng.md.
"""
from __future__ import annotations

import difflib
import hashlib
import re
import unicodedata
from collections import Counter
from pathlib import Path

from voice_bieu_cam import KIEU_BC

GIONG_CHINH = "Trúc Ly"   # giọng mặc định của plugin
# mã: (tên giọng VieNeu, nâng/hạ mấy nửa cung, tốc độ)
GIONG = {
    "TL": (GIONG_CHINH, 0, 1.0),          # người dẫn chuyện, nhân vật nữ chính
    "LA": ("Ngọc Huyền", 0, 1.0),         # nhân viên spa, chuyên viên tư vấn
    "BAN": ("Quỳnh Anh", 0, 1.0),         # bạn bè, khách nữ
    "BA": ("Đoan Trang", -2.5, 0.95),     # bà lớn tuổi
    "AN": ("Hải Đăng", 0, 1.0),           # nam trẻ
    "ONG": ("Phạm Tuyên", -1.5, 0.97),    # ông lớn tuổi
    "NHI": ("Quỳnh Anh", 5, 1.04),        # nhân vật nhỏ xíu, vui nhộn (nâng giọng)
    "XAU": ("Minh Đức", -3.5, 1.0),       # quái vật, tin đồn (hạ giọng)
    "MAY": ("Mai Anh", 0, 1.0),           # máy chỉ đường, loa thông báo
}
# kiểu đọc, khai báo bằng "= doc": (tốc độ, từ nhấn: dài gấp, cao thêm mấy nửa cung, to thêm mấy dB). Chủ dự án chọn "vui" làm mặc định (30/12/2026)
KIEU_DOC = {"vui": (1.10, 1.3, 2.0, 4.0), "vua": (1.0, 1.22, 1.2, 3.0), "nhe": (0.90, 1.1, 0.5, 1.0)}
DOC_CHINH = "vui"
MOC = re.compile(r"\[(\d+(?:\.\d+)?)(?:>(\d+(?:\.\d+)?))?\]")
KEP = re.compile(r"\{([^{}|]*)\|([^{}|]*)\}")   # {chữ hiện|cách đọc}
# chữ tả biểu cảm, tiếng động: [thở dài], (cười), ♪... Phụ đề chỉ hiện lời nói nên các chữ này phải bỏ
BIEU_CAM = re.compile(r"\[[^\[\]]*\]|\((?=[^()]*\b(?:cười|thở|hắng giọng|ho|khóc|la hét|reo|vỗ tay|nhạc|âm nhạc|im lặng|tiếng \w+)\b)[^()]*\)|[♪♫]", re.I)


def khoa(ten_giong: str, chu: str, kieu: str = "") -> str:
    """Mã của một lần đọc: đổi lời hoặc đổi giọng thì thành mã mới, đổi mốc giây hay chỗ nhấn thì dùng lại bản đã đọc."""
    return hashlib.sha1(f"{ten_giong}|{chu}{'|giu dau' if cam_ngan(chu) else ''}{'|~' + kieu if kieu else ''}".encode("utf-8")).hexdigest()[:12]


def bo_bieu_cam(tu: list[dict]) -> list[dict]:
    """Bỏ khỏi phụ đề các chữ tả biểu cảm trong transcript ([{w, s, e}]), kể cả khi máy nghe tách thành nhiều từ: '(thở' + 'dài)'."""
    cau, o = " ".join(w["w"] for w in tu), []
    bo, i = [m.span() for m in BIEU_CAM.finditer(cau)], 0
    for w in tu:
        a, b = i, i + len(w["w"])
        i = b + 1
        con = "".join(cau[k] for k in range(a, b) if not any(x <= k < y for x, y in bo))
        if con == w["w"]:
            o.append(w)
        elif re.search(r"\w", con):
            o.append({**w, "w": con})
    return o


def toc_do(doc: str, ma: str) -> float:
    """Tốc độ của một giọng theo kiểu đọc. Giọng hạ trầm (người già, quái vật) giữ tốc độ riêng vì đọc nhanh dễ nuốt chữ."""
    _, cung, td = GIONG[ma]
    return td if cung < 0 else td * KIEU_DOC[doc][0]


def cam_ngan(chu: str) -> bool:
    """Câu cảm thán, câu hỏi dưới 5 tiếng: VieNeu tự đổi dấu ! ? cuối thành dấu chấm nên đọc cụt, voice_worker.py phải giữ dấu lại."""
    return chu[-1:] in "!?" and len(chu.split()) < 5


def them_vai(cho: str, s: str):
    """'= vai RIA Thiện Minh +0 1.0': thêm một mã giọng cho phim (tên giọng VieNeu, nâng/hạ mấy nửa cung, tốc độ)."""
    m = re.fullmatch(r"([A-Z]{2,4})\s+(\D+?)(?:\s+([+-]?\d+(?:\.\d+)?))?(?:\s+(\d+(?:\.\d+)?))?", s.strip())
    if not m:
        raise SystemExit(f"{cho}: viết '= vai <MÃ> <tên giọng> [nâng/hạ mấy nửa cung] [tốc độ]', vd '= vai RIA Thiện Minh -1 0.97'")
    g = (m[2].strip(), float(m[3] or 0), float(m[4] or 1))
    if GIONG.setdefault(m[1], g) != g:
        raise SystemExit(f"{cho}: mã {m[1]} đã là giọng {GIONG[m[1]][0]}, đặt mã khác")


def cho_nhan(s: str) -> list[list[int]]:
    """Các đoạn *cần nhấn*, tính bằng thứ tự tiếng: 'Càng liếm là *càng nứt* đấy' → [[3, 5]]."""
    o, n = [], 0
    for i, x in enumerate(s.split("*")):
        m = len(tieng(x))
        if i % 2 and m:
            o.append([n, n + m])
        n += m
    return o


def doc_loi(f: Path) -> dict:
    """Trả về các khai báo và `doan`: [{dong, giong, ten, chu, khoa, khuc: [{t, han, chu}]}]."""
    o: dict = {"file": str(f), "doan": []}
    for so, d in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
        d = unicodedata.normalize("NFC", d.strip())
        if not d or d[0] == "#":
            continue
        if d[0] == "=":
            p = d[1:].split(None, 1)
            if p[0] == "vai":
                them_vai(f"{f.name} dòng {so}", p[1] if len(p) > 1 else "")
            else:
                o[p[0]] = p[1].strip() if len(p) > 1 else True
            continue
        m = re.match(r"([A-Z]{2,4})?(?:~([a-z-]+))?:\s*", d)
        g, bc = (m[1] or "TL", m[2] or "") if m else ("TL", "")
        d = d[m.end():] if m else d
        if g not in GIONG:
            raise SystemExit(f"{f.name} dòng {so}: không có mã giọng {g}. Có: {', '.join(GIONG)}")
        if bc and bc not in KIEU_BC:
            raise SystemExit(f"{f.name} dòng {so}: không có biểu cảm ~{bc}. Có: {', '.join(KIEU_BC)}")
        ph = MOC.split(d)
        if ph[0].strip():
            raise SystemExit(f"{f.name} dòng {so}: thiếu mốc [giây] ở đầu dòng: {d[:40]}")
        kh = [{"t": float(ph[i]), "han": float(ph[i + 1]) if ph[i + 1] else None, "goc": re.sub(r"\s+", " ", ph[i + 2]).strip()}
              for i in range(1, len(ph), 3)]
        for k in kh:
            k["chu"] = KEP.sub(r"\2", k["goc"])
            if k["chu"].count("*") % 2:
                raise SystemExit(f"{f.name} dòng {so}: dấu * phải có đủ cặp quanh từ cần nhấn: {k['goc'][:60]}")
            k["nhan"], k["chu"] = cho_nhan(k["chu"]), k["chu"].replace("*", "")
            if re.search(r"[{}|]", k["chu"]):
                raise SystemExit(f"{f.name} dòng {so}: viết {{chữ hiện|cách đọc}} chưa đúng: {k['goc'][:60]}")
        if BIEU_CAM.search(d_chu := " ".join(k["goc"] for k in kh)) or "[" in d_chu:
            raise SystemExit(f"{f.name} dòng {so}: trong ngoặc vuông chỉ có mốc giây. Không ghi [cười], (thở dài): muốn có thở dài, ngạc nhiên thì ghi ~tên biểu cảm đầu dòng (vd ~tho-dai: [3.0] ...), "
                             "hãy để cảm xúc trong lời (Ôi trời ơi! Thích thế!)")
        if any(not k["chu"] for k in kh):
            raise SystemExit(f"{f.name} dòng {so}: có mốc [giây] mà không có lời")
        o["doan"].append({"dong": so, "giong": g, "kieu": bc, "khuc": kh, "chu": " ".join(k["chu"] for k in kh)})
        if bc and tieng(o["doan"][-1]["chu"])[:len(tieng(KIEU_BC[bc][3]))] != tieng(KIEU_BC[bc][3]):
            raise SystemExit(f"{f.name} dòng {so}: câu ~{bc} phải mở đầu bằng '{KIEU_BC[bc][3]}', ví dụ: {KIEU_BC[bc][5]}")
    if not o["doan"]:
        raise SystemExit(f"{f.name}: chưa có câu nào")
    for d in o["doan"]:
        d["ten"] = o["giong"] if d["giong"] == "TL" and isinstance(o.get("giong"), str) else GIONG[d["giong"]][0]
        if d["kieu"] and d["ten"] != GIONG_CHINH:
            raise SystemExit(f"{f.name} dòng {d['dong']}: biểu cảm ~{d['kieu']} chỉ có ở giọng {GIONG_CHINH}")
        d["san"] = bool(d["kieu"]) and tieng(d["chu"]) == tieng(KIEU_BC[d["kieu"]][5])   # trùng câu mẫu: dùng luôn bản chủ dự án đã nghe và chọn
        d["khoa"] = khoa(d["ten"], d["chu"], d["kieu"])
    ks = [k for d in o["doan"] for k in d["khuc"]]
    for a, b in zip(ks, ks[1:]):
        if b["t"] <= a["t"]:
            raise SystemExit(f"{f.name}: mốc {b['t']} đứng sau mốc {a['t']}, các mốc phải tăng dần")
    if o.setdefault("doc", DOC_CHINH) not in KIEU_DOC:
        raise SystemExit(f"{f.name}: '= doc {o['doc']}' không có. Dùng: {', '.join(KIEU_DOC)} (không ghi = {DOC_CHINH})")
    if "dai" in o:
        o["dai"] = float(o["dai"])
    return o


# ---------------------------------------------------------------- đổi số ra chữ, bỏ khác biệt chính tả rồi mới so
CS = "không một hai ba bốn năm sáu bảy tám chín".split()
THAY = {
    "mốt": "một", "lăm": "năm", "nhăm": "năm", "tư": "bốn", "lẻ": "linh", "mươi": "mười", "ngàn": "nghìn", "%": "phần trăm",
    "uv": "u vê", "uva": "u vê a", "uvb": "u vê bê", "spf": "ét pê ép", "ésp": "ét pê", "sps": "ét pê ép", "fps": "ét pê ép", "pa": "pê a", "bha": "bê hát a",
    "aha": "a hát a", "c": "xê", "z": "dét", "zét": "dét", "ok": "ô kê", "alo": "a lô", "alô": "a lô",
    "mm": "mi li mét", "milimet": "mi li mét", "milimét": "mi li mét", "ml": "mi li lít", "cm": "xen ti mét", "kg": "ki lô gam",
    "axit": "a xít", "axít": "a xít", "acid": "a xít", "urê": "u rê", "ure": "u rê", "oxit": "ô xít", "ôxit": "ô xít",
    "oxide": "ô xít", "hormone": "hoóc môn", "hormon": "hoóc môn", "retin": "rê tin", "cậy": "cạy", "liu": "lưu", "cuồng": "quầng", "olive": "ô lưu", "ceramid": "ceramide", "ceramate": "ceramide", "ceramic": "ceramide", "piêu": "peel", "tretinoid": "tretinoin", "tritinoin": "tretinoin", "isatretinoin": "isotretinoin", "icetretinoin": "isotretinoin", "icetritinoin": "isotretinoin", "cacao": "ca cao", "pill": "peel", "pil": "peel", "vaselin": "vaseline", "cotton": "cốt tông", "coton": "cốt tông", "mùng": "", "mồng": "", "oxy": "ô xít",
    "kỹ": "kĩ", "kỳ": "kì", "lý": "lí", "mỹ": "mĩ", "sỹ": "sĩ", "quí": "quý", "tuỳ": "tùy", "uỷ": "ủy", "thuỷ": "thủy", "hoá": "hóa",
    "hoà": "hòa", "khoẻ": "khỏe", "xoá": "xóa", "toà": "tòa", "loá": "lóa", "loè": "lòe", "xoè": "xòe", "xoà": "xòa", "thoả": "thỏa",
    "doạ": "dọa", "hoạ": "họa", "nhoè": "nhòe",
    # "wax" đọc kiểu Việt là "oắc", máy nghe viết ra đủ kiểu
    **{t: "wax" for t in "watts watt wash watch wat walk quắc quát quốc quắp goắc oắc oắt quoắc".split()},
}


def _ba(n: int, day: bool = False) -> list[str]:
    t, c, d = n // 100, n // 10 % 10, n % 10
    o = [CS[t], "trăm"] if t or day else []
    if c == 0:
        o += ((["linh"] if o else []) + [CS[d]]) if d else []
    else:
        o += (["mười"] if c == 1 else [CS[c], "mười"]) + ([CS[d]] if d else [])
    return o or ["không"]


def tung_so(s: str) -> list[str]:
    return [CS[int(c)] for c in s]


def so_chu(s: str) -> list[str]:
    if len(s) >= 7 or (s[0] == "0" and len(s) > 1):   # số điện thoại đọc từng số
        return tung_so(s)
    n = int(s)
    if n < 1000:
        return _ba(n)
    return _ba(n // 1000) + ["nghìn"] + ([] if n % 1000 == 0 else _ba(n % 1000, True)) if n < 10 ** 6 else tung_so(s)


def tieng(s: str) -> list[str]:
    """Tách thành từng tiếng, đã đưa về một kiểu viết (số thành chữ, từ viết tắt thành cách đọc)."""
    s = unicodedata.normalize("NFC", s).lower()
    s = re.sub(r"(?:(?<=\d)\s*|^\W*)[-–]\s*(?=\d)", " đến ", s)   # máy nghe viết "2-6 buổi", "10 -25%"
    s = re.sub(r"(\d)[.](\d{3})\b", r"\1\2", s)
    if re.search(r"\d{3,4}\.\d\d\.\d\d", s):
        s = re.sub(r"(\d)[.](?=\d)", r"\1", s)
    o: list[str] = []
    for t in re.findall(r"\d+|%|[a-zà-ỹđ]+", s):
        o += so_chu(t) if t.isdigit() else THAY.get(t, t).split()
    return o


# ---------------------------------------------------------------- tên riêng của spa, lấy từ brand
TEN: list[str] = []
LIEN = re.compile(r"(?i)(?:[b-df-hj-np-tv-xz]{1,2}[aeiouy]){2,}")   # tên viết liền nhiều tiếng: Mimi, Hana


def dat_ten(ds: list[str]):
    """Nạp tên spa, tên dịch vụ có viết hoa. Tên viết liền (Mimi Spa, hay gọi tắt là Mimi) được đọc tách tiếng (Mi Mi) mà phụ đề vẫn hiện như trong brand."""
    ds = [x.strip() for x in ds if x]
    ds += [t for x in ds for t in x.split() if LIEN.fullmatch(t)]
    TEN[:] = sorted({x for x in ds if re.search(r"[A-ZĐ]", x) and len("".join(tieng(x))) > 3}, key=len, reverse=True)


def _khop_ten(ra: list[list[str]], goc: list[str]):
    """Máy nghe viết tên riêng liền hay rời đều tính là đúng: đổi về đúng các tiếng trong lời."""
    for ten in TEN:
        k = "".join(tieng(ten))
        doan = next((goc[i:j] for i in range(len(goc)) for j in range(i + 1, min(len(goc), i + 8) + 1) if "".join(goc[i:j]) == k), None)
        if not doan:
            continue
        for i in range(len(ra)):
            for j in range(i + 1, min(len(ra), i + 8) + 1):
                x = "".join(t for ts in ra[i:j] for t in ts)
                # tên không dấu hay bị máy nghe viết lệch một chữ cái (Mimi Spa, Mini Spa); tên ngắn thì chỉ bỏ qua lệch nguyên âm (Mimi, Mimo)
                lech = {c for a, b in zip(x, k) if a != b for c in (a, b)}
                if x == k or (len(x) == len(k) and x.isascii() and k.isascii() and x[0] == k[0] and sum(a != b for a, b in zip(x, k)) == 1 and
                              (len(k) > 5 or lech <= set("aeiouy"))):
                    n = max(1, len(doan) - (j - i) + 1)
                    ra[i:j] = [doan[:n]] + [doan[n + h:n + h + 1] for h in range(j - i - 1)]
                    break


def tieng_nghe(tu: list[str], goc: list[str]) -> list[list[str]]:
    """Tiếng máy nghe được của từng từ. Máy nghe hay viết số bằng chữ số: chọn cách đọc (cả số hay từng số) có trong lời gốc;
    số điện thoại bị gom thành cụm (0912 3456 78) thì đọc lại từng số."""
    lien = f" {' '.join(goc)} "
    so = [re.sub(r"\D", "", w) if re.fullmatch(r"\W*[\d.\-]+\W*", w) else "" for w in tu]
    dt: set[int] = set()
    i = 0
    while i < len(tu):
        j = i
        while j < len(tu) and so[j]:
            j += 1
        if j > i and so[i][0] == "0" and len("".join(so[i:j])) >= 8:
            dt |= set(range(i, j))
        i = max(j, i + 1)
    ra = []
    for i, w in enumerate(tu):
        rieng = so[i] and (i in dt or (2 < len(so[i]) < 7 and f" {' '.join(tung_so(so[i]))} " in lien))
        ra.append(tung_so(so[i]) if rieng else tieng(w))
    _khop_ten(ra, goc)
    return ra


def _bac(t: str) -> str:
    """Giọng miền Bắc đọc tr như ch, s như x, r và gi như d: không tính là đọc sai."""
    for a, b in (("tr", "ch"), ("s", "x"), ("gi", "d"), ("r", "d")):
        if t.startswith(a) and len(t) > len(a):
            return b + t[len(a):]
    return t


def khop(goc: list[str], nghe: list[str]):
    """So hai dãy tiếng: trả về các đoạn khác nhau (kiểu difflib) và bảng vị trí lời gốc -> vị trí nghe được."""
    ops = difflib.SequenceMatcher(None, [_bac(t) for t in goc], [_bac(t) for t in nghe], autojunk=False).get_opcodes()
    m = {}
    for loai, i0, i1, j0, j1 in ops:
        if loai == "equal" or (loai == "replace" and i1 - i0 == j1 - j0):
            for k in range(i1 - i0):
                m[i0 + k] = j0 + k
    return ops, m


# ---------------------------------------------------------------- chữ hiện trong phụ đề
_S = r"(?:không|một|mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín)"
_N = rf"(?:{_S}|mười|mươi|trăm|linh)(?: (?:{_S}|mười|mươi|trăm|linh))*"
HIEN = {   # cách đọc → chữ viết quen thuộc
    "ét pê ép": "SPF", "u vê a": "UVA", "u vê bê": "UVB", "u vê": "UV", "bê hát a": "BHA", "a hát a": "AHA",
    "vitamin xê": "vitamin C", "a xít": "axit", "u rê": "urê", "ô xít": "oxit", "hoóc môn": "hormone", "ô kê": "OK",
}
DON_VI = {"phần trăm": "%", "mi li mét": " mm", "mi li lít": " ml", "xen ti mét": " cm", "ki lô gam": " kg"}
_HIEN = re.compile(rf"(?i)(?<!\w)(?:(?P<dt>{_S}(?:,? {_S}){{7,10}})|(?P<spf>ét pê ép (?P<tu>từ )?(?P<s>{_N}))|"
                   rf"(?P<pt>(?:(?P<a>{_N}) đến )?(?P<b>{_N}) (?P<dv>{'|'.join(DON_VI)}))|(?P<k>{'|'.join(HIEN)}))(?!\w)")


def _doc_so(s: str) -> int:
    """'hai mươi lăm' → 25 (dưới 1000)."""
    n = c = 0
    for t in s.lower().split():
        t = {"mốt": "một", "tư": "bốn", "lăm": "năm"}.get(t, t)
        if t in CS:
            c = CS.index(t)
        elif t == "trăm":
            n, c = n + c * 100, 0
        elif t in ("mười", "mươi"):
            n, c = n + (c or 1) * 10, 0
    return n + c


def _viet(m: re.Match) -> str:
    if m["dt"]:
        x = "".join("." if t == "," else str(CS.index({"mốt": "một", "tư": "bốn", "lăm": "năm"}.get(t, t))) for t in re.findall(r",|\w+", m["dt"].lower()))
        return x if x[0] == "0" else m[0]      # chỉ đổi số điện thoại
    if m["spf"]:
        return f"SPF {m['tu'] or ''}{_doc_so(m['s'])}"
    if m["pt"]:
        return (f"{_doc_so(m['a'])}–" if m["a"] else "") + f"{_doc_so(m['b'])}{DON_VI[m['dv'].lower()]}"
    x = HIEN[m["k"].lower()]
    return x[0].upper() + x[1:] if m["k"][0].isupper() else x


def chu_hien(goc: str) -> list[tuple[str, str]]:
    """Lời gốc → [(chữ hiện trong phụ đề, cách đọc)], mỗi phần tử là một từ hoặc một cụm đổi cách viết."""
    goc = goc.replace("*", "")
    for ten in TEN:
        r = r"\s?".join(map(re.escape, re.sub(r"\s+", "", ten)))
        goc = "".join(x if i % 2 else re.sub(rf"(?i)(?<!\w){r}(?!\w)", lambda m: f"{{{ten}|{m[0]}}}", x) for i, x in enumerate(re.split(r"(\{[^{}]*\})", goc)))
    s = "".join(x if i % 2 else _HIEN.sub(lambda m: f"{{{_viet(m)}|{m[0]}}}", x) for i, x in enumerate(re.split(r"(\{[^{}]*\})", goc)))
    o = []
    for x in re.findall(r"(?:\{[^{}]*\}|[^\s{}])+", s):   # cụm {..|..} dính cả dấu câu đứng cạnh
        o.append((KEP.sub(r"\1", x), KEP.sub(r"\2", x)))
    return o


def uoc(chu: str) -> float:
    """Ước số giây giọng Trúc Ly đọc câu này."""
    return len(tieng(chu)) / 5.15 + 0.2 * len(re.findall(r"[,:;]", chu)) + 0.36 * max(0, len(re.findall(r"[.!?]+", chu)) - 1)


# ---------------------------------------------------------------- chữ máy hay đọc sai -> cách viết trong lời
KHO = [
    (r"\d", "số và phần trăm viết ra chữ (vd 70% → bảy mươi phần trăm; số điện thoại đọc từng cặp, ngắt bằng dấu phẩy)"),
    (r"\bSPF\b", "SPF → ét pê ép"), (r"\bUV[AB]\b", "UVA/UVB → u vê a / u vê bê"), (r"\b[AB]HA\b", "AHA/BHA → a hát a / bê hát a"),
    (r"\bPA\b", "PA → pê a"), (r"[Vv]itamin C\b", "vitamin C → vitamin xê"), (r"(?i)\ba(xít|xit|cid)\b", "axit → a xít"),
    (r"(?i)\burê\b", "urê → u rê"), (r"(?i)\boxit\b", "oxit → ô xít"), (r"(?i)\bhormone?\b", "hormone → hoóc môn"),
    (r"\bmm\b|\bml\b|\bcm\b", "đơn vị viết ra chữ (mi li mét, mi li lít)"), (r"\.\.\.|…", "bỏ dấu ba chấm, dùng dấu phẩy hoặc dấu chấm"),
    (r"[()/&+]", "bỏ ký hiệu ( ) / & +, viết thành lời"),
    (r"(?i)\bbít (?:lỗ|chân)", "'bít' đọc lướt dễ nghe thành chữ thô → tắc lỗ chân lông, lấp kín chân lông"),
    (r"(?i)(?<!bệnh )\btrĩ\b", "chữ 'trĩ' đứng một mình hay bị đọc sai → bệnh trĩ"),
    (r"(?i)(?:^|[.!?] )(?:nặn|sạm|sờ|rủ|nám|retinol)\b", "chữ khó đứng đầu câu hay bị đọc sai → thêm một hai chữ phía trước (vd 'càng nặn', 'da sạm đi', 'vết nám')"),
]
# Chữ viết đúng mà Trúc Ly hay đọc sai (đo trên khoảng 1.900 bản đọc: các chữ này sai từ 4 đến 10 lần trong 10 lần đọc) → chữ thay thế đọc rõ
DOI = {
    "chườm": "đắp khăn lạnh, đắp khăn ấm", "thìa": "chừng này, hai ngón tay kem", "tuýp": "kem, lọ kem", "day": "xoa nắn, xoa bóp",
    "hằn": "sâu", "già": "lão hoá, lớn tuổi, thêm tuổi", "nheo": "nhăn mắt lại", "trông": "nhìn",
    "dởm": "kém", "bỏ dở": "bỏ giữa chừng", "xẹp": "lặn, bớt", "sần sùi": "thô, không mịn", "quấn": "lấy khăn thấm, lấy khăn bọc",
    "xuôi chiều": "theo chiều", "lác đác": "rải rác", "hõm": "chỗ sâu", "soi gương": "nhìn gương, ghé sát gương", "choáng": "chóng mặt",
}
KHO += [(rf"(?i)\b{a}\b", f"giọng đọc hay sai chữ '{a}' → {b}") for a, b in DOI.items()]


NOI = re.compile(r"(?i)(?:là|thì|và|với|hay|hoặc|của|bị|được|có|từ|để|nằm)\b(?! lại\b)")   # người nói không ngắt hơi trước các chữ này


def tu_nhien(chu: str) -> list[str]:
    """Những chỗ ngắt hơi vụn làm một dòng lời nghe như máy đọc."""
    o = []
    for cau in re.split(r"[.!?]", chu):
        ve = [x.strip() for x in cau.split(",")]
        for x, y in zip(ve, ve[1:]):
            if NOI.match(y) and (len(tieng(x)) <= 4 or len(tieng(y)) <= 3):
                o.append(f"ngắt vụn ở '{x}, {y}' → bỏ dấu phẩy cho liền hơi")
    return o


def nhip_noi(ks: list[dict], dai: float) -> list[str]:
    """Nhận xét chung cả bài: hơi nói dài hay vụn, nhấn nhiều hay ít, câu nào cũng kết một kiểu."""
    chu = " ".join(k["chu"] for k in ks)
    cau = [x for x in re.split(r"[.!?]", chu) if tieng(x)]
    ve = [n for x in cau if len(tieng(x)) > 7 for n in (len(tieng(y)) for y in re.split("[,;:]", x)) if n]   # câu ngắn thì khỏi xét
    tb, nhan = sum(ve) / len(ve) if ve else 6, sum(len(k["nhan"]) for k in ks)
    o = [f"mỗi hơi trung bình {tb:.1f} tiếng, nhấn {nhan} chỗ"]
    if tb < 5:
        o.append("→ ngắt vụn, nghe như máy: gộp vế cho mỗi hơi khoảng 6 tiếng")
    if not nhan:
        o.append("→ chưa nhấn chỗ nào: đặt dấu * quanh vài từ quan trọng nhất")
    elif nhan > max(2, dai / 4):
        o.append("→ nhấn dày quá thì không còn là nhấn: khoảng 5 đến 8 giây một chỗ")
    t, n = Counter(tieng(c)[-1] for c in cau).most_common(1)[0]
    if n > max(3, len(cau) * 0.35):
        o.append(f"→ {n}/{len(cau)} câu cùng kết bằng '{t}': đổi vài câu cho đỡ đều đều")
    return o


THO = set("lồn đít địt đụ cặc buồi cứt đĩ".split())   # máy nghe ra chữ thô tục thì coi như bản đọc hỏng


def tu_kho(chu: str) -> list[str]:
    o = [g for r, g in KHO if re.search(r, chu)]
    for t in {t for ten in TEN for t in ten.split()}:
        if LIEN.fullmatch(t) and re.search(rf"\b{t}\b", chu):
            o.append(f"tên viết liền '{t}' → tách tiếng: {' '.join(re.findall(r'[^aeiouy]+[aeiouy]', t.lower())).title()} (phụ đề vẫn hiện '{t}')")
    return o
