import os
import tempfile
import unittest
from pathlib import Path

from unittest import mock

from greyline_hub.paths import system_install, user_config_path, user_state_dir


class InstallPathTests(unittest.TestCase):
    def test_xdg_config_and_system_root(self):
        with mock.patch("greyline_hub.paths.sys.platform", "linux"):
            self.assertFalse(system_install(Path("/tmp/greyline-hub")))
            self.assertTrue(system_install(Path("/usr/lib/greyline-hub")))
            self.assertTrue(system_install(Path("/opt/greyline-hub")))
        with tempfile.TemporaryDirectory() as tmp, mock.patch("greyline_hub.paths.sys.platform", "linux"):
            env = os.environ.copy()
            os.environ["XDG_CONFIG_HOME"] = tmp
            os.environ["XDG_STATE_HOME"] = str(Path(tmp) / "state")
            try:
                self.assertEqual(user_config_path(), Path(tmp) / "greyline-hub" / "config.json")
                self.assertEqual(user_state_dir(), Path(tmp) / "state" / "greyline-hub")
            finally:
                os.environ.clear()
                os.environ.update(env)

    def test_windows_appdata_paths(self):
        env = {
            "APPDATA": r"C:\Users\radio\AppData\Roaming",
            "LOCALAPPDATA": r"C:\Users\radio\AppData\Local",
        }
        with mock.patch("greyline_hub.paths.sys.platform", "win32"), mock.patch.dict(os.environ, env, clear=False):
            self.assertEqual(user_config_path(), Path(env["APPDATA"]) / "GreylineHub" / "config.json")
            self.assertEqual(user_state_dir(), Path(env["LOCALAPPDATA"]) / "GreylineHub" / "state")
            install = Path(env["LOCALAPPDATA"]) / "GreylineHub" / "app"
            self.assertTrue(system_install(install))
            self.assertFalse(system_install(Path(env["LOCALAPPDATA"]) / "OtherApp"))
