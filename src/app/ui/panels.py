import sys

from PySide6.QtCore import QRegularExpression, Qt, Signal
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QWidget


class SidePanel(QWidget):
    source_requested = Signal(object)
    sink_requested = Signal(object)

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

        self._source = self._id_field()
        self._sink = self._id_field()
        layout.addWidget(QLabel("Исток (S)"), 3, 0)
        layout.addWidget(self._source, 3, 1)
        layout.addWidget(QLabel("Сток (T)"), 4, 0)
        layout.addWidget(self._sink, 4, 1)
        self._source.editingFinished.connect(
            lambda: self.source_requested.emit(self._read_id(self._source))
        )
        self._sink.editingFinished.connect(
            lambda: self.sink_requested.emit(self._read_id(self._sink))
        )
        self._error = QLabel()
        self._error.setWordWrap(True)
        self._error.hide()
        layout.addWidget(self._error, 5, 0, 1, 2)

        layout.setRowMinimumHeight(6, 12)
        properties = QLabel("Свойства")
        properties.setStyleSheet(heading_style)
        layout.addWidget(properties, 7, 0, 1, 2)
        self._selection = QLabel()
        layout.addWidget(self._selection, 8, 0, 1, 2)
        self.show_selection([])
        layout.setRowStretch(9, 1)

    @staticmethod
    def _id_field() -> QLineEdit:
        field = QLineEdit()
        field.setPlaceholderText("ID вершины")
        field.setClearButtonEnabled(True)
        limit = sys.get_int_max_str_digits() or field.maxLength()
        digits = QRegularExpression(f"[0-9]{{0,{limit}}}")
        field.setValidator(QRegularExpressionValidator(digits, field))
        return field

    @staticmethod
    def _read_id(field: QLineEdit) -> int | None:
        text = field.text()
        return int(text) if text else None

    def show_terminals(
        self, source: int | None, sink: int | None, error: str = ""
    ) -> None:
        self._source.setText(str(source) if source is not None else "")
        self._sink.setText(str(sink) if sink is not None else "")
        self._error.setText(error)
        self._error.setVisible(bool(error))

    def show_selection(self, vertex_ids: list[int]) -> None:
        if not vertex_ids:
            self._selection.setText("Выберите вершину")
        elif len(vertex_ids) == 1:
            self._selection.setText(f"Вершина {vertex_ids[0]}")
        else:
            self._selection.setText(f"Выбрано вершин: {len(vertex_ids)}")
