from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QWidget,
)


class GenerationDialog(QDialog):
    MAX_COUNT = 2**31 - 1  # QLabel.setNum uses a signed Qt int.
    LARGE_GRAPH_SIZE = 10_000

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("Случайный граф")
        form = QFormLayout(self)
        form.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(12)

        self._vertices = QLineEdit("6")
        self._edges = QLineEdit("8")
        form.addRow("Вершины", self._vertices)
        form.addRow("Рёбра", self._edges)
        self._hint = QLabel()
        self._hint.setMinimumWidth(300)
        form.addRow(self._hint)
        form.addRow(QLabel("Новый граф заменит текущий."))
        self._warning = QLabel("Для такого графа может не хватить памяти.", objectName="warning")
        form.addRow(self._warning)

        buttons = QDialogButtonBox()
        self._create = buttons.addButton("Создать", QDialogButtonBox.ButtonRole.AcceptRole)
        self._create.setObjectName("create")
        buttons.addButton("Отмена", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        self._vertices.textChanged.connect(self._validate)
        self._edges.textChanged.connect(self._validate)
        self._validate()
        self._vertices.selectAll()

    def counts(self) -> tuple[int, int]:
        return int(self._vertices.text()), int(self._edges.text())

    def _validate(self) -> None:
        self._create.setEnabled(False)
        self._warning.hide()
        for field in (self._vertices, self._edges):
            text = field.text()
            if not text.isascii() or not text.isdecimal():
                self._hint.setText("Введите целые числа от 0 и выше.")
                return

        try:
            vertices, edges = self.counts()
        except ValueError:
            self._hint.setText("Слишком длинное число.")
            return
        if max(vertices, edges) > self.MAX_COUNT:
            self._hint.setText(f"Введите числа не больше {self.MAX_COUNT}.")
            return

        maximum = min(vertices * (vertices - 1), self.MAX_COUNT)
        if edges > maximum:
            self._hint.setText(f"Слишком много рёбер. Максимум - {maximum}.")
            return

        self._warning.setVisible(vertices + edges >= self.LARGE_GRAPH_SIZE)
        self._hint.setText(f"Число рёбер - от 0 до {maximum}.")
        self._create.setEnabled(True)
