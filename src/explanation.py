import chess

piece_name = {
    chess.PAWN: "Pawn",
    chess.KNIGHT: "Knight",
    chess.BISHOP: "Bishop",
    chess.ROOK: "Rook",
    chess.QUEEN: "Queen",
    chess.KING: "King"
}

def explanation(board, move_accuracy, best_move):
    last_move = board.peek()
    to_sq = last_move.to_square
    piece_moved = board.piece_at(to_sq).piece_type
    attackers_len = len(board.attackers(board.turn, to_sq))
    defenders_len = len(board.attackers(not board.turn, to_sq))

    prev_board = board.copy()
    prev_board.pop()
    best_san = (
        prev_board.san(best_move)
        if isinstance(best_move, chess.Move)
        else best_move
    )
    msg = ""

    if move_accuracy < 35.0 and move_accuracy > 1.0:
        if attackers_len + 1 > defenders_len:
            msg = f"You sacrificed your {piece_name[piece_moved]} for nothing."
        elif defenders_len == 0 and attackers_len > 0:
            msg = f"You left your {piece_name[piece_moved]} undefended."
    elif move_accuracy == 100.0:
        msg = "Good move! That is what the engine would play!"

    if move_accuracy != 100.0:
        msg += f" A better move would be {best_san}."

    return msg
