import argparse
import logging
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description="WebManager")
    display = parser.add_mutually_exclusive_group()
    display.add_argument("--dock", dest="display", action="store_const", const="dock",
                         help="Align browser windows below the tab bar (default)")
    display.add_argument("--separate", dest="display", action="store_const", const="separate",
                         help="Bring browser windows to the foreground separately")
    display.add_argument("--embed", dest="display", action="store_const", const="embed",
                         help="Embed browser windows as child windows (experimental)")
    parser.set_defaults(display="dock")
    options = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(1, "WebManager cần Windows.\n")

    from PySide6.QtCore import QLockFile, QStandardPaths
    from PySide6.QtWidgets import QApplication, QMessageBox

    from .settings import Settings
    from .ui.main_window import MainWindow

    logging.basicConfig(level=logging.INFO)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("WebManager")
    directory = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    directory.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(directory / "desktop.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, "WebManager", "Không mở được phiên mới. Hãy kiểm tra WebManager có đang chạy không.")
        return 1
    window = MainWindow(Settings(), embed_windows=options.display == "embed", dock_windows=options.display == "dock")
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
