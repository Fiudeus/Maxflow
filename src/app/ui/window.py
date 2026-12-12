from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QSplitter

from .canvas import GraphCanvas
from .panels import SidePanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Maxflow")
        self.resize(1100, 700)

        self.panel = SidePanel()
        self.canvas = GraphCanvas()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.panel)
        splitter.addWidget(self.canvas)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)
        splitter.setSizes([256, self.width() - 256])
