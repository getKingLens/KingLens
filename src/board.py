import chess.svg
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtSvg import QSvgWidget
from PyQt5.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QWidget

CLARA = "bg-[#FFC267]"
ESCURA = "bg-[#C36C15]"
MARCADA = "bg-[#F6E05E]"
CANTOS = {(0, 0): "rounded-tl-lg", (7, 0): "rounded-tr-lg",
          (0, 7): "rounded-bl-lg", (7, 7): "rounded-br-lg"}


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

    def mostrar(self, peca):
        simbolo = peca.symbol() if peca else None
        if simbolo == self.simbolo:
            return
        self.simbolo = simbolo
        if peca:
            self.imagem.load(chess.svg.piece(peca).encode("utf-8"))
        self.imagem.setVisible(peca is not None)

    def marcar(self, ligada):
        cor = MARCADA if ligada else self.cor
        self.setProperty("class", f"{cor} {self.canto}")
        self.style().unpolish(self)
        self.style().polish(self)


class Board(QWidget):
    casa_clicada = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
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

    def atualizar(self, tab):
        for (x, y), casa in self.casas.items():
            casa.mostrar(tab[y][x])