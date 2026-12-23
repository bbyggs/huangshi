"""Read and preview the MuMu emulator window on Windows.

This is a read-only starter: it captures the visible MuMu window, shows a live
preview, reports capture rate, and can save a frame with the S key.
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import sys
import time
from datetime import datetime
from pathlib import Path
from tkinter import Tk, Label, Button, StringVar
from tkinter import ttk

try:
    from PIL import ImageGrab, ImageTk
except ImportError as exc:
    raise SystemExit("Pillow is required. Install it with: python -m pip install Pillow") from exc


WINDOW_TITLE_HINTS = ("MuMu安卓设备 娱乐", "MuMu")
user32 = ctypes.windll.user32


def find_mumu_window() -> int | None:
    """Return a visible MuMu top-level window handle."""
    matches: list[int] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def visit(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        caption = title.value
        if any(hint.casefold() in caption.casefold() for hint in WINDOW_TITLE_HINTS):
            matches.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    return matches[0] if matches else None


def window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    if rect.right <= rect.left or rect.bottom <= rect.top:
        return None
    return rect.left, rect.top, rect.right, rect.bottom


class ScreenReader:
    def __init__(self, fps: float, save_dir: Path):
        self.interval = 1.0 / max(0.5, fps)
        self.save_dir = save_dir
        self.root = Tk()
        self.root.title("MuMu 画面读取器（只读）")
        self.root.geometry("560x480+1140+60")
        self.root.minsize(420, 300)

        self.status = StringVar(value="正在查找 MuMu 窗口…")
        Label(self.root, textvariable=self.status, anchor="w").pack(fill="x", padx=8, pady=6)
        self.preview = Label(self.root, text="等待画面…", background="#202020", foreground="white")
        self.preview.pack(fill="both", expand=True, padx=8, pady=4)
        row = ttk.Frame(self.root)
        row.pack(fill="x", padx=8, pady=8)
        Button(row, text="保存当前帧（S）", command=self.save_frame).pack(side="left")
        Button(row, text="退出", command=self.root.destroy).pack(side="right")

        self.current_image = None
        self.last_capture = 0.0
        self.frame_count = 0
        self.fps_started = time.perf_counter()
        self.root.bind("s", lambda _event: self.save_frame())
        self.root.bind("S", lambda _event: self.save_frame())
        self.root.bind("q", lambda _event: self.root.destroy())
        self.root.bind("Q", lambda _event: self.root.destroy())
        self.root.after(100, self.capture_once)

    def capture_once(self):
        hwnd = find_mumu_window()
        rect = window_rect(hwnd) if hwnd else None
        if rect is None:
            self.status.set("没找到 MuMu 窗口。请先打开模拟器，并保持窗口未最小化。")
            self.root.after(1000, self.capture_once)
            return

        try:
            image = ImageGrab.grab(bbox=rect, all_screens=True)
            self.current_image = image.copy()
            display = image.copy()
            display.thumbnail((590, 420))
            photo = ImageTk.PhotoImage(display)
            self.preview.configure(image=photo, text="")
            self.preview.image = photo

            now = time.perf_counter()
            self.frame_count += 1
            elapsed = now - self.fps_started
            if elapsed >= 1.0:
                measured_fps = self.frame_count / elapsed
                self.status.set(
                    f"读取中  |  {image.width}×{image.height}  |  {measured_fps:.1f} 帧/秒  |  S 保存画面"
                )
                self.frame_count = 0
                self.fps_started = now
        except Exception as exc:  # keep the preview alive and show a useful error
            self.status.set(f"读取失败：{exc}")

        elapsed = time.perf_counter() - self.last_capture
        delay = max(1, int((self.interval - elapsed) * 1000))
        self.last_capture = time.perf_counter()
        self.root.after(delay, self.capture_once)

    def save_frame(self):
        if self.current_image is None:
            self.status.set("还没有可保存的画面。")
            return
        self.save_dir.mkdir(parents=True, exist_ok=True)
        path = self.save_dir / f"mumu_frame_{datetime.now():%Y%m%d_%H%M%S}.png"
        self.current_image.save(path)
        self.status.set(f"已保存：{path}")

    def run(self):
        self.root.mainloop()


def main() -> int:
    if sys.platform != "win32":
        raise SystemExit("This starter currently supports Windows only.")
    parser = argparse.ArgumentParser(description="Live, read-only preview of the MuMu window")
    parser.add_argument("--fps", type=float, default=5.0, help="capture target (default: 5 frames/second)")
    parser.add_argument(
        "--save-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "captures",
        help="folder for frames saved with S",
    )
    args = parser.parse_args()
    ScreenReader(args.fps, args.save_dir).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
