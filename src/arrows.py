import chess
from PyQt5.QtCore import QEvent, QLineF, QPointF, Qt
from PyQt5.QtGui import QColor, QPainter, QPolygonF
from PyQt5.QtWidgets import QWidget

class ArrowLayer(QWidget):
    def __init__(self, board_widget):
        super().__init__(board_widget)
        self.casas = board_widget.casas
        self.setas = []
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(board_widget.rect())
        board_widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self.resize(event.size())
        return False

    def mostrar(self, setas):
        """setas = [(casa_origem, casa_destino, cor), ...] no formato do chess."""
        self.setas = setas
        self.raise_()
        self.update()

    def _centro(self, square):
        posicao = (chess.square_file(square), 7 - chess.square_rank(square))
        return QPointF(self.casas[posicao].geometry().center())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)

        for origem, destino, cor in self.setas:
            inicio, fim = self._centro(origem), self._centro(destino)
            linha = QLineF(inicio, fim)
            if linha.length() == 0:
                continue
            frente = (fim - inicio) / linha.length()
            lado = QPointF(-frente.y(), frente.x())

            saida = inicio + frente * 20
            base = fim - frente * 24
            painter.setBrush(QColor(cor))
            painter.drawPolygon(QPolygonF([
                saida + lado * 5, base + lado * 5, base + lado * 15,
                fim,
                base - lado * 15, base - lado * 5, saida - lado * 5,
            ]))