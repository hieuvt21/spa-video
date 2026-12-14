"""Phiên âm lời nói tiếng Việt (faster-whisper, chạy trên máy), có mốc thời gian từng từ.

Dùng:
  python transcribe.py                       # mọi video trong video-goc (bỏ qua file đã có cache)
  python transcribe.py video-goc/a.mp4 --model large-v3-turbo
  python transcribe.py --force               # phiên âm lại
  python transcribe.py video-goc/thu-am.m4a  # file tự thu âm (dùng làm "voiceover" khi dựng từ ảnh)
Kết quả: .work/clips/<ten>/transcript.json (đoạn + từ) và transcript.txt (dễ đọc).
Từ điển thuật ngữ: brand/thuat-ngu.txt (mỗi dòng một từ: tên spa, dịch vụ, sản phẩm) giúp viết đúng chính tả.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from common import AUDIO_EXT, BRAND, GOC, VIDEO_EXT, clip_work_dir, expand_paths, ffmpeg, fmt_t, list_media, probe, resolve


def glossary_prompt() -> str | None:
    f = BRAND / "thuat-ngu.txt"
    if not f.exists():
        return None
    words = [w.strip() for w in f.read_text(encoding="utf-8-sig").splitlines() if w.strip() and not w.startswith("#")]
    return ("Video spa làm đẹp. " + ", ".join(words) + ".") if words else None


def transcribe(path: Path, model, lang: str, loc_on: str | None = None) -> dict:
    # Giải mã bằng ffmpeg -> mảng float32 16kHz mono (không cần PyAV). Footage ồn: phiên âm trên bản đã lọc ồn.
    import numpy as np
    src = path
    if loc_on:
        from denoise import denoise
        src = denoise(path, loc_on) or path
    raw = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn", "-ac", "1",
                          "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32).copy()
    segs, info = model.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True,
                                  vad_parameters={"min_silence_duration_ms": 400},
                                  initial_prompt=glossary_prompt(), beam_size=5)
    out = []
    for s in segs:
        out.append({
            "start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
            "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)}
                      for w in (s.words or []) if w.word.strip()],
        })
    return {"file": str(path), "language": info.language, "segments": out}


def _add_cuda_dlls() -> None:
    """Nếu đã cài nvidia-cublas-cu12 / nvidia-cudnn-cu12 bằng pip, thêm thư mục DLL của chúng để GPU chạy được."""
    import importlib.util
    for mod in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_runtime"):
        try:
            spec = importlib.util.find_spec(mod)
        except ModuleNotFoundError:
            continue
        if not spec or not spec.submodule_search_locations:
            continue
        b = Path(list(spec.submodule_search_locations)[0]) / "bin"
        if b.exists():
            os.add_dll_directory(str(b))
            os.environ["PATH"] = str(b) + os.pathsep + os.environ.get("PATH", "")


def load_model(name: str, force_cpu: bool = False):
    _add_cuda_dlls()
    from faster_whisper import WhisperModel
    device, ctype = "cpu", "int8"
    if not force_cpu:
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                ok = ctranslate2.get_supported_compute_types("cuda")
                ctype = next((t for t in ("float16", "int8_float16", "int8", "float32") if t in ok), None)
                device = "cuda" if ctype else "cpu"
                ctype = ctype or "int8"
        except Exception:
            device, ctype = "cpu", "int8"
    print(f"Tải model {name} trên {device}/{ctype} (lần đầu sẽ tải về, có thể mất vài phút)...", flush=True)
    try:
        return WhisperModel(name, device=device, compute_type=ctype), device
    except Exception as e:
        if device == "cpu":
            raise
        print(f"   Không dùng được GPU ({str(e)[:120]}), chuyển sang CPU.", flush=True)
        return WhisperModel(name, device="cpu", compute_type="int8"), "cpu"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--folder", default=None)
    ap.add_argument("--model", default=os.environ.get("WHISPER_MODEL", "large-v3-turbo"),
                    help="tiny/base/small/medium/large-v3-turbo (mặc định, chính xác nhất cho tiếng Việt)")
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--cpu", action="store_true", help="bắt buộc chạy CPU")
    ap.add_argument("--loc-on", choices=["nhe", "vua", "manh", "khong"], default=None,
                    help="lọc ồn trước khi phiên âm (mặc định: theo gợi ý của analyze.py)")
    a = ap.parse_args()
    files = expand_paths(a.files, VIDEO_EXT | AUDIO_EXT) or list_media(resolve(a.folder) if a.folder else GOC, VIDEO_EXT | AUDIO_EXT,
                                                             recursive=True)
    todo = []
    for f in files:
        tj = clip_work_dir(f) / "transcript.json"
        if tj.exists() and not a.force:
            print(f"== {f.name}: đã có transcript (dùng --force để làm lại)")
            continue
        if not probe(f)["has_audio"]:
            print(f"== {f.name}: không có âm thanh, bỏ qua")
            continue
        todo.append(f)
    if not todo:
        return
    model, device = load_model(a.model, a.cpu)
    for f in todo:
        print(f"== Phiên âm {f.name} ...", flush=True)
        loc = a.loc_on
        if loc is None:  # tự lọc khi analyze.py đã đo thấy ồn
            info_p = clip_work_dir(f) / "info.json"
            if info_p.exists():
                loc = json.loads(info_p.read_text(encoding="utf-8-sig")).get("goi_y_loc_on")
        if loc == "khong":
            loc = None
        try:
            res = transcribe(f, model, a.lang, loc)
        except Exception as e:  # thường do thiếu thư viện CUDA (cublas/cudnn) -> chạy lại bằng CPU
            if device == "cpu":
                raise
            print(f"   GPU lỗi ({str(e)[:120]}), chuyển sang CPU...", flush=True)
            model, device = load_model(a.model, True)
            res = transcribe(f, model, a.lang, loc)
        wd = clip_work_dir(f)
        (wd / "transcript.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = [f"[{fmt_t(s['start'])} - {fmt_t(s['end'])}] {s['text']}" for s in res["segments"]]
        (wd / "transcript.txt").write_text("\n".join(lines), encoding="utf-8")
        print("\n".join("   " + l for l in lines) or "   (không có lời nói)")


if __name__ == "__main__":
    main()
