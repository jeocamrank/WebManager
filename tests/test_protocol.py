import base64
import hashlib
import io
import json
from pathlib import Path
import unittest

from webmanager.bridge.protocol import (
    BrowserTab, EXTENSION_ID, FrameBuffer, HEADER, MAX_MESSAGE, ProtocolError, encode, http_url, read_frame,
)


class ShortReads(io.BytesIO):
    def read(self, size):
        return super().read(min(size, 2))


class ProtocolTests(unittest.TestCase):
    def test_split_frames_and_multiple_messages(self):
        messages = [{"type": "snapshot", "title": "Nhạc Việt"}, {"type": "result", "ok": True}]
        encoded = b"".join(map(encode, messages))
        frames = FrameBuffer()
        self.assertEqual(list(frames.feed(encoded[:5])), [])
        self.assertEqual(list(frames.feed(encoded[5:])), messages)
        stream = ShortReads(encoded)
        self.assertEqual([read_frame(stream), read_frame(stream), read_frame(stream)], messages + [None])

    def test_invalid_size_and_truncated_content(self):
        with self.assertRaises(ProtocolError):
            list(FrameBuffer().feed(HEADER.pack(MAX_MESSAGE + 1)))
        with self.assertRaises(ProtocolError):
            read_frame(io.BytesIO(HEADER.pack(15) + b"{}"))

    def test_invalid_tab_data(self):
        with self.assertRaises(ProtocolError):
            BrowserTab.parse({"tabId": True, "windowId": 2, "title": "Tab"})
        with self.assertRaises(ProtocolError):
            BrowserTab.parse({"tabId": 1})

    def test_tab_host_is_optional_and_excludes_url_details(self):
        tab = {"tabId": 1, "windowId": 2}
        self.assertEqual(BrowserTab.parse(tab).host, "")
        self.assertEqual(BrowserTab.parse({**tab, "host": "mail.example.org"}).host, "mail.example.org")
        for host in ("https://example.org", "example.org/path", "example.org?key", "example.org\n",
                     "example.org\x00", "example.org\\path", 42):
            with self.subTest(host=host), self.assertRaises(ProtocolError):
                BrowserTab.parse({**tab, "host": host})

    def test_only_valid_web_links(self):
        for url in ("file:///c:/test.html", "javascript:void(0)", "https://", "https://[", "https://a\n.test"):
            with self.subTest(url=url), self.assertRaises(ProtocolError):
                http_url(url)
        self.assertEqual(http_url("https://example.org/?t=nhạc"), "https://example.org/?t=nhạc")

    def test_extension_public_key_matches_host_origin(self):
        manifest = Path(__file__).resolve().parents[1] / "extension" / "manifest.json"
        key = base64.b64decode(json.loads(manifest.read_text(encoding="utf-8"))["key"])
        digits = hashlib.sha256(key).hexdigest()[:32]
        self.assertEqual("".join(chr(ord("a") + int(digit, 16)) for digit in digits), EXTENSION_ID)
