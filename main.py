import sys

from PySide6.QtWidgets import QApplication

from droid import APP_NAME, icons
from droid.main_window import MainWindow
from droid.style import STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Droid")
    app.setWindowIcon(icons.app_icon())
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()
    if len(sys.argv) > 1:
        window.open_paths(sys.argv[1:])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
