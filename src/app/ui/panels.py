from PySide6.QtCore import Qt, Signal, SignalInstance
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from flow import Edge, FlowResult


class SidePanel(QWidget):
    import_requested = Signal()
    export_requested = Signal()
    generate_requested = Signal()
    clear_graph_requested = Signal()
    step_requested = Signal()
    run_requested = Signal()
    reset_requested = Signal()
    source_requested = Signal(object)
    sink_requested = Signal(object)
    invalid_id = Signal(str)
    capacity_requested = Signal(object, object)

    def __init__(self) -> None:
        super().__init__()
        self._calculating = False
        self.setMinimumWidth(200)
        layout = QGridLayout(self)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setVerticalSpacing(12)

        self._import_button = self._command_button("Импорт…", self.import_requested)
        self._export_button = self._command_button("Экспорт…", self.export_requested)
        self._generate_button = self._command_button("Случайный граф…", self.generate_requested)
        self._clear_button = QPushButton("Очистить граф")
        self._clear_button.setToolTip(
            "Удалить все вершины и рёбра без сохранения. Нумерация начнётся с 1."
        )
        self._clear_button.clicked.connect(self.clear_graph_requested)
        actions = QGridLayout()
        actions.setSpacing(8)
        actions.addWidget(self._import_button, 0, 0)
        actions.addWidget(self._export_button, 0, 1)
        actions.addWidget(self._generate_button, 1, 0, 1, 2)
        actions.addWidget(self._clear_button, 2, 0, 1, 2)
        layout.addLayout(actions, 0, 0, 1, 2)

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
        algorithm = QLabel("Алгоритм")
        algorithm.setStyleSheet(heading_style)
        layout.addWidget(algorithm, 8, 0, 1, 2)
        layout.addWidget(self._create_calculation_controls(), 9, 0, 1, 2)

        layout.setRowMinimumHeight(10, 12)
        self._properties = QLabel("Свойства")
        self._properties.setStyleSheet(heading_style)
        layout.addWidget(self._properties, 11, 0, 1, 2)
        self._selection = QLabel()
        layout.addWidget(self._selection, 12, 0, 1, 2)

        self._selected_edge: Edge | None = None
        self._edge_fields = self._create_edge_fields()
        layout.addWidget(self._edge_fields, 13, 0, 1, 2)
        for field in (self._source, self._sink, self._capacity):
            field.textChanged.connect(self._update_calculation_buttons)
            field.editingFinished.connect(self._update_calculation_buttons)

        self.show_counts(0, 0)
        self.clear_calculation(ready=False)
        self.show_selection([], [])
        layout.setRowStretch(14, 1)

    def _edited_field(self) -> QLineEdit | None:
        field = self.focusWidget()
        if isinstance(field, QLineEdit) and field.isModified():
            return field
        return None

    def _command_button(self, text: str, requested: SignalInstance) -> QPushButton:
        button = QPushButton(text)
        # Keep the editor focused until clicked so we can detect a pending edit.
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        def request() -> None:
            field = self._edited_field()
            button.setFocus()
            if field is not None:
                error = self._capacity_error if field is self._capacity else self._error
                if error.isVisible():
                    field.setFocus()
                    field.selectAll()
                    return

            if button.isEnabled():
                requested.emit()

        button.clicked.connect(request)
        return button

    def _create_calculation_controls(self) -> QWidget:
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setVerticalSpacing(8)
        layout.setColumnStretch(0, 1)
        self._run_button = self._command_button("Рассчитать поток", self.run_requested)
        self._step_button = self._command_button("Следующий шаг", self.step_requested)
        self._reset_button = QPushButton("Сброс")
        self._reset_button.setToolTip("Остановить и сбросить расчёт, сохранив граф, исток и сток.")
        self._reset_button.clicked.connect(self.reset_requested)
        layout.addWidget(self._run_button, 0, 0, 1, 2)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(self._step_button, 2)
        actions.addWidget(self._reset_button, 1)
        layout.addLayout(actions, 1, 0, 1, 2)

        self._flow_title = QLabel()
        self._flow_title.setWordWrap(True)
        self._total_flow = QLabel()
        self._step_count = QLabel()
        layout.addWidget(self._flow_title, 2, 0)
        layout.addWidget(self._total_flow, 2, 1, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(QLabel("Шаг"), 3, 0)
        layout.addWidget(self._step_count, 3, 1, Qt.AlignmentFlag.AlignRight)
        return widget

    def _create_edge_fields(self) -> QWidget:
        widget = QWidget()
        fields = QGridLayout(widget)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setVerticalSpacing(8)
        self._flow = QLabel()
        fields.addWidget(QLabel("Поток"), 0, 0)
        fields.addWidget(self._flow, 0, 1, Qt.AlignmentFlag.AlignRight)
        self._capacity = QLineEdit()
        capacity_label = QLabel("Пропускная способность")
        capacity_label.setBuddy(self._capacity)
        fields.addWidget(capacity_label, 1, 0, 1, 2)
        fields.addWidget(self._capacity, 2, 0, 1, 2)
        self._capacity_error = QLabel()
        self._capacity_error.setWordWrap(True)
        self._capacity_error.hide()
        fields.addWidget(self._capacity_error, 3, 0, 1, 2)
        self._step_info = QLabel()
        self._step_info.setWordWrap(True)
        fields.addWidget(self._step_info, 4, 0, 1, 2)
        self._capacity.editingFinished.connect(self._submit_capacity)
        return widget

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

    def set_calculating(self, busy: bool) -> None:
        self._calculating = busy
        for control in (
            self._import_button, self._export_button, self._generate_button, self._clear_button,
            self._source, self._sink, self._capacity,
        ):
            control.setEnabled(not busy)
        self._update_calculation_buttons()

    def show_busy(self, message: str) -> None:
        self._reset_button.setEnabled(True)
        self._flow_title.setText(message)
        self._total_flow.clear()
        self._step_count.clear()

    def _update_calculation_buttons(self) -> None:
        # A click can commit the last edit before the command is sent.
        has_terminals = bool(self._source.text() and self._sink.text())
        pending_edit = has_terminals and self._edited_field() is not None
        enabled = not self._calculating and (self._can_calculate or pending_edit)
        self._run_button.setEnabled(enabled)
        self._step_button.setEnabled(enabled)

    def clear_calculation(self, ready: bool) -> None:
        self._can_calculate = ready
        self._update_calculation_buttons()
        self._reset_button.setEnabled(False)
        self._flow_title.setText("Расчёт не запущен")
        self._total_flow.clear()
        self._step_count.setText("0")

    def show_calculation(self, result: FlowResult, ready: bool) -> None:
        self._can_calculate = ready and not result.finished
        self._update_calculation_buttons()
        self._reset_button.setEnabled(True)
        self._flow_title.setText("Максимальный поток" if result.finished else "Текущий поток")
        self._total_flow.setText(str(result.total_flow))
        self._step_count.setText(str(result.step_count))

    def show_selection(
        self, vertex_ids: list[int], edges: list[Edge], flow: int = 0, change: int = 0
    ) -> None:
        if not vertex_ids and len(edges) == 1:
            self.show_edge(edges[0], flow, change)
            return

        self._selected_edge = None
        self._edge_fields.hide()
        count = len(vertex_ids) + len(edges)
        if count == 0:
            text = "Выберите вершину или ребро"
        elif count > 1:
            text = f"Вершин: {len(vertex_ids)}, рёбер: {len(edges)}"
        else:
            text = f"Вершина {vertex_ids[0]}"
        self._selection.setText(text)

    def show_edge(self, edge: Edge, flow: int, change: int) -> None:
        self._selection.setText(f"Ребро {edge.id}   ·   {edge.source} → {edge.target}")
        self._flow.setText(str(flow))
        self._step_info.setVisible(change != 0)
        if change > 0:
            self._step_info.setText(
                f"Прямой проход {edge.source} → {edge.target}.\n"
                f"Поток увеличился на {change}."
            )
        elif change < 0:
            self._step_info.setText(
                f"Обратный проход {edge.target} → {edge.source}.\n"
                f"Поток на ребре {edge.source} → {edge.target}\n"
                f"уменьшился на {abs(change)}."
            )
        if self._selected_edge is not edge:
            self._selected_edge = edge
            self._capacity.setText(str(edge.capacity))
            self._capacity_error.hide()
        self._edge_fields.show()

    def focus_capacity(self) -> None:
        self._capacity.setFocus()
        self._capacity.selectAll()

    def _submit_capacity(self) -> None:
        edge = self._selected_edge
        if edge is None or not self._capacity.isModified():
            return

        text = self._capacity.text()
        if not text.isascii() or not text.isdecimal():
            self._reject_capacity(edge, "Введите целое число от 0 и выше.")
            return
        try:
            capacity = int(text)
        except ValueError:
            self._reject_capacity(edge, "Слишком длинное число.")
            return

        self._capacity.setText(str(capacity))
        self._capacity_error.hide()
        if capacity != edge.capacity:
            self.capacity_requested.emit(edge.id, capacity)

    def _reject_capacity(self, edge: Edge, error: str) -> None:
        self._capacity.setText(str(edge.capacity))
        self._capacity_error.setText(error)
        self._capacity_error.show()
