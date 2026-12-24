import sys
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QHBoxLayout, QWidget, 
    QVBoxLayout, QStackedLayout, QPushButton, QAction
)
from gamelogic import game
from animations import motion
from board import Board

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KingLens")
        self.setProperty("class", "bg-neutral-900")

        self.criar_menu()

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Adicionado 'self.' para funcionar dentro de ao_clicar()
        self.tabuleiro = Board()
        self.tabuleiro.setProperty("class", "rounded-md")
        self.tabuleiro.atualizar(game.tab)
        self.tabuleiro.casa_clicada.connect(self.ao_clicar)

        side_panel = QWidget()
        side_panel.setProperty("class", "bg-neutral-800 rounded-md")

        side_panel_layout = QVBoxLayout(side_panel)
        self.side_panel_content = QStackedLayout()
        side_panel_tabs = QHBoxLayout()

        button = QPushButton("Analyze")
        button.pressed.connect(lambda: self.side_panel_content.setCurrentIndex(0))
        side_panel_tabs.addWidget(button)

        side_panel_layout.addLayout(side_panel_tabs)
        side_panel_layout.addLayout(self.side_panel_content)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(64)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.addWidget(self.tabuleiro)
        main_layout.addWidget(side_panel)

    def criar_menu(self):
        menubar = self.menuBar()
        analysis_menu = menubar.addMenu("Analysis")
        engine_submenu = analysis_menu.addMenu("Arrows")

        self.best_move_action = QAction("Best Move Arrows", self)
        self.best_move_action.setCheckable(True)
        self.best_move_action.setChecked(True)
        engine_submenu.addAction(self.best_move_action)
        self.prev_move_action = QAction("Previous Move Arrows", self)
        self.prev_move_action.setCheckable(True)
        self.prev_move_action.setChecked(False)
        engine_submenu.addAction(self.prev_move_action)
        self.attackers_action = QAction("Attackers Arrows", self)
        self.attackers_action.setCheckable(True)
        self.attackers_action.setChecked(True)
        engine_submenu.addAction(self.attackers_action)
        self.defenders_action = QAction("Defenders Arrows", self)
        self.defenders_action.setCheckable(True)
        self.defenders_action.setChecked(False)
        engine_submenu.addAction(self.defenders_action)

    def ao_clicar(self, x, y):
        game.click(x, y, self.tabuleiro)
        self.tabuleiro.atualizar(game.tab)
        for posicao, casa in self.tabuleiro.casas.items():
            casa.marcar(posicao == game.selected)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    css = Path(__file__).with_name("style.qss")
    app.setStyleSheet(css.read_text(encoding="utf-8"))
    motion(app)
    app.setStyleSheet(app.styleSheet())

    janela = MainWindow()
    janela.show()
    
    janela.raise_()
    janela.activateWindow()

    sys.exit(app.exec_())
