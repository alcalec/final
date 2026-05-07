"""
roulette_logic.py
-----------------
Pure game logic for American Roulette (0 and 00).
No GUI code — safe to import anywhere.

Bet types and payouts:
  straight  - single number          35:1
  split     - 2 adjacent numbers     17:1
  street    - 3 numbers in a row     11:1
  corner    - 4 numbers in a square   8:1
  five      - 0/00/1/2/3 basket       6:1  (American only)
  line      - 6 numbers (2 streets)   5:1
  dozen     - 1st / 2nd / 3rd dozen   2:1
  column    - column 1 / 2 / 3        2:1
  color     - red or black            1:1
  parity    - even or odd             1:1
  half      - low (1-18)/high(19-36)  1:1
"""

import random

# ── Constants ──────────────────────────────────────────────────────────────────

SINGLE_ZERO = 0
DOUBLE_ZERO = 37          # 37 is the internal code for "00"
NUMBERS = list(range(0, 37)) + [DOUBLE_ZERO]

RED_NUMBERS = {1, 3, 5, 7, 9, 12, 14, 16, 18,
               19, 21, 23, 25, 27, 30, 32, 34, 36}
BLACK_NUMBERS = {2, 4, 6, 8, 10, 11, 13, 15, 17,
                 20, 22, 24, 26, 28, 29, 31, 33, 35}

# Physical clockwise order — American wheel
WHEEL_ORDER = [
    0, 28, 9, 26, 30, 11, 7, 20, 32, 17, 5, 22,
    34, 15, 3, 24, 36, 13, 1, 37, 27, 10, 25, 29,
    12, 8, 19, 31, 18, 6, 21, 33, 16, 4, 23, 35, 14, 2
]

BET_PAYOUTS = {
    "straight": 35,
    "split":    17,
    "street":   11,
    "corner":    8,
    "five":      6,
    "line":      5,
    "dozen":     2,
    "column":    2,
    "color":     1,
    "parity":    1,
    "half":      1,
}

# ── Core functions ─────────────────────────────────────────────────────────────

def spin_wheel() -> int:
    """Return a random winning number (37 means '00')."""
    return random.choice(NUMBERS)


def number_color(n: int) -> str:
    """Return 'red', 'black', or 'green'."""
    if n in (SINGLE_ZERO, DOUBLE_ZERO):
        return "green"
    return "red" if n in RED_NUMBERS else "black"


def display_number(n: int) -> str:
    """Human-readable number string (37 → '00')."""
    return "00" if n == DOUBLE_ZERO else str(n)


def bet_payout(bet_type: str) -> int:
    return BET_PAYOUTS.get(bet_type, 0)


def bets_placement(bet_type: str, selection, amount: int) -> bool:
    """Validate a bet. Returns True if legal."""
    if amount < 1:
        return False
    if bet_type not in BET_PAYOUTS:
        return False

    valid = set(range(0, 37)) | {DOUBLE_ZERO}

    if bet_type == "straight":
        return isinstance(selection, int) and selection in valid

    if bet_type in ("split", "street", "corner", "line"):
        lengths = {"split": 2, "street": 3, "corner": 4, "line": 6}
        return (isinstance(selection, (list, tuple)) and
                len(selection) == lengths[bet_type] and
                all(n in valid for n in selection))

    if bet_type == "five":
        expected = {0, DOUBLE_ZERO, 1, 2, 3}
        return isinstance(selection, (list, tuple, set)) and set(selection) == expected

    if bet_type in ("dozen", "column"):
        return selection in (1, 2, 3)

    if bet_type == "color":
        return selection in ("red", "black")

    if bet_type == "parity":
        return selection in ("even", "odd")

    if bet_type == "half":
        return selection in ("low", "high")

    return False


def check_win(bet: dict, winning_number: int) -> bool:
    """Return True if the bet wins."""
    t   = bet["type"]
    sel = bet["selection"]
    n   = winning_number

    if t == "straight":
        return n == sel

    if t in ("split", "street", "corner", "line"):
        return n in sel

    if t == "five":
        return n in {0, DOUBLE_ZERO, 1, 2, 3}

    if t == "dozen":
        if n in (0, DOUBLE_ZERO): return False
        if sel == 1: return 1  <= n <= 12
        if sel == 2: return 13 <= n <= 24
        if sel == 3: return 25 <= n <= 36
        return False

    if t == "column":
        if n in (0, DOUBLE_ZERO): return False
        if sel == 1: return n % 3 == 1
        if sel == 2: return n % 3 == 2
        if sel == 3: return n % 3 == 0
        return False

    if t == "color":
        return number_color(n) == sel

    if t == "parity":
        if n in (0, DOUBLE_ZERO): return False
        if sel == "even": return n % 2 == 0
        if sel == "odd":  return n % 2 == 1
        return False

    if t == "half":
        if n in (0, DOUBLE_ZERO): return False
        if sel == "low":  return 1  <= n <= 18
        if sel == "high": return 19 <= n <= 36
        return False

    return False


def resolve_bets(placed_bets: list, winning_number: int) -> int:
    """Return total chips returned (stake + net winnings on winning bets)."""
    total = 0
    for bet in placed_bets:
        if check_win(bet, winning_number):
            total += bet["amount"] * (bet_payout(bet["type"]) + 1)
    return total


def validate_balance(balance: int, total_bet: int) -> bool:
    return balance >= total_bet and total_bet > 0


# ── Grid geometry (vertical 3-col × 12-row layout matching the image) ──────────
#
#  The table image shows a VERTICAL layout:
#    - 3 columns (left=col1: 1,4,7,...,34  mid=col2: 2,5,8,...,35  right=col3: 3,6,9,...,36)
#    - 12 rows (top=row1: 1,2,3  ...  bottom=row12: 34,35,36)
#  Outside bets are on the LEFT, Dozens on the RIGHT, 2:1 at the BOTTOM.
#

def grid_col_row(n: int):
    """
    For numbers 1-36 return (col, row) in the vertical layout.
    col 1 (leftmost) = numbers 1,4,7,...,34
    col 2 (middle)   = numbers 2,5,8,...,35
    col 3 (rightmost)= numbers 3,6,9,...,36
    row 1 (top)      = numbers 1,2,3
    row 12 (bottom)  = numbers 34,35,36
    """
    row = (n - 1) // 3 + 1   # 1..12
    col = (n - 1) % 3 + 1    # 1..3
    return col, row


def row_numbers(row: int) -> tuple:
    """The three numbers in a given grid row (row 1 = top = 1,2,3)."""
    base = (row - 1) * 3 + 1
    return (base, base + 1, base + 2)


def split_pair(a: int, b: int) -> tuple:
    return tuple(sorted([a, b]))


def corner_quad(row: int, col: int) -> tuple:
    """
    4-number corner at top-left (row, col).
    row: 1..11, col: 1 or 2.
    Returns 4 numbers at (row,col), (row,col+1), (row+1,col), (row+1,col+1).
    """
    r1 = row_numbers(row)
    r2 = row_numbers(row + 1)
    return tuple(sorted([r1[col-1], r1[col], r2[col-1], r2[col]]))


def line_numbers(row: int) -> tuple:
    """6 numbers spanning rows row and row+1."""
    return row_numbers(row) + row_numbers(row + 1)