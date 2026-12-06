import json
import re
import struct
from dataclasses import dataclass
from urllib.parse import urlsplit


PIPE_NAME = "WebManager.NativeMessaging.v1"
HOST_NAME = "com.webmanager.bridge"
EXTENSION_ID = "ebjoodjinplifnbmkhgipepldobhemao"
EXTENSION_ORIGIN = f"chrome-extension://{EXTENSION_ID}/"
MAX_MESSAGE = 1024 * 1024
HEADER = struct.Struct("<I")


class ProtocolError(ValueError):
    pass


def encode(message):
    payload = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if not 0 < len(payload) <= MAX_MESSAGE:
        raise ProtocolError("Invalid message length")
    return HEADER.pack(len(payload)) + payload


def decode(payload):
    try:
        message = json.loads(payload.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError) as error:
        raise ProtocolError("Invalid JSON message") from error
    if not isinstance(message, dict):
        raise ProtocolError("Expected an object")
    return message


def message_length(header):
    size = HEADER.unpack(header)[0]
    if not 0 < size <= MAX_MESSAGE:
        raise ProtocolError("Invalid message length")
    return size


class FrameBuffer:
    def __init__(self):
        self.buffer = bytearray()

    def feed(self, chunk):
        self.buffer.extend(chunk)
        while len(self.buffer) >= HEADER.size:
            size = message_length(self.buffer[:HEADER.size])
            end = HEADER.size + size
            if len(self.buffer) < end:
                return
            payload = self.buffer[HEADER.size:end]
            del self.buffer[:end]
            yield decode(payload)


def read_frame(stream):
    header = read_exact(stream, HEADER.size)
    if not header:
        return None
    if len(header) != HEADER.size:
        raise ProtocolError("Truncated message header")
    size = message_length(header)
    payload = read_exact(stream, size)
    if len(payload) != size:
        raise ProtocolError("Truncated message body")
    return decode(payload)


def read_exact(stream, size):
    data = bytearray()
    while len(data) < size:
        chunk = stream.read(size - len(data))
        if not chunk:
            break
        data.extend(chunk)
    return data


def identifier(value):
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise ProtocolError("Invalid browser identifier")
    return value


def profile_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9-]{36}", value):
        raise ProtocolError("Invalid profile identifier")
    return value


def http_url(value):
    if not isinstance(value, str) or len(value) > 8192 or any(ord(char) < 32 for char in value):
        raise ProtocolError("Invalid link")
    try:
        url = urlsplit(value)
        if url.scheme not in {"http", "https"} or not url.hostname:
            raise ProtocolError("Only HTTP and HTTPS links are supported")
    except ValueError as error:
        raise ProtocolError("Invalid HTTP or HTTPS link") from error
    return value


@dataclass(frozen=True)
class BrowserTab:
    tab_id: int
    window_id: int
    title: str
    audible: bool
    host: str = ""

    @classmethod
    def parse(cls, message):
        if not isinstance(message, dict):
            raise ProtocolError("Invalid tab")
        title = message.get("title", "")
        audible = message.get("audible", False)
        host = message.get("host", "")
        if not isinstance(title, str) or len(title) > 512 or type(audible) is not bool:
            raise ProtocolError("Invalid tab metadata")
        if not isinstance(host, str) or len(host) > 255 or any(
            not char.isprintable() or char.isspace() or char in "\\/?#@" for char in host
        ):
            raise ProtocolError("Invalid tab host")
        return cls(identifier(message.get("tabId")), identifier(message.get("windowId")), title, audible, host)
