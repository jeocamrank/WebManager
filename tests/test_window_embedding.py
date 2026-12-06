import ctypes as ct
import sys
import unittest
from unittest.mock import patch

if sys.platform == "win32":
    from webmanager.windows import embedding


@unittest.skipUnless(sys.platform == "win32", "Win32 browser embedding")
class WindowEmbeddingTests(unittest.TestCase):
    def test_resize_realigns_a_browser_that_moved_outside_its_pane(self):
        window = embedding.BrowserWindow(10, 11, 12, "chrome", "Browser")
        attachment = embedding.Attachment(window, 20, 0, 0, None, embedding.api.WindowPlacement())
        browser_rect = (-500, 100, 200, 500)

        def client_rect(_hwnd, output):
            output._obj.right, output._obj.bottom = 700, 400
            return True

        def to_screen(_hwnd, output):
            output._obj.x, output._obj.y = -500, 100
            return True

        def window_rect(_hwnd, output):
            rect = output._obj
            rect.left, rect.top, rect.right, rect.bottom = browser_rect
            return True

        with (
            patch.object(embedding.api, "get_parent", return_value=20),
            patch.object(embedding.api, "get_client_rect", side_effect=client_rect),
            patch.object(embedding.api, "client_to_screen", side_effect=to_screen),
            patch.object(embedding.api, "get_window_rect", side_effect=window_rect),
            patch.object(embedding.api, "set_position", return_value=True) as position,
        ):
            attachment.resize()
            position.assert_not_called()
            browser_rect = (-450, 200, 1470, 1280)
            attachment.resize()
            flags = embedding.SWP_NOZORDER | embedding.SWP_NOACTIVATE
            position.assert_called_once_with(10, None, 0, 0, 700, 400, flags)

    def test_click_target_uses_signed_parent_coordinates(self):
        message = embedding.wt.MSG()
        message.hWnd = 1
        message.message = embedding.WM_PARENTNOTIFY
        message.wParam = embedding.WM_LBUTTONDOWN
        message.lParam = (-15 & 0xFFFF) | (120 << 16)

        def to_screen(hwnd, output):
            self.assertEqual(hwnd, 1)
            self.assertEqual((output._obj.x, output._obj.y), (-15, 120))
            output._obj.x -= 720
            return True

        def hit_test(point):
            self.assertEqual((point.x, point.y), (-735, 120))
            return 2

        with (
            patch.object(embedding.api, "client_to_screen", side_effect=to_screen),
            patch.object(embedding.api, "window_from_point", side_effect=hit_test) as hit,
        ):
            self.assertEqual(embedding.descendant_click_target(ct.addressof(message)), 2)
            message.wParam = 0x0204
            self.assertIsNone(embedding.descendant_click_target(ct.addressof(message)))
            self.assertEqual(hit.call_count, 1)

    def test_focus_only_moves_to_the_visible_attached_browser_in_the_foreground(self):
        window = embedding.BrowserWindow(10, 11, 12, "chrome", "Browser")
        attachment = embedding.Attachment(window, 20, 0, 0, None, embedding.api.WindowPlacement())
        with (
            patch.object(embedding.api, "get_parent", return_value=20) as parent,
            patch.object(embedding.api, "is_visible", return_value=True) as visible,
            patch.object(embedding.api, "get_ancestor", return_value=30),
            patch.object(embedding.api, "get_foreground", return_value=30) as foreground,
            patch.object(embedding.api, "get_focus", return_value=40),
            patch.object(embedding.api, "is_child", return_value=False) as is_child,
            patch.object(embedding, "same_window", return_value=True) as same_window,
            patch.object(embedding.api, "set_focus") as focus,
        ):
            attachment.focus()
            focus.assert_called_once_with(10)
            focus.reset_mock()
            blocked_cases = (
                ("detached", parent, None),
                ("hidden", visible, False),
                ("background", foreground, 31),
                ("already focused", is_child, True),
                ("stale handle", same_window, False),
            )
            for reason, check, blocked in blocked_cases:
                with self.subTest(reason=reason):
                    original = check.return_value
                    check.return_value = blocked
                    attachment.focus()
                    focus.assert_not_called()
                    check.return_value = original
