from PySide6.QtCore import Qt, Signal, SignalInstance
from PySide6.QtWidgets import QGridLayout, QLabel, QLineEdit, QPushButton, QWidget


class SidePanel(QWidget):
    clear_graph_requested = Signal()
    source_requested = Signal(object)
    sink_requested = Signal(object)
    invalid_id = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(200)
        layout = QGridLayout(self)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setVerticalSpacing(12)

        self._clear_button = QPushButton("Очистить граф")
        self._clear_button.setToolTip(
            "Удалить все вершины и рёбра без сохранения. Нумерация начнётся с 1."
        )
        self._clear_button.clicked.connect(self.clear_graph_requested)
        layout.addWidget(self._clear_button, 0, 0, 1, 2)

        heading_style = "font-weight: 600; font-size: 15px; padding-bottom: 6px;"
        info = QLabel("Информация о графе")
        info.setStyleSheet(heading_style)
        layout.addWidget(info, 1, 0, 1, 2)

        self._vertex_count = QLabel()
        self._edge_count = QLabel()
        layout.addWidget(QLabel("Вершины"), 2, 0)
        layout.addWidget(self._vertex_count, 2, 1, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(QLabel("Рёбра"), 3, 0)
        layout.addWidget(self._edge_count, 3, 1, Qt.AlignmentFlag.AlignRight)

        self._source = self._id_field(self.source_requested)
        self._sink = self._id_field(self.sink_requested)
        source_label = QLabel("Исток (S)")
        sink_label = QLabel("Сток (T)")
        source_label.setBuddy(self._source)
        sink_label.setBuddy(self._sink)
        layout.addWidget(source_label, 4, 0)
        layout.addWidget(self._source, 4, 1)
        layout.addWidget(sink_label, 5, 0)
        layout.addWidget(self._sink, 5, 1)
        self._error = QLabel()
        self._error.setWordWrap(True)
        self._error.hide()
        layout.addWidget(self._error, 6, 0, 1, 2)

        layout.setRowMinimumHeight(7, 12)
        self._properties = QLabel("Свойства")
        self._properties.setStyleSheet(heading_style)
        layout.addWidget(self._properties, 8, 0, 1, 2)
        self._selection = QLabel()
        layout.addWidget(self._selection, 9, 0, 1, 2)
        self.show_counts(0, 0)
        self.show_selection([], [])
        layout.setRowStretch(10, 1)

    def _id_field(self, requested: SignalInstance) -> QLineEdit:
        field = QLineEdit()
        field.setPlaceholderText("ID вершины")
        field.setClearButtonEnabled(True)
        field.editingFinished.connect(lambda: self._submit_id(field, requested))
        return field

    def _submit_id(self, field: QLineEdit, requested: SignalInstance) -> None:
        if not field.isModified():
            return

        text = field.text()
        if not text:
            requested.emit(None)
            return
        if not text.isascii() or not text.isdecimal():
            self.invalid_id.emit("Для ID используйте цифры 0–9.")
            return
        try:
            vertex_id = int(text)
        except ValueError:
            self.invalid_id.emit("Слишком длинный ID вершины.")
        else:
            requested.emit(vertex_id)

    def show_counts(self, vertices: int, edges: int) -> None:
        self._vertex_count.setNum(vertices)
        self._edge_count.setNum(edges)
        has_vertices = vertices > 0
        self._clear_button.setEnabled(has_vertices)
        self._properties.setVisible(has_vertices)
        self._selection.setVisible(has_vertices)

    def show_terminals(
        self, source: int | None, sink: int | None, error: str = ""
    ) -> None:
        self._source.setText(str(source) if source is not None else "")
        self._sink.setText(str(sink) if sink is not None else "")
        self.show_error(error)

    def show_error(self, error: str) -> None:
        self._error.setText(error)
        self._error.setVisible(bool(error))

    def show_selection(self, vertex_ids: list[int], edge_ids: list[int]) -> None:
        count = len(vertex_ids) + len(edge_ids)
        if count == 0:
            text = "Выберите вершину или ребро"
        elif count > 1:
            text = f"Вершин: {len(vertex_ids)}, рёбер: {len(edge_ids)}"
        elif vertex_ids:
            text = f"Вершина {vertex_ids[0]}"
        else:
            text = f"Ребро {edge_ids[0]}"
        self._selection.setText(text)
