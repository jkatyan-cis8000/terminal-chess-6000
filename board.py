from enum import Enum
from copy import deepcopy


class PieceType(Enum):
    PAWN = "pawn"
    KNIGHT = "knight"
    BISHOP = "bishop"
    ROOK = "rook"
    QUEEN = "queen"
    KING = "king"


class Piece:
    def __init__(self, piece_type: PieceType, color: str):
        self.type = piece_type
        self.color = color
        self.has_moved = False

    def __repr__(self) -> str:
        return f"Piece({self.type.value}, {self.color})"


class Board:
    def __init__(self):
        self.grid = [[None for _ in range(8)] for _ in range(8)]
        self._setup_starting_position()

    def _setup_starting_position(self):
        for i in range(8):
            self.grid[1][i] = Piece(PieceType.PAWN, "black")
            self.grid[6][i] = Piece(PieceType.PAWN, "white")

        pieces = [PieceType.ROOK, PieceType.KNIGHT, PieceType.BISHOP, PieceType.QUEEN,
                  PieceType.KING, PieceType.BISHOP, PieceType.KNIGHT, PieceType.ROOK]

        for i, piece_type in enumerate(pieces):
            self.grid[0][i] = Piece(piece_type, "black")
            self.grid[7][i] = Piece(piece_type, "white")

    def get_piece(self, x: int, y: int) -> Piece | None:
        return self.grid[x][y]

    def set_piece(self, x: int, y: int, piece: Piece) -> None:
        self.grid[x][y] = piece

    def is_empty(self, x: int, y: int) -> bool:
        return self.grid[x][y] is None

    def copy(self) -> "Board":
        new_board = Board.__new__(Board)
        new_board.grid = deepcopy(self.grid)
        return new_board

    def __str__(self) -> str:
        rows = []
        for x in range(8):
            row = []
            for y in range(8):
                piece = self.grid[x][y]
                if piece is None:
                    row.append(".")
                else:
                    char = self._piece_char(piece)
                    row.append(char)
            rows.append(" ".join(row))
        return "\n".join(rows)

    def _piece_char(self, piece: Piece) -> str:
        piece_chars = {
            ("white", PieceType.PAWN): "P",
            ("white", PieceType.ROOK): "R",
            ("white", PieceType.KNIGHT): "N",
            ("white", PieceType.BISHOP): "B",
            ("white", PieceType.QUEEN): "Q",
            ("white", PieceType.KING): "K",
            ("black", PieceType.PAWN): "p",
            ("black", PieceType.ROOK): "r",
            ("black", PieceType.KNIGHT): "n",
            ("black", PieceType.BISHOP): "b",
            ("black", PieceType.QUEEN): "q",
            ("black", PieceType.KING): "k",
        }
        return piece_chars[(piece.color, piece.type)]
