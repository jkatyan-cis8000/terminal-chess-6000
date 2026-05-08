from copy import deepcopy
from board import Board, Piece, PieceType
from moves import Move, MoveValidator


class GameState:
    """State snapshot for undo/redo functionality."""
    def __init__(self, board: Board, current_turn: str, castling_rights: dict, 
                 en_passant_target, move_history: list):
        self.board_state = deepcopy(board.grid)
        self.current_turn = current_turn
        self.castling_rights = deepcopy(castling_rights)
        self.en_passant_target = en_passant_target
        self.move_history = move_history.copy()


class Game:
    """Main game state manager for chess."""
    
    def __init__(self):
        self.board = Board()
        self.current_turn = "white"
        self.move_history: list[Move] = []
        self.is_game_over = False
        self.winner: Optional[str] = None
        
        # Initialize move validator
        self.validator = MoveValidator(self.board)
        
        # Track game state for undo
        self.state_stack: list[GameState] = []
    
    def make_move(self, move: Move) -> bool:
        """Execute a move and update game state."""
        if self.is_game_over:
            return False
        
        # Validate move is legal
        legal_moves = self.get_legal_moves()
        if move not in legal_moves:
            return False
        
        # Save state for undo
        self._save_state()
        
        # Update board
        self.board.set_piece(move.from_sq[0], move.from_sq[1], None)
        self.board.set_piece(move.to_sq[0], move.to_sq[1], move.piece)
        move.piece.has_moved = True
        
        # Handle castling - move rook
        if move.is_castling:
            if move.to_sq[1] == 6:  # Kingside
                rook = self.board.get_piece(move.from_sq[0], 7)
                self.board.set_piece(move.from_sq[0], 7, None)
                self.board.set_piece(move.from_sq[0], 5, rook)
                rook.has_moved = True
            else:  # Queenside
                rook = self.board.get_piece(move.from_sq[0], 0)
                self.board.set_piece(move.from_sq[0], 0, None)
                self.board.set_piece(move.from_sq[0], 3, rook)
                rook.has_moved = True
        
        # Handle en passant - remove captured pawn
        if move.is_en_passant:
            capture_row = move.from_sq[0]
            capture_col = move.to_sq[1]
            captured_pawn = self.board.get_piece(capture_row, capture_col)
            self.board.set_piece(capture_row, capture_col, None)
            move.captured = captured_pawn
        
        # Handle promotion
        if move.promotion:
            move.piece.type = move.promotion
        
        # Update castling rights
        self._update_castling_rights(move)
        
        # Update en passant target
        self._update_en_passant_target(move)
        
        # Add to history
        self.move_history.append(move)
        
        # Switch turn
        self.current_turn = "black" if self.current_turn == "white" else "white"
        
        # Check game end conditions
        self._check_game_end()
        
        return True
    
    def undo_move(self) -> bool:
        """Undo the last move and restore previous state."""
        if not self.state_stack:
            return False
        
        # Restore state
        state = self.state_stack.pop()
        self.board.grid = state.board_state
        self.current_turn = state.current_turn
        self.validator.castling_rights = state.castling_rights
        self.validator.en_passant_target = state.en_passant_target
        self.move_history = state.move_history.copy()
        
        # Reset game over status
        self.is_game_over = False
        self.winner = None
        
        return True
    
    def get_legal_moves(self) -> list[Move]:
        """Get all legal moves for current player."""
        return self.validator.get_legal_moves()
    
    def is_check(self) -> bool:
        """Check if current player's king is in check."""
        return self.validator._is_in_check(self.current_turn)
    
    def is_checkmate(self) -> bool:
        """Check if current player is in checkmate."""
        return self.validator.is_checkmate(self.current_turn)
    
    def is_stalemate(self) -> bool:
        """Check if current player is in stalemate."""
        return self.validator.is_stalemate(self.current_turn)
    
    def _save_state(self):
        """Save current state for undo functionality."""
        state = GameState(
            board=self.board,
            current_turn=self.current_turn,
            castling_rights=self.validator.castling_rights,
            en_passant_target=self.validator.en_passant_target,
            move_history=self.move_history
        )
        self.state_stack.append(state)
    
    def _update_castling_rights(self, move: Move):
        """Update castling rights after a move."""
        piece = move.piece
        color = piece.color
        
        # If king moves, lose both castling rights
        if piece.type == PieceType.KING:
            self.validator.castling_rights[color]['kingside'] = False
            self.validator.castling_rights[color]['queenside'] = False
        
        # If rook moves, lose that side's castling right
        if piece.type == PieceType.ROOK:
            if move.from_sq[1] == 0:  # Queenside rook
                self.validator.castling_rights[color]['queenside'] = False
            elif move.from_sq[1] == 7:  # Kingside rook
                self.validator.castling_rights[color]['kingside'] = False
        
        # If rook is captured, update opponent's castling rights
        if move.captured and move.captured.type == PieceType.ROOK:
            opponent = "black" if color == "white" else "white"
            if move.to_sq[1] == 0:
                self.validator.castling_rights[opponent]['queenside'] = False
            elif move.to_sq[1] == 7:
                self.validator.castling_rights[opponent]['kingside'] = False
    
    def _update_en_passant_target(self, move: Move):
        """Update en passant target square after a move."""
        piece = move.piece
        
        # Set en passant target if pawn made double move
        if piece.type == PieceType.PAWN:
            direction = -1 if piece.color == "white" else 1
            if move.to_sq[0] == move.from_sq[0] + 2 * direction:
                self.validator.en_passant_target = (
                    move.from_sq[0] + direction,
                    move.from_sq[1]
                )
            else:
                self.validator.en_passant_target = None
        else:
            self.validator.en_passant_target = None
    
    def _check_game_end(self):
        """Check if game has ended (checkmate or stalemate)."""
        if self.is_checkmate():
            self.is_game_over = True
            self.winner = "black" if self.current_turn == "white" else "white"
        elif self.is_stalemate():
            self.is_game_over = True
            self.winner = "draw"
