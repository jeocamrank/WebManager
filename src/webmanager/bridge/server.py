import uuid
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtNetwork import QLocalServer

from .protocol import BrowserTab, FrameBuffer, PIPE_NAME, ProtocolError, encode, http_url, profile_id


@dataclass
class Connection:
    socket: object
    frames: FrameBuffer = field(default_factory=FrameBuffer)
    session: str = field(default_factory=lambda: uuid.uuid4().hex)
    profile: str = ""
    browser: str = ""
    tabs: dict[int, BrowserTab] = field(default_factory=dict)


class BrowserBridge(QObject):
    changed = Signal()
    add_requested = Signal(str, int, object, object)
    operation_failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.accept)
        self.peers = {}
        self.sessions: dict[str, Connection] = {}

    def start(self):
        return self.server.listen(PIPE_NAME)

    def stop(self):
        self.server.close()
        for socket in list(self.peers):
            socket.abort()

    @Slot()
    def accept(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            peer = Connection(socket)
            self.peers[socket] = peer
            socket.readyRead.connect(self.read_pending)
            socket.disconnected.connect(self.peer_disconnected)
            self.receive(peer)

    @Slot()
    def peer_disconnected(self):
        socket = self.sender()
        peer = self.peers.pop(socket, None)
        if peer and self.sessions.pop(peer.session, None):
            self.changed.emit()
        socket.deleteLater()

    @Slot()
    def read_pending(self):
        peer = self.peers.get(self.sender())
        if peer:
            self.receive(peer)

    def receive(self, peer):
        try:
            for message in peer.frames.feed(bytes(peer.socket.readAll())):
                self.handle(peer, message)
        except ProtocolError:
            peer.socket.abort()

    def handle(self, peer, message):
        kind = message.get("type")
        if kind == "hello" and not peer.profile:
            profile = profile_id(message.get("profile"))
            browser = message.get("browser")
            if message.get("version") != 1 or browser not in ("chrome", "coccoc"):
                raise ProtocolError("Unsupported extension")
            old = next((session for session in self.sessions.values() if session.profile == profile), None)
            if old:
                old.socket.abort()
            peer.profile = profile
            peer.browser = browser
            self.sessions[peer.session] = peer
            self.changed.emit()
            self.send(peer, {"type": "snapshot_request"})
        elif kind == "snapshot" and peer.profile:
            rows = message.get("tabs")
            if not isinstance(rows, list) or len(rows) > 4000:
                raise ProtocolError("Invalid tab list")
            tabs = [BrowserTab.parse(row) for row in rows]
            peer.tabs = {tab.tab_id: tab for tab in tabs}
            self.changed.emit()
        elif kind == "opened" and peer.profile:
            tab = BrowserTab.parse(message.get("tab"))
            peer.tabs[tab.tab_id] = tab
            self.changed.emit()
            self.add_requested.emit(peer.session, tab.tab_id, 0, None)
        elif kind == "add" and not peer.profile:
            profile = profile_id(message.get("profile"))
            tab = BrowserTab.parse(message.get("tab"))
            hwnd = message.get("hwnd")
            if type(hwnd) is not int or not 0 <= hwnd < 2**64:
                raise ProtocolError("Invalid window handle")
            session = next((session for session in self.sessions.values() if session.profile == profile), None)
            if not session:
                self.finish_add(peer, False, "Hồ sơ chưa kết nối. Vui lòng thử lại.")
                return
            current = session.tabs.get(tab.tab_id)
            if current and current.window_id != tab.window_id:
                self.finish_add(peer, False, "Tab vừa chuyển cửa sổ. Hãy thử lại từ cửa sổ mới.")
                return
            if current is None:
                session.tabs[tab.tab_id] = tab
                self.changed.emit()
            self.add_requested.emit(session.session, tab.tab_id, hwnd, peer)
        elif kind == "result" and peer.profile and message.get("ok") is False:
            error = message.get("error")
            self.operation_failed.emit(error[:300] if isinstance(error, str) else "Trình duyệt từ chối thao tác.")
        else:
            raise ProtocolError("Unexpected message")

    def send(self, peer, message):
        return peer.socket.write(encode(message)) >= 0

    def finish_add(self, requester, accepted, error="Chưa thêm được tab. Hãy kiểm tra cửa sổ nguồn."):
        if requester is not None and self.peers.get(requester.socket) is requester:
            message = {"type": "result", "ok": accepted}
            if not accepted:
                message["error"] = error
            self.send(requester, message)

    def activate(self, session, tab_id, focus, window_id=None):
        peer = self.sessions.get(session)
        tab = peer.tabs.get(tab_id) if peer else None
        if tab is None or (window_id is not None and window_id != tab.window_id):
            return False
        return self.send(peer, {"type": "activate", "tabId": tab.tab_id, "windowId": tab.window_id, "focus": focus})

    def open(self, session, url=None):
        peer = self.sessions.get(session)
        if not peer:
            return False
        message = {"type": "open"}
        if url is not None:
            message["url"] = http_url(url)
        return self.send(peer, message)
