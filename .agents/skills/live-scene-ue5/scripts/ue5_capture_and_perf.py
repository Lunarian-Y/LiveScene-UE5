#!/usr/bin/env python3
"""Launch a packaged UE5 Windows executable, exercise real Win32 inputs, capture stills & perf metrics.

Uses real Win32 SendInput (keyboard + mouse) rather than editor camera hacks alone,
records GPU VRAM / system RAM via nvidia-smi & psutil, and parses UE5 CsvProfiler CSVs
for exact mean FPS, mean frame time, P95, P99, and hitch counts.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import json
import math
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

import psutil
from PIL import ImageGrab


user32 = ctypes.windll.user32
try:
    # Per-monitor DPI awareness v2 so GetClientRect/ClientToScreen match physical pixels on HiDPI Windows 11
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_MOVE = 0x0001

VK_MAP = {
    "W": 0x57,
    "A": 0x41,
    "S": 0x53,
    "D": 0x44,
    "Q": 0x51,
    "E": 0x45,
    "F": 0x46,
    "G": 0x47,
    "O": 0x4F,
    "P": 0x50,
    "H": 0x48,
    "1": 0x31,
    "2": 0x32,
    "3": 0x33,
    "4": 0x34,
    "5": 0x35,
    "HOME": 0x24,
    "ESC": 0x1B,
    "SPACE": 0x20,
    "SHIFT": 0x10,
    "F9": 0x78,
}


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


def send_key(vk: int, hold_s: float = 0.08) -> None:
    scan = user32.MapVirtualKeyW(vk, 0)
    down = INPUT(type=INPUT_KEYBOARD, union=INPUT_UNION(ki=KEYBDINPUT(vk, scan, 0, 0, None)))
    up = INPUT(type=INPUT_KEYBOARD, union=INPUT_UNION(ki=KEYBDINPUT(vk, scan, KEYEVENTF_KEYUP, 0, None)))
    user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))
    time.sleep(hold_s)
    user32.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))


def send_mouse_move(dx: int, dy: int, steps: int = 8) -> None:
    sx = int(dx / max(steps, 1))
    sy = int(dy / max(steps, 1))
    for _ in range(steps):
        inp = INPUT(type=INPUT_MOUSE, union=INPUT_UNION(mi=MOUSEINPUT(sx, sy, 0, MOUSEEVENTF_MOVE, 0, None)))
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.02)


def find_process_window(pid: int, min_w: int = 640, min_h: int = 400, timeout_s: float = 40.0) -> tuple[int, tuple[int, int, int, int]] | None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        found: list[tuple[int, tuple[int, int, int, int]]] = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def enum_cb(hwnd: int, _: int) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True
            win_pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(win_pid))
            if win_pid.value != pid:
                return True
            rect = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            if (rect.right - rect.left) >= min_w and (rect.bottom - rect.top) >= min_h:
                found.append((hwnd, (rect.left, rect.top, rect.right, rect.bottom)))
            return True

        user32.EnumWindows(enum_cb, 0)
        if found:
            return found[0]
        time.sleep(0.5)
    return None


def sample_gpu_vram_mb() -> dict[str, Any]:
    if not shutil.which("nvidia-smi"):
        return {}
    proc = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return {}
    cols = [c.strip() for c in proc.stdout.splitlines()[0].split(",")]
    if len(cols) < 5:
        return {}
    return {
        "gpu_name": cols[0],
        "driver_version": cols[1],
        "vram_used_mib": int(cols[2]),
        "vram_total_mib": int(cols[3]),
        "gpu_util_pct": int(cols[4]),
    }


def parse_csv_profile(csv_path: Path) -> dict[str, Any]:
    csv.field_size_limit(min(sys.maxsize, 64 * 1024 * 1024))
    frame_times: list[float] = []
    gt_times: list[float] = []
    rt_times: list[float] = []
    gpu_times: list[float] = []

    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ft = row.get("FrameTime")
            if not ft:
                continue
            try:
                v = float(ft)
                if v > 0.0:
                    frame_times.append(v)
                if row.get("GameThreadTime"):
                    gt_times.append(float(row["GameThreadTime"]))
                if row.get("RenderThreadTime"):
                    rt_times.append(float(row["RenderThreadTime"]))
                if row.get("GPUTime"):
                    gpu_times.append(float(row["GPUTime"]))
            except ValueError:
                continue

    if not frame_times:
        return {"frames": 0}

    def summarize(samples: list[float]) -> dict[str, Any]:
        srt = sorted(samples)
        n = len(srt)
        mean_ms = sum(srt) / n
        p95 = srt[min(n - 1, int(math.ceil(0.95 * n)) - 1)]
        p99 = srt[min(n - 1, int(math.ceil(0.99 * n)) - 1)]
        return {
            "frames": n,
            "mean_frame_ms": round(mean_ms, 3),
            "mean_fps": round(1000.0 / mean_ms, 2) if mean_ms > 0 else 0.0,
            "p95_frame_ms": round(p95, 3),
            "p99_frame_ms": round(p99, 3),
            "hitches_over_33ms": sum(1 for x in srt if x > 33.33),
            "hitches_over_50ms": sum(1 for x in srt if x > 50.0),
        }

    # Separate cold startup frames (first 20% or up to 60 frames) from warmed steady-state frames
    skip = min(60, len(frame_times) // 4)
    warmed = frame_times[skip:] if len(frame_times) > skip + 10 else frame_times
    warmed_gt = gt_times[skip:] if len(gt_times) > skip + 10 else gt_times
    warmed_rt = rt_times[skip:] if len(rt_times) > skip + 10 else rt_times
    warmed_gpu = gpu_times[skip:] if len(gpu_times) > skip + 10 else gpu_times

    return {
        "full_run": summarize(frame_times),
        "warmed_steady_state": {
            **summarize(warmed),
            "skipped_cold_frames": skip,
            "mean_gamethread_ms": round(sum(warmed_gt) / len(warmed_gt), 3) if warmed_gt else None,
            "mean_renderthread_ms": round(sum(warmed_rt) / len(warmed_rt), 3) if warmed_rt else None,
            "mean_gpu_ms": round(sum(warmed_gpu) / len(warmed_gpu), 3) if warmed_gpu else None,
        },
    }


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def grab_window_png(hwnd: int, out_path: Path) -> bool:
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return False
    pt_tl = POINT(rect.left, rect.top)
    pt_br = POINT(rect.right, rect.bottom)
    user32.ClientToScreen(hwnd, ctypes.byref(pt_tl))
    user32.ClientToScreen(hwnd, ctypes.byref(pt_br))
    if pt_br.x <= pt_tl.x or pt_br.y <= pt_tl.y:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = ImageGrab.grab(bbox=(pt_tl.x, pt_tl.y, pt_br.x, pt_br.y))
    img.save(out_path)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True, help="Packaged Windows executable")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for screenshots & perf JSON")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--warmup", type=float, default=6.0, help="Warmup seconds before sampling")
    parser.add_argument("--sample-seconds", type=float, default=8.0, help="CSV profile sampling seconds")
    parser.add_argument("--exec-cmds", default="", help="Optional UE -ExecCmds string")
    parser.add_argument("--profile", action="store_true", help="Enable UE CsvProfiler (adds green overlay; disable for clean QA stills)")
    parser.add_argument("--test-inputs", action="store_true", help="Send real Win32 WASD/mouse/preset/Home/Esc inputs")
    args = parser.parse_args()

    exe = args.exe.resolve()
    if not exe.is_file():
        print(f"ERROR: executable not found: {exe}", file=sys.stderr)
        return 2

    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_dir = args.out_dir / "csv_profile"
    csv_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(exe),
        "-windowed",
        f"-ResX={args.width}",
        f"-ResY={args.height}",
        "-WinX=40",
        "-WinY=40",
        "-NoVerifyGC",
        "-notrace",
        "-nosound",
    ]
    if args.profile:
        cmd.extend(
            [
                f"-csvCaptureDir={csv_dir.as_posix()}",
                "-csvCaptureName=perf_run",
                f"-csvCaptureFrames={max(120, int(args.sample_seconds * 60))}",
            ]
        )
    if args.exec_cmds:
        cmd.append(f"-ExecCmds={args.exec_cmds}")

    proc = subprocess.Popen(cmd, cwd=str(exe.parent))
    report: dict[str, Any] = {
        "exe": str(exe),
        "resolution": [args.width, args.height],
        "warmup_seconds": args.warmup,
        "sample_seconds": args.sample_seconds,
        "launched": False,
        "screenshots": [],
        "input_sequence": [],
        "clean_exit_via_esc": False,
    }

    try:
        # Match actual game child process (launcher stub spawns Binaries/Win64/*-Win64-*.exe)
        time.sleep(2.0)
        target_pid = proc.pid
        try:
            parent_p = psutil.Process(proc.pid)
            children = parent_p.children(recursive=True)
            if children:
                target_pid = children[-1].pid
        except psutil.Error:
            pass

        min_w = int(args.width * 0.75)
        min_h = int(args.height * 0.75)
        win = find_process_window(target_pid, min_w=min_w, min_h=min_h, timeout_s=45.0)
        if not win and target_pid != proc.pid:
            win = find_process_window(proc.pid, min_w=min_w, min_h=min_h, timeout_s=5.0)
        if not win:
            report["error"] = "Window did not appear within timeout"
            return 3

        hwnd, rect = win
        report["launched"] = True
        report["window_rect"] = list(rect)
        user32.SetForegroundWindow(hwnd)
        time.sleep(args.warmup)

        # Capture Home still
        home_png = args.out_dir / "01_home.png"
        if grab_window_png(hwnd, home_png):
            report["screenshots"].append(str(home_png))

        # Hardware memory snapshot while running
        report["gpu_snapshot"] = sample_gpu_vram_mb()
        try:
            p_info = psutil.Process(target_pid)
            report["process_ram_mib"] = round(p_info.memory_info().rss / (1024 * 1024), 1)
        except psutil.Error:
            pass

        if args.test_inputs:
            user32.SetForegroundWindow(hwnd)
            # Real keyboard move & mouse look
            send_key(VK_MAP["W"], 0.6)
            send_mouse_move(160, -20)
            time.sleep(0.5)
            moved_png = args.out_dir / "02_moved_input.png"
            if grab_window_png(hwnd, moved_png):
                report["screenshots"].append(str(moved_png))
            report["input_sequence"].append("W(0.6s)+MouseMove(160,-20)")

            # Presets 2, 3, 4, 5 if bound
            for key, label in [
                ("2", "03_preset2.png"),
                ("3", "04_preset3.png"),
                ("4", "05_preset4.png"),
                ("5", "06_preset5.png"),
            ]:
                send_key(VK_MAP[key], 0.1)
                time.sleep(0.9)
                p = args.out_dir / label
                if grab_window_png(hwnd, p):
                    report["screenshots"].append(str(p))
                report["input_sequence"].append(f"Key_{key}")

            # Home reset check
            send_key(VK_MAP["HOME"], 0.1)
            time.sleep(0.9)
            home_ret = args.out_dir / "07_home_after_reset.png"
            if grab_window_png(hwnd, home_ret):
                report["screenshots"].append(str(home_ret))
            report["input_sequence"].append("Key_HOME")

        time.sleep(max(1.0, args.sample_seconds))

        # Test Esc quit (check both parent stub and actual game child process)
        if args.test_inputs:
            user32.SetForegroundWindow(hwnd)
            send_key(VK_MAP["ESC"], 0.12)
            report["input_sequence"].append("Key_ESC")
            for _ in range(16):
                child_alive = psutil.pid_exists(target_pid)
                if proc.poll() is not None or not child_alive:
                    report["clean_exit_via_esc"] = True
                    break
                time.sleep(0.5)
    finally:
        try:
            parent_p = psutil.Process(proc.pid)
            for child in parent_p.children(recursive=True):
                child.terminate()
            parent_p.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    # Look for generated CSV profile files
    csv_files = list(csv_dir.glob("*.csv")) + list(exe.parent.rglob("Saved/Profiling/CSV/*.csv"))
    if csv_files:
        newest = max(csv_files, key=lambda p: p.stat().st_mtime)
        report["csv_profile_file"] = str(newest)
        report["performance"] = parse_csv_profile(newest)
    else:
        report["performance"] = {"note": "No CSV profiler output found (Shipping builds strip CsvProfiler; measure Development build for CSV stats)."}

    out_json = args.out_dir / "capture_perf_report.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["launched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
