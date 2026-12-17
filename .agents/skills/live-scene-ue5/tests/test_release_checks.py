"""Windows regression cases for the actual release CLI, staging and profile reader."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import package_windows
import ue5_capture_and_perf as capture
import ue5_runner
import verify_delivery


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ue5-check-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def fixture(self):
        # Minimal signatures exercise file validation only. No runnable program here.
        for name, content in {
            "Windows/Scene.exe": b"MZ-launcher",
            "Windows/Engine/Binaries/Win64/UnrealGame.exe": b"MZ-game",
            "Windows/Engine/Binaries/helper.dll": b"dependency",
            "Windows/Scene/Content/Paks/Scene.pak": b"payload",
            "Source/Unreal/Scene.uproject": b'{"FileVersion":3}',
            "Source/Blender/Scene.blend": b"BLENDER-v400",
            "README.md": b"Launch Scene.exe",
            "PROGRESS.md": b"Test checkpoint",
            "ASSET_MANIFEST.json": b'{"scene_name":"test"}',
        }.items():
            self.write(name, content)
        Image.new("RGB", (4, 4), "navy").save(self.write("Review/Screenshots/home.png", b""))

    def check_cli(self, expected, *args):
        out = self.root / "report.json"
        proc = subprocess.run([sys.executable, str(SCRIPTS / "verify_delivery.py"),
            "--delivery-dir", str(self.root), "--out", str(out), *args],
            capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, int(not expected), proc.stderr)
        result = json.loads(out.read_text(encoding="utf-8"))
        self.assertIs(result["passed"], expected)
        return result

    def test_payload_changed_under_same_launcher(self):
        self.fixture()
        result = self.check_cli(True)
        hashes = self.write("known.json", json.dumps(result["runtime_sha256"]).encode())
        self.check_cli(True, "--hashes", str(hashes))
        self.write("Windows/Scene/Content/Paks/Scene.pak", b"changed")
        changed = self.check_cli(False, "--hashes", str(hashes))
        self.assertEqual(changed["primary_exe_sha256"], result["primary_exe_sha256"])
        self.assertIn("Scene.pak", next(c["detail"] for c in changed["checks"] if not c["ok"]))

    def test_empty_and_invalid_files(self):
        self.fixture()
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            with self.subTest(file=path.name):
                content = path.read_bytes()
                path.write_bytes(b"")
                self.assertFalse(verify_delivery.verify_delivery(self.root)["passed"])
                path.write_bytes(content)
        for name in ["Review/Screenshots/home.png", "Source/Unreal/Scene.uproject", "ASSET_MANIFEST.json"]:
            self.fixture()
            self.write(name, b"invalid")
            self.assertFalse(verify_delivery.verify_delivery(self.root)["passed"], name)

    def test_staged_failure_does_not_replace_working_build(self):
        self.fixture()
        self.write("UE/Engine/Build/BatchFiles/RunUAT.bat", b"test")
        original = self.write("Windows/Scene.exe", b"MZ-good")
        def incomplete(cmd, **kwargs):
            stage = Path(next(k.split("=", 1)[1] for k in cmd if k.startswith("-archivedirectory=")))
            (stage / "Windows").mkdir()
            (stage / "Windows/Scene.exe").write_bytes(b"MZ-incomplete")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with patch.object(package_windows.subprocess, "run", side_effect=incomplete):
            result = package_windows.package_windows(self.root / "Source/Unreal/Scene.uproject",
                self.root / "Windows", "Shipping", self.root / "UE", None, False, 5)
        self.assertFalse(result["promoted"])
        self.assertEqual(original.read_bytes(), b"MZ-good")

    def test_failed_rename_restores_previous_build(self):
        original = self.write("Windows/Scene.exe", b"known")
        with self.assertRaises(FileNotFoundError):
            package_windows.promote(self.root / "missing/Windows", original.parent)
        self.assertEqual(original.read_bytes(), b"known")

    def test_only_current_editor_errors_count(self):
        project = self.write("Source/Unreal/Scene.uproject", b'{"FileVersion":3}')
        self.write("UE/Engine/Binaries/Win64/UnrealEditor-Cmd.exe", b"test")
        self.write("Source/Unreal/Saved/Logs/Scene.log", b"LogPython: Error: stale")
        result = subprocess.CompletedProcess([], 0, "current output", "")
        with patch.object(ue5_runner.subprocess, "run", return_value=result):
            args = (project, self.root / "test.py", self.root / "UE")
            self.assertEqual(ue5_runner.run_editor_python(*args)["diagnostics"]["error_count"], 0)
            result.stderr = "LogPython: Error: current"
            self.assertEqual(ue5_runner.run_editor_python(*args)["diagnostics"]["error_count"], 1)

    def test_stale_or_ambiguous_csv(self):
        old = self.write("Game/Saved/Profiling/CSV/old.csv", b"1")
        before = capture.csv_snapshot(self.root, self.root)
        other = self.write("other.csv", b"2")
        log = "Writing CSV to file : ../../../Game/Saved/Profiling/CSV/old.csv"
        with self.assertRaises(ValueError):
            capture.current_csv(before, capture.csv_snapshot(self.root, self.root), log)
        old.write_bytes(b"12")
        after = capture.csv_snapshot(self.root, self.root)
        self.assertEqual(capture.current_csv(before, after, log), old)
        self.assertIn(other, after)
        with self.assertRaises(ValueError):
            capture.current_csv(before, after, log + "\n" + log)

    def test_profile_rejects_short_missing_footer_and_invalid_data(self):
        samples = b"EVENTS,FrameTime\n,10\n,20\n"
        tail = b"EVENTS,FrameTime\n[HasHeaderRowAtEnd],1\n"
        csv_path = self.write("run.csv", samples + tail)
        self.assertEqual(capture.parse_csv_profile(csv_path, 2)["full_run"]["p95_frame_ms"], 20)
        for content in (samples, samples + b",30\n" + tail, samples.replace(b"20", b"NaN") + tail):
            csv_path.write_bytes(content)
            with self.assertRaises(ValueError):
                capture.parse_csv_profile(csv_path, 2)


if __name__ == "__main__":
    unittest.main()
