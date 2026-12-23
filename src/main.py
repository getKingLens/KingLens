import sys
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QWidget, QGridLayout, QPushButton
from PyQt5.QtSvg import QSvgWidget
from gamelogic import game
import chess.svg
from animations import motion

app = QApplication(sys.argv)
app.setStyle("Fusion")
css = Path(__file__).parent / "style.qtcss"
app.setStyleSheet(css.read_text(encoding="utf-8"))
motion(app)

janela = QWidget()
janela.setProperty("class", "bg-neutral-900")

tabuleiro = QGridLayout()
tabuleiro.setSpacing(0)

for y in range(8):
    for x in range(8):
        dark = (x + y) % 2 != 0
        peca = game.tab[y][x]

        casa = QPushButton()
        casa.setFixedSize(64, 64)
        casa.setProperty("class", "bg-[#C36C15]" if dark else "bg-[#FFC267]")

        if peca is not None:
            layout_casa = QHBoxLayout(casa)
            layout_casa.setContentsMargins(4, 4, 4, 4)
            peca_img = QSvgWidget()
            peca_img.load(chess.svg.piece(peca).encode("utf-8"))
            layout_casa.addWidget(peca_img)

        tabuleiro.addWidget(casa, y, x)

main = QHBoxLayout()
main.addLayout(tabuleiro)

janela.setLayout(main)
janela.show()
sys.exit(app.exec_())
