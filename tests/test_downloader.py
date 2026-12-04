import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "xre"))

import downloader


class FakeProcess:
    def __init__(self, output, return_code=0):
        self.stdout = io.StringIO(output)
        self.return_code = return_code

    def wait(self):
        return self.return_code


class DownloaderTests(unittest.TestCase):
    def test_parses_only_reported_git_phase_percentages(self):
        self.assertEqual(
            downloader.parse_git_progress("Receiving objects: 42% (5/12)"),
            ("Receiving objects", 42),
        )
        self.assertIsNone(downloader.parse_git_progress("Cloning into: repo"))

    @patch("downloader.subprocess.Popen")
    def test_clone_returns_path_and_forwards_git_progress(self, popen):
        popen.return_value = FakeProcess(
            "Cloning into '/tmp/repo'...\nReceiving objects: 42% (5/12)\n"
        )
        logs = []
        progress = []
        with tempfile.TemporaryDirectory() as folder:
            result = downloader.download_repository(
                "https://github.com/octocat/hello-world.git",
                "git",
                location=folder,
                logger=logs.append,
                progress_callback=lambda phase, percent: progress.append((phase, percent)),
            )

            self.assertEqual(result, Path(folder) / "hello-world")
            self.assertEqual(progress, [("Receiving objects", 42)])
            self.assertTrue(any("Downloaded successfully" in line for line in logs))
            command = popen.call_args.args[0]
            self.assertIn("--progress", command)
            self.assertIn("--", command)

    @patch("downloader.subprocess.Popen")
    def test_clone_failure_returns_none(self, popen):
        popen.return_value = FakeProcess("fatal: repository not found\n", 128)
        logs = []
        with tempfile.TemporaryDirectory() as folder:
            result = downloader.download_repository(
                "https://github.com/octocat/hello-world",
                "git",
                location=folder,
                logger=logs.append,
            )

        self.assertIsNone(result)
        self.assertTrue(any("exited with code 128" in line for line in logs))


if __name__ == "__main__":
    unittest.main()
