import chess


class GameLogic:
    def __init__(self):
        self.reset()

    def _build_tab(self):
        return [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]

    def click(self, x, y):
        square = chess.square(x, 7 - y)
        piece = self.board.piece_at(square)

        if piece and piece.color == self.board.turn:
            self.selected = None if self.selected == (x, y) else (x, y)
            return

        if self.selected is not None:
            self.move(square)
            self.selected = None

    def destinos(self):
        if self.selected is None:
            return {}
        sx, sy = self.selected
        origem = chess.square(sx, 7 - sy)
        return {
            (chess.square_file(m.to_square), 7 - chess.square_rank(m.to_square)):
                self.board.is_capture(m)
            for m in self.board.legal_moves
            if m.from_square == origem
        }

    def move(self, destino):
        sx, sy = self.selected
        origem = chess.square(sx, 7 - sy)
        try:
            lance = self.board.find_move(origem, destino)
        except ValueError:
            return False
        self.board.push(lance)
        self.tab = self._build_tab()
        return True

    def reset(self):
        self.board = chess.Board()
        self.tab = self._build_tab()
        self.selected = None


game = GameLogic()
