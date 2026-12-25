from json import loads as json_loads
from math import exp

import chess
import chess.engine
from PyQt5.QtCore import QSettings

engine = None

def init():
    global engine
    close()

    settings = QSettings("JProMi", "KingLens")
    name = settings.value("last_engine", "", type=str)
    engines = json_loads(settings.value("engines", "[]", type=str))
    path = next((e["path"] for e in engines if e["name"] == name), None)
    
    if not path:
        return False

    try:
        engine = chess.engine.SimpleEngine.popen_uci(path)
    except Exception as error:
        print(f"ERROR opening engine: {error}")
        return False
    return True


def close():
    global engine
    if engine:
        try:
            engine.quit()
        except Exception:
            pass
        engine = None


def best_move(fen, depth=15):
    board = chess.Board(fen)
    if not engine or board.is_game_over():
        return None
    return engine.play(board, chess.engine.Limit(depth=depth)).move


def advantage(fen, depth=15):
    board = chess.Board(fen)
    if board.is_checkmate():
        return 0.0 if board.turn == chess.WHITE else 100.0
    if board.is_game_over():
        return 50.0
    if not engine:
        return None

    info = engine.analyse(board, chess.engine.Limit(depth=depth))
    centipawns = info["score"].white().score(mate_score=10000)
    return 50 + 50 * (2 / (1 + exp(-0.00368208 * centipawns)) - 1)


def move_accuracy(fen_before, fen_after, depth=15):
    before = advantage(fen_before, depth)
    after = advantage(fen_after, depth)
    if before is None or after is None:
        return None

    loss = before - after
    if chess.Board(fen_before).turn == chess.BLACK:
        loss = -loss

    accuracy = 103.1668 * exp(-0.04354 * max(0, loss)) - 3.1669
    return max(0.0, min(100.0, accuracy))