import chess

class GameLogic:
    def __init__(self, fen: str = chess.STARTING_FEN):
        self.board = chess.Board(fen)
        self.redo_stack: list[chess.Move] = []

    def make_move(self, move: chess.Move):
        if move in self.board.legal_moves:
            self.board.push(move)
            self.redo_stack.clear()
            return True
        return False

    def undo_move(self):
        if not self.board.move_stack:
            return False
        move = self.board.pop()
        self.redo_stack.append(move)
        return True

    def redo_move(self):
        if not self.redo_stack:
            return False
        move = self.redo_stack.pop()
        self.board.push(move)
        return True

    def go_to_start(self):
        while self.board.move_stack:
            self.redo_stack.append(self.board.pop())

    def go_to_end(self):
        while self.redo_stack:
            self.board.push(self.redo_stack.pop())

    def load_pgn_game(self, game: chess.pgn.Game):
        self.board = game.board()
        self.redo_stack = list(reversed(list(game.mainline_moves())))

