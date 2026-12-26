"""Máy đọc của voice.py: chạy bằng Python riêng của bộ giọng đọc (không dùng thư viện khác của plugin).

  <bộ giọng>/Scripts/python.exe voice_worker.py <viec.json> [số luồng]
viec.json: {"viec": [{"chu", "ten", "hat", "ra"}], "het": false}. Mở nhiều máy cùng lúc được: mỗi việc chỉ một máy nhận (file .lam).
Tự thoát khi "het" là true, hoặc khi voice.py ngừng cập nhật viec.json quá 3 phút.
"""
import json
import os
import sys
import time
from pathlib import Path

VIEC = Path(sys.argv[1])
LUONG = int(sys.argv[2]) if len(sys.argv) > 2 else 2
HAT_QUA_GIO = 300   # giây: việc nhận quá lâu mà chưa xong thì máy khác được làm lại


def uu_tien_thap():
    """Nhường CPU cho các chương trình người dùng đang mở."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
    except Exception:
        pass


def nhan(ra: Path) -> bool:
    khoa = ra.with_suffix(".lam")
    if khoa.exists():
        if time.time() - khoa.stat().st_mtime < HAT_QUA_GIO:
            return False
        khoa.unlink(missing_ok=True)
    try:
        os.close(os.open(str(khoa), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except OSError:
        return False


def main():
    uu_tien_thap()
    import numpy as np
    import soundfile as sf
    from vieneu import Vieneu
    may = Vieneu(backend="onnx", threads=LUONG)
    print("SẴN SÀNG", flush=True)
    while VIEC.exists() and time.time() - VIEC.stat().st_mtime < 180:
        try:
            v = json.loads(VIEC.read_text(encoding="utf-8"))
        except (OSError, ValueError):   # đang được ghi lại
            time.sleep(0.2)
            continue
        if v.get("het"):
            break
        lam = next((x for x in v["viec"] if not Path(x["ra"]).exists() and nhan(Path(x["ra"]))), None)
        if not lam:
            time.sleep(0.5)
            continue
        ra, t0 = Path(lam["ra"]), time.time()
        try:
            np.random.seed(lam["hat"])   # mỗi hạt giống cho một cách nhấn nhá khác
            x = may.infer(lam["chu"], voice=lam["ten"], temperature=0.8)
            tam = ra.with_name(ra.stem + ".tam.wav")
            sf.write(str(tam), x, 48000, subtype="PCM_16")
            os.replace(tam, ra)
            print(f"{ra.name} {len(x) / 48000:.1f}s (làm {time.time() - t0:.1f}s)", flush=True)
        except Exception as e:
            print(f"LỖI {ra.name}: {e!r}", flush=True)
            time.sleep(1)
        finally:
            ra.with_suffix(".lam").unlink(missing_ok=True)


main()
