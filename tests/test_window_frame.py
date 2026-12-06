import ctypes as ct
import sys
import unittest
from unittest.mock import patch

if sys.platform == "win32":
    from webmanager.windows import frame


@unittest.skipUnless(sys.platform == "win32", "Win32 window frame")
class WindowFrameTests(unittest.TestCase):
    def test_resize_zone_scales_on_a_monitor_left_of_primary(self):
        def window_rect(_hwnd, output):
            output._obj.left = -800
            output._obj.top = -100
            output._obj.right = -200
            output._obj.bottom = 500
            return True

        def hit(x, y):
            return frame.resize_hit(1, (x & 0xFFFF) | ((y & 0xFFFF) << 16))

        with patch.object(frame.api, "get_window_rect", side_effect=window_rect), patch.object(frame, "get_window_dpi", return_value=144):
            self.assertEqual(hit(-794, -94), 13)
            self.assertEqual(hit(-201, 499), 17)
            self.assertIsNone(hit(-792, -92))
            self.assertIsNone(hit(-801, -95))

    def test_custom_frame_keeps_client_area_when_maximized(self):
        message = frame.wt.MSG()
        message.message = frame.WM_NCCALCSIZE
        message.wParam = 1
        self.assertEqual(frame.native_frame_result(ct.addressof(message), resizable=False), 0)

        message.message = frame.WM_NCHITTEST
        self.assertIsNone(frame.native_frame_result(ct.addressof(message), resizable=False))
