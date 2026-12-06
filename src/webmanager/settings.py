from PySide6.QtCore import QSettings


class Settings:
    def __init__(self):
        self.data = QSettings("WebManager", "Desktop")

    def restore_window(self, window):
        geometry = self.data.value("window/geometry")
        if geometry:
            window.restoreGeometry(geometry)

    def save_window(self, window):
        self.data.setValue("window/geometry", window.saveGeometry())

    def profile_label(self, profile, default=""):
        return self.data.value(f"profiles/{profile}", default, type=str)

    def set_profile_label(self, profile, label):
        key = f"profiles/{profile}"
        if label:
            self.data.setValue(key, label)
        else:
            self.data.remove(key)
