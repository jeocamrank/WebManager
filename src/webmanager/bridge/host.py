import os
import sys
import threading

from PySide6.QtCore import QCoreApplication, QObject, Signal
from PySide6.QtNetwork import QLocalSocket

from ..windows.discovery import calling_browser, inspect_window
from .protocol import EXTENSION_ORIGIN, PIPE_NAME, FrameBuffer, ProtocolError, encode, read_frame


class InputReader(QObject):
    message = Signal(object)
    closed = Signal()

    def run(self):
        try:
            with os.fdopen(os.dup(sys.stdin.fileno()), "rb", buffering=0) as stdin:
                while (message := read_frame(stdin)) is not None:
                    self.message.emit(message)
        except (ProtocolError, OSError) as error:
            print(f"WebManager: {error}", file=sys.stderr)
        finally:
            self.closed.emit()


def main():
    args = sys.argv[1:]
    if EXTENSION_ORIGIN not in args:
        print("WebManager: unrecognized extension origin", file=sys.stderr)
        return 1
    hwnd = 0
    for arg in args:
        if arg.startswith("--parent-window="):
            try:
                hwnd = int(arg.split("=", 1)[1])
            except ValueError:
                return 1
    app = QCoreApplication([sys.argv[0]])
    socket = QLocalSocket()
    socket.connectToServer(PIPE_NAME)
    if not socket.waitForConnected(1800):
        print("WebManager: open the desktop app first", file=sys.stderr)
        return 1

    frames = FrameBuffer()
    parent_window = inspect_window(hwnd) if hwnd else None
    browser = parent_window.browser if parent_window else calling_browser()

    def send(message):
        try:
            if message.get("type") == "add":
                message["hwnd"] = hwnd
            elif message.get("type") == "hello" and browser:
                message["browser"] = browser
            socket.write(encode(message))
        except ProtocolError:
            app.exit(1)

    def receive():
        try:
            for message in frames.feed(bytes(socket.readAll())):
                sys.stdout.buffer.write(encode(message))
                sys.stdout.buffer.flush()
        except (ProtocolError, OSError):
            app.exit(1)

    reader = InputReader()
    reader.message.connect(send)
    reader.closed.connect(app.quit)
    socket.readyRead.connect(receive)
    socket.disconnected.connect(app.quit)
    threading.Thread(target=reader.run, daemon=True).start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
