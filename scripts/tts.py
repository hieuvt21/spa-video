"""Giọng đọc AI tiếng Việt (Microsoft Edge TTS, miễn phí, cần Internet) cho video dựng từ ảnh.

Dùng:
  python tts.py --ten khuyen-mai-t12 "Câu 1. Câu 2. Câu 3."
  python tts.py --ten khuyen-mai-t12 --file .work/projects/khuyen-mai-t12/kich-ban.txt --giong nam --toc +10%
  python tts.py --giong-list
Kết quả: .work/projects/<ten>/giong-doc_<giong>_<ma>.mp3 + phụ đề từng từ (transcript.json trong .work/clips/...)
  -> đặt vào edit.json: "voiceover": {"file": "<đường dẫn in ra>", "start": 0}
In ra mốc thời gian từng câu để chia thời lượng cho từng ảnh.
Lưu ý: nội dung kịch bản được gửi lên dịch vụ đọc của Microsoft; cùng kịch bản + giọng + tốc độ thì dùng lại file cũ.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path

from common import WORK, clip_work_dir, fmt_t, probe, resolve, write_json

VOICES = {"nu": "vi-VN-HoaiMyNeural", "nam": "vi-VN-NamMinhNeural"}


def clean_script(text: str) -> str:
    lines = [l.strip() for l in text.replace("\r", "").split("\n") if l.strip() and not l.strip().startswith("#")]
    out = []
    for l in lines:   # mỗi dòng là một câu: thêm dấu chấm nếu thiếu để giọng ngắt nghỉ đúng
        out.append(l if re.search(r"[.!?…:;,]$", l) else l + ".")
    return " ".join(out)


async def _speak(text: str, voice: str, rate: str, pitch: str, boundary: str, mp3: Path) -> list[dict]:
    import edge_tts
    marks = []
    com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary=boundary)
    with open(mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] in ("WordBoundary", "SentenceBoundary"):
                marks.append({"text": ch["text"], "s": ch["offset"] / 1e7, "e": (ch["offset"] + ch["duration"]) / 1e7})
    return marks


def split_sentence(sent: dict) -> list[dict]:
    """Chế độ theo câu: chia mốc từng từ theo độ dài chữ (đủ chính xác cho phụ đề 3–4 từ)."""
    words = sent["text"].split()
    if not words:
        return []
    weights = [len(w) + 2 for w in words]
    tot, t, out = sum(weights), sent["s"], []
    span = sent["e"] - sent["s"]
    for w, k in zip(words, weights):
        d = span * k / tot
        out.append({"w": w, "s": round(t, 2), "e": round(t + d, 2)})
        t += d
    return out


def synthesize(text: str, voice: str, rate: str, pitch: str, mp3: Path) -> tuple[list[dict], list[dict]]:
    """Trả về (câu, từ). Thử lấy mốc từng từ; giọng nào dịch vụ không hỗ trợ thì lấy theo câu rồi tự chia."""
    last = None
    for boundary in ("WordBoundary", "SentenceBoundary"):
        for _ in range(2):
            try:
                marks = asyncio.run(_speak(text, voice, rate, pitch, boundary, mp3))
                break
            except Exception as e:  # dịch vụ đôi khi đóng kết nối -> thử lại / đổi chế độ
                last = e
                marks = None
        if marks:
            break
    if not marks:
        raise SystemExit(f"Không tạo được giọng đọc ({str(last)[:200]}). Kiểm tra Internet rồi thử lại, hoặc đổi --giong.")
    if boundary == "SentenceBoundary":
        sents = marks
        words = [w for s in sents for w in split_sentence(s)]
        return sents, words
    words = restore_punct([{"w": m["text"], "s": round(m["s"], 2), "e": round(m["e"], 2)} for m in marks], text)
    # ghép từ thành câu theo dấu câu
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?…]$", w["w"]):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    return [{"text": " ".join(x["w"] for x in c), "s": c[0]["s"], "e": c[-1]["e"]} for c in sents], words


def restore_punct(words: list[dict], text: str) -> list[dict]:
    """Mốc từ dịch vụ thường bỏ dấu câu ('mụn,' -> 'mụn'): gắn lại theo kịch bản gốc."""
    toks = text.split()
    i = 0
    for w in words:
        n = len(w["w"].split())
        if toks[i:i + n] and re.sub(r"[^\w%]", "", " ".join(toks[i:i + n])).lower() == re.sub(r"[^\w%]", "", w["w"]).lower():
            w["w"] = " ".join(toks[i:i + n])
            i += n
        else:   # không khớp (số đọc thành chữ...) -> tìm token kế tiếp khớp
            for j in range(i, min(i + 6, len(toks))):
                if re.sub(r"[^\w%]", "", toks[j]).lower() == re.sub(r"[^\w%]", "", w["w"]).lower():
                    w["w"] = toks[j]
                    i = j + 1
                    break
    return words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?", help="kịch bản (hoặc dùng --file)")
    ap.add_argument("--file", help="file kịch bản .txt, mỗi dòng một câu; dòng bắt đầu bằng # bị bỏ qua")
    ap.add_argument("--ten", default="giong-doc", help="tên dự án (thư mục .work/projects/<ten>)")
    ap.add_argument("--giong", default="nu", help="nu (HoaiMy) | nam (NamMinh) | tên giọng Edge đầy đủ")
    ap.add_argument("--toc", default="+0%", help="tốc độ đọc, vd +10%% (nhanh hơn, hợp TikTok) hoặc -10%%")
    ap.add_argument("--cao-do", default="+0Hz", help="cao độ, vd +2Hz")
    ap.add_argument("--giong-list", action="store_true", help="liệt kê giọng tiếng Việt")
    a = ap.parse_args()
    if a.giong_list:
        for k, v in VOICES.items():
            print(f"  {k}: {v}")
        return
    raw = resolve(a.file).read_text(encoding="utf-8-sig") if a.file else (a.text or "")
    text = clean_script(raw)
    if not text:
        raise SystemExit("Chưa có kịch bản. Truyền câu chữ hoặc --file kich-ban.txt")
    voice = VOICES.get(a.giong, a.giong)
    rate = a.toc if a.toc.startswith(("+", "-")) else "+" + a.toc
    key = hashlib.sha1(f"{text}|{voice}|{rate}|{a.cao_do}".encode()).hexdigest()[:8]
    pdir = WORK / "projects" / a.ten
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "kich-ban.txt").write_text(raw.strip() + "\n", encoding="utf-8") if not a.file else None
    mp3 = pdir / f"giong-doc_{a.giong if a.giong in VOICES else 'khac'}_{key}.mp3"
    meta_p = pdir / f"giong-doc_{key}.json"
    if mp3.exists() and meta_p.exists():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        print("(dùng lại giọng đọc đã tạo cho kịch bản này)")
    else:
        print(f"Tạo giọng đọc {voice} tốc độ {rate} ...", flush=True)
        sents, words = synthesize(text, voice, rate, a.cao_do, mp3)
        dur = probe(mp3)["duration"]
        meta = {"file": str(mp3), "giong": voice, "toc": rate, "thoi_luong": dur, "cau": sents}
        write_json(meta_p, meta)
        # phụ đề: cùng định dạng transcript.json của transcribe.py để render.py dùng chung
        segs = [{"start": round(s["s"], 2), "end": round(s["e"], 2), "text": s["text"],
                 "words": [w for w in words if s["s"] - 0.01 <= w["s"] <= s["e"] + 0.01]} for s in sents]
        write_json(clip_work_dir(mp3) / "transcript.json", {"file": str(mp3), "language": "vi", "nguon": "tts", "segments": segs})
    rel = mp3.relative_to(WORK.parent).as_posix()
    print(f"Giọng đọc: {rel}  ({meta['thoi_luong']:.1f}s)")
    print("Mốc từng câu (dùng để chia thời lượng ảnh):")
    for i, s in enumerate(meta["cau"], 1):
        print(f"  {i}. {fmt_t(s['s'])} → {fmt_t(s['e'])}  {s['text']}")
    print(f'edit.json: "voiceover": {{"file": "{rel}", "start": 0}}')


if __name__ == "__main__":
    main()
