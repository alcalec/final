"""
roulette_logic.py
-----------------
Pure game logic for European Roulette.
No GUI code — safe to import anywhere.
"""

import random

# ── Wheel data ─────────────────────────────────────────────────────────────────

NUMBERS = list(range(0, 37))  # 0–36

RED_NUMBERS = {1, 3, 5, 7, 9, 12, 14, 16, 18,
               19, 21, 23, 25, 27, 30, 32, 34, 36}

BLACK_NUMBERS = {2, 4, 6, 8, 10, 11, 13, 15, 17,
                 20, 22, 24, 26, 28, 29, 31, 33, 35}

# Physical order of numbers around the wheel (clockwise from 0)
WHEEL_ORDER = [
    0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27,
    13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1,
    20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26
]

# ── Payout multipliers (net, excluding stake return) ───────────────────────────

BET_PAYOUTS = {
    "straight": 35,  # single number
    "split":    17,  # two adjacent numbers
    "street":   11,  # three numbers in a row
    "corner":    8,  # four numbers forming a square
    "line":      5,  # six numbers (two streets)
    "dozen":     2,  # 1st / 2nd / 3rd dozen
    "column":    2,  # column 1 / 2 / 3
    "color":     1,  # red or black
    "parity":    1,  # even or odd
    "half":      1,  # low (1-18) or high (19-36)
}

# ── Core functions ─────────────────────────────────────────────────────────────

def spin_wheel() -> int:
    """Return a random winning number 0–36."""
    return random.randint(0, 36)


def number_color(n: int) -> str:
    """Return 'red', 'black', or 'green' for a given number."""
    if n == 0:
        return "green"
    if n in RED_NUMBERS:
        return "red"
    return "black"


def bet_payout(bet_type: str) -> int:
    """Return the payout multiplier for a given bet type key."""
    return BET_PAYOUTS.get(bet_type, 0)


def bets_placement(bet_type: str, selection, amount: int) -> bool:
    """
    Validate whether a bet is legal.

    Parameters
    ----------
    bet_type  : one of the keys in BET_PAYOUTS
    selection : the thing being bet on (int, str, or list of ints)
    amount    : chip amount (must be >= 1)

    Returns True if valid, False otherwise.
    """
    if amount < 1:
        return False
    if bet_type not in BET_PAYOUTS:
        return False

    if bet_type == "straight":
        return isinstance(selection, int) and 0 <= selection <= 36

    if bet_type == "split":
        return (isinstance(selection, (list, tuple)) and
                len(selection) == 2 and
                all(0 <= n <= 36 for n in selection))

    if bet_type == "street":
        return (isinstance(selection, (list, tuple)) and
                len(selection) == 3 and
                all(0 <= n <= 36 for n in selection))

    if bet_type == "corner":
        return (isinstance(selection, (list, tuple)) and
                len(selection) == 4 and
                all(0 <= n <= 36 for n in selection))

    if bet_type == "line":
        return (isinstance(selection, (list, tuple)) and
                len(selection) == 6 and
                all(0 <= n <= 36 for n in selection))

    if bet_type == "dozen":
        return selection in (1, 2, 3)

    if bet_type == "column":
        return selection in (1, 2, 3)

    if bet_type == "color":
        return selection in ("red", "black")

    if bet_type == "parity":
        return selection in ("even", "odd")

    if bet_type == "half":
        return selection in ("low", "high")

    return False


def check_win(bet: dict, winning_number: int) -> bool:
    """
    Return True if a single placed bet wins.

    bet = {"type": ..., "selection": ..., "amount": ...}
    """
    t   = bet["type"]
    sel = bet["selection"]
    n   = winning_number

    if t == "straight":
        return n == sel

    if t == "split":
        return n in sel

    if t == "street":
        return n in sel

    if t == "corner":
        return n in sel

    if t == "line":
        return n in sel

    if t == "dozen":
        if sel == 1: return 1  <= n <= 12
        if sel == 2: return 13 <= n <= 24
        if sel == 3: return 25 <= n <= 36
        return False

    if t == "column":
        if n == 0:
            return False
        if sel == 1: return n % 3 == 1
        if sel == 2: return n % 3 == 2
        if sel == 3: return n % 3 == 0
        return False

    if t == "color":
        return number_color(n) == sel

    if t == "parity":
        if n == 0:
            return False
        if sel == "even": return n % 2 == 0
        if sel == "odd":  return n % 2 == 1
        return False

    if t == "half":
        if n == 0:
            return False
        if sel == "low":  return 1  <= n <= 18
        if sel == "high": return 19 <= n <= 36
        return False

    return False


def resolve_bets(placed_bets: list, winning_number: int) -> int:
    """
    Calculate net result for all placed bets.

    Returns the total amount WON (positive) or 0 if everything lost.
    The caller is responsible for subtracting the total stake separately.
    """
    total_won = 0
    for bet in placed_bets:
        if check_win(bet, winning_number):
            multiplier = bet_payout(bet["type"])
            total_won += bet["amount"] * (multiplier + 1)  # stake back + winnings
    return total_won


def validate_balance(balance: int, total_bet: int) -> bool:
    """Return True if the player can afford the total bet."""
    return balance >= total_bet and total_bet > 0
