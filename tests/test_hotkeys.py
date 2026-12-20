import sys
import unittest
from unittest.mock import MagicMock, patch

from TitanArmyControl.hotkeys import OPTIONS, assignments, normalize


class HotkeyTests(unittest.TestCase):
    def test_modifiers(self):
        self.assertEqual(len(set(OPTIONS)), 15)
        for option in OPTIONS:
            self.assertEqual(normalize(option + "+0"), option + "+0")
        bindings, errors = assignments([{"hotkey": key} for key in
                                        ("alt + CTRL+1", "Ctrl+Alt+1", "2", "Shift+Win+3")])
        self.assertEqual(bindings, {"Ctrl+Alt+1": 0, "Shift+Win+3": 3})
        self.assertEqual(set(errors), {1, 2})

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_partial_registration_and_retry(self):
        from TitanArmyControl import windows_backend as backend
        api = MagicMock()
        api.PeekMessageW.return_value = 0
        api.RegisterHotKey.side_effect = [1, 0, 1, 1]
        profiles = [{"hotkey": "Ctrl+Shift+" + digit} for digit in "123"]
        callback = MagicMock()
        with patch.object(backend, "user32", api), patch.object(backend.ctypes, "get_last_error", return_value=1409):
            manager = backend.HotkeyManager(MagicMock(), callback)
            try:
                errors = manager.start(profiles)
                self.assertEqual(set(errors), {1})
                self.assertIn("1409", errors[1])
                self.assertEqual(set(manager.active), {"Ctrl+Shift+1", "Ctrl+Shift+3"})
                self.assertEqual(manager.start(profiles), {})
                api.UnregisterHotKey.assert_not_called()
                self.assertEqual(manager.start(profiles[1:]), {})
                self.assertEqual(api.RegisterHotKey.call_count, 4)
                manager.events.put((manager.generation, "Ctrl+Shift+3"))
                manager._dispatch()
                callback.assert_called_once_with(1)
            finally:
                manager.stop()
            self.assertEqual(api.UnregisterHotKey.call_count, 3)
