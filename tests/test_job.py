import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.dict(os.environ, RGB_HOME="dummy"):
    from scripts import rgb_job as job


class JobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.video = self.root / "input.mp4"
        self.video.touch()

    def invoke(self, *flags, missing=()):
        with patch.object(job, "ROOT", self.root), patch.object(job, "run"), \
             patch.object(job, "gpu"), patch.object(sys, "argv", ["rgb_job.py", "auto", str(self.video), *flags]), \
             patch.object(job, "cli", return_value={"missing_models": missing}) as cli:
            self.cli = cli
            job.main()

    def test_default_only_plans(self):
        self.invoke()
        self.cli.assert_called_once()
        self.assertEqual(len(self.cli.call_args.args), 1)
        self.assertFalse((self.root / "output").exists())

    def test_body_only_disables_camera(self):
        self.invoke("--body-only")
        self.assertEqual(self.cli.call_args.args[0][-2:], ["--camera-interval", "-1"])

    def test_missing_blocks_execution(self):
        with self.assertRaisesRegex(RuntimeError, "Missing model"):
            self.invoke("--execute", missing=["FlowHMR"])
        self.cli.assert_called_once()

    def test_cli_preflight_flag(self):
        with patch.object(job, "run", return_value='{"ok":true}') as run:
            job.cli(["reconstruct", self.video])
        self.assertEqual(run.call_args.args[-1], "--dry-run")

    def test_cli_failure(self):
        with patch.object(job, "run", return_value='{"ok":false}'):
            with self.assertRaises(RuntimeError):
                job.cli(["reconstruct", self.video])
