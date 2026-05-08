# Board module

## PieceType enum

- PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING

## Piece class

- type: PieceType
- color: "white" or "black"
- has_moved: bool

## Board class

- 8x8 grid (0-indexed: (0,0)=a8, (7,7)=h1)
- Methods: get_piece, set_piece, is_empty, copy, __str__, __init__

## Piece representation

- Uppercase for white: P, R, N, B, Q, K
- Lowercase for black: p, r, n, b, q, k
