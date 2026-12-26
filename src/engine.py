from json import loads as json_loads
from math import exp
from threading import Lock, Thread
import chess
import chess.engine
from PyQt5.QtCore import QSettings

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}

engine = None
engine_lock = Lock()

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
        with engine_lock:
            engine = chess.engine.SimpleEngine.popen_uci(path)
    except Exception as error:
        print(f"ERROR opening engine: {error}")
        return False
    return True

def close():
    global engine
    with engine_lock:
        if engine:
            try:
                engine.quit()
            except Exception:
                pass
            engine = None

def calc_win_percentage(score):
    white_score = score.white()
    if white_score.is_mate():
        mate_in = white_score.mate()
        if mate_in > 0:
            return 100.0
        if mate_in < 0:
            return 0.0
    centipawns = max(-10000, min(10000, white_score.score(mate_score=10000)))
    return 50 + 50 * (2 / (1 + exp(-0.00368208 * centipawns)) - 1)

def find_vulnerable_pieces(board: chess.Board, color: chess.Color):
    vulnerable = []
    enemy_color = not color

    for sq, piece in board.piece_map().items():
        if piece.color != color or piece.piece_type == chess.KING:
            continue

        attackers = board.attackers(enemy_color, sq)
        if not attackers:
            continue

        defenders = board.attackers(color, sq)

        if len(defenders) == 0:
            vulnerable.append((sq, piece.piece_type, "undefended"))
            continue

        min_attacker_val = min(
            PIECE_VALUES[board.piece_at(a).piece_type] for a in attackers
        )
        if min_attacker_val < PIECE_VALUES[piece.piece_type]:
            vulnerable.append((sq, piece.piece_type, "lower_value_attacker"))
            continue

        if len(attackers) > len(defenders):
            vulnerable.append((sq, piece.piece_type, "outnumbered"))

    vulnerable.sort(key=lambda item: PIECE_VALUES[item[1]], reverse=True)
    return vulnerable

def format_eval(score):
    white_score = score.white()
    if white_score.is_mate():
        mate_in = white_score.mate()
        if mate_in == 0:
            return "#"
        return f"M{abs(mate_in)}"
    cp = white_score.score()
    if cp is None:
        return "0.0"
    val = cp / 100.0
    if abs(val) < 0.05:
        return "0.0"
    return f"{val:+.1f}"

def analyze_live(fen, stop_flag):
    board = chess.Board(fen)

    if board.is_checkmate():
        if board.turn == chess.WHITE:
            yield (0.0, None, 0, "0-1", 0)
        else:
            yield (100.0, None, 0, "1-0", 0)
        return
    if board.is_game_over() or not engine:
        yield (50.0, None, 0, "0.0", None)
        return

    with engine_lock:
        if not engine or stop_flag.is_set():
            return

        with engine.analysis(board, limit=None) as analysis:
            Thread(target=lambda: (stop_flag.wait(), analysis.stop()), daemon=True).start()

            for info in analysis:
                if stop_flag.is_set():
                    break

                if "score" in info and "pv" in info and info["pv"] and not info.get("upperbound") and not info.get("lowerbound"):
                    win_pct = calc_win_percentage(info["score"])
                    eval_text = format_eval(info["score"])
                    mate_in = info["score"].pov(board.turn).mate()
                    move = info["pv"][0]
                    depth = info.get("depth", 0)
                    yield (win_pct, move, depth, eval_text, mate_in)


def best_move(fen, depth=15):
    board = chess.Board(fen)
    if not engine or board.is_game_over():
        return None
    with engine_lock:
        if not engine:
            return None
        return engine.play(board, chess.engine.Limit(depth=depth)).move

def advantage_depth(fen, depth=15):
    board = chess.Board(fen)
    if board.is_checkmate():
        return 0.0 if board.turn == chess.WHITE else 100.0
    if board.is_game_over():
        return 50.0
    if not engine:
        return None

    with engine_lock:
        if not engine:
            return None
        info = engine.analyse(board, chess.engine.Limit(depth=depth))
    return calc_win_percentage(info["score"])

def move_accuracy_depth(fen_before, fen_after, depth=15):
    before = advantage_depth(fen_before, depth)
    after = advantage_depth(fen_after, depth)
    if before is None or after is None:
        return None

    loss = before - after
    if chess.Board(fen_before).turn == chess.BLACK:
        loss = -loss

    accuracy = 103.1668 * exp(-0.04354 * max(0, loss)) - 3.1669
    return max(0.0, min(100.0, accuracy))
