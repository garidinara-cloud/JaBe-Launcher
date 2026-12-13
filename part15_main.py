import sys
import os

if hasattr(sys, "_MEIPASS"):
    sys.path.insert(0, sys._MEIPASS)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from part02_theme import PRISM_STYLE_QSS
from part14_main_ui import JaBeMainWindow

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(PRISM_STYLE_QSS)
    window = JaBeMainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
