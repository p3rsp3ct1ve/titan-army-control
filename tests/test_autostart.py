import sys
import unittest
from unittest.mock import patch, MagicMock

if sys.platform == "win32":
    from TitanArmyControl import windows_backend as backend
elif sys.platform == "linux":
    from TitanArmyControl import linux_backend as backend


@unittest.skipUnless(sys.platform == "win32", "Windows registry")
class RegistryTests(unittest.TestCase):
    def test_migration(self):
        for suffix, mode in [("", "window"), (" --minimized", "tray")]:
            with self.subTest(mode=mode), patch.object(sys, "frozen", True, create=True), patch.object(backend, "winreg") as reg:
                query = reg.QueryValueEx
                query.return_value = ('"C:\\Old Folder\\app.exe"' + suffix, reg.REG_SZ)
                self.assertEqual(backend.read_autostart_mode(sync_path=True), mode)
                expected = backend.autostart_command(mode == "tray")
                self.assertEqual(reg.SetValueEx.call_args.args[-1], expected)
                query.return_value = (expected, reg.REG_SZ)
                self.assertEqual(backend.read_autostart_mode(sync_path=True), mode)
                reg.SetValueEx.assert_called_once()

    def test_disabled_and_source(self):
        with patch.object(backend, "winreg") as reg:
            reg.QueryValueEx.return_value = ('"C:\\old.exe"', reg.REG_SZ)
            self.assertEqual(backend.read_autostart_mode(sync_path=True), "window")
            with patch.object(sys, "frozen", True, create=True):
                reg.QueryValueEx.side_effect = FileNotFoundError
                self.assertEqual(backend.read_autostart_mode(sync_path=True), "off")
            reg.CreateKey.assert_not_called()


@unittest.skipUnless(sys.platform == "linux", "Linux desktop entry")
class DesktopTests(unittest.TestCase):
    def test_migration(self):
        path = MagicMock()
        with patch.object(sys, "frozen", True, create=True), patch.object(backend, "AUTOSTART_PATH", path):
            for mode in ("window", "tray"):
                backend.write_autostart_mode(mode)
                current = path.write_text.call_args.args[0]
                path.write_text.reset_mock()
                path.read_text.return_value = current.replace(backend._desktop_command(), '"/old folder/app"')
                self.assertEqual(backend.read_autostart_mode(sync_path=True), mode)
                path.write_text.assert_called_once_with(current, encoding="utf-8")
                path.write_text.reset_mock()
                path.read_text.return_value = current
                self.assertEqual(backend.read_autostart_mode(sync_path=True), mode)
                path.read_text.return_value = current.replace("enabled=true", "enabled=false")
                self.assertEqual(backend.read_autostart_mode(sync_path=True), "off")
                path.write_text.assert_not_called()
