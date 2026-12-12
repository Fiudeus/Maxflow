from collections.abc import Callable

from PySide6.QtCore import QObject, QPointF, Qt, Slot

from ..document import GraphDocument
from .items import EdgeItem, VertexItem
from .window import MainWindow


class Controller(QObject):
    MAX_ID_DIGITS_IN_ERROR = 20

    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        super().__init__(window)
        self._window = window
        window.panel.clear_graph_requested.connect(self._clear_graph)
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

    def _clear_graph(self) -> None:
        if self._document.vertex_count > 0 and self._window.confirm_clear_graph():
            self.replace_document(GraphDocument())

    def replace_document(self, document: GraphDocument) -> None:
        self._document = document
        self._window.canvas.reset_graph(document.vertices, document.edges)
        self._update_graph_info()
        self._update_terminals()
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
        self._window.panel.show_edge(edge, 0)
        self._window.panel.focus_capacity()

    def _remove_edge(self, edge_id: int) -> None:
        self._document.remove_edge(edge_id)
        self._window.canvas.graph_scene.remove_edge(edge_id)
        self._window.panel.show_error("")
        self._update_graph_info()

    def _set_capacity(self, edge_id: int, capacity: int) -> None:
        edge = self._document.set_capacity(edge_id, capacity)
        flow = self._edge_flow(edge_id)
        self._window.canvas.graph_scene.update_edge(edge, flow)
        self._window.panel.show_edge(edge, flow)

    def _edge_flow(self, edge_id: int) -> int:
        result = self._document.result()
        return result.edge_flows[edge_id] if result is not None else 0

    def _update_graph_info(self) -> None:
        vertices = self._document.vertex_count
        self._window.panel.show_counts(vertices, self._document.edge_count)
        self._window.canvas.set_graph_empty(vertices == 0)

    def _set_source(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_source, vertex_id, self._document.sink)

    def _set_sink(self, vertex_id: int | None) -> None:
        self._set_terminal(self._document.set_sink, vertex_id, self._document.source)

    def _set_terminal(
        self, assign: Callable[[int | None], None], vertex_id: int | None, other: int | None
    ) -> None:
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
        flow = self._edge_flow(edges[0].id) if len(edges) == 1 and not vertices else 0
        self._window.panel.show_selection(vertices, edges, flow)
