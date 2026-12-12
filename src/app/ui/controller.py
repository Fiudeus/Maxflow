from PySide6.QtCore import QObject, QPointF, Qt, Slot

from ..document import GraphDocument
from .window import MainWindow


class Controller(QObject):
    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        super().__init__(window)
        self._window = window
        self._document = document
        window.canvas.vertex_requested.connect(self._add_vertex)
        window.canvas.graph_scene.selectionChanged.connect(
            self._update_properties, Qt.ConnectionType.QueuedConnection
        )

    def _add_vertex(self, position: QPointF) -> None:
        vertex_id = self._document.add_vertex()
        self._window.canvas.graph_scene.add_vertex(vertex_id, position)
        self._window.panel.vertex_count.setNum(len(self._document.vertices))

    @Slot()
    def _update_properties(self) -> None:
        selected = self._window.canvas.graph_scene.selectedItems()
        self._window.panel.show_selection([vertex.vertex_id for vertex in selected])
