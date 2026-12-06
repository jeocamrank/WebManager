import os
import time
import unittest
from uuid import uuid4

from PySide6.QtCore import QCoreApplication
from PySide6.QtNetwork import QLocalSocket
from PySide6.QtTest import QTest

from webmanager.bridge.protocol import FrameBuffer, encode
from webmanager.bridge.server import BrowserBridge


@unittest.skipUnless(os.name == "nt", "Windows named pipe integration")
class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.app = QCoreApplication.instance() or QCoreApplication([])
        self.bridge = BrowserBridge()
        self.pipe = f"WebManager.Tests.{uuid4().hex}"
        self.assertTrue(self.bridge.server.listen(self.pipe))
        self.addCleanup(self.bridge.stop)

    def connect(self, profile):
        socket = QLocalSocket()
        socket.connectToServer(self.pipe)
        self.assertTrue(socket.waitForConnected(500))
        socket.write(encode({"type": "hello", "version": 1, "profile": profile, "browser": "chrome"}))
        socket.write(encode({"type": "snapshot", "tabs": [{"tabId": 7, "windowId": 3, "title": "Gmail"}]}))
        return socket

    def wait_until(self, condition):
        deadline = time.monotonic() + 2
        while not condition() and time.monotonic() < deadline:
            QTest.qWait(15)
        self.assertTrue(condition())

    def test_reconnect_invalidates_previous_session_without_touching_other_profile(self):
        profile = str(uuid4())
        first = self.connect(profile)
        other = self.connect(str(uuid4()))
        self.wait_until(lambda: len(self.bridge.sessions) == 2 and all(peer.tabs for peer in self.bridge.sessions.values()))
        old_session = next(key for key, peer in self.bridge.sessions.items() if peer.profile == profile)
        self.assertTrue(self.bridge.activate(old_session, 7, False))

        replacement = self.connect(profile)
        self.wait_until(lambda: old_session not in self.bridge.sessions and len(self.bridge.sessions) == 2)
        self.assertFalse(self.bridge.activate(old_session, 7, False))
        self.assertEqual({peer.tabs[7].title for peer in self.bridge.sessions.values() if peer.tabs}, {"Gmail"})
        for socket in (first, other, replacement):
            socket.abort()

    def test_activate_only_targets_the_current_window(self):
        socket = self.connect(str(uuid4()))
        self.wait_until(lambda: any(peer.tabs for peer in self.bridge.sessions.values()))
        session = next(iter(self.bridge.sessions))
        self.assertFalse(self.bridge.activate(session, 7, False, window_id=5))
        self.assertTrue(self.bridge.activate(session, 7, False, window_id=3))
        frames = FrameBuffer()
        messages = []

        def received_activation():
            messages.extend(frames.feed(bytes(socket.readAll())))
            return any(message["type"] == "activate" for message in messages)

        self.wait_until(received_activation)
        self.assertEqual(messages[-1], {"type": "activate", "tabId": 7, "windowId": 3, "focus": False})
        socket.abort()

    def test_popup_waits_for_desktop_confirmation(self):
        profile = str(uuid4())
        browser = self.connect(profile)
        self.wait_until(lambda: any(peer.tabs for peer in self.bridge.sessions.values()))
        requests = []
        self.bridge.add_requested.connect(lambda *request: requests.append(request))
        popup = QLocalSocket()
        popup.connectToServer(self.pipe)
        self.assertTrue(popup.waitForConnected(500))
        tab = {"tabId": 7, "windowId": 3, "title": "Gmail"}
        popup.write(encode({"type": "add", "profile": profile, "tab": tab, "hwnd": 99}))
        self.wait_until(lambda: bool(requests))
        self.assertEqual(popup.bytesAvailable(), 0)
        session, tab_id, hwnd, requester = requests[0]
        self.assertEqual((session, tab_id, hwnd), (next(iter(self.bridge.sessions)), 7, 99))
        self.bridge.finish_add(requester, False, "Cancelled")
        self.wait_until(lambda: popup.bytesAvailable() > 0)
        self.assertEqual(list(FrameBuffer().feed(bytes(popup.readAll()))), [{"type": "result", "ok": False, "error": "Cancelled"}])

        popup.write(encode({"type": "add", "profile": profile, "tab": {**tab, "windowId": 5}, "hwnd": 99}))
        self.wait_until(lambda: popup.bytesAvailable() > 0)
        self.assertFalse(list(FrameBuffer().feed(bytes(popup.readAll())))[0]["ok"])
        self.assertEqual(len(requests), 1)
        popup.abort()
        browser.abort()
