from typing import Optional
from copy import deepcopy
from board import Board, Piece, PieceType


class Move:
    def __init__(self, from_sq: tuple[int, int], to_sq: tuple[int, int], 
                 piece: Piece, captured: Optional[Piece] = None,
                 promotion: Optional[PieceType] = None, 
                 is_castling: bool = False,
                 is_en_passant: bool = False):
        self.from_sq = from_sq
        self.to_sq = to_sq
        self.piece = piece
        self.captured = captured
        self.promotion = promotion
        self.is_castling = is_castling
        self.is_en_passant = is_en_passant
        self.notation = self._notation()

    def _notation(self) -> str:
        """Generate standard algebraic notation for the move."""
        piece_char = self.piece.type.name[0] if self.piece.type != PieceType.PAWN else ""
        capture_char = "x" if self.captured or self.is_en_passant else ""
        to_file = chr(ord('a') + self.to_sq[1])
        to_rank = str(8 - self.to_sq[0])
        
        if self.is_castling:
            if self.to_sq[1] == 6:  # Kingside
                return "O-O"
            else:  # Queenside
                return "O-O-O"
        
        promotion_part = f"={self.promotion.name[0]}" if self.promotion else ""
        return f"{piece_char}{capture_char}{to_file}{to_rank}{promotion_part}"


class MoveValidator:
    """Validates moves and generates legal moves for a board position."""
    
    def __init__(self, board: Board):
        self.board = board
        # Track castling rights: {color: {'kingside': bool, 'queenside': bool}}
        self.castling_rights = {
            'white': {'kingside': True, 'queenside': True},
            'black': {'kingside': True, 'queenside': True}
        }
        # Track en passant target square: (row, col) or None
        self.en_passant_target: Optional[tuple[int, int]] = None

    def _on_board(self, x: int, y: int) -> bool:
        """Check if coordinates are on the board."""
        return 0 <= x < 8 and 0 <= y < 8

    def _get_piece_at(self, x: int, y: int) -> Optional[Piece]:
        """Get piece at position."""
        if self._on_board(x, y):
            return self.board.get_piece(x, y)
        return None

    def _is_own_piece(self, x: int, y: int, color: str) -> bool:
        """Check if the piece at position belongs to the given color."""
        piece = self._get_piece_at(x, y)
        return piece is not None and piece.color == color

    def _is_enemy_piece(self, x: int, y: int, color: str) -> bool:
        """Check if the piece at position belongs to the opponent."""
        piece = self._get_piece_at(x, y)
        return piece is not None and piece.color != color

    def _is_empty(self, x: int, y: int) -> bool:
        """Check if position is empty."""
        return self._on_board(x, y) and self.board.is_empty(x, y)

    def _get_possible_moves_for_piece(self, x: int, y: int) -> list[tuple[int, int]]:
        """Get all pseudo-legal moves for a piece (without checking for king safety)."""
        piece = self.board.get_piece(x, y)
        if not piece:
            return []
        
        moves = []
        color = piece.color
        direction = -1 if color == 'white' else 1  # White moves up (decreasing row), black down
        
        # Pawn moves
        if piece.type == PieceType.PAWN:
            # Forward move
            if self._is_empty(x + direction, y):
                moves.append((x + direction, y))
                # Double move from starting position
                start_row = 6 if color == 'white' else 1
                if x == start_row and self._is_empty(x + 2 * direction, y):
                    moves.append((x + 2 * direction, y))
            
            # Captures
            for dy in [-1, 1]:
                if self._is_enemy_piece(x + direction, y + dy, color):
                    moves.append((x + direction, y + dy))
                # En passant
                if self.en_passant_target and (x + direction, y + dy) == self.en_passant_target:
                    moves.append((x + direction, y + dy))
        
        # Knight moves
        elif piece.type == PieceType.KNIGHT:
            offsets = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
            for dx, dy in offsets:
                nx, ny = x + dx, y + dy
                if self._on_board(nx, ny) and (self._is_empty(nx, ny) or self._is_enemy_piece(nx, ny, color)):
                    moves.append((nx, ny))
        
        # King moves
        elif piece.type == PieceType.KING:
            offsets = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
            for dx, dy in offsets:
                nx, ny = x + dx, y + dy
                if self._on_board(nx, ny) and (self._is_empty(nx, ny) or self._is_enemy_piece(nx, ny, color)):
                    moves.append((nx, ny))
            
            # Castling
            if self.castling_rights[color]['kingside'] and not self._is_in_check(color):
                # Kingside castling
                if (self._is_empty(x, y + 1) and self._is_empty(x, y + 2) and
                    self._is_empty(x, y + 3) and  # Check rook is there
                    not self._is_attacked(x, y + 1, color) and
                    not self._is_attacked(x, y + 2, color)):
                    moves.append((x, y + 2))
            
            if self.castling_rights[color]['queenside'] and not self._is_in_check(color):
                # Queenside castling
                if (self._is_empty(x, y - 1) and self._is_empty(x, y - 2) and
                    self._is_empty(x, y - 3) and self._is_empty(x, y - 4) and
                    not self._is_attacked(x, y - 1, color) and
                    not self._is_attacked(x, y - 2, color)):
                    moves.append((x, y - 2))
        
        # Sliding pieces (bishop, rook, queen)
        else:
            directions = []
            if piece.type in [PieceType.BISHOP, PieceType.QUEEN]:
                directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
            if piece.type in [PieceType.ROOK, PieceType.QUEEN]:
                directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                while self._on_board(nx, ny):
                    if self._is_empty(nx, ny):
                        moves.append((nx, ny))
                    elif self._is_enemy_piece(nx, ny, color):
                        moves.append((nx, ny))
                        break
                    else:
                        break
                    nx += dx
                    ny += dy
        
        return moves

    def _is_attacked(self, x: int, y: int, color: str) -> bool:
        """Check if position (x, y) is attacked by the opponent."""
        opponent_color = 'black' if color == 'white' else 'white'
        
        # Check for attacks from all opponent pieces
        for rx in range(8):
            for ry in range(8):
                piece = self.board.get_piece(rx, ry)
                if piece and piece.color == opponent_color:
                    moves = self._get_possible_moves_for_piece(rx, ry)
                    if (x, y) in moves:
                        return True
        return False

    def _find_king(self, color: str) -> tuple[int, int]:
        """Find the king's position for the given color."""
        for x in range(8):
            for y in range(8):
                piece = self.board.get_piece(x, y)
                if piece and piece.type == PieceType.KING and piece.color == color:
                    return (x, y)
        return (-1, -1)

    def _is_in_check(self, color: str) -> bool:
        """Check if the king of the given color is in check."""
        king_pos = self._find_king(color)
        if king_pos == (-1, -1):
            return False
        return self._is_attacked(king_pos[0], king_pos[1], color)

    def get_legal_moves(self) -> list[Move]:
        """Get all legal moves for the current board position."""
        legal_moves = []
        
        for x in range(8):
            for y in range(8):
                piece = self.board.get_piece(x, y)
                if piece and piece.color == self.board.current_turn:
                    pseudo_moves = self._get_possible_moves_for_piece(x, y)
                    
                    for to_sq in pseudo_moves:
                        # Create a test move
                        test_move = Move(
                            from_sq=(x, y),
                            to_sq=to_sq,
                            piece=piece,
                            captured=self.board.get_piece(*to_sq)
                        )
                        
                        # Make the move on a copy of the board
                        test_board = self.board.copy()
                        test_board.set_piece(x, y, None)
                        test_board.set_piece(to_sq[0], to_sq[1], piece)
                        
                        # Check if the king is in check after the move
                        if not self._is_in_check(color, test_board):
                            legal_moves.append(test_move)
        
        return legal_moves

    def is_checkmate(self, color: str) -> bool:
        """Check if the given color is in checkmate."""
        if not self._is_in_check(color):
            return False
        return len(self.get_legal_moves()) == 0

    def is_stalemate(self, color: str) -> bool:
        """Check if the given color is in stalemate."""
        if self._is_in_check(color):
            return False
        return len(self.get_legal_moves()) == 0
