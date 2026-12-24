import chess

class GameLogic:
    def __init__(self):
        self.reset()

    def _build_tab(self):
        return [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]

    def click(self, x, y, tab):
        square = chess.square(x, 7 - y)
        piece = self.board.piece_at(square)

        if piece and piece.color == self.board.turn:
            self.selected = None if self.selected == (x, y) else (x, y)
            return

        if self.selected is not None:
            self.move(square, tab)
            self.selected = None
        
        tab.atualizar(self.tab)

    def move(self, destino, tab):
        sx, sy = self.selected
        origem = chess.square(sx, 7 - sy)
        try:
            lance = self.board.find_move(origem, destino)
        except ValueError:
            return False
        self.board.push(lance)
        self.tab = self._build_tab()
        tab.atualizar(self.tab)
        return True

    def reset(self):
        self.board = chess.Board()
        self.tab = self._build_tab()
        self.selected = None


game = GameLogic()