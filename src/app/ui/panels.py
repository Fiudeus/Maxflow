from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget


class SidePanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(200)
        layout = QGridLayout(self)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setVerticalSpacing(12)

        title = QLabel("Информация о графе")
        title.setStyleSheet("font-weight: 600; font-size: 15px; padding-bottom: 6px;")
        layout.addWidget(title, 0, 0, 1, 2)

        self.vertex_count = QLabel("0")
        self.edge_count = QLabel("0")
        layout.addWidget(QLabel("Вершины"), 1, 0)
        layout.addWidget(self.vertex_count, 1, 1, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(QLabel("Рёбра"), 2, 0)
        layout.addWidget(self.edge_count, 2, 1, Qt.AlignmentFlag.AlignRight)
        layout.setRowStretch(3, 1)
