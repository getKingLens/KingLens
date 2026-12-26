import chess


class GameLogic:
    def __init__(self, fen: str = chess.STARTING_FEN):
        self.reset(fen)

    def reset(self, fen: str = chess.STARTING_FEN):
        self.board = chess.Board(fen)
        self.redo_stack: list[chess.Move] = []
        self._refresh()

    def _refresh(self):
        self.tab = [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]
        self.selected = None

    def click(self, x, y, choose_promotion=None):
        square = chess.square(x, 7 - y)
        piece = self.board.piece_at(square)

        if piece and piece.color == self.board.turn:
            self.selected = None if self.selected == (x, y) else (x, y)
            return

        if self.selected is not None:
            sx, sy = self.selected
            try:
                move = self.board.find_move(chess.square(sx, 7 - sy), square)
            except ValueError:
                self.selected = None
                return

            if move.promotion and choose_promotion:
                promotion = choose_promotion(x, y, self.board.turn)
                if promotion is None:
                    self.selected = None
                    return
                move = chess.Move(move.from_square, move.to_square, promotion=promotion)

            self.make_move(move)

    def legal_targets(self):
        if self.selected is None:
            return {}
        sx, sy = self.selected
        origin = chess.square(sx, 7 - sy)
        return {
            (chess.square_file(m.to_square), 7 - chess.square_rank(m.to_square)):
                self.board.is_capture(m)
            for m in self.board.legal_moves
            if m.from_square == origin
        }

    def make_move(self, move: chess.Move):
        if move not in self.board.legal_moves:
            return False
        self.board.push(move)
        self.redo_stack.clear()
        self._refresh()
        return True

    def undo_move(self):
        if not self.board.move_stack:
            return False
        self.redo_stack.append(self.board.pop())
        self._refresh()
        return True

    def redo_move(self):
        if not self.redo_stack:
            return False
        self.board.push(self.redo_stack.pop())
        self._refresh()
        return True

    def go_to_start(self):
        while self.undo_move():
            pass

    def go_to_end(self):
        while self.redo_move():
            pass


game = GameLogic()
