import sys

from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

import theme
from ui_main import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    theme.ensure_icons()
    app.setApplicationName("怀月小筑")
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon(str(theme.APP_ICON)))
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(theme.build_qss())

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
