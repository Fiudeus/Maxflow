import sys
from pathlib import Path

from PySide6.QtCore import QDir, Qt
from PySide6.QtWidgets import QApplication

from .document import GraphDocument
from .ui.controller import Controller
from .ui.window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    ui = Path(__file__).with_name("ui")
    QDir.addSearchPath("maxflow", str(ui / "icons"))
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet((ui / "style.qss").read_text(encoding="utf-8"))

    window = MainWindow()
    controller = Controller(window, GraphDocument())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
