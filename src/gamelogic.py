import chess

class GameLogic:
    def __init__(self):
        self.board = chess.Board()
        self.selected = None

        self.tab = [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]
    
    def _build_tab(self):
        return [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]
    
    def move(self, move):
        self.board.is_legal(move)
        self.board.push(move)
        self.tab = [
            [self.board.piece_at(chess.square(col, row)) for col in range(8)]
            for row in range(7, -1, -1)
        ]
    
    def reset(self):
        self.board = chess.Board()
        self._build_tab()
        self.selected = None



game = GameLogic()

