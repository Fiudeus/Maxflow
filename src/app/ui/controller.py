from PySide6.QtCore import QPointF

from ..document import GraphDocument
from .window import MainWindow


class Controller:
    def __init__(self, window: MainWindow, document: GraphDocument) -> None:
        self._window = window
        self._document = document
        window.canvas.vertex_requested.connect(self._add_vertex)

    def _add_vertex(self, position: QPointF) -> None:
        vertex_id = self._document.add_vertex()
        self._window.canvas.graph_scene.add_vertex(vertex_id, position)
        self._window.panel.vertex_count.setNum(len(self._document.vertices))
