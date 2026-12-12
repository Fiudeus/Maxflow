import sys

from PySide6.QtWidgets import QApplication

from .document import GraphDocument
from .ui.controller import Controller
from .ui.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    controller = Controller(window, GraphDocument())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
