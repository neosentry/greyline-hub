import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from greyline_hub.config import ConfigError, prepare
from greyline_hub.logsetup import _rewrite_descriptor, resolved_log_path


class LoggingConfigTests(unittest.TestCase):
    def test_defaults_follow_the_platform(self):
        cfg = prepare({})
        self.assertEqual(cfg["logging"]["max_bytes"], 1_048_576)
        self.assertEqual(cfg["logging"]["backups"], 3)
        self.assertEqual(cfg["logging"]["file"], "")
        with mock.patch("greyline_hub.paths.sys.platform", "linux"):
            self.assertIsNone(resolved_log_path(cfg))
        with mock.patch("greyline_hub.paths.sys.platform", "darwin"):
            path = resolved_log_path(cfg)
            self.assertEqual(path, Path.home() / "Library" / "Logs" / "GreylineHub.log")
        local = r"C:\Users\radio\AppData\Local"
        with mock.patch("greyline_hub.paths.sys.platform", "win32"), mock.patch.dict(
            os.environ, {"LOCALAPPDATA": local}, clear=False
        ):
            path = resolved_log_path(cfg)
            self.assertEqual(path, Path(local) / "GreylineHub" / "Logs" / "GreylineHub.log")

    def test_explicit_file_and_rejection(self):
        log_path = Path(tempfile.gettempdir()) / "greyline-hub.log"
        cfg = prepare({"logging": {"file": str(log_path), "max_bytes": 65536, "backups": 1}})
        self.assertEqual(resolved_log_path(cfg), log_path)
        self.assertEqual(cfg["logging"]["backups"], 1)
        none = prepare({"logging": {"file": "none"}})
        self.assertIsNone(resolved_log_path(none))
        with self.assertRaises(ConfigError):
            prepare({"logging": {"file": "relative.log"}})
        with self.assertRaises(ConfigError):
            prepare({"logging": {"max_bytes": 10}})

    def test_descriptor_trim_keeps_the_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stderr.log"
            payload = b"A" * 100 + b"TAIL"
            path.write_bytes(payload)
            fd = os.open(path, os.O_RDWR)
            try:
                _rewrite_descriptor(fd, len(payload), 4)
            finally:
                os.close(fd)
            self.assertEqual(path.read_bytes(), b"TAIL")
