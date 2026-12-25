import sys
import webbrowser
from pathlib import Path

import chess
from PyQt5.QtCore import QThread
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QHBoxLayout, QWidget,
    QVBoxLayout, QStackedLayout, QPushButton, QAction,
    QLabel
)

from animations import motion
from arrows import ArrowLayer
from board import Board
from Config import ConfigWindow
from engine import init, best_move, close
from gamelogic import game

AZUL, AMARELO, VERMELHO, VERDE = "#b03b82f6", "#90eab308", "#a0ef4444", "#a022c55e"
LARANJA = "#c0f97316"


class BestMoveThread(QThread):
    """Calcula o melhor lance sem travar a janela."""
    fen = None
    move = None

    def run(self):
        try:
            self.move = best_move(self.fen)
        except Exception as error:
            print(f"ERROR in engine: {error}")
            self.move = None


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KingLens")
        self.setProperty("class", "bg-neutral-900")
        self.user_arrows = []
        self.inspected = None

        self.criar_menu()
        self.config_window = ConfigWindow(parent=self)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.tabuleiro = Board()
        self.tabuleiro.atualizar(game.tab)
        self.tabuleiro.casa_clicada.connect(self.square_clicker_handler)
        self.tabuleiro.arraste_direito.connect(self.right_drag_handler)
        self.arrows = ArrowLayer(self.tabuleiro)

        self.finder = BestMoveThread(self)
        self.finder.finished.connect(self.update_arrows)
        QApplication.instance().aboutToQuit.connect(self.finder.wait)

        side_panel = QWidget()
        side_panel.setProperty("class", "bg-neutral-800 rounded-md")

        side_panel_layout = QVBoxLayout(side_panel)
        self.side_panel_content = QStackedLayout()
        side_panel_tabs = QHBoxLayout()

        self.warning = QLabel("Add an engine in Preferences -> Create Engine")
        self.warning.setProperty("class", "text-white")
        self.warning.setWordWrap(True)
        self.warning.setVisible(not init())
        side_panel_layout.addWidget(self.warning)

        button = QPushButton("Analyze")
        button.setProperty("class", "bg-neutral-700 text-white rounded-md py-2")
        button.clicked.connect(lambda: self.side_panel_content.setCurrentIndex(0))
        side_panel_tabs.addWidget(button)

        side_panel_layout.addLayout(side_panel_tabs)
        side_panel_layout.addLayout(self.side_panel_content)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(64)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.addWidget(self.tabuleiro)
        main_layout.addWidget(side_panel)

        self.update_arrows()

    def criar_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        self.about = QAction("About KingLens", self)
        self.about.triggered.connect(lambda: webbrowser.open("https://github.com/JPro561/KingLens"))

        self.open_config = QAction("Open Preferences", self)
        self.open_config.triggered.connect(self.open_preferences)
        self.open_config.setMenuRole(QAction.PreferencesRole)

        file_menu.addActions([self.about, self.open_config])

        analysis_menu = menubar.addMenu("Analysis")

        self.show_advantage_bar = QAction("Show Advantage Bar", self)
        self.show_advantage_bar.setCheckable(True)
        analysis_menu.addAction(self.show_advantage_bar)
        analysis_menu.addSeparator()

        arrows_menu = analysis_menu.addMenu("Arrows")

        def opcao(texto, marcada):
            action = QAction(texto, self)
            action.setCheckable(True)
            action.setChecked(marcada)
            action.toggled.connect(lambda _: self.update_arrows())
            arrows_menu.addAction(action)
            return action

        self.best_move_action = opcao("Best Move Arrows", True)
        self.prev_move_action = opcao("Previous Move Arrows", False)
        self.attackers_action = opcao("Attackers Arrows", True)
        self.defenders_action = opcao("Defenders Arrows", False)

    def square_clicker_handler(self, x, y):
        self.user_arrows.clear()
        self.inspected = None
        game.click(x, y)
        self.tabuleiro.atualizar(game.tab)
        self.tabuleiro.destacar(game.selected, game.destinos())
        self.update_arrows()

    def right_drag_handler(self, origem, destino):
        start = chess.square(origem[0], 7 - origem[1])
        end = chess.square(destino[0], 7 - destino[1])

        if start != end:
            if (start, end) in self.user_arrows:
                self.user_arrows.remove((start, end))
            else:
                self.user_arrows.append((start, end))
        else:
            piece = game.board.piece_at(start)
            self.inspected = start if piece and self.inspected != start else None
            game.selected = None
            marked = origem if self.inspected is not None else None
            self.tabuleiro.destacar(marked, {})

        self.update_arrows()

    def update_arrows(self):
        board = game.board
        setas = []

        if self.prev_move_action.isChecked() and board.move_stack:
            last = board.peek()
            setas.append((last.from_square, last.to_square, AMARELO))

        square = self.inspected
        if square is None and game.selected is not None:
            x, y = game.selected
            square = chess.square(x, 7 - y)

        if square is not None:
            color = board.color_at(square)
            inspecting = self.inspected is not None
            if inspecting or self.attackers_action.isChecked():
                setas += [(a, square, VERMELHO) for a in board.attackers(not color, square)]
            if inspecting or self.defenders_action.isChecked():
                setas += [(d, square, AZUL) for d in board.attackers(color, square)]

        if self.best_move_action.isChecked():
            fen = board.fen()
            if self.finder.fen == fen and not self.finder.isRunning():
                if self.finder.move:
                    move = self.finder.move
                    setas.append((move.from_square, move.to_square, VERDE))
            elif not self.finder.isRunning():
                self.finder.fen = fen
                self.finder.start()

        setas += [(a, b, LARANJA) for a, b in self.user_arrows]
        self.arrows.mostrar(setas)

    def open_preferences(self):
        if self.config_window.exec_():
            self.finder.wait()
            self.warning.setVisible(not init())
            self.finder.fen = None
            self.update_arrows()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    css = Path(__file__).with_name("style.qss")
    app.setStyleSheet(css.read_text(encoding="utf-8"))
    motion(app)

    janela = MainWindow()
    janela.show()

    app.aboutToQuit.connect(close)

    janela.raise_()
    janela.activateWindow()

    sys.exit(app.exec_())