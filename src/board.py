import chess.svg
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtSvg import QSvgWidget
from PyQt5.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QWidget, QSizePolicy

CLARA = "bg-[#FFC267]"
ESCURA = "bg-[#C36C15]"
MARCADA = "bg-[#F6E05E]"
CANTOS = {(0, 0): "rounded-tl-lg", (7, 0): "rounded-tr-lg",
          (0, 7): "rounded-bl-lg", (7, 7): "rounded-br-lg"}

_SVG = b'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">%s</svg>'
PONTO = _SVG % b'<circle cx="50" cy="50" r="17" fill="#000" fill-opacity="0.25"/>'
ANEL = _SVG % (b'<circle cx="50" cy="50" r="46" fill="none" stroke="#000" '
               b'stroke-opacity="0.25" stroke-width="8"/>')


class Square(QPushButton):
    def __init__(self, x, y):
        super().__init__()
        self.cor = ESCURA if (x + y) % 2 else CLARA
        self.canto = CANTOS.get((x, y), "")
        self.simbolo = None
        self.setFixedSize(64, 64)
        self.setProperty("class", f"{self.cor} {self.canto}")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.imagem = QSvgWidget()
        self.imagem.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.imagem.hide()
        layout.addWidget(self.imagem)

        self.indicador = QSvgWidget(self)
        self.indicador.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.indicador.setGeometry(4, 4, 56, 56)
        self.indicador.hide()

    def mostrar(self, peca):
        simbolo = peca.symbol() if peca else None
        if simbolo == self.simbolo:
            return
        self.simbolo = simbolo
        if peca:
            self.imagem.load(chess.svg.piece(peca).encode("utf-8"))
        self.imagem.setVisible(peca is not None)

    def indicar(self, captura):
        if captura is not None:
            self.indicador.load(ANEL if captura else PONTO)
            self.indicador.raise_()
        self.indicador.setVisible(captura is not None)

    def marcar(self, ligada):
        classes = f"{MARCADA if ligada else self.cor} {self.canto}"
        if classes == self.property("class"):
            return
        self.setProperty("class", classes)
        self.style().unpolish(self)
        self.style().polish(self)


class Board(QWidget):
    casa_clicada = pyqtSignal(int, int)
    arraste_direito = pyqtSignal(tuple, tuple)

    def __init__(self):
        super().__init__()
        self.setFixedSize(512, 512)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._origem = None
        grade = QGridLayout(self)
        grade.setSpacing(0)
        grade.setContentsMargins(0, 0, 0, 0)


    def __init__(self):
        super().__init__()
        self._origem = None
        grade = QGridLayout(self)
        grade.setSpacing(0)
        grade.setContentsMargins(0, 0, 0, 0)

        self.casas = {}
        for y in range(8):
            for x in range(8):
                casa = Square(x, y)
                casa.clicked.connect(lambda _, x=x, y=y: self.casa_clicada.emit(x, y))
                grade.addWidget(casa, y, x)
                self.casas[x, y] = casa

    def _posicao(self, ponto):
        return next((p for p, casa in self.casas.items()
                     if casa.geometry().contains(ponto)), None)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._origem = self._posicao(event.pos())

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.RightButton or self._origem is None:
            return
        origem, self._origem = self._origem, None
        destino = self._posicao(event.pos())
        if destino is not None:
            self.arraste_direito.emit(origem, destino)

    def atualizar(self, tab):
        for (x, y), casa in self.casas.items():
            casa.mostrar(tab[y][x])

    def destacar(self, selecionada, destinos):
        for posicao, casa in self.casas.items():
            casa.marcar(posicao == selecionada)
            casa.indicar(destinos.get(posicao))