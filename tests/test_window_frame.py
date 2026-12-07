import ctypes as ct
import sys
import unittest
from unittest.mock import Mock, patch

if sys.platform == "win32":
    from webmanager.windows import frame


@unittest.skipUnless(sys.platform == "win32", "Win32 window frame")
class WindowFrameTests(unittest.TestCase):
    def test_custom_window_enables_native_minimize_animation_styles(self):
        initial = frame.WS_THICKFRAME
        with (
            patch.object(frame.api, "get_style", return_value=initial) as get_style,
            patch.object(frame.api, "set_style", return_value=initial) as set_style,
            patch.object(frame.api, "set_position", return_value=True) as position,
        ):
            frame.enable_native_frame(1)
            set_style.assert_called_once_with(1, frame.GWL_STYLE, initial | frame.WS_CAPTION)
            flags = frame.SWP_FRAMECHANGED | frame.SWP_NOACTIVATE | frame.SWP_NOZORDER | frame.SWP_NOMOVE | frame.SWP_NOSIZE
            position.assert_called_once_with(1, None, 0, 0, 0, 0, flags)

            get_style.return_value |= frame.WS_CAPTION
            frame.enable_native_frame(1)
            self.assertEqual(set_style.call_count, 1)
            self.assertEqual(position.call_count, 1)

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

    def test_minimize_preparation_leaves_the_system_in_charge_of_the_transition(self):
        preparing_click = Mock()
        preparing_minimize = Mock()
        message = frame.wt.MSG(message=frame.WM_MOUSEACTIVATE, lParam=frame.WM_LBUTTONDOWN << 16)
        address = ct.addressof(message)
        self.assertIsNone(frame.native_frame_result(address, False, on_mouse_activate=preparing_click))
        preparing_click.assert_called_once()

        message.message = frame.WM_SYSCOMMAND
        message.wParam = frame.SC_MINIMIZE | 2
        self.assertIsNone(frame.native_frame_result(address, False, on_minimize=preparing_minimize))
        preparing_minimize.assert_called_once()

    def test_maximized_client_fits_the_left_monitors_work_area(self):
        def monitor_info(_monitor, output):
            output._obj.work = frame.wt.RECT(-1920, 0, 0, 1030)
            return True

        proposed = frame.wt.RECT(-1929, -9, 9, 1039)
        message = frame.wt.MSG(
            hWnd=1, message=frame.WM_NCCALCSIZE, wParam=1, lParam=ct.addressof(proposed)
        )
        with (
            patch.object(frame.api, "is_maximized", return_value=True),
            patch.object(frame.api, "monitor_from_rect", return_value=10),
            patch.object(frame.api, "get_monitor_info", side_effect=monitor_info),
        ):
            self.assertEqual(frame.native_frame_result(ct.addressof(message), False), 0)
        self.assertEqual((proposed.left, proposed.top, proposed.right, proposed.bottom), (-1920, 0, 0, 1030))
