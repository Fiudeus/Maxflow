from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget


class SidePanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(200)
        layout = QGridLayout(self)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setVerticalSpacing(12)

        heading_style = "font-weight: 600; font-size: 15px; padding-bottom: 6px;"
        info = QLabel("Информация о графе")
        info.setStyleSheet(heading_style)
        layout.addWidget(info, 0, 0, 1, 2)

        self.vertex_count = QLabel("0")
        self.edge_count = QLabel("0")
        layout.addWidget(QLabel("Вершины"), 1, 0)
        layout.addWidget(self.vertex_count, 1, 1, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(QLabel("Рёбра"), 2, 0)
        layout.addWidget(self.edge_count, 2, 1, Qt.AlignmentFlag.AlignRight)

        layout.setRowMinimumHeight(3, 12)
        properties = QLabel("Свойства")
        properties.setStyleSheet(heading_style)
        layout.addWidget(properties, 4, 0, 1, 2)
        self._selection = QLabel()
        layout.addWidget(self._selection, 5, 0, 1, 2)
        self.show_selection([])
        layout.setRowStretch(6, 1)

    def show_selection(self, vertex_ids: list[int]) -> None:
        if not vertex_ids:
            self._selection.setText("Выберите вершину")
        elif len(vertex_ids) == 1:
            self._selection.setText(f"Вершина {vertex_ids[0]}")
        else:
            self._selection.setText(f"Выбрано вершин: {len(vertex_ids)}")
