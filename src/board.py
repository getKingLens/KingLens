import chess
import chess.svg
from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer, QSvgWidget
from PyQt5.QtWidgets import QDialog, QFrame, QGridLayout, QHBoxLayout, QPushButton, QSizePolicy, QWidget

LIGHT = "bg-[#FFC267]"
DARK = "bg-[#C36C15]"
SELECTED = "bg-[#F6E05E]"
CORNERS = {(0, 0): "rounded-tl-lg", (7, 0): "rounded-tr-lg",
          (0, 7): "rounded-bl-lg", (7, 7): "rounded-br-lg"}

_SVG = b'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">%s</svg>'
DOT = _SVG % b'<circle cx="50" cy="50" r="17" fill="#000" fill-opacity="0.25"/>'
RING = _SVG % (b'<circle cx="50" cy="50" r="46" fill="none" stroke="#000" '
               b'stroke-opacity="0.25" stroke-width="8"/>')


def _icon(piece):
    pixmap = QPixmap(96, 96)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(chess.svg.piece(piece).encode("utf-8")).render(painter)
    painter.end()
    return QIcon(pixmap)


class Square(QPushButton):
    def __init__(self, x, y):
        super().__init__()
        self.color = DARK if (x + y) % 2 else LIGHT
        self.corner = CORNERS.get((x, y), "")
        self.symbol = None
        self.setFixedSize(64, 64)
        self.setProperty("class", f"{self.color} {self.corner}")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.image = QSvgWidget()
        self.image.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.image.hide()
        layout.addWidget(self.image)

        self.indicator = QSvgWidget(self)
        self.indicator.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.indicator.setGeometry(4, 4, 56, 56)
        self.indicator.hide()

    def show_piece(self, piece):
        symbol = piece.symbol() if piece else None
        if symbol == self.symbol:
            return
        self.symbol = symbol
        if piece:
            self.image.load(chess.svg.piece(piece).encode("utf-8"))
        self.image.setVisible(piece is not None)

    def set_indicator(self, is_capture):
        if is_capture is not None:
            self.indicator.load(RING if is_capture else DOT)
            self.indicator.raise_()
        self.indicator.setVisible(is_capture is not None)

    def set_marked(self, marked):
        classes = f"{SELECTED if marked else self.color} {self.corner}"
        if classes == self.property("class"):
            return
        self.setProperty("class", classes)
        self.style().unpolish(self)
        self.style().polish(self)


class Board(QWidget):
    square_clicked = pyqtSignal(int, int)
    right_dragged = pyqtSignal(tuple, tuple)

    def __init__(self):
        super().__init__()
        self.setFixedSize(512, 512)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._drag_start = None
        grid = QGridLayout(self)
        grid.setSpacing(0)
        grid.setContentsMargins(0, 0, 0, 0)

        self.squares = {}
        for y in range(8):
            for x in range(8):
                square_button = Square(x, y)
                square_button.clicked.connect(lambda _, x=x, y=y: self.square_clicked.emit(x, y))
                grid.addWidget(square_button, y, x)
                self.squares[x, y] = square_button

    def _square_at(self, point):
        return next((p for p, square_button in self.squares.items()
                     if square_button.geometry().contains(point)), None)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._drag_start = self._square_at(event.pos())

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.RightButton or self._drag_start is None:
            return
        origin, self._drag_start = self._drag_start, None
        target = self._square_at(event.pos())
        if target is not None:
            self.right_dragged.emit(origin, target)

    def choose_promotion(self, x, y, color):
        """Pill above the board. Returns the piece type, or None if cancelled."""
        menu = QDialog(self, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WA_TranslucentBackground)

        pill = QFrame(menu)
        pill.setObjectName("pill")
        pill.setFixedSize(252, 72)
        pill.setStyleSheet(
            "#pill { background: #262626; border: 1px solid #525252; border-radius: 36px; }"
            "QPushButton { background: transparent; border: none; border-radius: 28px; }"
            "QPushButton:hover { background: #525252; }")

        row = QHBoxLayout(pill)
        row.setContentsMargins(8, 8, 8, 8)
        row.setSpacing(4)

        choice = []
        for piece_type in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT):
            button = QPushButton()
            button.setFixedSize(56, 56)
            button.setIcon(_icon(chess.Piece(piece_type, color)))
            button.setIconSize(QSize(44, 44))
            button.clicked.connect(lambda _, t=piece_type: (choice.append(t), menu.accept()))
            row.addWidget(button)

        menu.setFixedSize(pill.size())
        # centered, just above the board
        top_left = self.mapToGlobal(self.rect().topLeft())
        menu.move(top_left.x() + (self.width() - menu.width()) // 2,
                  top_left.y() - menu.height() - 8)
        menu.exec_()
        return choice[0] if choice else None

    def refresh(self, tab):
        for (x, y), square_button in self.squares.items():
            square_button.show_piece(tab[y][x])

    def highlight(self, selected, legal_targets):
        for position, square_button in self.squares.items():
            square_button.set_marked(position == selected)
            square_button.set_indicator(legal_targets.get(position))
