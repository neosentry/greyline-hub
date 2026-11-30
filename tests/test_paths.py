import os
import tempfile
import unittest
from pathlib import Path

from greyline_hub.paths import system_install, user_config_path, user_state_dir


class InstallPathTests(unittest.TestCase):
    def test_xdg_config_and_system_root(self):
        self.assertFalse(system_install(Path("/tmp/greyline-hub")))
        self.assertTrue(system_install(Path("/usr/lib/greyline-hub")))
        self.assertTrue(system_install(Path("/opt/greyline-hub")))
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            os.environ["XDG_CONFIG_HOME"] = tmp
            os.environ["XDG_STATE_HOME"] = str(Path(tmp) / "state")
            try:
                self.assertEqual(user_config_path(), Path(tmp) / "greyline-hub" / "config.json")
                self.assertEqual(user_state_dir(), Path(tmp) / "state" / "greyline-hub")
            finally:
                os.environ.clear()
                os.environ.update(env)
