import chess
from PyQt5.QtCore import QEvent, QLineF, QPointF, Qt
from PyQt5.QtGui import QColor, QPainter, QPolygonF
from PyQt5.QtWidgets import QWidget

class ArrowLayer(QWidget):
    def __init__(self, board_widget):
        super().__init__(board_widget)
        self.squares = board_widget.squares
        self.arrows = []
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(board_widget.rect())
        board_widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self.resize(event.size())
        return False

    def set_arrows(self, arrows):
        self.arrows = arrows
        self.raise_()
        self.update()

    def _center(self, square):
        position = (chess.square_file(square), 7 - chess.square_rank(square))
        return QPointF(self.squares[position].geometry().center())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)

        for origin, target, color in self.arrows:
            start, end = self._center(origin), self._center(target)
            row = QLineF(start, end)
            if row.length() == 0:
                continue
            forward = (end - start) / row.length()
            side = QPointF(-forward.y(), forward.x())

            tail = start + forward * 20
            head_base = end - forward * 24
            painter.setBrush(QColor(color))
            painter.drawPolygon(QPolygonF([
                tail + side * 5, head_base + side * 5, head_base + side * 15,
                end,
                head_base - side * 15, head_base - side * 5, tail - side * 5,
            ]))
