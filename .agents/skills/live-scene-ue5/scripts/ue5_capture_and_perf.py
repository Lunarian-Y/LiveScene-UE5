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
import re
import uuid
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

import psutil
from PIL import Image, ImageGrab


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
    "TAB": 0x09,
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
    try:
        time.sleep(hold_s)
    finally:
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


def csv_snapshot(build: Path, output: Path) -> dict[Path, tuple[int, int]]:
    files = [*output.glob("*.csv"), *build.glob("*/Saved/Profiling/CSV/*.csv")]
    return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in files if p.is_file()}


def current_csv(before: dict, after: dict, log: str) -> Path:
    names = re.findall(r"Writing CSV to file\s*:\s*(.+?\.csv)", log, re.I)
    if len(names) != 1:
        raise ValueError("Expected one CSV completion record in this launch log")
    name = Path(names[0].replace("\\", "/")).name
    matches = [p for p in after if p.name == name and after[p] != before.get(p)]
    if len(matches) != 1:
        raise ValueError("No unique fresh CSV for this launch")
    return matches[0]


def parse_csv_profile(csv_path: Path, expected_frames: int | None = None) -> dict[str, Any]:
    csv.field_size_limit(min(sys.maxsize, 64 * 1024 * 1024))
    frame_times: list[float] = []
    gt_times: list[float] = []
    rt_times: list[float] = []
    gpu_times: list[float] = []

    complete = False
    with csv_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("EVENTS") == "[HasHeaderRowAtEnd]":
                complete = True
                continue
            if row.get("EVENTS") == "EVENTS" and row.get("FrameTime") == "FrameTime":
                continue
            ft = row.get("FrameTime")
            if not ft or complete:
                raise ValueError(f"Malformed CSV row {reader.line_num}")
            v = float(ft)
            if not math.isfinite(v) or v <= 0:
                raise ValueError(f"Invalid frame time on row {reader.line_num}")
            frame_times.append(v)
            for column, values in (("GameThreadTime", gt_times), ("RenderThreadTime", rt_times), ("GPUTime", gpu_times)):
                if row.get(column):
                    metric = float(row[column])
                    if not math.isfinite(metric):
                        raise ValueError(f"Invalid {column} on row {reader.line_num}")
                    values.append(metric)

    if not frame_times or (expected_frames is not None and (not complete or len(frame_times) != expected_frames)):
        raise ValueError(f"Incomplete profile: {len(frame_times)} frames, expected {expected_frames}, footer={complete}")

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

    # Compatibility summary only. This trim does not establish a steady-state interval.
    skip = min(60, len(frame_times) // 4)
    warmed = frame_times[skip:] if len(frame_times) > skip + 10 else frame_times
    warmed_gt, warmed_rt, warmed_gpu = [
        series[skip:] if len(series) == len(frame_times) else []
        for series in (gt_times, rt_times, gpu_times)
    ]

    return {
        "scope": "Startup capture. Trimmed summary only. Check route coverage and warmup separately.",
        "captured_seconds": round(sum(frame_times) / 1000, 3),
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
    parser.add_argument("--sample-seconds", type=float, default=8.0, help="Dwell time and default CSV frame budget at 60 FPS")
    parser.add_argument("--exec-cmds", default="", help="Optional UE -ExecCmds string")
    parser.add_argument("--profile", action="store_true", help="Enable UE CsvProfiler (adds green overlay; disable for clean QA stills)")
    parser.add_argument("--test-inputs", action="store_true", help="Send real Win32 WASD/mouse/preset/Home/Esc inputs")
    parser.add_argument("--frames", type=int, help="Exact startup frame count for --profile")
    args = parser.parse_args()
    if args.frames is not None and (args.frames < 2 or not args.profile):
        parser.error("--frames requires --profile and at least two frames")

    exe = args.exe.resolve()
    if not exe.is_file():
        print(f"ERROR: executable not found: {exe}", file=sys.stderr)
        return 2

    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_dir = args.out_dir / "csv_profile"
    csv_dir.mkdir(parents=True, exist_ok=True)

    frames = args.frames or max(120, int(args.sample_seconds * 60))
    log_path = args.out_dir.resolve() / f"run-{uuid.uuid4().hex[:12]}.log"
    csv_dir = csv_dir.resolve()
    before = csv_snapshot(exe.parent, csv_dir) if args.profile else {}
    cmd = [
        str(exe),
        "-windowed",
        "-ForceRes",
        "-NoHighDPI",
        f"-abslog={log_path}",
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
                f"-csvCaptureFrames={frames}",
            ]
        )
    if args.exec_cmds:
        cmd.append(f"-ExecCmds={args.exec_cmds}")

    proc = subprocess.Popen(cmd, cwd=str(exe.parent))
    report: dict[str, Any] = {
        "exe": str(exe),
        "resolution": [args.width, args.height],
        "resolution_note": "Requested game resolution. See capture_sizes for physical desktop pixels. Check internal scale separately.",
        "warmup_seconds": args.warmup,
        "sample_seconds": args.sample_seconds,
        "launched": False,
        "screenshots": [],
        "input_sequence": [],
        "clean_exit_via_esc": False,
    }

    report["log_file"] = str(log_path)
    report["passed"] = False
    report["profile_requested"] = args.profile
    target = None
    try:
        parent = psutil.Process(proc.pid)
        deadline = time.monotonic() + 45
        win = None
        while not win and time.monotonic() < deadline and proc.poll() is None:
            for candidate in [*parent.children(recursive=True), parent]:
                win = find_process_window(candidate.pid, int(args.width * .75), int(args.height * .75), .25)
                if win:
                    target = candidate
                    break
        if not win or target is None:
            raise RuntimeError("No game window found")
        hwnd, rect = win
        report.update(launched=True, window_rect=list(rect), game_pid=target.pid)
        user32.SetForegroundWindow(hwnd)
        time.sleep(args.warmup)

        def require_focus():
            if not target.is_running() or user32.GetForegroundWindow() != hwnd:
                raise RuntimeError("Game lost focus. Retry with the game in the foreground.")

        def shot(label):
            require_focus()
            dest = args.out_dir / label
            if not grab_window_png(hwnd, dest):
                raise RuntimeError(f"Capture failed: {label}")
            with Image.open(dest) as image:
                report.setdefault("capture_sizes", {})[label] = list(image.size)
            report["screenshots"].append(str(dest))

        def press(key, hold=.1):
            require_focus()
            send_key(VK_MAP[key], hold)
            report["input_sequence"].append("Key_" + key)

        shot("01_home.png")
        report["gpu_snapshot"] = sample_gpu_vram_mb()
        report["process_ram_mib"] = round(target.memory_info().rss / (1024 * 1024), 1)
        if args.test_inputs:
            press("W", .6)
            require_focus()
            send_mouse_move(160, -20)
            report["input_sequence"].append("MouseMove(160,-20)")
            time.sleep(.5)
            shot("02_moved_input.png")
            for key in range(2, 6):
                press(str(key))
                time.sleep(.9)
                shot(f"{key+1:02d}_preset{key}.png")
            press("HOME")
            time.sleep(.9)
            shot("07_home_after_reset.png")

        time.sleep(max(1.0, args.sample_seconds))
        press("ESC")
        code = proc.wait(timeout=12)
        stopped = not target.is_running()
        report.update(exit_code=code, game_stopped=stopped, clean_exit_via_esc=stopped and code == 0)
        if not stopped:
            raise RuntimeError("Game process still running after launcher exit")
        if args.profile:
            log = log_path.read_text(encoding="utf-8", errors="replace")
            source = current_csv(before, csv_snapshot(exe.parent, csv_dir), log)
            report["csv_profile_file"] = str(source)
            report["performance"] = parse_csv_profile(source, frames)
            if "LogExit: Exiting." not in log:
                raise RuntimeError("Missing normal engine shutdown")
        # UE profiling can return 777003 with complete data and a normal engine shutdown.
        # It never proves the separate Esc acceptance check.
        if code and not (args.profile and not args.test_inputs and code == 777003):
            raise RuntimeError(f"Unexpected exit code {code}")
        report["passed"] = True
    except (RuntimeError, OSError, ValueError, csv.Error, psutil.Error, subprocess.TimeoutExpired) as err:
        report["error"] = str(err)
    finally:
        if not report["passed"]:
            try:
                if target is not None and target.is_running():
                    target.terminate()
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
            except (OSError, psutil.Error, subprocess.TimeoutExpired):
                report["cleanup_incomplete"] = True

    out_json = args.out_dir / "capture_perf_report.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
