import sys
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

app = QApplication(sys.argv)
app.setStyle("macos")

janela = QWidget()
janela.setProperty("class", "bg-zinc-950")
layout = QVBoxLayout(janela)

titulo = QLabel("Olá!")
titulo.setProperty("class", "text-white text-2xl font-bold")
layout.addWidget(titulo)

botao = QPushButton("Confirmar")
botao.setProperty("class", "bg-blue-600 hover:bg-blue-500 text-white rounded-lg px-4 py-2")
layout.addWidget(botao)

#css = Path(__file__).with_name("style.qtcss")
#app.setStyleSheet(css.read_text(encoding="utf-8"))

janela.show()
sys.exit(app.exec_())