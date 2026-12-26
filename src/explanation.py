import chess
from engine import find_vulnerable_pieces as fvp_engine

piece_name = {
    chess.PAWN: "Pawn",
    chess.KNIGHT: "Knight",
    chess.BISHOP: "Bishop",
    chess.ROOK: "Rook",
    chess.QUEEN: "Queen",
    chess.KING: "King"
}

def _unlocked_castling(prev_board: chess.Board, board: chess.Board, color: chess.Color) -> bool:
    if not board.has_castling_rights(color):
        return False
    if color == chess.WHITE:
        kingside_path = [chess.F1, chess.G1]
        queenside_path = [chess.B1, chess.C1, chess.D1]
    else:
        kingside_path = [chess.F8, chess.G8]
        queenside_path = [chess.B8, chess.C8, chess.D8]
    if board.has_kingside_castling_rights(color):
        was_blocked = any(prev_board.piece_at(sq) is not None for sq in kingside_path)
        is_clear = all(board.piece_at(sq) is None for sq in kingside_path)
        if was_blocked and is_clear:
            return True
    if board.has_queenside_castling_rights(color):
        was_blocked = any(prev_board.piece_at(sq) is not None for sq in queenside_path)
        is_clear = all(board.piece_at(sq) is None for sq in queenside_path)
        if was_blocked and is_clear:
            return True
    return False


def _piece_moved(board: chess.Board, square: chess.Square) -> bool:
    if board.piece_at(square) is None:
        return False
    moves = list(board.move_stack)
    temp = board.root()
    moved_from_origin = {}
    for move in moves:
        src, dst = move.from_square, move.to_square
        moved_from_origin.pop(src, False)
        moved_from_origin[dst] = True
        if temp.is_castling(move):
            if dst == chess.G1:
                moved_from_origin[chess.F1] = moved_from_origin.pop(chess.H1, True)
            elif dst == chess.C1:
                moved_from_origin[chess.D1] = moved_from_origin.pop(chess.A1, True)
            elif dst == chess.G8:
                moved_from_origin[chess.F8] = moved_from_origin.pop(chess.H8, True)
            elif dst == chess.C8:
                moved_from_origin[chess.D8] = moved_from_origin.pop(chess.A8, True)
        temp.push(move)
    return moved_from_origin.get(square, False)

def explain(board, move_accuracy, mate_in, best_move):
    if not board.move_stack:
        return ""
    
    if board.is_checkmate():
        winner = "White" if board.turn == chess.BLACK else "Black"
        return f"GG! Checkmate by {winner}."

    last_move = board.peek()
    from_sq = last_move.from_square
    to_sq = last_move.to_square
    piece_moved = board.piece_at(to_sq).piece_type
    
    attackers_len = len(board.attackers(board.turn, to_sq))
    defenders_len = len(board.attackers(not board.turn, to_sq))
    fvp = fvp_engine(board, not board.turn)
    
    prev_board = board.copy()
    prev_board.pop()
    
    best_san = (
        prev_board.san(best_move)
        if isinstance(best_move, chess.Move)
        else best_move
    )
    is_castling = prev_board.is_castling(last_move)

    msg = ""

    att_b = len(prev_board.attacks(from_sq))
    att_a = len(board.attacks(to_sq))
    
    is_developing = (
        piece_moved in {chess.KNIGHT, chess.BISHOP} 
        and not _piece_moved(prev_board, from_sq)
    )

    if mate_in is not None and move_accuracy <= 0.25 and 0 < mate_in <= 2:
        msg = "This move literally puts you on a forced mate!"
    elif 0.25 < move_accuracy < 75.0:
        msg = "You shouldn't have done this."
        if attackers_len > 0 and defenders_len == 0:
            msg = f"You left your {piece_name[piece_moved].lower()} undefended."
        elif attackers_len > 0 and defenders_len < attackers_len:
            msg = "If you start trading pieces, you'll lose material!"
        elif fvp:
            _, vuln_type, _ = fvp[0]
            msg = f"You left your {piece_name[vuln_type].lower()} vulnerable to an attack!"
    elif move_accuracy >= 75.0:
        msg = "Good move!"
        if att_a > att_b:
            dev_text = " while developing it" if is_developing else ""
            msg = f"Great move! You're moving your {piece_name[piece_moved].lower()} to a more active square{dev_text}."
        elif is_castling:
            msg = "Good move! This protects your king while developing your rook to a better square."
        elif _unlocked_castling(prev_board, board, not board.turn):
            msg = f"Good move! You're moving your {piece_name[piece_moved].lower()} and making castling possible!"
    
    if last_move == best_move:
        if msg == "Good move!":
            msg = "Good move! That is what the engine would play!"
    else:
        msg += f" A better move would be {best_san}."

    return msg.strip()
