"""Open a trusted generated scene in a separate WE window, sample it and close that window."""
import argparse
import ctypes
import os
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageChops

from scene_common import new_directory, read_json, write_json
from scene_validator import validate


def capture(handle, size):
    import win32gui
    import win32ui
    context = win32gui.GetDC(handle)
    screen = win32ui.CreateDCFromHandle(context)
    memory = screen.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(screen, *size)
    memory.SelectObject(bitmap)
    try:
        if not ctypes.windll.user32.PrintWindow(handle, memory.GetSafeHdc(), 3):
            raise RuntimeError("PrintWindow failed")
        return Image.frombytes("RGB", size, bitmap.GetBitmapBits(True), "raw", "BGRX", 0, 1)
    finally:
        memory.DeleteDC()
        win32gui.DeleteObject(bitmap.GetHandle())
        screen.DeleteDC()
        win32gui.ReleaseDC(handle, context)


def preview(args, out):
    import win32con
    import win32gui
    import win32ui
    engine = args.engine.resolve()
    executable = engine / "wallpaper64.exe"
    projection = read_json(args.project / "scene.json")["general"]["orthogonalprojection"]
    height = round(args.width * projection["height"] / projection["width"])
    if not 32 <= height <= 2160:
        raise ValueError("Choose a width that gives a window height of 32–2160 pixels")
    title = f"WEMPreview{os.getpid()}x{time.monotonic_ns()}"
    log = engine / "log.txt"
    start_offset = log.stat().st_size if log.exists() else None
    config = subprocess.STARTUPINFO()
    config.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    config.wShowWindow = win32con.SW_HIDE
    command = [str(executable), "-control", "openWallpaper", "-file", str(args.project.resolve() / "project.json"),
               "-playInWindow", title, "-width", str(args.width), "-height", str(height)]
    if args.offscreen:
        edge = ctypes.windll.user32.GetSystemMetrics(76) + ctypes.windll.user32.GetSystemMetrics(78) + 120
        command.extend(["-x", str(edge), "-y", "50"])
    subprocess.Popen(command, cwd=engine, startupinfo=config)
    handle = None
    frames = 0
    changed = 0
    brightest = 0
    try:
        for _ in range(250):
            handle = win32gui.FindWindow("WPEOverlappedWallpaper", title)
            if handle:
                break
            time.sleep(0.04)
        if not handle:
            raise RuntimeError(f"No separate preview window named {title}. Check WE is already running.")
        if args.offscreen:
            win32gui.SetWindowPos(handle, 0, edge, 50, 0, 0, win32con.SWP_NOSIZE | win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
        time.sleep(0.5)
        start = time.perf_counter()
        previous = None
        while time.perf_counter() - start < args.seconds:
            if not win32gui.IsWindow(handle) or win32gui.GetWindowText(handle) != title:
                break
            size = win32gui.GetClientRect(handle)[2:]
            image = capture(handle, size)
            brightest = max(brightest, max(high for low, high in image.getextrema()))
            if previous is not None and ImageChops.difference(previous, image).getbbox():
                changed += 1
            previous = image
            image.save(out / f"frame{frames:04}.png", compress_level=1)
            frames += 1
            time.sleep(max(0, start + frames / args.fps - time.perf_counter()))
        elapsed = time.perf_counter() - start
    finally:
        if handle and win32gui.IsWindow(handle) and win32gui.GetWindowText(handle) == title:
            win32gui.PostMessage(handle, win32con.WM_CLOSE, 0, 0)
    errors = 0
    if start_offset is not None and log.exists():
        with log.open("rb") as stream:
            stream.seek(start_offset)
            errors = sum(b"error" in row.lower() and (b"shader" in row.lower() or b"script" in row.lower())
                         for row in stream)
    return {"frames": frames, "changed_pairs": changed, "seconds": round(elapsed, 3),
            "interrupted": elapsed < args.seconds,
            "capture_hz": round(frames / elapsed, 2), "all_black": not brightest,
            "concurrent_shader_or_script_errors": errors if start_offset is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--engine", type=Path, required=True, help="Running Wallpaper Engine installation")
    parser.add_argument("--seconds", type=float, default=4)
    parser.add_argument("--offscreen", action="store_true", help="Move the named preview outside the virtual desktop")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--fps", type=int, default=12, help="Target capture rate, independent of renderer")
    args = parser.parse_args()
    if os.name != "nt" or not 0.5 <= args.seconds <= 30 or not 128 <= args.width <= 1920 or not 1 <= args.fps <= 60:
        parser.error("Use Windows, 0.5–30 s, width 128–1920 and 1–60 samples per second")
    print("Checked:", validate(args.project))
    with new_directory(args.out) as out:
        report = preview(args, out)
        print(report)
        write_json(out / "preview.json", report)
    if report["interrupted"] or report["all_black"] or report["concurrent_shader_or_script_errors"]:
        raise SystemExit("Check frames and engine log before delivery")


if __name__ == "__main__":
    main()
