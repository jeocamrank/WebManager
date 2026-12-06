from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .windows.discovery import BrowserWindow


@dataclass(frozen=True)
class Entry:
    key: tuple
    window: "BrowserWindow"
    title: str
    profile: str = ""
    audible: bool = False
    host: str = ""


class Workspace:
    def __init__(self):
        self.entries: list[Entry] = []

    def index(self, key):
        return next((index for index, entry in enumerate(self.entries) if entry.key == key), None)

    def add(self, entry, index=None):
        existing = self.index(entry.key)
        if existing is not None:
            return existing
        if index is None:
            index = len(self.entries)
        self.entries.insert(index, entry)
        return index

    def move(self, before, after):
        self.entries.insert(after, self.entries.pop(before))

    def remove(self, index):
        return self.entries.pop(index)
