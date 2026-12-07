import subprocess
import sys
import unittest
from textwrap import dedent
from unittest.mock import Mock, patch

if sys.platform == "win32":
    from webmanager.windows import docking


@unittest.skipUnless(sys.platform == "win32", "Win32 browser docking")
class WindowDockingTests(unittest.TestCase):
    def setUp(self):
        window = docking.BrowserWindow(10, 11, 12, "chrome", "Browser")
        placement = docking.api.WindowPlacement()
        placement.showCmd = docking.SW_SHOWMAXIMIZED
        self.dock = docking.DockedWindow(window, 20, 30, placement)

    def test_sync_keeps_unrelated_foreground_window_in_front(self):
        with (
            patch.object(docking.api, "get_foreground", return_value=40),
            patch.object(docking.api, "get_ancestor", return_value=40),
            patch.object(docking.api, "set_position") as position,
            patch.object(docking.api, "show") as show,
        ):
            self.dock.sync(reveal=True)
            position.assert_not_called()
            show.assert_not_called()

    def test_blank_header_click_recovers_if_windows_has_already_raised_the_host(self):
        from webmanager.ui import main_window

        window = Mock(docked=self.dock, native_size_move=False)
        window.isMinimized.return_value = False
        window.add_menu.isVisible.return_value = False
        window.add_button.rect().contains.return_value = False
        window.header.rect().contains.return_value = True
        window.header.childAt.return_value = None
        window.stack.rect().contains.return_value = False
        window.finish_edge_click.side_effect = lambda dock: main_window.MainWindow.finish_edge_click(window, dock)

        with (
            patch.object(main_window, "QCursor"),
            patch.object(main_window, "QTimer") as timer,
            patch.object(main_window, "get_foreground", side_effect=(self.dock.host, 40)),
        ):
            self.assertEqual(main_window.MainWindow.prepare_header_click(window), main_window.MA_NOACTIVATE)
            after_click = timer.singleShot.call_args.args[2]
            after_click()
            after_click()
            window.resume_dock.assert_called_once()

    def test_maximizing_and_restoring_webmanager_reveal_the_docked_browser(self):
        # The bridge tests already initialize a non-GUI QCoreApplication.
        script = dedent("""
            from unittest.mock import Mock
            from PySide6.QtCore import Qt
            from PySide6.QtWidgets import QApplication
            from webmanager.ui.main_window import MainWindow
            from webmanager.windows.docking import DockedWindow, BrowserWindow, api

            app = QApplication([])
            window = MainWindow(Mock(), connect_browsers=False, dock_windows=True)
            dock = DockedWindow(BrowserWindow(10, 11, 12, "chrome", ""), 20, 30, api.WindowPlacement())
            window.docked = dock
            try:
                for state in (Qt.WindowState.WindowMaximized, Qt.WindowState.WindowNoState):
                    dock.reveal_pending = dock.focus_pending = False
                    dock.resume_until = None
                    window.setWindowState(state)
                    app.processEvents()
                    assert dock.reveal_pending and dock.focus_pending and dock.resume_pending, state
                dock.reveal_pending = dock.focus_pending = False
                dock.resume_until = None
                window.on_enter_size_move()
                assert window.native_size_move
                window.on_exit_size_move()
                assert not window.native_size_move
                assert dock.reveal_pending and dock.focus_pending and dock.resume_pending
            finally:
                window.docked = None
                window.close()
        """)
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_restoring_the_workspace_requests_browser_restore_while_foreground_is_elsewhere(self):
        with (
            patch.object(docking.api, "get_foreground", return_value=40),
            patch.object(docking.api, "get_ancestor", return_value=40),
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking, "is_topmost", return_value=False),
            patch.object(docking, "is_fullscreen", return_value=False),
            patch.object(docking.api, "is_visible", return_value=True),
            patch.object(docking.api, "is_minimized", side_effect=lambda hwnd: hwnd == 10),
            patch.object(docking.api, "get_window_rect", return_value=True),
            patch.object(docking.api, "show_async", return_value=True) as show,
            patch.object(docking.api, "foreground") as activate,
        ):
            self.dock.request_reveal()
            self.assertFalse(self.dock.sync())
            show.assert_called_once_with(10, docking.SW_SHOWNOACTIVATE)
            activate.assert_not_called()
            self.assertTrue(self.dock.resume_pending)

    def test_sync_retries_pending_reveal_after_focus_and_restore_delays(self):
        def get_client_rect(_hwnd, output):
            output._obj.right, output._obj.bottom = 600, 400
            return True

        with (
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking, "is_topmost", return_value=False),
            patch.object(docking, "is_fullscreen", return_value=False),
            patch.object(docking.api, "get_foreground", side_effect=(40, 50, 20)),
            patch.object(docking.api, "get_ancestor", side_effect=(40, 20, 10)) as ancestor,
            patch.object(docking.api, "window_from_point", return_value=10),
            patch.object(docking.api, "is_visible", return_value=True),
            patch.object(docking.api, "is_minimized", return_value=False),
            patch.object(docking.api, "is_maximized", side_effect=(True, True, True, False)),
            patch.object(docking.api, "get_window_rect", return_value=True),
            patch.object(docking.api, "client_to_screen", return_value=True),
            patch.object(docking.api, "get_client_rect", side_effect=get_client_rect),
            patch.object(docking.api, "get_window", return_value=10),
            patch.object(docking.api, "get_dwm_window_attribute", return_value=-1),
            patch.object(docking.api, "set_position", return_value=True) as position,
            patch.object(docking.api, "show") as show,
        ):
            self.assertFalse(self.dock.sync(reveal=True))
            show.assert_not_called()
            self.assertFalse(self.dock.sync())
            show.assert_called_once_with(10, docking.SW_SHOWNOACTIVATE)
            position.assert_not_called()
            self.assertTrue(self.dock.sync())
            self.assertEqual(show.call_count, 2)
            ancestor.assert_any_call(50, docking.GA_ROOTOWNER)
            position.assert_called_once()
            self.assertFalse(self.dock.reveal_pending)

    def test_sync_does_not_resize_fullscreen_browser_on_the_left_monitor(self):
        def get_window_rect(_hwnd, output):
            output._obj.left, output._obj.bottom = -1920, 1080
            return True

        def get_monitor_info(_monitor, output):
            output._obj.monitor.left, output._obj.monitor.bottom = -1920, 1080
            return True

        with (
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking.api, "get_foreground", return_value=10),
            patch.object(docking.api, "get_style", return_value=0),
            patch.object(docking.api, "is_visible", return_value=True),
            patch.object(docking.api, "is_minimized", return_value=False),
            patch.object(docking.api, "is_maximized", return_value=True),
            patch.object(docking.api, "get_window_rect", side_effect=get_window_rect),
            patch.object(docking.api, "monitor_from_window", return_value=40),
            patch.object(docking.api, "get_monitor_info", side_effect=get_monitor_info),
            patch.object(docking.api, "set_position") as position,
            patch.object(docking.api, "show") as show,
        ):
            self.dock.sync(reveal=True)
            position.assert_not_called()
            show.assert_not_called()

    def test_sync_restores_a_docked_browser_that_remaximizes_without_a_new_selection(self):
        def get_client_rect(_hwnd, output):
            output._obj.right, output._obj.bottom = 600, 400
            return True

        with (
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking, "is_topmost", return_value=False),
            patch.object(docking, "is_fullscreen", return_value=False),
            patch.object(docking.api, "get_foreground", return_value=10),
            patch.object(docking.api, "is_visible", return_value=True),
            patch.object(docking.api, "is_minimized", return_value=False),
            patch.object(docking.api, "is_maximized", side_effect=(True, False)),
            patch.object(docking.api, "get_window_rect", return_value=True),
            patch.object(docking.api, "get_window", return_value=20),
            patch.object(docking.api, "client_to_screen", return_value=True),
            patch.object(docking.api, "get_client_rect", side_effect=get_client_rect),
            patch.object(docking.api, "get_dwm_window_attribute", return_value=-1),
            patch.object(docking.api, "set_position", return_value=True) as position,
            patch.object(docking.api, "show") as show,
        ):
            self.assertTrue(self.dock.sync())
            show.assert_called_once_with(10, docking.SW_SHOWNOACTIVATE)
            position.assert_called_once()

    def test_sync_fills_the_pane_with_the_visible_browser_frame(self):
        browser_rect = [100, 150, 800, 690]

        def rect(output, left, top, right, bottom):
            output._obj.left, output._obj.top = left, top
            output._obj.right, output._obj.bottom = right, bottom
            return True

        def get_window_rect(hwnd, output):
            if hwnd == self.dock.host:
                return rect(output, 300, 200, 900, 700)
            return rect(output, *browser_rect)

        def get_visible_rect(_hwnd, _attribute, output, _size):
            left, top, right, bottom = browser_rect
            rect(output, left + 8, top, right - 8, bottom - 8)
            return 0

        def map_pane(_hwnd, output):
            output._obj.x, output._obj.y = 301, 250
            return True

        with (
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking, "is_topmost", return_value=False),
            patch.object(docking.api, "get_foreground", return_value=10),
            patch.object(docking.api, "get_window", return_value=20) as neighbor,
            patch.object(docking.api, "get_style", return_value=docking.WS_THICKFRAME),
            patch.object(docking.api, "is_visible", return_value=True) as visible,
            patch.object(docking.api, "is_minimized", return_value=False),
            patch.object(docking.api, "is_maximized", return_value=False),
            patch.object(docking.api, "get_window_rect", side_effect=get_window_rect),
            patch.object(docking.api, "get_dwm_window_attribute", side_effect=get_visible_rect),
            patch.object(docking.api, "client_to_screen", side_effect=map_pane),
            patch.object(docking.api, "get_client_rect", side_effect=lambda _hwnd, output: rect(output, 0, 0, 598, 449)),
            patch.object(docking.api, "set_position", return_value=True) as position,
        ):
            self.assertTrue(self.dock.sync())
            position.assert_called_once_with(10, None, 292, 250, 616, 458, docking.SWP_NOACTIVATE | docking.SWP_NOZORDER)

            position.reset_mock()
            browser_rect[:] = [100, 150, 716, 608]
            self.assertTrue(self.dock.sync())
            move_only = docking.SWP_NOACTIVATE | docking.SWP_NOZORDER | docking.SWP_NOSIZE
            position.assert_called_once_with(10, None, 292, 250, 616, 458, move_only)

            position.reset_mock()
            neighbor.side_effect = lambda hwnd, _direction: {20: 40, 40: None}[hwnd]
            visible.side_effect = lambda hwnd: hwnd != 40
            with (
                patch.object(docking.api, "get_foreground", return_value=20),
                patch.object(docking.api, "window_from_point", return_value=30),
                patch.object(docking.api, "get_ancestor", return_value=20),
                patch.object(docking.api, "foreground") as focus,
            ):
                self.assertFalse(self.dock.sync(reveal=True))
                self.assertIsNone(position.call_args.args[1])
                focus.assert_not_called()
                self.dock.focus_pending = True
                self.assertFalse(self.dock.sync())
                focus.assert_called_once_with(10)
                self.assertTrue(self.dock.reveal_pending)

            position.reset_mock()
            self.dock.outgoing_window = docking.BrowserWindow(60, 61, 62, "coccoc", "Previous")
            with (
                patch.object(docking.api, "get_foreground", return_value=60),
                patch.object(docking.api, "window_from_point", return_value=10),
                patch.object(docking.api, "get_ancestor", side_effect=(60, 10)),
            ):
                self.assertTrue(self.dock.sync())
                position.assert_called_once()
                self.assertFalse(self.dock.reveal_pending)
                self.assertIsNone(self.dock.outgoing_window)

    def test_tab_switch_changes_only_z_order_and_removal_restores_original_placement(self):
        with (
            patch.object(docking, "same_window", return_value=True),
            patch.object(docking, "top_level", return_value=True),
            patch.object(docking, "is_topmost", return_value=False),
            patch.object(docking.api, "set_placement", return_value=True) as restore_placement,
            patch.object(docking.api, "show") as show,
            patch.object(docking.api, "set_position", return_value=True) as position,
        ):
            self.dock.park()
            flags = docking.SWP_NOSIZE | docking.SWP_NOMOVE | docking.SWP_NOACTIVATE | docking.SWP_NOOWNERZORDER
            position.assert_called_once_with(10, 20, 0, 0, 0, 0, flags)
            restore_placement.assert_not_called()
            show.assert_not_called()

            self.dock.restore()
            self.assertEqual(restore_placement.call_args.args[0], 10)
            self.assertEqual(restore_placement.call_args.args[1]._obj.showCmd, docking.SW_SHOWMAXIMIZED)

    def test_resize_grip_is_raised_once_without_raising_the_browser_or_host(self):
        grip = 40
        with (
            patch.object(docking.api, "get_window", return_value=self.dock.host) as owner,
            patch.object(docking, "is_topmost", side_effect=(False, True)),
            patch.object(docking.api, "set_position", return_value=True) as position,
        ):
            self.dock.place_resize_grip(grip)
            self.dock.place_resize_grip(grip)
            owner.assert_called_with(grip, docking.GW_OWNER)
            flags = docking.SWP_NOMOVE | docking.SWP_NOSIZE | docking.SWP_NOACTIVATE | docking.SWP_NOOWNERZORDER
            position.assert_called_once_with(grip, docking.HWND_TOPMOST, 0, 0, 0, 0, flags)

    def test_grip_starts_the_hosts_native_resize_at_the_cursor_on_a_left_monitor(self):
        import ctypes as ct
        from ctypes import wintypes as wt

        from webmanager.windows import frame

        def map_grip(hwnd, output):
            self.assertEqual((hwnd, output._obj.x, output._obj.y), (40, 1354, 435))
            output._obj.x, output._obj.y = -422, 500
            return True

        def host_bounds(_hwnd, output):
            bounds = output._obj
            bounds.left, bounds.top, bounds.right, bounds.bottom = -1776, 65, -420, 990
            return True

        with (
            patch.object(frame.api, "client_to_screen", side_effect=map_grip),
            patch.object(frame.api, "get_window_rect", side_effect=host_bounds),
            patch.object(frame, "get_window_dpi", return_value=120),
            patch.object(frame.api, "get_foreground", return_value=10),
            patch.object(frame.api, "foreground") as activate,
            patch.object(frame, "release_capture") as release,
            patch.object(frame, "post_message", return_value=True) as post,
        ):
            message = wt.MSG(hWnd=40, message=frame.WM_LBUTTONDOWN, lParam=1354 | (435 << 16))
            self.assertTrue(frame.start_native_resize(20, ct.addressof(message)))
            activate.assert_called_once_with(20)
            release.assert_called_once()
            post.assert_called_once_with(20, frame.WM_NCLBUTTONDOWN, 11, (-422 & 0xFFFF) | (500 << 16))
