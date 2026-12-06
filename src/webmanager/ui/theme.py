from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def workspace_palette():
    palette = QPalette()
    colors = {
        QPalette.ColorRole.Window: "#11171e",
        QPalette.ColorRole.WindowText: "#e7eef5",
        QPalette.ColorRole.Base: "#161e27",
        QPalette.ColorRole.AlternateBase: "#1b2630",
        QPalette.ColorRole.Text: "#e7eef5",
        QPalette.ColorRole.Button: "#202b36",
        QPalette.ColorRole.ButtonText: "#e7eef5",
        QPalette.ColorRole.Mid: "#344451",
        QPalette.ColorRole.Dark: "#344451",
        QPalette.ColorRole.Highlight: "#61ddcc",
        QPalette.ColorRole.HighlightedText: "#102820",
        QPalette.ColorRole.PlaceholderText: "#a2b2c3",
        QPalette.ColorRole.ToolTipBase: "#202b36",
        QPalette.ColorRole.ToolTipText: "#e7eef5",
    }
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#8795a5"))
    return palette


def apply_workspace_theme(window):
    app = QApplication.instance()
    app.setStyle("Fusion")
    app.setPalette(workspace_palette())
    window.setStyleSheet(WORKSPACE_STYLE)


WORKSPACE_STYLE = """
#windowHeader { background: palette(window); }
QLabel#brand { color: palette(window-text); font-size: 14px; font-weight: 700; padding: 0 7px 0 3px; }
#browserSurface { background: palette(base); }
QLabel#panelHeading { color: palette(window-text); font-size: 23px; font-weight: 600; }
QLabel#panelHint { color: palette(placeholder-text); }
QPushButton, QToolButton {
    color: palette(button-text); background: palette(button); border: 1px solid palette(mid);
    border-radius: 6px; padding: 0 10px; min-height: 29px;
}
QPushButton:focus, QToolButton:focus { background: #344656; }
QPushButton:hover, QToolButton:hover { background: #2b3947; }
QPushButton:pressed, QToolButton:pressed { background: #17232d; }
QListWidget:focus { border: 1px solid palette(highlight); }
QPushButton[primary="true"] { background: palette(highlight); color: palette(highlighted-text); font-weight: 600; }
QPushButton[primary="true"]:focus { background: #a3eee4; }
QPushButton[primary="true"]:hover { background: #83e8da; }
QPushButton[primary="true"]:pressed { background: #52c6b7; }
QToolButton#addButton, QToolButton#tabClose, QToolButton[chromeControl="true"] { padding: 0; background: transparent; border-color: transparent; }
QToolButton#addButton { border-radius: 15px; }
QToolButton#addButton::menu-indicator { image: none; width: 0; }
QToolButton#tabClose { min-height: 0; border-radius: 4px; }
QToolButton#addButton:focus, QToolButton#tabClose:focus, QToolButton[chromeControl="true"]:focus { background: #344656; }
QToolButton#addButton:hover, QToolButton#tabClose:hover, QToolButton[chromeControl="true"]:hover { background: #2b3947; }
QToolButton#addButton:pressed, QToolButton#tabClose:pressed, QToolButton[chromeControl="true"]:pressed { background: #1a242e; }
QToolButton#exitButton:hover { background: #513039; }
QToolButton#exitButton:pressed { background: #3d222a; }
QTabBar::tab {
    color: palette(placeholder-text); background: transparent; border: 1px solid transparent;
    border-radius: 6px; padding: 6px 9px; min-height: 18px; max-width: 238px; margin-right: 3px;
}
QTabBar::tab:hover { color: palette(text); background: palette(alternate-base); }
QTabBar::tab:selected {
    color: palette(text); background: #354350;
}
QTabBar::tab:selected:hover { background: #3d4b58; }
QTabBar::tab:selected:focus { background: #455767; }
QDockWidget { color: palette(window-text); }
QDockWidget::title { background: palette(button); padding: 8px 28px 8px 10px; text-align: left; }
QListWidget { color: palette(text); background: palette(base); border: 1px solid palette(mid); border-radius: 6px; }
QListWidget[browserPicker="true"] { activate-on-singleclick: 1; }
QListWidget::item { padding: 6px 8px; min-height: 23px; }
QListWidget::item:hover { background: #273746; }
QListWidget::item:selected { color: palette(highlighted-text); background: palette(highlight); }
QStatusBar { color: palette(placeholder-text); padding-left: 7px; }
"""
