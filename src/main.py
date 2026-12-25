import sys
import webbrowser
from pathlib import Path
from threading import Event
import chess
from PyQt5.QtCore import QThread, QSettings, pyqtSignal, Qt
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QHBoxLayout, QWidget,
    QVBoxLayout, QStackedLayout, QPushButton, QAction,
    QLabel, QMessageBox
)
from PyQt5.QtGui import QIcon
from helper_widgets import AdvantageBar
from animations import motion
from arrows import ArrowLayer
from board import Board
from Config import ConfigWindow
from engine import init, analyze_live, close
from gamelogic import game
from math import exp
from move_labels import ClassificationLabel

AZUL, AMARELO, VERMELHO, VERDE = "#b03b82f6", "#90eab308", "#a0ef4444", "#a022c55e"
LARANJA = "#c0f97316"

class LiveAnalysisThread(QThread):
    updated = pyqtSignal(int, float, object, int, str)

    def __init__(self, search_id, fen, parent=None):
        super().__init__(parent)
        self.search_id = search_id
        self.fen = fen
        self.stop_flag = Event()

    def run(self):
        try:
            for win_pct, move, depth, eval_text in analyze_live(self.fen, self.stop_flag):
                if self.stop_flag.is_set():
                    break
                self.updated.emit(self.search_id, win_pct, move, depth, eval_text)
        except Exception as error:
            print(f"ERROR in engine: {error}")

    def stop_async(self):
        self.stop_flag.set()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KingLens")
        self.resize(1200, 700)
        self.setProperty("class", "bg-neutral-900")
        self.settings = QSettings("JProMi", "KingLens")
        self.user_arrows = []
        self.inspected = None

        self.search_id = 0
        self.analyzer = None
        self._old_threads = []

        self.current_win_pct = 50.0
        self.current_best_move = None
        self.current_depth = 0

        self.played_best = False
        self.prev_win_pct = None
        self.prev_turn = None

        self.criar_menu()
        self.config_window = ConfigWindow(parent=self)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.tabuleiro = Board()
        self.tabuleiro.atualizar(game.tab)
        self.tabuleiro.casa_clicada.connect(self.square_clicker_handler)
        self.tabuleiro.arraste_direito.connect(self.right_drag_handler)
        self.arrows = ArrowLayer(self.tabuleiro)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        board_wrapper = QWidget()
        board_wrapper.setFixedWidth(512)

        self.advantage_bar = AdvantageBar()
        self.advantage_bar.setFixedWidth(512)
        self.advantage_bar.setVisible(self.show_advantage_bar.isChecked())

        self.tabuleiro_cont = QVBoxLayout(board_wrapper)
        self.tabuleiro_cont.setContentsMargins(0, 0, 0, 0)
        self.tabuleiro_cont.setSpacing(12)
        self.tabuleiro_cont.addWidget(self.tabuleiro)
        self.tabuleiro_cont.addWidget(self.advantage_bar)

        left_layout.addWidget(board_wrapper, 0, Qt.AlignCenter)

        side_panel = QWidget()
        side_panel.setProperty("class", "bg-neutral-800 rounded-lg")

        side_panel_layout = QVBoxLayout(side_panel)
        self.side_panel_content = QStackedLayout()

        analyze_page = QWidget()
        analyze_layout = QVBoxLayout(analyze_page)

        self.engine_label = QLabel("Selected engine:")
        self.engine_label.setProperty("class", "text-white font-normal")
        self.best_move_label = QLabel("Best move:")
        self.best_move_label.setProperty("class", "text-white font-normal")
        self.last_move_label = QLabel("Last move:")
        self.last_move_label.setProperty("class", "text-white font-normal")
        self.move_accuracy_label = QLabel("Move accuracy:")
        self.move_accuracy_label.setProperty("class", "text-white font-normal")
        self.win_label = QLabel("Win%:")
        self.win_label.setProperty("class", "text-white font-normal")
        self.depth_label = QLabel("Engine depth:")
        self.depth_label.setProperty("class", "text-white font-normal")
        self.classification = ClassificationLabel()
        analyze_layout.addWidget(self.classification)
        analyze_layout.addWidget(self.engine_label)
        analyze_layout.addWidget(self.best_move_label)
        analyze_layout.addWidget(self.last_move_label)
        analyze_layout.addWidget(self.move_accuracy_label)
        analyze_layout.addWidget(self.win_label)
        analyze_layout.addWidget(self.depth_label)
        analyze_layout.addStretch()
        self.undo_button = QPushButton()
        self.undo_button.setIcon(QIcon("assets/icons/undo.svg"))
        self.undo_button.setProperty("class", "bg-transparent border-0 p-0")
        self.redo_button = QPushButton()
        self.redo_button.setIcon(QIcon("assets/icons/redo.svg"))
        self.redo_button.setProperty("class", "bg-transparent border-0 p-0")
        analyze_layout.addWidget(self.undo_button)
        analyze_layout.addWidget(self.redo_button)

        self.side_panel_content.addWidget(analyze_page)

        side_panel_tabs = QHBoxLayout()

        engine_ok = init()

        button = QPushButton("Analyze")
        button.setProperty("class", "bg-neutral-700 text-white rounded-md py-2 px-10")
        button.clicked.connect(lambda: self.side_panel_content.setCurrentIndex(0))
        side_panel_tabs.addWidget(button)

        side_panel_layout.addLayout(side_panel_tabs)
        side_panel_layout.addLayout(self.side_panel_content)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(40)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.addWidget(left_panel, 1)
        main_layout.addWidget(side_panel, 1)

        if engine_ok:
            self.start_analysis()

        if not engine_ok:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Warning)
            msg.setWindowTitle("KingLens")
            msg.setText("No engine detected")
            msg.setInformativeText("Add an engine in Preferences -> Create Engine.")
            msg.exec_()

        self.update_arrows()

    def criar_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        self.about = QAction("About KingLens", self)
        self.about.triggered.connect(lambda: webbrowser.open("https://github.com/getKingLens/KingLens"))

        self.open_config = QAction("Preferences", self)
        self.open_config.triggered.connect(self.open_preferences)
        self.open_config.setMenuRole(QAction.PreferencesRole)

        file_menu.addActions([self.about, self.open_config])

        file_menu = menubar.addMenu("File")

        self.new_game_action = file_menu.addAction("New Game")
        self.new_game_action = file_menu.addAction("New Game versus Engine (you as white)")
        self.new_game_action = file_menu.addAction("New Game versus Engine (you as black)")

        analysis_menu = menubar.addMenu("Analysis")

        self.show_advantage_bar = QAction("Show Advantage Bar", self)
        self.show_advantage_bar.setCheckable(True)
        self.show_advantage_bar.setChecked(self.settings.value("menubar_advantage_bar_action", True, type=bool))
        self.show_advantage_bar.toggled.connect(self.show_advantage_bar_func)
        analysis_menu.addAction(self.show_advantage_bar)
        analysis_menu.addSeparator()

        arrows_menu = analysis_menu.addMenu("Arrows")

        def opcao(texto, chave, padrao):
            action = QAction(texto, self)
            action.setCheckable(True)
            action.setChecked(self.settings.value(chave, padrao, type=bool))
            action.toggled.connect(lambda checked: self.on_arrow_option_toggled(chave, checked))
            arrows_menu.addAction(action)
            return action

        self.best_move_action = opcao("Best Move Arrows", "menubar_arrow_best_move_action", True)
        self.prev_move_action = opcao("Previous Move Arrows", "menubar_arrow_previous_move_action", False)
        self.attackers_action = opcao("Attackers Arrows", "menubar_arrow_attackers_action", True)
        self.defenders_action = opcao("Defenders Arrows", "menubar_arrow_defenders_action", False)

    def start_analysis(self):
        self.search_id += 1
        if self.analyzer:
            old = self.analyzer
            old.stop_async()
            self._old_threads.append(old)
            old.finished.connect(lambda t=old: self._old_threads.remove(t) if t in self._old_threads else None)

        self.current_best_move = None
        self.current_depth = 0
        self.best_move_label.setText("Best move:")

        thread = LiveAnalysisThread(self.search_id, game.board.fen(), self)
        thread.updated.connect(self.on_engine_update)
        self.analyzer = thread
        thread.start()

    def on_engine_update(self, search_id, win_pct, move, depth, eval_text):
        if search_id != self.search_id:
            return
        
        self.engine_label.setText(f"Selected engine: {self.settings.value('last_engine', '', type=str)}")
        win_text = "white with advantage" if win_pct > 50 else "black with advantage"
        if win_pct < 1.0:
            win_text = "black almost winning"
        elif win_pct > 99.0:
            win_text = "white almost winning"
        if win_pct == 0.0:
            win_text = "black wins"
        elif win_pct == 100.0:
            win_text = "white wins"
        
        self.win_label.setText(f"Win%: {win_pct:.3f}% ({win_text})")
        self.depth_label.setText(f"Engine depth: {depth}")
        self.current_win_pct = win_pct
        self.current_depth = depth
        self.advantage_bar.set_value(win_pct, eval_text)

        if self.prev_win_pct is not None:
            acc = self.calc_accuracy_from_win(self.prev_win_pct, win_pct, self.prev_turn)
            self.move_accuracy_label.setText(f"Move accuracy: {acc:.1f}%")
            self.classification.show_result(acc, self.played_best)

        if move != self.current_best_move:
            self.current_best_move = move
            if move and move in game.board.legal_moves:
                self.best_move_label.setText(f"Best move: {game.board.san(move)} (d{depth})")
            elif win_pct == 100.0 or win_pct == 0.0:
                self.best_move_label.setText("Best move: none (checkmate)")
            else:
                self.best_move_label.setText("Best move:")
            self.update_arrows()

    def square_clicker_handler(self, x, y):
        fen_antes = game.board.fen()
        turno_antes = game.board.turn
        win_antes = self.current_win_pct
        best_antes = self.current_best_move

        self.user_arrows.clear()
        self.inspected = None
        game.click(x, y)
        self.tabuleiro.atualizar(game.tab)
        self.tabuleiro.destacar(game.selected, game.destinos())

        if game.board.fen() != fen_antes:
            lance = game.board.peek()
            anterior = game.board.copy()
            anterior.pop()
            self.last_move_label.setText(f"Last move: {anterior.san(lance)}")

            self.prev_win_pct = win_antes
            self.prev_turn = turno_antes
            self.played_best = lance == best_antes
            self.move_accuracy_label.setText("Move accuracy:")
            self.classification.clear()
            self.start_analysis()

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

        if square is not None and board.piece_at(square) is not None:
            color = board.color_at(square)
            inspecting = self.inspected is not None
            if inspecting or self.attackers_action.isChecked():
                setas += [(a, square, VERMELHO) for a in board.attackers(not color, square)]
            if inspecting or self.defenders_action.isChecked():
                setas += [(d, square, AZUL) for d in board.attackers(color, square)]

        if self.best_move_action.isChecked() and self.current_best_move:
            move = self.current_best_move
            setas.append((move.from_square, move.to_square, VERDE))

        setas += [(a, b, LARANJA) for a, b in self.user_arrows]
        self.arrows.mostrar(setas)

    def open_preferences(self):
        if self.config_window.exec_():
            if self.analyzer:
                self.analyzer.stop_async()
                self.analyzer.wait()
            for t in list(self._old_threads):
                t.stop_async()
                t.wait()

            engine_ok = init()
            if not engine_ok:
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Warning)
                msg.setWindowTitle("KingLens")
                msg.setText("No engine detected")
                msg.setInformativeText("Add an engine in Preferences -> Create Engine.")
                msg.exec_()
            else:
                self.start_analysis()
            self.update_arrows()

    def on_arrow_option_toggled(self, chave, checked):
        self.settings.setValue(chave, checked)
        self.update_arrows()

    def show_advantage_bar_func(self, checked):
        self.settings.setValue("menubar_advantage_bar_action", checked)
        self.advantage_bar.setVisible(checked)
    
    def calc_accuracy_from_win(self, win_before, win_after, turn_before: chess.Color):
        loss = win_before - win_after
        if turn_before == chess.BLACK:
            loss = -loss

        accuracy = 103.1668 * exp(-0.04354 * max(0.0, loss)) - 3.1669
        return max(0.0, min(100.0, accuracy))


    def closeEvent(self, event):
        if self.analyzer:
            self.analyzer.stop_async()
            self.analyzer.wait()
        for t in list(self._old_threads):
            t.stop_async()
            t.wait()
        close()
        super().closeEvent(event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    css = Path(__file__).with_name("style.qss")
    app.setStyleSheet(css.read_text(encoding="utf-8"))
    motion(app)

    janela = MainWindow()
    janela.show()

    janela.raise_()
    janela.activateWindow()

    sys.exit(app.exec_())
