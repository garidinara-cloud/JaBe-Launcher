PRISM_STYLE_QSS = """
QMainWindow, QDialog, QWidget {
    background-color: #1e1f22;
    color: #e0e2e6;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}

QToolBar {
    background-color: #2b2d31;
    border-bottom: 1px solid #141517;
    spacing: 6px;
    padding: 5px;
}

QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 6px 10px;
    color: #e0e2e6;
    font-weight: bold;
}
QToolButton:hover {
    background-color: #383a40;
    border: 1px solid #4e5058;
}

QFrame#SidePanel {
    background-color: #26282c;
    border-left: 1px solid #141517;
}

QPushButton {
    background-color: #35373c;
    border: 1px solid #484b52;
    border-radius: 4px;
    padding: 7px 12px;
    color: #ffffff;
}
QPushButton:hover {
    background-color: #42454c;
    border-color: #5c6069;
}

QPushButton#LaunchBtn {
    background-color: #3ba55c;
    border: 1px solid #2d8047;
    font-weight: bold;
    font-size: 14px;
    padding: 10px;
}
QPushButton#LaunchBtn:hover {
    background-color: #43b868;
}

QListWidget {
    background-color: #18191c;
    border: 1px solid #2b2d31;
    border-radius: 4px;
    padding: 8px;
}
QListWidget::item {
    background-color: #26282c;
    border: 1px solid #313338;
    border-radius: 6px;
    padding: 10px;
    margin: 5px;
}
QListWidget::item:selected {
    background-color: #36393f;
    border: 2px solid #4CAF50;
}

QTabWidget::pane {
    border: 1px solid #2b2d31;
    background-color: #1e1f22;
}
QTabBar::tab {
    background-color: #2b2d31;
    color: #b5bac1;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background-color: #1e1f22;
    color: #ffffff;
    border-top: 2px solid #4CAF50;
}

QLineEdit, QComboBox, QSpinBox, QTextEdit {
    background-color: #141517;
    border: 1px solid #383a40;
    border-radius: 4px;
    padding: 5px 8px;
    color: #ffffff;
}
"""
