from collections.abc import Callable

from PySide6.QtCore import QObject, QPointF, Qt, Slot

from flow import FlowResult, generate_graph

from ..document import GraphDocument
from ..storage import Positions, load, save
from .calculation import CalculationRunner
from .items import EdgeItem, VertexItem
from .window import MainWindow


class Controller(QObject):
    MAX_ID_DIGITS_IN_ERROR = 20

    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        super().__init__(window)
        self._window = window
        self._displayed_result: FlowResult | None = None
        self._runner = CalculationRunner(self)
        self._runner.updating.connect(lambda: window.panel.show_busy("Обновление графа…"))
        self._runner.finished.connect(self._finish_run)
        self._runner.failed.connect(self._fail_run)
        window.panel.import_requested.connect(self._import_graph)
        window.panel.export_requested.connect(self._export_graph)
        window.panel.generate_requested.connect(self._generate_graph)
        window.panel.clear_graph_requested.connect(self._clear_graph)
        window.panel.step_requested.connect(self._step)
        window.panel.run_requested.connect(self._run)
        window.panel.reset_requested.connect(self._reset)
        window.panel.invalid_id.connect(self._update_terminals)
        window.panel.capacity_requested.connect(self._set_capacity)
        window.canvas.vertex_requested.connect(self._add_vertex)
        window.canvas.edge_requested.connect(self._add_edge)
        window.canvas.vertex_removal_requested.connect(self._remove_vertex)
        window.canvas.edge_removal_requested.connect(self._remove_edge)
        window.canvas.graph_scene.selectionChanged.connect(
            self._update_properties, Qt.ConnectionType.QueuedConnection
        )
        for view in (window.canvas, window.panel):
            view.source_requested.connect(self._set_source)
            view.sink_requested.connect(self._set_sink)
        self.replace_document(document)

    def _import_graph(self) -> None:
        path = self._window.choose_import_path()
        if path is None:
            return

        try:
            document, positions = load(path)
        except OSError:
            self._window.show_import_error("Проверьте, что файл существует и доступен для чтения.")
        except ValueError:
            self._window.show_import_error(
                "Проверьте формат JSON, данные графа, координаты и сохранённый результат."
            )
        else:
            self.replace_document(document, positions)

    def _export_graph(self) -> None:
        path = self._window.choose_export_path()
        if path is None:
            return

        positions = self._window.canvas.graph_scene.vertex_positions()
        try:
            save(path, self._document, positions)
        except OSError:
            self._window.show_export_error(
                "Проверьте права на запись и свободное место или выберите другую папку."
            )
        except ValueError:
            self._window.show_export_error("Данные графа не удалось записать в формате JSON.")

    def _generate_graph(self) -> None:
        counts = self._window.choose_graph_size()
        if counts is None:
            return

        vertex_count, edge_count = counts
        graph = generate_graph(vertex_count, edge_count)
        self.replace_document(GraphDocument(graph))

    def _clear_graph(self) -> None:
        if self._document.vertex_count > 0 and self._window.confirm_clear_graph():
            self.replace_document(GraphDocument())

    def replace_document(self, document: GraphDocument, positions: Positions | None = None) -> None:
        self._runner.stop()
        self._window.set_calculating(False)
        self._document = document
        self._step_changes: dict[int, int] = {}
        self._window.canvas.reset_graph(document.vertices, document.edges, positions)
        self._update_graph_info()
        self._update_terminals()

    def _step(self) -> None:
        self._window.canvas.cancel_edge_creation()
        step = self._document.step()
        if step is not None:
            self._step_changes = step.changes
        self._show_calculation(self._document.result())

    def _run(self) -> None:
        self._window.canvas.cancel_edge_creation()
        self._window.panel.show_error("")
        self._window.panel.show_busy("Идёт расчёт…")
        self._window.set_calculating(True)
        self._runner.start(self._document, self._window.canvas.graph_scene)

    def _finish_run(self, result: FlowResult) -> None:
        self._step_changes = {}
        try:
            self._show_result(result)
        except Exception as error:
            self._window.panel.show_error(f"Не удалось показать результат. {error}")
            self._clear_calculation()
        finally:
            self._window.set_calculating(False)

    def _fail_run(self, message: str) -> None:
        self._window.set_calculating(False)
        self._window.panel.show_error(f"Не удалось завершить расчёт. {message}")
        self._clear_calculation()

    def _reset(self) -> None:
        self._runner.stop()
        try:
            self._clear_calculation()
        finally:
            self._window.set_calculating(False)

    def _clear_calculation(self) -> None:
        self._document.reset()
        self._step_changes = {}
        # Some edges may already show flows before the result reaches the panel.
        self._window.canvas.graph_scene.show_flows({}, {})
        self._show_result(None)

    def _show_calculation(self, result: FlowResult | None) -> None:
        if result is None or result.finished:
            self._step_changes = {}
        if result is not None or self._displayed_result is not None:
            flows = result.edge_flows if result is not None else {}
            self._window.canvas.graph_scene.show_flows(flows, self._step_changes)
        self._show_result(result)

    def _show_result(self, result: FlowResult | None) -> None:
        ready = self._document.source is not None and self._document.sink is not None
        if result is None:
            self._window.panel.clear_calculation(ready)
        else:
            self._window.panel.show_calculation(result, ready)
        self._displayed_result = result
        self._update_properties()

    def _add_vertex(self, position: QPointF) -> None:
        vertex_id = self._document.add_vertex()
        self._window.canvas.graph_scene.add_vertex(vertex_id, position)
        self._update_terminals()
        self._update_graph_info()

    def _remove_vertex(self, vertex_id: int) -> None:
        self._document.remove_vertex(vertex_id)
        self._window.canvas.graph_scene.remove_vertex(vertex_id)
        self._update_terminals()
        self._update_graph_info()

    def _add_edge(self, source: int, target: int) -> None:
        try:
            edge = self._document.add_edge(source, target, 1)
        except ValueError:
            if source == target:
                error = "Нельзя соединить вершину с самой собой."
            else:
                error = f"Ребро {source} → {target} уже существует."
            self._window.panel.show_error(error)
            return

        scene = self._window.canvas.graph_scene
        scene.add_edge(edge)
        scene.select_edge(edge.id)
        self._window.panel.show_error("")
        self._update_graph_info()
        self._window.panel.focus_capacity()

    def _remove_edge(self, edge_id: int) -> None:
        self._document.remove_edge(edge_id)
        self._window.canvas.graph_scene.remove_edge(edge_id)
        self._window.panel.show_error("")
        self._update_graph_info()

    def _set_capacity(self, edge_id: int, capacity: int) -> None:
        edge = self._document.set_capacity(edge_id, capacity)
        result = self._document.result()
        flow = result.edge_flows[edge_id] if result is not None else 0
        self._window.canvas.graph_scene.update_edge(edge, flow)
        self._show_calculation(result)

    def _update_graph_info(self) -> None:
        vertices = self._document.vertex_count
        self._window.panel.show_counts(vertices, self._document.edge_count)
        self._window.canvas.set_graph_empty(vertices == 0)
        self._show_calculation(self._document.result())

    def _set_source(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_source, vertex_id, self._document.sink)

    def _set_sink(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_sink, vertex_id, self._document.source)

    def _set_terminal(
        self, assign: Callable[[int | None], None], vertex_id: int | None, other: int | None
    ) -> None:
        previous = (self._document.source, self._document.sink)
        try:
            assign(vertex_id)
        except ValueError:
            if vertex_id == other:
                error = "Исток и сток должны быть разными вершинами."
            elif len(str(vertex_id)) <= self.MAX_ID_DIGITS_IN_ERROR:
                error = f"Вершины с ID {vertex_id} нет в графе."
            else:
                error = "Вершины с таким ID нет в графе."
            self._update_terminals(error)
        else:
            self._update_terminals()
            if previous != (self._document.source, self._document.sink):
                self._show_calculation(self._document.result())

    def _update_terminals(self, error: str = "") -> None:
        source = self._document.source
        sink = self._document.sink
        self._window.panel.show_terminals(source, sink, error)
        self._window.canvas.graph_scene.show_terminals(source, sink)

    @Slot()
    def _update_properties(self) -> None:
        selected = self._window.canvas.graph_scene.selectedItems()
        vertices = [item.vertex_id for item in selected if isinstance(item, VertexItem)]
        edges = [item.edge for item in selected if isinstance(item, EdgeItem)]
        flow = 0
        change = 0
        if len(edges) == 1 and not vertices and self._displayed_result is not None:
            edge_id = edges[0].id
            flow = self._displayed_result.edge_flows[edge_id]
            change = self._step_changes.get(edge_id, 0)
        self._window.panel.show_selection(vertices, edges, flow, change)
