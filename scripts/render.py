"""Render video từ bản dựng edit.json: ffmpeg (cắt ghép, màu, âm thanh, phụ đề) + HyperFrames (đồ hoạ động).

Dùng:
  python render.py .work/projects/<ten>/edit.json                      # xuất cho mọi nền tảng trong "targets"
  python render.py .work/projects/<ten>/edit.json --targets tiktok      # chỉ 1 nền tảng
  python render.py .work/projects/<ten>/edit.json --preview             # bản nháp nhỏ, nhanh (nền tảng đầu tiên)
  python render.py .work/projects/<ten>/edit.json --plan                # chỉ in dòng thời gian
  thêm --no-graphics để bỏ đồ hoạ HyperFrames (dùng chữ thường).
Kết quả: video-sua/<ten>/<ten>_<nen-tang>.mp4 (+ .srt). Xem reference/edit-json.md.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import time
from pathlib import Path

import denoise
import graphics
from common import (BRAND, SUA, WORK, clip_work_dir, deep_merge, ffmpeg, fmt_t, is_image, load_style, load_yaml, open_image,
                    probe, read_json, resolve, run, target_spec, tonemap_vf, write_json)
from voice_text import bo_bieu_cam

ASPECTS = {"9:16": (9, 16), "4:5": (4, 5), "1:1": (1, 1), "16:9": (16, 9)}


def even(x: float) -> int:
    return int(math.ceil(x / 2.0)) * 2


def out_size(aspect: str, short_side: int = 1080) -> tuple[int, int]:
    aw, ah = ASPECTS[aspect]
    if aw <= ah:
        return even(short_side), even(short_side * ah / aw)
    return even(short_side * aw / ah), even(short_side)


def ass_color(hex_color: str, alpha: int = 0) -> str:
    h = hex_color.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def atempo_chain(speed: float) -> str:
    parts, s = [], speed
    while s > 2.0:
        parts.append("atempo=2.0"); s /= 2.0
    while s < 0.5:
        parts.append("atempo=0.5"); s /= 0.5
    parts.append(f"atempo={s:.4f}")
    return ",".join(parts)


def grade_filter(g: dict) -> str:
    if not g:
        return ""
    f = [f"eq=contrast={g.get('contrast', 1)}:brightness={g.get('brightness', 0)}:"
         f"saturation={g.get('saturation', 1)}:gamma={g.get('gamma', 1)}"]
    w = float(g.get("warmth", 0))
    if w:
        f.append(f"colorbalance=rm={w:.3f}:gm={w / 4:.3f}:bm={-w:.3f}:rs={w / 2:.3f}:bs={-w / 2:.3f}")
    if g.get("sharpen"):
        f.append(f"unsharp=5:5:{float(g['sharpen']):.2f}")
    if g.get("vignette"):
        f.append("vignette=PI/5")
    return ",".join(f)


# ---------------------------------------------------------------- từng đoạn
def video_chain(info: dict, W: int, H: int, fps: int, speed: float, dur: float, zoom: str, fx: float, fy: float,
                style: dict, scale: float = 1.0) -> list[str]:
    sw, sh = info["width"], info["height"]
    vf = [f"setpts=(PTS-STARTPTS)/{speed}"]
    tm = [tonemap_vf(info)] if info.get("hdr") else []   # HDR (iPhone) -> màu thường, làm ở cỡ khung xuất cho nhanh
    if zoom in ("in", "out"):
        amt = float(style.get("zoom", {}).get("amount", 0.08))
        k = 2  # dựng ở 2x rồi zoompan để chuyển động mượt
        s = max(W * k / sw, H * k / sh)
        cw, ch = even(sw * s), even(sh * s)
        n = max(1, int(round(dur * fps)))
        z = f"1+{amt}*on/{n}" if zoom == "in" else f"{1 + amt}-{amt}*on/{n}"
        vf += [f"scale={cw}:{ch}:flags=bicubic", f"crop={W * k}:{H * k}:{int((cw - W * k) * fx)}:{int((ch - H * k) * fy)}",
               f"fps={fps}", f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s={W}x{H}:fps={fps}", *tm]
    else:
        zf = float(style.get("zoom", {}).get("punch", 1.15)) if zoom == "punch" else scale
        s = max(W / sw, H / sh) * zf
        cw, ch = even(sw * s), even(sh * s)
        vf += [f"scale={cw}:{ch}:flags=lanczos", f"crop={W}:{H}:{int((cw - W) * fx)}:{int((ch - H) * fy)}", *tm, f"fps={fps}"]
    return vf


# ---------------------------------------------------------------- cảnh từ ảnh tĩnh
IMG_K = 3          # dựng khung ảnh ở 3x kích thước xuất rồi zoompan -> chuyển động mượt, không giật
IMG_DEFAULTS = {"duration": 2.5, "motion": "auto", "zoom": 0.12, "pan": 0.14, "fit": "auto", "blur": 40, "dim": 0.55}
MOTIONS = ("none", "zoom-in", "zoom-out", "pan-left", "pan-right", "pan-up", "pan-down")
AUTO_CYCLE = ("zoom-in", "pan-right", "zoom-out", "pan-left")


def img_opts(style: dict) -> dict:
    return {**IMG_DEFAULTS, **(style.get("anh") or {})}


def image_canvas(src: Path, W: int, H: int, fx: float, fy: float, fit: str, scale: float, opt: dict):
    """Ảnh -> khung W x H. cover = phủ kín (cắt quanh điểm nhấn); blur = giữ trọn ảnh trên nền mờ của chính nó;
    auto = cover nếu tỉ lệ ảnh gần tỉ lệ khung, ngược lại blur (vd ảnh ngang đặt vào khung dọc);
    nen = giữ trọn ảnh trên nền màu opt["nen"] (hợp ảnh sản phẩm nền trắng / PNG trong suốt)."""
    from PIL import Image, ImageEnhance, ImageFilter
    img = open_image(src)
    iw, ih = img.size
    if fit == "auto":
        r = (iw / ih) / (W / H)
        fit = "cover" if 1 / 1.45 <= r <= 1.45 else "blur"
    s = max(W / iw, H / ih)
    if fit == "cover":
        s *= scale
        cw, ch = max(W, round(iw * s)), max(H, round(ih * s))
        big = img.resize((cw, ch), Image.LANCZOS)
        x, y = int((cw - W) * fx), int((ch - H) * fy)
        return big.crop((x, y, x + W, y + H))
    if fit == "nen":
        bg = Image.new("RGB", (W, H), opt.get("nen") or "#FFFFFF")
        c = min(W / iw, H / ih) * scale * 0.86
        fg = img.resize((max(1, round(iw * c)), max(1, round(ih * c))), Image.LANCZOS)
        bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        return bg
    # blur: nền = ảnh phủ kín, làm mờ + tối; trên = trọn ảnh
    small = img.resize((max(1, round(iw * s / 8)), max(1, round(ih * s / 8))), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(max(1, opt["blur"] / 8)))
    bg = small.resize((round(iw * s), round(ih * s)), Image.BILINEAR)
    bx, by = (bg.width - W) // 2, (bg.height - H) // 2
    bg = ImageEnhance.Brightness(bg.crop((bx, by, bx + W, by + H))).enhance(float(opt["dim"]))
    c = min(W / iw, H / ih) * scale
    fg = img.resize((max(1, round(iw * c)), max(1, round(ih * c))), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return bg


def render_image_segment(clip: dict, idx: int, W: int, H: int, fps: int, style: dict, rdir: Path, enc: list,
                         post: list) -> Path:
    from PIL import Image
    opt = img_opts(style)
    if clip.get("nen"):
        opt["nen"] = clip["nen"]
    dur = float(clip.get("duration", opt["duration"]))
    k = IMG_K
    CW, CH = W * k, H * k
    fx, fy = float(clip.get("focus_x", 0.5)), float(clip.get("focus_y", 0.5))
    fit = clip.get("fit", opt["fit"])
    split = clip.get("split")
    if split:   # trước / sau từ 2 ảnh: dọc -> trên/dưới, ngang -> trái/phải
        s2 = resolve(split["src"])
        if not is_image(resolve(clip["src"])) or not is_image(s2):
            raise SystemExit("Chia đôi khung: hai nguồn phải cùng là ảnh hoặc cùng là video.")
        vertical = H >= W
        hw, hh = (CW, even(CH / 2)) if vertical else (even(CW / 2), CH)
        a = image_canvas(resolve(clip["src"]), hw, hh, fx, fy, "cover", float(clip.get("scale", 1.0)), opt)
        b = image_canvas(s2, hw, hh, float(split.get("focus_x", 0.5)), float(split.get("focus_y", 0.5)), "cover",
                         float(split.get("scale", 1.0)), opt)
        canvas = Image.new("RGB", (CW, CH))
        canvas.paste(a, (0, 0))
        canvas.paste(b, (0, hh) if vertical else (hw, 0))
        motion = clip.get("motion", "none")
    else:
        canvas = image_canvas(resolve(clip["src"]), CW, CH, fx, fy, fit, float(clip.get("scale", 1.0)), opt)
        motion = clip.get("motion", opt["motion"])
    if motion == "auto":
        motion = AUTO_CYCLE[idx % len(AUTO_CYCLE)]
    if motion not in MOTIONS:
        raise SystemExit(f"motion '{motion}' không hợp lệ. Dùng: auto, {', '.join(MOTIONS)}")
    cpath = rdir / f"img_{idx:03d}.png"
    canvas.save(cpath, compress_level=1)

    n = max(2, int(round(dur * fps)))
    E = f"(0.5-0.5*cos(PI*on/{n - 1}))"          # tăng tốc nhẹ ở đầu, chậm lại ở cuối
    za, pa = float(clip.get("amount", opt["zoom"])), float(clip.get("amount", opt["pan"]))
    if motion == "none":
        vf = [f"scale={W}:{H}:flags=lanczos", f"fps={fps}"]
        inp = ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", cpath.name]
    else:
        if motion in ("zoom-in", "zoom-out"):
            z = f"1+{za}*{E}" if motion == "zoom-in" else f"{1 + za}-{za}*{E}"
            x, y = f"(iw-iw/zoom)*{fx}", f"(ih-ih/zoom)*{fy}"
        else:
            z = f"{1 + pa}"
            prog = {"pan-right": E, "pan-left": f"(1-{E})", "pan-down": E, "pan-up": f"(1-{E})"}[motion]
            if motion in ("pan-left", "pan-right"):
                x, y = f"(iw-iw/zoom)*{prog}", f"(ih-ih/zoom)*{fy}"
            else:
                x, y = f"(iw-iw/zoom)*{fx}", f"(ih-ih/zoom)*{prog}"
        vf = [f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={fps}"]
        inp = ["-i", cpath.name]
    out = rdir / f"seg_{idx:03d}.mov"
    cmd = [ffmpeg(), "-y", "-hide_banner"] + inp + ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                                                   "-filter_complex", f"[0:v]{','.join(vf + post)}[v];[1:a]anull[a]",
                                                   "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}"] + enc + ["-c:a", "pcm_s16le", out]
    run(cmd, cwd=rdir)
    cpath.unlink(missing_ok=True)
    return out


def normalize_clip(c: dict, style: dict, br: dict) -> dict:
    """Cảnh ảnh: chuẩn hoá in/out/speed theo 'duration' để dòng thời gian dùng chung với cảnh video."""
    if not is_image(c["src"]):
        return c
    c = dict(c)
    d = float(c.get("duration", img_opts(style)["duration"]))
    c.update({"in": 0.0, "out": d, "duration": d, "speed": 1.0, "audio": False, "_image": True})
    if c.get("nen") in ("brand", "chinh", "phu"):   # màu nền lấy từ brand
        c["nen"] = br.get({"brand": "mau_nen", "chinh": "mau_chinh", "phu": "mau_phu"}[c["nen"]]) or "#FFFFFF"
    return c


def render_segment(clip: dict, idx: int, W: int, H: int, fps: int, style: dict, rdir: Path, enc: list,
                   denoise_default=False) -> Path:
    src = resolve(clip["src"])
    post = [g for g in [grade_filter(style.get("grade", {}))] if g]
    lut = style.get("grade", {}).get("lut")
    if lut and resolve(lut).exists():
        shutil.copy(resolve(lut), rdir / "lut.cube")
        post.append("lut3d=lut.cube")
    post += ["setsar=1", "format=yuv420p"]
    if is_image(src):
        return render_image_segment(clip, idx, W, H, fps, style, rdir, enc, post)
    info = probe(src)
    t_in = float(clip.get("in", 0))
    t_out = min(float(clip.get("out", info["duration"])), info["duration"])
    speed = float(clip.get("speed", 1.0))
    src_dur = max(0.1, t_out - t_in)
    dur = src_dur / speed
    zoom = clip.get("zoom", style.get("zoom", {}).get("default", "none"))
    fx, fy = float(clip.get("focus_x", 0.5)), float(clip.get("focus_y", 0.5))

    out = rdir / f"seg_{idx:03d}.mov"
    cmd = [ffmpeg(), "-y", "-hide_banner", "-ss", f"{t_in:.3f}", "-t", f"{src_dur:.3f}", "-i", src]
    split = clip.get("split")
    n_in = 1
    if split:  # chia đôi khung: dọc -> trên/dưới, ngang -> trái/phải
        s2 = resolve(split["src"])
        if is_image(s2):
            raise SystemExit("Chia đôi khung: hai nguồn phải cùng là ảnh hoặc cùng là video.")
        info2 = probe(s2)
        cmd += ["-ss", f"{float(split.get('in', 0)):.3f}", "-t", f"{src_dur:.3f}", "-i", s2]
        n_in = 2
        vertical = H >= W
        hw, hh = (W, even(H / 2)) if vertical else (even(W / 2), H)
        a = video_chain(info, hw, hh, fps, speed, dur, "none", fx, fy, style, float(clip.get("scale", 1.0)))
        b = video_chain(info2, hw, hh, fps, speed, dur, "none", float(split.get("focus_x", 0.5)),
                        float(split.get("focus_y", 0.5)), style, float(split.get("scale", 1.0)))
        stack = "vstack" if vertical else "hstack"
        fc = (f"[0:v]{','.join(a)}[va];[1:v]{','.join(b)}[vb];[va][vb]{stack}=inputs=2,"
              f"scale={W}:{H},{','.join(post)}[v]")
    else:
        vf = video_chain(info, W, H, fps, speed, dur, zoom, fx, fy, style, float(clip.get("scale", 1.0)))
        fc = f"[0:v]{','.join(vf + post)}[v]"

    if clip.get("audio", True) and info["has_audio"]:
        a_in = "0:a"
        level = clip.get("denoise", denoise_default)
        if level:
            wav = denoise.denoise(src, level)
            if wav:
                cmd += ["-ss", f"{t_in:.3f}", "-t", f"{src_dur:.3f}", "-i", wav]
                a_in = f"{n_in}:a"
        af = ["asetpts=PTS-STARTPTS"]
        if speed != 1.0:
            af.append(atempo_chain(speed))
        af.append(f"volume={clip.get('volume', 1.0)}")
        if style.get("voice_cleanup", True):
            af.append("highpass=f=80")
        af.append("aresample=48000,aformat=channel_layouts=stereo")
        fc += f";[{a_in}]{','.join(af)}[a]"
    else:
        cmd += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        fc += f";[{n_in}:a]anull[a]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}"] + enc + ["-c:a", "pcm_s16le", out]
    run(cmd, cwd=rdir)
    return out


def render_end_card(idx: int, W: int, H: int, fps: int, dur: float, color: str, rdir: Path, enc: list) -> Path:
    out = rdir / f"seg_{idx:03d}.mov"
    run([ffmpeg(), "-y", "-hide_banner", "-f", "lavfi", "-i", f"color=c=0x{color.lstrip('#')}:s={W}x{H}:r={fps}:d={dur:.3f}",
         "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
         "-vf", "format=yuv420p,setsar=1"] + enc + ["-c:a", "pcm_s16le", "-shortest", out], cwd=rdir)
    return out


# ---------------------------------------------------------------- phụ đề / chữ (ASS)
def voiceovers(edit: dict) -> list[dict]:
    vo = edit.get("voiceover") or []
    return [vo] if isinstance(vo, dict) else list(vo)


def load_words(clip: dict) -> list[dict]:
    data = read_json(clip_work_dir(resolve(clip["src"])) / "transcript.json")
    return bo_bieu_cam([w for s in data["segments"] for w in s.get("words", [])]) if data else []


def caption_chunks(words: list[dict], max_words: int) -> list[list[dict]]:
    chunks, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["s"] - cur[-1]["e"] > 0.5):
            chunks.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?,;:]$", w["w"]):
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    return chunks


def ass_escape(t: str) -> str:
    return t.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def ass_time(t: float) -> str:
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    cs = int(round((s - int(s)) * 100))
    if cs == 100:
        s, cs = s + 1, 0
    return f"{int(h)}:{int(m):02d}:{int(s):02d}.{cs:02d}"


def srt_time(t: float) -> str:
    ms = int(round(max(t, 0) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_ass(edit: dict, st: dict, br: dict, timeline: list[dict], W: int, H: int, total: float, safe: dict,
              texts: list[dict], end_lines: list[str] | None, rdir: Path) -> tuple[Path, list]:
    cap = deep_merge(st.get("captions", {}), edit.get("captions", {}))
    tx = st.get("texts", {})
    accent = br.get("mau_chinh", "#F5C542")
    font_body = br.get("font_chu") or cap.get("font", "Arial")
    font_title = br.get("font_tieu_de") or tx.get("font", font_body)
    side = int(W * max(0.07, safe.get("right", 0.05) + 0.02))

    def style_line(name, font, size, prim, sec, outline_c, back_c, bold, border_style, outline, shadow, align, mv):
        return (f"Style: {name},{font},{int(size)},{prim},{sec},{outline_c},{back_c},{-1 if bold else 0},0,0,0,"
                f"100,100,0,0,{border_style},{outline},{shadow},{align},{side},{side},{int(mv)},1")

    cap_size = H * float(cap.get("size", 0.04))
    cap_mb = max(float(cap.get("margin_bottom", 0.2)), safe.get("bottom", 0.1) + 0.03)
    karaoke = cap.get("mode") == "karaoke"
    styles = [
        style_line("Cap", font_body, cap_size,
                   ass_color(cap.get("highlight", accent)) if karaoke else ass_color(cap.get("color", "#FFFFFF")),
                   ass_color(cap.get("color", "#FFFFFF")), "&H50000000" if cap.get("box") else "&H00000000",
                   "&H96000000", cap.get("bold", True), 3 if cap.get("box") else 1,
                   cap_size * 0.18 if cap.get("box") else max(2, cap_size * 0.08), 0 if cap.get("box") else 2, 2, H * cap_mb),
        style_line("Title", font_title, H * float(tx.get("title_size", 0.055)), ass_color(tx.get("title_color", "#FFFFFF")),
                   "&H000000FF", ass_color(tx.get("title_outline", "#000000")), "&H80000000", True, 1, H * 0.004, 2, 8,
                   H * (safe.get("top", 0.06) + 0.03)),
        style_line("Tag", font_body, H * float(tx.get("tag_size", 0.032)), ass_color(tx.get("tag_text", "#FFFFFF")),
                   "&H000000FF", ass_color(accent), ass_color(accent), True, 3, H * 0.012, 0, 5, 0),
        style_line("CTA", font_title, H * float(tx.get("cta_size", 0.05)), ass_color("#FFFFFF"), "&H000000FF",
                   ass_color(accent), "&H00000000", True, 1, H * 0.003, 0, 5, 0),
    ]
    ev, srt = [], []
    if cap.get("enabled", True):
        maxw = int(cap.get("max_words", 4))
        upper = cap.get("uppercase", False)
        groups = []
        for si, seg in enumerate(timeline):
            clip = seg.get("clip")
            if not clip or clip.get("_image") or not clip.get("captions", True) or not clip.get("audio", True):
                continue
            t_in, t_out, sp = seg["in"], seg["out"], seg["speed"]
            seg_end = seg["start"] + seg["dur"] - (timeline[si + 1]["td"] if si + 1 < len(timeline) else 0)
            ws = [dict(w) for w in load_words(clip) if w["s"] >= t_in - 0.05 and w["e"] <= t_out + 0.1]
            for w in ws:
                w["s"] = seg["start"] + (max(w["s"], t_in) - t_in) / sp
                w["e"] = min(seg["start"] + (min(w["e"], t_out) - t_in) / sp, seg_end)
            groups.append([w for w in ws if w["s"] < seg_end - 0.05])
        for vo in voiceovers(edit):   # lời từ file tự thu âm đặt trên dòng thời gian
            if not vo.get("captions", True):
                continue
            v_in, v_out, v_st = float(vo.get("in", 0)), float(vo.get("out", 1e9)), float(vo.get("start", 0))
            ws = [dict(w) for w in load_words({"src": vo["file"]}) if w["s"] >= v_in - 0.05 and w["e"] <= v_out + 0.1]
            for w in ws:
                w["s"], w["e"] = v_st + w["s"] - v_in, min(v_st + w["e"] - v_in, total)
            groups.append([w for w in ws if w["s"] < total - 0.05])
        for ws in groups:
            for ch in caption_chunks(ws, maxw):
                a, b = ch[0]["s"], max(ch[-1]["e"], ch[0]["s"] + 0.3)
                words = [w["w"].upper() if upper else w["w"] for w in ch]
                plain = " ".join(words)
                srt.append((a, b, plain))
                if karaoke:
                    parts, t = [], a
                    for w, txt in zip(ch, words):
                        k = max(1, int(round((w["e"] - t) * 100)))
                        parts.append(f"{{\\k{k}}}{ass_escape(txt)} ")
                        t = w["e"]
                    pop = "{\\fscx85\\fscy85\\t(0,90,\\fscx100\\fscy100)}" if cap.get("pop", True) else ""
                    ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{pop}{''.join(parts).strip()}")
                else:
                    ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fad(80,80)}}{ass_escape(plain)}")

    pos_map = {"top": (8, H * (safe.get("top", 0.06) + 0.03)), "center": (5, 0), "upper": (8, H * 0.30),
               "lower": (2, H * 0.34), "bottom": (2, H * (safe.get("bottom", 0.1) + 0.08))}
    for t in texts:
        kind = {"title": "Title", "tag": "Tag", "cta": "CTA"}.get(t.get("style", "title"), "Title")
        align, mv = pos_map.get(t.get("pos", "top"), pos_map["top"])
        size = float(t.get("size", 1.0))
        anim = "{\\fad(150,150)\\fscx70\\fscy70\\t(0,160,\\fscx%d\\fscy%d)}" % (100 * size, 100 * size)
        ev.append(f"Dialogue: 2,{ass_time(t['start'])},{ass_time(t['end'])},{kind},,0,0,{int(mv)},,"
                  f"{{\\an{align}}}{anim}{ass_escape(t['text'])}")

    endc = next((s for s in timeline if s.get("end_card")), None)
    if endc and end_lines:
        n = len(end_lines)
        for i, line in enumerate(end_lines):
            y = H / 2 + (i - (n - 1) / 2) * H * 0.075
            ev.append(f"Dialogue: 3,{ass_time(endc['start'] + 0.2 + 0.15 * i)},{ass_time(total)},{'CTA' if i == 0 else 'Tag'},,0,0,0,,"
                      f"{{\\an5\\pos({W // 2},{int(y)})\\fad(250,0)}}{ass_escape(line)}")

    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding\n" + "\n".join(styles) +
            "\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(ev) + "\n")
    p = rdir / "subs.ass"
    p.write_text(head, encoding="utf-8-sig")
    return p, sorted(srt)


def graphics_as_texts(items: list[dict]) -> list[dict]:
    """Dự phòng khi không render được HyperFrames: đổi khối đồ hoạ thành chữ ASS."""
    out = []
    for g in items:
        v, s, e = g.get("vars", {}), g["start"], g["start"] + g["duration"]
        k = g["type"]
        if k == "title":
            out.append({"text": v.get("text", ""), "start": s, "end": e, "pos": g.get("pos", "top"), "style": "title"})
        elif k in ("tag", "step"):
            txt = f"{v.get('num', '')} {v.get('text', '')}".strip()
            out.append({"text": txt, "start": s, "end": e, "pos": g.get("pos", "upper"), "style": "tag"})
        elif k == "price":
            out.append({"text": "\n".join(x for x in (v.get("title"), v.get("price"), v.get("note")) if x), "start": s, "end": e,
                        "pos": g.get("pos", "center"), "style": "tag", "size": 1.2})
        elif k == "lower-third":
            out.append({"text": " - ".join(x for x in (v.get("name"), v.get("sub")) if x), "start": s, "end": e,
                        "pos": "lower", "style": "tag"})
        elif k == "cta":
            out.append({"text": "\n".join(x for x in (v.get("text"), v.get("sub")) if x), "start": s, "end": e,
                        "pos": g.get("pos", "center"), "style": "cta"})
        elif k == "before-after":
            out.append({"text": v.get("label1", "TRƯỚC"), "start": s, "end": e, "pos": "top", "style": "tag"})
            out.append({"text": v.get("label2", "SAU"), "start": s, "end": e, "pos": "lower", "style": "tag"})
    return out


# ---------------------------------------------------------------- dòng thời gian
def build_timeline(clips: list, segs: list, endc: dict | None, tr_def: dict) -> tuple[list, float]:
    items = [{"clip": c} for c in clips] + ([{"end_card": True}] if endc else [])
    timeline, L = [], 0.0
    for i, it in enumerate(items):
        if it.get("clip"):
            c = it["clip"]
            sp = float(c.get("speed", 1.0))
            d = probe(segs[i])["duration"] if segs else (float(c["out"]) - float(c.get("in", 0))) / sp
            it.update({"in": float(c.get("in", 0)), "out": float(c["out"]), "speed": sp})
        else:
            d = probe(segs[i])["duration"] if segs else float(endc.get("duration", 3))
        if i == 0:
            td, ttype = 0.0, None
        else:
            prev = items[i - 1].get("clip") or {}
            ttype = endc.get("transition", "fade") if it.get("end_card") else prev.get("transition", tr_def.get("type", "fade"))
            td = 0.0 if ttype in (None, "none", "cut") else float(prev.get("transition_duration", tr_def.get("duration", 0.4)))
            td = min(td, timeline[-1]["dur"] / 2, d / 2)
        start = L - td
        it.update({"start": start, "dur": d, "td": td, "ttype": ttype})
        timeline.append(it)
        L = start + d
    return timeline, L


def fix_loudness(out: Path, target: float = -14.0) -> None:
    """Đo lại và chỉnh tuyến tính âm thanh về đúng mục tiêu (giữ nguyên hình)."""
    r = run([ffmpeg(), "-hide_banner", "-i", out, "-vn", "-af",
             f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return
    j = json.loads(m.group(0))
    if j["input_i"] in ("-inf", "inf") or abs(float(j["input_i"]) - target) <= 0.7:
        return
    af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
          "aresample=48000")
    tmp = out.with_name(out.stem + ".tmp.mp4")
    run([ffmpeg(), "-y", "-hide_banner", "-i", out, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", af,
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
    tmp.replace(out)


# ---------------------------------------------------------------- 1 nền tảng
def render_target(edit: dict, edit_path: Path, st: dict, br: dict, target: str, preview: bool, plan: bool,
                  use_gfx: bool) -> dict | None:
    tkey, tspec = target_spec(target)
    name = edit.get("name") or edit_path.parent.name
    W, H = out_size(tspec["aspect"], int(edit.get("width", 1080)))
    fps = int(edit.get("fps", 30))
    if preview:
        W, H = even(W / 2), even(H / 2)
    safe = tspec["safe"]
    rdir = WORK / "render" / name / (tkey + ("-nhap" if preview else ""))
    rdir.mkdir(parents=True, exist_ok=True)
    enc_seg = ["-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast", "-crf", "26" if preview else "14",
               "-pix_fmt", "yuv420p", "-r", str(fps)]
    tr_def = st.get("transition", {"type": "fade", "duration": 0.4})
    clips = [normalize_clip(c, st, br) for c in edit["clips"] if tkey in c.get("only", [tkey])]   # "only": ["tiktok"] = chỉ 1 nền tảng
    endc = edit.get("end_card")
    if endc is None and st.get("end_card", {}).get("enabled"):
        endc = {}
    if endc is not None and endc is not False:
        endc = deep_merge(st.get("end_card", {}), endc)
    else:
        endc = None

    print(f"\n### {tspec['label']} ({W}x{H}){' – bản nháp' if preview else ''}", flush=True)
    t0 = time.time()
    segs = []
    for i, c in enumerate(clips):
        rng = (f"ảnh {c['duration']:.1f}s {c.get('motion', 'none' if c.get('split') else img_opts(st)['motion'])}"
               if c.get("_image")
               else f"{c.get('in', 0)}–{c.get('out', 'hết')}s")
        print(f"[{i + 1}/{len(clips)}] {Path(c['src']).name} {rng}" + (" + chia đôi" if c.get("split") else ""), flush=True)
        if not plan:
            segs.append(render_segment(c, i, W, H, fps, st, rdir, enc_seg, edit.get("denoise", st.get("denoise", False))))
    if endc and not plan:
        segs.append(render_end_card(len(clips), W, H, fps, float(endc.get("duration", 3)),
                                    endc.get("color") or br.get("mau_nen", "#1E1A17"), rdir, enc_seg))
    timeline, total = build_timeline(clips, segs, endc, tr_def)
    for it in timeline:
        lbl = "MÀN KẾT" if it.get("end_card") else Path(it["clip"]["src"]).name
        print(f"   {fmt_t(it['start'])} → {fmt_t(it['start'] + it['dur'])}  {lbl}" +
              (f"  (chuyển {it['ttype']} {it['td']:.2f}s)" if it["td"] else ""))
    print(f"   Tổng thời lượng ≈ {total:.1f}s")
    for vo in voiceovers(edit):
        vf = resolve(vo["file"])
        if not vf.exists():
            raise SystemExit(f"Không thấy file thu âm: {vo['file']}")
        v_end = float(vo.get("start", 0)) + min(float(vo.get("out", 1e9)), probe(vf)["duration"]) - float(vo.get("in", 0))
        print(f"   Lời (file thu âm) {vf.name}: {fmt_t(float(vo.get('start', 0)))} → {fmt_t(v_end)}"
              + (f"  CẢNH BÁO: dài hơn video {v_end - total:.1f}s, phần cuối sẽ bị cắt – tăng thời lượng ảnh/cảnh"
                 if v_end > total + 0.05 else ""))
    if plan:
        return None

    # đồ hoạ: khối do edit.json chỉ định + màn kết
    end_lines = (endc or {}).get("lines") or [x for x in (br.get("hotline"), br.get("dia_chi")) if x]
    headline = (endc or {}).get("headline") or br.get("ten", "")
    gfx_items = [dict(g) for g in edit.get("graphics", [])]
    end_item = None
    if endc:
        e0 = timeline[-1]["start"]
        end_item = {"type": "end-card", "start": e0, "duration": total - e0,
                    "vars": {"headline": headline, "lines_html": "\n".join(end_lines)}}
    gfx_file = None
    if use_gfx and graphics.available() and (gfx_items or end_item):
        graphics.set_brand_logo(br.get("logo", "brand/logo.png"))
        comp = rdir / "hf"
        if comp.exists():
            shutil.rmtree(comp)
        graphics.build(gfx_items + ([end_item] if end_item else []), W, H, total, graphics.theme_from(st, br), safe,
                       edit.get("style"), comp)
        gfx_file = graphics.render(comp, rdir / "gfx.webm", 15 if preview else fps)
    texts = list(edit.get("texts", []))
    ass_end_lines = None
    if gfx_file is None:
        texts += graphics_as_texts(gfx_items)
        ass_end_lines = [headline] + end_lines if endc else None
    ass, srt = build_ass(edit, st, br, timeline, W, H, total, safe, texts, ass_end_lines, rdir)

    # ghép cuối
    inputs, fc = [], []
    for i, s in enumerate(segs):
        inputs += ["-i", s.name]
        fc.append(f"[{i}:v]fps={fps},settb=AVTB,setpts=PTS-STARTPTS[s{i}]")
        fc.append(f"[{i}:a]asetpts=PTS-STARTPTS[t{i}]")
    v, au = "[s0]", "[t0]"
    for i in range(1, len(segs)):
        it = timeline[i]
        if it["td"] > 0:
            fc.append(f"{v}[s{i}]xfade=transition={it['ttype']}:duration={it['td']:.3f}:offset={it['start']:.3f}[v{i}]")
            fc.append(f"{au}[t{i}]acrossfade=d={it['td']:.3f}:c1=tri:c2=tri[a{i}]")
        else:
            fc.append(f"{v}[s{i}]concat=n=2:v=1:a=0[v{i}]")
            fc.append(f"{au}[t{i}]concat=n=2:v=0:a=1[a{i}]")
        v, au = f"[v{i}]", f"[a{i}]"
    n_in = len(segs)

    logo = resolve(br.get("logo", "brand/logo.png"))
    if edit.get("logo", True) and logo.exists():
        inputs += ["-i", str(logo)]
        lw = even(W * float(br.get("logo_rong", 0.16)))
        mx, my = int(W * 0.04), int(H * safe.get("top", 0.05) * 0.6 + W * 0.02)
        pos = {"top-right": f"W-w-{mx}:{my}", "top-left": f"{mx}:{my}", "bottom-right": f"W-w-{mx}:H-h-{int(H * safe['bottom'])}",
               "bottom-left": f"{mx}:H-h-{int(H * safe['bottom'])}"}.get(br.get("logo_vi_tri", "top-left"), f"{mx}:{my}")
        end_t = timeline[-1]["start"] if endc else total
        fc.append(f"[{n_in}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={br.get('logo_do_dam', 0.9)}[lg]")
        fc.append(f"{v}[lg]overlay={pos}:enable='lt(t,{end_t:.2f})'[vl]")
        v = "[vl]"
        n_in += 1
    if gfx_file:
        inputs += ["-c:v", "libvpx-vp9", "-i", str(gfx_file)]
        fc.append(f"[{n_in}:v]scale={W}:{H},format=yuva420p,setpts=PTS-STARTPTS[gx]")
        fc.append(f"{v}[gx]overlay=0:0:eof_action=pass:format=auto[vg]")
        v = "[vg]"
        n_in += 1
    fonts = BRAND / "fonts"
    fd = ""
    if fonts.exists() and any(fonts.iterdir()):
        shutil.copytree(fonts, rdir / "fonts", dirs_exist_ok=True)
        fd = ":fontsdir=fonts"
    fc.append(f"{v}ass=subs.ass{fd},format=yuv420p[vout]")

    for k, vo in enumerate(voiceovers(edit)):   # giọng đọc trộn vào tiếng gốc -> nhạc tự giảm khi có giọng
        vf = resolve(vo["file"])
        if vo.get("denoise"):
            vf = Path(denoise.denoise(vf, vo["denoise"]) or vf)
        inputs += ["-i", str(vf)]
        d = int(round(float(vo.get("start", 0)) * 1000))
        trim = f"atrim=start={float(vo.get('in', 0)):.3f}" + (f":end={float(vo['out']):.3f}" if vo.get("out") else "")
        fc.append(f"[{n_in}:a]{trim},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"volume={float(vo.get('volume', 1.0))},adelay={d}|{d}[vo{k}]")
        fc.append(f"{au}[vo{k}]amix=inputs=2:duration=first:normalize=0[av{k}]")
        au = f"[av{k}]"
        n_in += 1

    music = edit.get("music")
    if music and music.get("file"):
        inputs += ["-stream_loop", "-1", "-ss", str(music.get("start", 0)), "-i", str(resolve(music["file"]))]
        mv = float(music.get("volume", st.get("music", {}).get("volume", 0.3)))
        fo = min(2.0, total / 4)
        fc.append(f"[{n_in}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                  f"volume={mv},afade=t=in:d=0.4,afade=t=out:st={total - fo:.3f}:d={fo:.3f}[m]")
        if music.get("duck", True):
            fc.append(f"{au}asplit=2[vo][vsc]")
            fc.append("[m][vsc]sidechaincompress=threshold=0.015:ratio=10:attack=15:release=400[md]")
            fc.append("[vo][md]amix=inputs=2:duration=first:normalize=0[mx]")
        else:
            fc.append(f"{au}[m]amix=inputs=2:duration=first:normalize=0[mx]")
        au = "[mx]"
        n_in += 1
    fc.append(f"{au}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]")
    (rdir / "graph.txt").write_text(";\n".join(fc), encoding="utf-8")

    if preview:
        out = rdir / f"{name}_{tkey}_nhap.mp4"
        enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "28"]
    else:
        odir = SUA / name
        odir.mkdir(parents=True, exist_ok=True)
        out = odir / f"{name}_{tkey}.mp4"
        # thông số an toàn cho TikTok / Facebook: H.264 High, 30fps, AAC 48kHz, faststart
        enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M",
               "-profile:v", "high", "-level", "4.2", "-g", str(fps * 2)]
    print("Ghép & xuất ...", flush=True)
    run([ffmpeg(), "-y", "-hide_banner"] + inputs + ["-/filter_complex", "graph.txt", "-map", "[vout]", "-map", "[ao]"] + enc +
        ["-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
         "-t", f"{total:.3f}", str(out)], cwd=rdir)
    if not preview:
        fix_loudness(out)
        if srt:
            lines = [f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{t}\n" for i, (s, e, t) in enumerate(srt, 1)]
            out.with_name(f"{name}.srt").write_text("\n".join(lines), encoding="utf-8")
    for p in rdir.glob("seg_*.mov"):
        p.unlink()
    print(f"XONG {tspec['label']} ({time.time() - t0:.0f}s): {out}" + ("" if gfx_file or not (gfx_items or end_item) or not use_gfx
                                                                     else "  [đồ hoạ: dùng chữ thường]"))
    return {"target": tkey, "output": str(out), "duration": round(total, 2), "size": [W, H], "graphics": bool(gfx_file)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit")
    ap.add_argument("--targets", help="danh sách nền tảng, vd tiktok,facebook-feed (mặc định theo edit.json)")
    ap.add_argument("--preview", action="store_true", help="bản nháp nhỏ, nhanh để duyệt")
    ap.add_argument("--plan", action="store_true", help="chỉ in dòng thời gian")
    ap.add_argument("--no-graphics", action="store_true", help="không dùng HyperFrames")
    a = ap.parse_args()

    edit_path = resolve(a.edit)
    edit = read_json(edit_path)
    st = load_style(edit.get("style", "sang-trong"))
    st = deep_merge(st, edit.get("style_override", {}))
    br = load_yaml(BRAND / "brand.yaml")
    targets = (a.targets.split(",") if a.targets else None) or edit.get("targets") or [edit.get("aspect", "tiktok")]
    if a.preview:
        targets = targets[:1]
    results = []
    for t in targets:
        r = render_target(edit, edit_path, st, br, t.strip(), a.preview, a.plan, not a.no_graphics)
        if r:
            results.append(r)
    if results:
        name = edit.get("name") or edit_path.parent.name
        write_json(WORK / "render" / name / "last_render.json", {"edit": str(edit_path), "preview": a.preview, "outputs": results})
        write_json(WORK / "last_render.json", {"edit": str(edit_path), "preview": a.preview, "outputs": results})


if __name__ == "__main__":
    main()
