import sys
import webbrowser
from math import exp
from pathlib import Path
from threading import Event

import chess
from PyQt5.QtCore import QThread, QSettings, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QHBoxLayout, QWidget,
    QVBoxLayout, QStackedLayout, QPushButton, QAction,
    QLabel, QMessageBox, QShortcut
)

from animations import motion
from arrows import ArrowLayer
from board import Board
from Config import ConfigWindow
from engine import init, analyze_live, close
from gamelogic import game, GameLogic
from helper_widgets import AdvantageBar
from move_labels import ClassificationLabel
from explanation import explain

BLUE, YELLOW, RED, GREEN = "#b03b82f6", "#90eab308", "#a0ef4444", "#a022c55e"
ORANGE = "#c0f97316"

def resource_path(relative_path: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path

class LiveAnalysisThread(QThread):
    updated = pyqtSignal(int, float, object, int, str, object)

    def __init__(self, search_id, fen, parent=None):
        super().__init__(parent)
        self.search_id = search_id
        self.fen = fen
        self.stop_flag = Event()

    def run(self):
        try:
            for win_pct, move, depth, eval_text, mate_in in analyze_live(self.fen, self.stop_flag):
                if self.stop_flag.is_set():
                    break
                self.updated.emit(self.search_id, win_pct, move, depth, eval_text, mate_in)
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

        self.engine_color = None
        self.engine_played_search_id = -1

        self.current_win_pct = 50.0
        self.current_best_move = None
        self.current_depth = 0

        self.played_best = False
        self.prev_win_pct = None
        self.prev_turn = None
        self.prev_best_move = None

        self.create_menu()
        self.config_window = ConfigWindow(parent=self)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.board_widget = Board()
        self.board_widget.refresh(game.tab)
        self.board_widget.square_clicked.connect(self.square_clicker_handler)
        self.board_widget.right_dragged.connect(self.right_drag_handler)
        self.arrows = ArrowLayer(self.board_widget)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        board_wrapper = QWidget()
        board_wrapper.setFixedWidth(512)

        self.advantage_bar = AdvantageBar()
        self.advantage_bar.setFixedWidth(512)
        self.advantage_bar.setVisible(self.show_advantage_bar.isChecked())

        board_layout = QVBoxLayout(board_wrapper)
        board_layout.setContentsMargins(0, 0, 0, 0)
        board_layout.setSpacing(12)
        board_layout.addWidget(self.board_widget)
        board_layout.addWidget(self.advantage_bar)

        left_layout.addWidget(board_wrapper, 0, Qt.AlignCenter)

        side_panel = QWidget()
        side_panel.setProperty("class", "bg-neutral-800 rounded-lg")
        side_panel_layout = QVBoxLayout(side_panel)
        self.side_panel_content = QStackedLayout()

        analyze_page = QWidget()
        analyze_layout = QVBoxLayout(analyze_page)

        self.classification = ClassificationLabel()
        analyze_layout.addWidget(self.classification)
        self.engine_label = self.add_info_label(analyze_layout, "Selected engine:")
        self.best_move_label = self.add_info_label(analyze_layout, "Best move:")
        self.last_move_label = self.add_info_label(analyze_layout, "Last move:")
        self.move_accuracy_label = self.add_info_label(analyze_layout, "Move accuracy:")
        self.win_label = self.add_info_label(analyze_layout, "Win%:")
        self.depth_label = self.add_info_label(analyze_layout, "Engine depth:")
        analyze_layout.addStretch()
        self.explation_label = self.add_info_label(analyze_layout, "Move Explanation:\n")
        self.explation_label.setWordWrap(True)
        self.side_panel_content.addWidget(analyze_page)

        side_panel_tabs = QHBoxLayout()
        button = QPushButton("Analyze")
        button.setProperty("class", "bg-neutral-700 text-white rounded-md py-2 px-10")
        button.clicked.connect(lambda: self.side_panel_content.setCurrentIndex(0))
        side_panel_tabs.addWidget(button)

        side_panel_layout.addLayout(side_panel_tabs)
        side_panel_layout.addLayout(self.side_panel_content)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(40)
        main_layout.setContentsMargins(40, 72, 40, 40)
        main_layout.addWidget(left_panel, 1)
        main_layout.addWidget(side_panel, 1)

        self.create_shortcuts()
        self.connect_engine()
        self.update_arrows()

    def add_info_label(self, layout, text):
        label = QLabel(text)
        label.setProperty("class", "text-white font-normal")
        layout.addWidget(label)
        return label

    def create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")

        separator = QAction()
        separator.setSeparator(True)

        self.about = QAction("About KingLens", self)
        self.about.triggered.connect(lambda: webbrowser.open("https://github.com/getKingLens/KingLens"))

        self.open_config = QAction("Preferences", self)
        self.open_config.triggered.connect(self.open_preferences)
        self.open_config.setMenuRole(QAction.PreferencesRole)

        file_menu.addActions([self.about, self.open_config])

        self.new_game_action = file_menu.addAction("New Game")
        self.new_game_action.triggered.connect(self.init_game)

        self.new_game_white_action = file_menu.addAction("New Game versus Engine (you as white)")
        self.new_game_white_action.triggered.connect(lambda: self.init_game_engine("white"))

        self.new_game_black_action = file_menu.addAction("New Game versus Engine (you as black)")
        self.new_game_black_action.triggered.connect(lambda: self.init_game_engine("black"))

        file_menu.addSeparator()

        self.undo_action = file_menu.addAction("Undo move")
        self.undo_action.triggered.connect(game.undo_move)
        self.redo_action = file_menu.addAction("Redo move")
        self.redo_action.triggered.connect(game.redo_move)

        analysis_menu = menubar.addMenu("Analysis")

        self.show_advantage_bar = QAction("Show Advantage Bar", self)
        self.show_advantage_bar.setCheckable(True)
        self.show_advantage_bar.setChecked(self.settings.value("menubar_advantage_bar_action", True, type=bool))
        self.show_advantage_bar.toggled.connect(self.show_advantage_bar_func)
        analysis_menu.addAction(self.show_advantage_bar)
        analysis_menu.addSeparator()

        arrows_menu = analysis_menu.addMenu("Arrows")

        def add_option(text, key, default):
            action = QAction(text, self)
            action.setCheckable(True)
            action.setChecked(self.settings.value(key, default, type=bool))
            action.toggled.connect(lambda checked: self.on_arrow_option_toggled(key, checked))
            arrows_menu.addAction(action)
            return action

        self.best_move_action = add_option("Best Move Arrows", "menubar_arrow_best_move_action", True)
        self.prev_move_action = add_option("Previous Move Arrows", "menubar_arrow_previous_move_action", False)
        self.attackers_action = add_option("Attackers Arrows", "menubar_arrow_attackers_action", True)
        self.defenders_action = add_option("Defenders Arrows", "menubar_arrow_defenders_action", False)

    def _reset_board_state(self):
        fresh = GameLogic()
        game.__dict__.update(fresh.__dict__)

        self.user_arrows.clear()
        self.inspected = None
        self.prev_win_pct = None
        self.prev_turn = None
        self.prev_best_move = None
        self.played_best = False
        self.current_win_pct = 50.0
        self.current_best_move = None
        self.current_depth = 0
        self.engine_played_search_id = -1

        self.board_widget.refresh(game.tab)
        self.board_widget.highlight(None, {})
        self.move_accuracy_label.setText("Move accuracy:")
        self.explation_label.setText("Move Explanation:\n")
        self.classification.clear()
        self.last_move_label.setText("Last move:")
        self.best_move_label.setText("Best move:")
        self.win_label.setText("Win%:")
        self.depth_label.setText("Engine depth:")
        self.advantage_bar.set_value(50.0, "0.0")

    def init_game(self):
        self.engine_color = None
        self._reset_board_state()
        self.start_analysis()
        self.update_arrows()

    def init_game_engine(self, player_color: str):
        if not self.settings.value("last_engine", "", type=str):
            QMessageBox.warning(
                self, "KingLens",
                "No engine detected.\nAdd one in Preferences -> Create Engine."
            )
            return

        self.engine_color = chess.BLACK if player_color == "white" else chess.WHITE
        self._reset_board_state()
        self.start_analysis()
        self.update_arrows()

    def _play_engine_move(self, move: chess.Move):
        if move not in game.board.legal_moves:
            return

        fen_before = game.board.fen()
        turn_before = game.board.turn
        win_before = self.current_win_pct
        best_before = self.current_best_move

        previous = game.board.copy()
        game.board.push(move)
        if hasattr(game, "redo_stack"):
            game.redo_stack.clear()
        if hasattr(game, "sync_tab"):
            game.sync_tab()
        else:
            fresh_tab = [[None] * 8 for _ in range(8)]
            for sq, piece in game.board.piece_map().items():
                r = 7 - chess.square_rank(sq)
                c = chess.square_file(sq)
                fresh_tab[r][c] = piece
            game.tab = fresh_tab

        if game.board.fen() != fen_before:
            self.board_widget.refresh(game.tab)
            self.board_widget.highlight(None, {})
            self.last_move_label.setText(f"Last move: {previous.san(move)}")
            self.prev_win_pct = win_before
            self.prev_turn = turn_before
            self.prev_best_move = best_before
            self.played_best = True
            self.start_analysis()
            self.update_arrows()

    def create_shortcuts(self):
        for key, action in (
            ("Left", game.undo_move),
            ("Right", game.redo_move),
            ("Up", game.go_to_start),
            ("Down", game.go_to_end)
        ):
            QShortcut(QKeySequence(key), self).activated.connect(
                lambda action=action: self.navigate(action)
            )

    def navigate(self, action):
        fen = game.board.fen()
        action()
        if game.board.fen() == fen:
            return

        self.board_widget.refresh(game.tab)
        self.board_widget.highlight(None, {})
        self.user_arrows.clear()
        self.inspected = None
        self.prev_win_pct = None
        self.prev_best_move = None
        self.move_accuracy_label.setText("Move accuracy:")
        self.explation_label.setText("Move Explanation:\n")
        self.classification.clear()
        self.last_move_label.setText("Last move:")
        self.start_analysis()
        self.update_arrows()

    def connect_engine(self):
        if init():
            self.start_analysis()
            return
        QMessageBox.warning(
            self,
            "KingLens",
            "No engine detected.\nAdd one in Preferences -> Create Engine."
        )

    def stop_analysis(self):
        threads = list(self._old_threads)
        if self.analyzer:
            threads.append(self.analyzer)
        for thread in threads:
            thread.stop_async()
            thread.wait()

    def start_analysis(self):
        self.search_id += 1
        if self.analyzer:
            old = self.analyzer
            old.stop_async()
            self._old_threads.append(old)
            old.finished.connect(
                lambda t=old: self._old_threads.remove(t) if t in self._old_threads else None
            )

        self.current_best_move = None
        self.current_depth = 0
        self.best_move_label.setText("Best move:")

        thread = LiveAnalysisThread(self.search_id, game.board.fen(), self)
        thread.updated.connect(self.on_engine_update)
        self.analyzer = thread
        thread.start()

    def on_engine_update(self, search_id, win_pct, move, depth, eval_text, mate_in):
        if search_id != self.search_id:
            return

        self.engine_label.setText(
            f"Selected engine: {self.settings.value('last_engine', '', type=str)}"
        )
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

        if self.prev_win_pct is not None and self.prev_turn != self.engine_color:
            accuracy = self.calc_accuracy_from_win(self.prev_win_pct, win_pct, self.prev_turn)
            self.move_accuracy_label.setText(f"Move accuracy: {accuracy:.1f}%")
            self.classification.show_result(accuracy, self.played_best)
            text = explain(game.board, accuracy, mate_in, self.prev_best_move)
            self.explation_label.setText(f"Move Explanation:\n{text}")

        if move != self.current_best_move:
            self.current_best_move = move
            if move and move in game.board.legal_moves:
                self.best_move_label.setText(f"Best move: {game.board.san(move)} (d{depth})")
            elif win_pct == 100.0 or win_pct == 0.0:
                self.best_move_label.setText("Best move: none (checkmate)")
            else:
                self.best_move_label.setText("Best move:")
            self.update_arrows()

        if (
            self.engine_color is not None
            and game.board.turn == self.engine_color
            and not game.board.is_game_over()
            and move in game.board.legal_moves
            and depth >= 10
            and self.engine_played_search_id != search_id
        ):
            self.engine_played_search_id = search_id
            QTimer.singleShot(150, lambda m=move: self._play_engine_move(m))

    def square_clicker_handler(self, x, y):
        if self.engine_color is not None and game.board.turn == self.engine_color:
            return

        fen_before = game.board.fen()
        turn_before = game.board.turn
        win_before = self.current_win_pct
        best_before = self.current_best_move

        self.user_arrows.clear()
        self.inspected = None
        game.click(x, y, self.board_widget.choose_promotion)
        self.board_widget.refresh(game.tab)
        self.board_widget.highlight(game.selected, game.legal_targets())

        if game.board.fen() != fen_before:
            played = game.board.peek()
            previous = game.board.copy()
            previous.pop()
            self.last_move_label.setText(f"Last move: {previous.san(played)}")

            self.prev_win_pct = win_before
            self.prev_turn = turn_before
            self.prev_best_move = best_before
            self.played_best = played == best_before
            self.move_accuracy_label.setText("Move accuracy:")
            self.explation_label.setText("Move Explanation:\n")
            self.classification.clear()
            self.start_analysis()

        self.update_arrows()

    def right_drag_handler(self, origin, target):
        start = chess.square(origin[0], 7 - origin[1])
        end = chess.square(target[0], 7 - target[1])

        if start != end:
            if (start, end) in self.user_arrows:
                self.user_arrows.remove((start, end))
            else:
                self.user_arrows.append((start, end))
            piece = game.board.piece_at(start)
            self.inspected = start if piece and self.inspected != start else None
            game.selected = None
            marked = origin if self.inspected is not None else None
            self.board_widget.highlight(marked, {})

        self.update_arrows()

    def update_arrows(self):
        board = game.board
        arrow_list = []

        if self.prev_move_action.isChecked() and board.move_stack:
            last = board.peek()
            arrow_list.append((last.from_square, last.to_square, YELLOW))

        square = self.inspected
        if square is None and game.selected is not None:
            x, y = game.selected
            square = chess.square(x, 7 - y)

        if square is not None and board.piece_at(square) is not None:
            color = board.color_at(square)
            inspecting = self.inspected is not None
            if inspecting or self.attackers_action.isChecked():
                arrow_list += [(a, square, RED) for a in board.attackers(not color, square)]
            if inspecting or self.defenders_action.isChecked():
                arrow_list += [(d, square, BLUE) for d in board.attackers(color, square)]

        if self.best_move_action.isChecked() and self.current_best_move:
            move = self.current_best_move
            arrow_list.append((move.from_square, move.to_square, GREEN))

        arrow_list += [(a, b, ORANGE) for a, b in self.user_arrows]
        self.arrows.set_arrows(arrow_list)

    def open_preferences(self):
        if self.config_window.exec_():
            self.stop_analysis()
            self.connect_engine()
            self.update_arrows()

    def on_arrow_option_toggled(self, key, checked):
        self.settings.setValue(key, checked)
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
        self.stop_analysis()
        close()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    css = resource_path("style.qss")
    if css.exists():
        app.setStyleSheet(css.read_text(encoding="utf-8"))
    motion(app)

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()

    sys.exit(app.exec_())

