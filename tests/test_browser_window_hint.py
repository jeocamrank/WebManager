import sys
import unittest
from unittest.mock import patch

if sys.platform == "win32":
    from webmanager.windows import discovery


@unittest.skipUnless(sys.platform == "win32", "Win32 browser window discovery")
class BrowserWindowHintTests(unittest.TestCase):
    def resolve(self, owner_pid, embedded):
        window = discovery.BrowserWindow(20, owner_pid, 400, "chrome", "Browser")

        def process(hwnd, result):
            result._obj.value = 8 if hwnd == 10 else owner_pid
            return 1

        def inspect(hwnd):
            return window if hwnd == 20 else None

        with (
            patch.object(discovery.api, "window_process", side_effect=process),
            patch.object(discovery.api, "get_window", side_effect=lambda hwnd, _relation: 20 if hwnd == 10 else None),
            patch.object(discovery.api, "get_parent", return_value=None),
            patch.object(discovery.api, "is_visible", return_value=not embedded),
            patch.object(discovery, "inspect_window", side_effect=inspect),
            patch.object(discovery, "top_level", return_value=not embedded),
        ):
            return discovery.browser_window_hint(10, (window,) if embedded else ())

    def test_popup_resolves_its_browser_even_when_attached(self):
        for embedded in (True, False):
            with self.subTest(embedded=embedded):
                self.assertEqual(self.resolve(8, embedded).hwnd, 20)

    def test_popup_does_not_cross_into_another_process(self):
        self.assertIsNone(self.resolve(9, False))
