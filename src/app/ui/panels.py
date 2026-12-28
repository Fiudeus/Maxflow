from PySide6.QtCore import Qt, Signal, SignalInstance
from PySide6.QtGui import QIcon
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
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._calculating = False
        layout = QGridLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(8)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.addLayout(self._create_graph_actions(), 0, 0, 1, 2)

        self._vertex_count = QLabel(objectName="vertexCount")
        self._edge_count = QLabel(objectName="edgeCount")
        counts = (("Вершины", self._vertex_count), ("Рёбра", self._edge_count))
        for column, (title, count) in enumerate(counts):
            row = QHBoxLayout()
            row.setSpacing(8)
            row.addWidget(QLabel(title))
            row.addWidget(count)
            row.addStretch()
            layout.addLayout(row, 1, column)

        self._source = self._id_field(self.source_requested)
        self._sink = self._id_field(self.sink_requested)
        source_label = QLabel("Исток (S)", objectName="sourceLabel", indent=0)
        sink_label = QLabel("Сток (T)", objectName="sinkLabel", indent=0)
        source_label.setBuddy(self._source)
        sink_label.setBuddy(self._sink)
        layout.addWidget(source_label, 2, 0)
        layout.addWidget(sink_label, 2, 1)
        layout.addWidget(self._source, 3, 0)
        layout.addWidget(self._sink, 3, 1)
        self._error = QLabel(objectName="graphError")
        self._error.setWordWrap(True)
        self._error.hide()
        layout.addWidget(self._error, 4, 0, 1, 2)

        algorithm = QLabel("Алгоритм", objectName="algorithm", indent=0)
        layout.addWidget(algorithm, 5, 0, 1, 2)
        layout.addWidget(self._create_calculation_controls(), 6, 0, 1, 2)

        self._properties = QLabel("Свойства", objectName="properties", indent=0)
        layout.addWidget(self._properties, 7, 0, 1, 2)
        self._selection = QLabel()
        layout.addWidget(self._selection, 8, 0, 1, 2)

        self._selected_edge: Edge | None = None
        self._edge_fields = self._create_edge_fields()
        layout.addWidget(self._edge_fields, 9, 0, 1, 2)
        for field in (self._source, self._sink, self._capacity):
            field.textChanged.connect(self._update_calculation_buttons)
            field.editingFinished.connect(self._update_calculation_buttons)

        self.show_counts(0, 0)
        self.clear_calculation(ready=False)
        self.show_selection([], [])
        layout.setRowStretch(10, 1)

    def _create_graph_actions(self) -> QGridLayout:
        actions = QGridLayout()
        actions.setSpacing(8)
        header = QHBoxLayout()
        header.addWidget(QLabel("Maxflow", objectName="title"), 1)
        self._clear_button = QPushButton(objectName="clearGraph")
        self._clear_button.setIcon(QIcon("maxflow:trash.svg"))
        self._clear_button.setAccessibleName("Очистить граф")
        self._clear_button.setToolTip(
            "Очистить граф. Все вершины и рёбра будут удалены без сохранения."
        )
        self._clear_button.clicked.connect(self.clear_graph_requested)
        header.addWidget(self._clear_button)
        actions.addLayout(header, 0, 0, 1, 2)

        self._import_button = self._command_button("Импорт…", self.import_requested)
        self._export_button = self._command_button("Экспорт…", self.export_requested)
        self._generate_button = self._command_button("Случайный граф…", self.generate_requested)
        self._import_button.setIcon(QIcon("maxflow:import.svg"))
        self._export_button.setIcon(QIcon("maxflow:export.svg"))
        self._generate_button.setIcon(QIcon("maxflow:shuffle.svg"))
        actions.addWidget(self._import_button, 1, 0)
        actions.addWidget(self._export_button, 1, 1)
        actions.addWidget(self._generate_button, 2, 0, 1, 2)
        return actions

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
        self._run_button.setObjectName("run")
        self._run_button.setIcon(QIcon("maxflow:play.svg"))
        self._step_button = self._command_button("Следующий шаг", self.step_requested)
        self._step_button.setIcon(QIcon("maxflow:step.svg"))
        self._reset_button = QPushButton("Сброс")
        self._reset_button.setIcon(QIcon("maxflow:reset.svg"))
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
        self._total_flow = QLabel(objectName="totalFlow")
        self._step_count = QLabel(objectName="stepCount")
        layout.addWidget(self._flow_title, 2, 0)
        layout.addWidget(self._total_flow, 2, 1, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(QLabel("Шаг"), 3, 0)
        layout.addWidget(self._step_count, 3, 1, Qt.AlignmentFlag.AlignRight)
        return widget

    def _create_edge_fields(self) -> QWidget:
        widget = QWidget()
        fields = QGridLayout(widget)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setVerticalSpacing(6)
        self._flow = QLabel(objectName="edgeFlow")
        fields.addWidget(QLabel("Поток"), 0, 0)
        fields.addWidget(self._flow, 0, 1, Qt.AlignmentFlag.AlignRight)
        self._capacity = QLineEdit()
        capacity_label = QLabel("Пропускная способность")
        capacity_label.setBuddy(self._capacity)
        fields.addWidget(capacity_label, 1, 0, 1, 2)
        fields.addWidget(self._capacity, 2, 0, 1, 2)
        self._capacity_error = QLabel(objectName="capacityError")
        self._capacity_error.setWordWrap(True)
        self._capacity_error.hide()
        fields.addWidget(self._capacity_error, 3, 0, 1, 2)
        self._step_info = QLabel(objectName="stepInfo", indent=0)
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
        backward = change < 0
        if change and self._step_info.property("backward") != backward:
            self._step_info.setProperty("backward", backward)
            self._step_info.style().polish(self._step_info)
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
