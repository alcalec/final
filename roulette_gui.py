"""
roulette_gui.py
---------------
Tkinter GUI for American Roulette (0 and 00).
Requires roulette_logic.py in the same directory.

Layout (matches roulettetable.webp):
  - Vertical number grid: 3 cols × 12 rows
  - 0 and 00 at the top
  - Outside bets (1-18, EVEN, RED, BLACK, ODD, 19-36) on the LEFT
  - Dozen bets (1st/2nd/3rd 12) on the RIGHT
  - 2:1 column bets at the BOTTOM
  - Spinning wheel BELOW the table
  - Bet-line overlays for split / street / corner / five / line
  - Drag-and-drop OR click to place chips
  - Click a placed chip to remove that single bet
  - "Remove Selected" and "Clear All" buttons

Run:
    python roulette_gui.py
"""

import math
import tkinter as tk
from tkinter import font as tkfont

import roulette_logic as logic

# ── Colours ────────────────────────────────────────────────────────────────────
BG_COLOR    = "#0d1f0f"
FELT_COLOR  = "#1a5c2a"
FELT_DARK   = "#154d23"
FELT_MID    = "#1e6b30"
GOLD_COLOR  = "#c9a84c"
GOLD_LT     = "#f0d080"
WHITE_COLOR = "#f5f0e8"
RED_COLOR   = "#cc2200"
RED_BRIGHT  = "#e03318"
BLACK_NUM   = "#111111"
GREEN_ZERO  = "#1a7a30"
HEADER_BG   = "#0a1a0c"
PANEL_BG    = "#0f2214"
RESULT_BG   = "#0a1a0c"
BORDER_COL  = "#c9a84c"

CHIP_COLORS = {
    1:   "#d0d0d0",
    5:   "#e05c5c",
    10:  "#4a90d9",
    25:  "#4db84a",
    50:  "#c47de0",
    100: "#e0a030",
}
CHIP_DENOMS = [1, 5, 10, 25, 50, 100]

# ── Table geometry ─────────────────────────────────────────────────────────────
# Vertical 3-col × 12-row grid
CW   = 58    # cell width  (number columns)
CH   = 40    # cell height (number rows)
ZH   = 48    # zero row height
OW   = 56    # outside-bet column width (left side)
DW   = 48    # dozen column width (right side)
COL_H = 38   # 2:1 column-bet row height at bottom

# Derived table dimensions
TABLE_W = OW + 3 * CW + DW          # total canvas width
TABLE_H = ZH + 12 * CH + COL_H      # total canvas height

# X offsets
X_OUT  = 0           # outside bets start
X_NUM  = OW          # number grid start
X_DOZ  = OW + 3*CW  # dozen column start

# Y offsets
Y_ZERO = 0           # zero row
Y_NUM  = ZH          # number grid start
Y_COL  = ZH + 12*CH  # 2:1 column bets

# Hotspot thickness for bet-line overlays (pixels from cell edge)
LINE_HIT = 8   # half-width of a split/street/line hover zone
CORNER_HIT = 10  # radius of corner hover zone


# ── Bet-line zone helpers ──────────────────────────────────────────────────────

def _num_rect(n):
    """Pixel rect (x1,y1,x2,y2) of number cell n (1-36)."""
    col, row = logic.grid_col_row(n)
    x1 = X_NUM + (col - 1) * CW
    y1 = Y_NUM + (row - 1) * CH
    return x1, y1, x1 + CW, y1 + CH


def _zero_rect(which):
    """Rect for 0 (which=0) or 00 (which=37)."""
    if which == 0:
        return X_NUM, Y_ZERO, X_NUM + CW, Y_ZERO + ZH
    else:
        return X_NUM + CW, Y_ZERO, X_NUM + 2 * CW, Y_ZERO + ZH


# ── Main application ───────────────────────────────────────────────────────────

class RouletteApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("American Roulette")
        self.configure(bg=BG_COLOR)
        self.resizable(True, True)
        self.minsize(900, 820)

        # ── Game state ─────────────────────────────────────────────────────────
        self.balance      = 1_000
        self.placed_bets  = []    # list of {"type","selection","amount","bet_key"}
        self.current_chip = 10
        self.spinning     = False

        # Chip drawings: bet_key -> [canvas_item_ids]
        self.chip_items   = {}

        # Drag state
        self._drag_value  = None   # chip value being dragged
        self._drag_win    = None   # Toplevel ghost window
        self._in_drag     = False  # True once motion starts

        # Bet-mode state (for click-to-place multi-number bets)
        self._bet_mode    = "straight"   # current mode selected in panel
        self._mode_pending = []          # partial selection for corner etc.

        # Wheel animation
        self._wheel_angle = 0.0
        self._ball_angle  = 0.0
        self._anim_id     = None

        # ── Build UI ───────────────────────────────────────────────────────────
        self._build_fonts()
        self._build_header()
        self._build_body()
        self._build_controls()
        self._update_header()

    # ══════════════════════════════════════════════════════════════════════════
    # Fonts
    # ══════════════════════════════════════════════════════════════════════════
    def _build_fonts(self):
        self.f_title  = tkfont.Font(family="Georgia", size=15, weight="bold")
        self.f_label  = tkfont.Font(family="Georgia", size=9)
        self.f_small  = tkfont.Font(family="Georgia", size=8)
        self.f_num    = tkfont.Font(family="Courier", size=10, weight="bold")
        self.f_num_sm = tkfont.Font(family="Courier", size=8,  weight="bold")
        self.f_btn    = tkfont.Font(family="Georgia", size=10, weight="bold")
        self.f_chip   = tkfont.Font(family="Courier", size=7,  weight="bold")
        self.f_result = tkfont.Font(family="Georgia", size=13, weight="bold")
        self.f_info   = tkfont.Font(family="Georgia", size=11)
        self.f_big    = tkfont.Font(family="Georgia", size=30, weight="bold")
        self.f_bust   = tkfont.Font(family="Georgia", size=20, weight="bold")
        self.f_mode   = tkfont.Font(family="Georgia", size=9,  weight="bold")

    # ══════════════════════════════════════════════════════════════════════════
    # Header
    # ══════════════════════════════════════════════════════════════════════════
    def _build_header(self):
        hdr = tk.Frame(self, bg=HEADER_BG, pady=5)
        hdr.pack(fill="x", side="top")
        tk.Label(hdr, text="✦  AMERICAN  ROULETTE  ✦",
                 font=self.f_title, bg=HEADER_BG, fg=GOLD_COLOR).pack()
        info = tk.Frame(hdr, bg=HEADER_BG)
        info.pack(pady=(2, 0))
        tk.Label(info, text="BALANCE:", font=self.f_label,
                 bg=HEADER_BG, fg=GOLD_COLOR).grid(row=0, column=0, padx=5)
        self.lbl_balance = tk.Label(info, text="$1,000",
                                    font=self.f_btn, bg=HEADER_BG, fg=WHITE_COLOR)
        self.lbl_balance.grid(row=0, column=1, padx=3)
        tk.Label(info, text="  |  BET:", font=self.f_label,
                 bg=HEADER_BG, fg=GOLD_COLOR).grid(row=0, column=2, padx=5)
        self.lbl_total_bet = tk.Label(info, text="$0",
                                      font=self.f_btn, bg=HEADER_BG, fg=WHITE_COLOR)
        self.lbl_total_bet.grid(row=0, column=3, padx=3)

    # ══════════════════════════════════════════════════════════════════════════
    # Body  (table canvas  |  right panel)
    # ══════════════════════════════════════════════════════════════════════════
    def _build_body(self):
        body = tk.Frame(self, bg=BG_COLOR)
        body.pack(fill="both", expand=True, padx=8, pady=6)

        # ── Left column: table + wheel ─────────────────────────────────────────
        left = tk.Frame(body, bg=BG_COLOR)
        left.pack(side="left", fill="both", expand=True)

        # Betting table canvas
        self.canvas = tk.Canvas(left, bg=FELT_COLOR,
                                width=TABLE_W, height=TABLE_H,
                                bd=0, highlightthickness=2,
                                highlightbackground=GOLD_COLOR)
        self.canvas.pack(padx=4, pady=4)
        self._draw_table()

        # Bind canvas mouse events
        self.canvas.bind("<ButtonPress-1>",   self._canvas_press)
        self.canvas.bind("<B1-Motion>",       self._canvas_motion)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_release)

        # Wheel below table
        self._build_wheel(left)

        # ── Right panel ────────────────────────────────────────────────────────
        self._build_panel(body)

    # ══════════════════════════════════════════════════════════════════════════
    # Wheel
    # ══════════════════════════════════════════════════════════════════════════
    def _build_wheel(self, parent):
        WS = 260
        self._wheel_size = WS
        wframe = tk.Frame(parent, bg=BG_COLOR)
        wframe.pack(pady=(6, 0))

        self.wheel_canvas = tk.Canvas(wframe, width=WS, height=WS,
                                      bg=BG_COLOR, bd=0, highlightthickness=0)
        self.wheel_canvas.pack(side="left", padx=8)

        num_frame = tk.Frame(wframe, bg=BG_COLOR)
        num_frame.pack(side="left", padx=8)
        tk.Label(num_frame, text="RESULT", font=self.f_label,
                 bg=BG_COLOR, fg=GOLD_COLOR).pack()
        self.lbl_wheel_num = tk.Label(num_frame, text="?",
                                      font=self.f_big, bg=BG_COLOR,
                                      fg=GOLD_COLOR, width=5)
        self.lbl_wheel_num.pack()

        self._draw_wheel_frame()

    def _draw_wheel_frame(self):
        c = self.wheel_canvas
        c.delete("all")
        WS = self._wheel_size
        cx = cy = WS / 2
        R_outer = WS / 2 - 4
        R_track  = R_outer * 0.90   # ball track ring
        R_pockets = R_outer * 0.78  # pocket arc radius
        r_inner  = R_outer * 0.35

        numbers = logic.WHEEL_ORDER
        N   = len(numbers)
        sweep = 360.0 / N

        for i, num in enumerate(numbers):
            start = self._wheel_angle + i * sweep
            col   = logic.number_color(num)
            fill  = ("#bb1f00" if col == "red"
                     else "#181818" if col == "black"
                     else "#1a7a30")
            c.create_arc(cx - R_pockets, cy - R_pockets,
                         cx + R_pockets, cy + R_pockets,
                         start=start, extent=sweep,
                         fill=fill, outline=GOLD_COLOR, width=1,
                         style="pieslice")
            # number label
            mid = math.radians(start + sweep / 2)
            tr  = (R_pockets + r_inner) / 2
            tx  = cx + tr * math.cos(mid)
            ty  = cy - tr * math.sin(mid)
            c.create_text(tx, ty,
                          text=logic.display_number(num),
                          fill=WHITE_COLOR,
                          font=tkfont.Font(family="Courier", size=6, weight="bold"),
                          angle=-(start + sweep / 2))

        # Track ring
        c.create_oval(cx - R_track,  cy - R_track,
                      cx + R_track,  cy + R_track,
                      fill="", outline="#7a6020", width=3)
        c.create_oval(cx - R_outer,  cy - R_outer,
                      cx + R_outer,  cy + R_outer,
                      fill="", outline=GOLD_COLOR, width=3)

        # Hub
        c.create_oval(cx - r_inner, cy - r_inner,
                      cx + r_inner, cy + r_inner,
                      fill="#0a1408", outline=GOLD_COLOR, width=2)
        c.create_text(cx, cy, text="●", fill=GOLD_COLOR,
                      font=tkfont.Font(family="Courier", size=14))

    def _draw_ball(self, r_frac=0.88):
        WS = self._wheel_size
        cx = cy = WS / 2
        R  = (WS / 2 - 4) * r_frac
        bx = cx + R * math.cos(math.radians(self._ball_angle))
        by = cy - R * math.sin(math.radians(self._ball_angle))
        self.wheel_canvas.create_oval(bx - 5, by - 5, bx + 5, by + 5,
                                      fill="ivory", outline=GOLD_COLOR,
                                      width=1, tags="ball")

    # ══════════════════════════════════════════════════════════════════════════
    # Table drawing
    # ══════════════════════════════════════════════════════════════════════════
    def _draw_table(self):
        c = self.canvas
        c.delete("all")
        self.cell_coords   = {}   # bet_key -> (x1,y1,x2,y2) — straight bets only
        self.overlay_zones = []   # list of (bet_key, hit_rect, canvas_items)

        self._draw_zero_row(c)
        self._draw_number_grid(c)
        self._draw_outside_bets(c)
        self._draw_dozen_column(c)
        self._draw_column_bets(c)
        self._draw_bet_line_overlays(c)
        self._redraw_chips()

    # ── Zero row ───────────────────────────────────────────────────────────────
    def _draw_zero_row(self, c):
        # 0
        self._make_cell(c, X_NUM, Y_ZERO, X_NUM + CW, Y_ZERO + ZH,
                        "0", GREEN_ZERO, "straight", 0, self.f_num)
        # 00
        self._make_cell(c, X_NUM + CW, Y_ZERO, X_NUM + 2 * CW, Y_ZERO + ZH,
                        "00", GREEN_ZERO, "straight", logic.DOUBLE_ZERO, self.f_num)
        # Third cell blank / five-bet area hint drawn in overlays
        # Draw green filler for third zero column
        c.create_rectangle(X_NUM + 2 * CW, Y_ZERO, X_NUM + 3 * CW, Y_ZERO + ZH,
                            fill=GREEN_ZERO, outline=GOLD_COLOR, width=1)
        c.create_text(X_NUM + 2 * CW + CW // 2, Y_ZERO + ZH // 2,
                      text="", fill=WHITE_COLOR, font=self.f_num)

    # ── Number grid ────────────────────────────────────────────────────────────
    def _draw_number_grid(self, c):
        for n in range(1, 37):
            col, row = logic.grid_col_row(n)
            x1 = X_NUM + (col - 1) * CW
            y1 = Y_NUM + (row - 1) * CH
            x2, y2 = x1 + CW, y1 + CH
            bg = RED_COLOR if n in logic.RED_NUMBERS else BLACK_NUM
            self._make_cell(c, x1, y1, x2, y2, str(n), bg,
                            "straight", n, self.f_num)

    # ── Outside bets (left column) ─────────────────────────────────────────────
    def _draw_outside_bets(self, c):
        # Six equal slabs stacked vertically covering the 12-row grid
        labels = [
            ("1 to 18",  "half",   "low"),
            ("EVEN",     "parity", "even"),
            ("RED",      "color",  "red"),
            ("BLACK",    "color",  "black"),
            ("ODD",      "parity", "odd"),
            ("19 to 36", "half",   "high"),
        ]
        total_h = 12 * CH
        slot_h  = total_h // 6
        for i, (label, btype, sel) in enumerate(labels):
            y1 = Y_NUM + i * slot_h
            y2 = y1 + slot_h
            if label == "RED":
                bg = RED_COLOR
            elif label == "BLACK":
                bg = BLACK_NUM
            else:
                bg = FELT_DARK
            self._make_cell(c, X_OUT, y1, X_OUT + OW, y2,
                            label, bg, btype, sel,
                            self.f_num_sm, WHITE_COLOR)

    # ── Dozen column (right side) ──────────────────────────────────────────────
    def _draw_dozen_column(self, c):
        labels = [("1st 12", 1), ("2nd 12", 2), ("3rd 12", 3)]
        rows_per_dozen = 4   # each dozen covers 4 rows (12 rows / 3 dozens)
        total_h = 12 * CH
        seg_h = total_h // 3
        for i, (label, dnum) in enumerate(labels):
            y1 = Y_NUM + i * seg_h
            y2 = y1 + seg_h
            self._make_cell(c, X_DOZ, y1, X_DOZ + DW, y2,
                            label, FELT_DARK, "dozen", dnum,
                            self.f_num_sm, GOLD_LT)

    # ── 2:1 column bets (bottom) ───────────────────────────────────────────────
    def _draw_column_bets(self, c):
        # col 1 = left number column (numbers 1,4,7,...,34)
        # col 2 = middle
        # col 3 = right
        for ci in range(3):
            x1 = X_NUM + ci * CW
            x2 = x1 + CW
            self._make_cell(c, x1, Y_COL, x2, Y_COL + COL_H,
                            "2:1", FELT_DARK, "column", ci + 1,
                            self.f_num_sm, GOLD_LT)

    # ── Generic cell helper ────────────────────────────────────────────────────
    def _make_cell(self, c, x1, y1, x2, y2, text, bg,
                   bet_type, selection, font, text_color=WHITE_COLOR):
        key = (bet_type, selection if not isinstance(selection, list)
               else tuple(sorted(selection)))
        self.cell_coords[key] = (x1, y1, x2, y2)

        rect = c.create_rectangle(x1, y1, x2, y2,
                                   fill=bg, outline=GOLD_COLOR, width=1)
        lbl  = c.create_text((x1 + x2) // 2, (y1 + y2) // 2,
                              text=text, fill=text_color, font=font)
        orig = bg

        def on_enter(e, r=rect, o=orig): c.itemconfig(r, fill=GOLD_COLOR)
        def on_leave(e, r=rect, o=orig): c.itemconfig(r, fill=o)

        c.tag_bind(rect, "<Enter>", on_enter)
        c.tag_bind(rect, "<Leave>", on_leave)
        c.tag_bind(lbl,  "<Enter>", on_enter)
        c.tag_bind(lbl,  "<Leave>", on_leave)

    # ══════════════════════════════════════════════════════════════════════════
    # Bet-line overlays  (split / street / corner / five / line)
    # ══════════════════════════════════════════════════════════════════════════
    def _draw_bet_line_overlays(self, c):
        """
        Draw invisible hot-zones between cells for multi-number bets.
        Each zone is a rectangle stored in self.overlay_zones as
          (bet_key, (hx1,hy1,hx2,hy2))
        """
        self.overlay_zones = []

        # ── FIVE-number bet: 0 / 00 / 1 / 2 / 3 ──────────────────────────────
        # Hot zone: border between zero row and row-1 of numbers
        five_sel = tuple(sorted([0, logic.DOUBLE_ZERO, 1, 2, 3]))
        five_key = ("five", five_sel)
        # Draw dashed highlight around the five-number area
        fx2 = X_NUM + 3 * CW
        c.create_rectangle(X_NUM, Y_ZERO, fx2, Y_ZERO + ZH + CH,
                            fill="", outline=GOLD_LT, width=2, dash=(5, 3))
        # Hot zone = horizontal strip between zero row bottom and row-1 top
        zone_y1 = Y_ZERO + ZH - LINE_HIT
        zone_y2 = Y_ZERO + ZH + LINE_HIT
        self.overlay_zones.append((five_key, (X_NUM, zone_y1, fx2, zone_y2)))

        # ── SPLITS — horizontal (between rows) ────────────────────────────────
        for row in range(1, 12):          # border between row and row+1
            for col in range(1, 4):
                na = logic.row_numbers(row)[col - 1]
                nb = logic.row_numbers(row + 1)[col - 1]
                key  = ("split", logic.split_pair(na, nb))
                x1, y1, x2, y2 = _num_rect(na)
                hx1 = x1
                hy1 = y2 - LINE_HIT
                hx2 = x2
                hy2 = y2 + LINE_HIT
                self.overlay_zones.append((key, (hx1, hy1, hx2, hy2)))

        # ── SPLITS — vertical (between columns) ───────────────────────────────
        for row in range(1, 13):
            for col in range(1, 3):       # border between col and col+1
                na = logic.row_numbers(row)[col - 1]
                nb = logic.row_numbers(row)[col]
                key  = ("split", logic.split_pair(na, nb))
                x1, y1, x2, y2 = _num_rect(na)
                hx1 = x2 - LINE_HIT
                hy1 = y1
                hx2 = x2 + LINE_HIT
                hy2 = y2
                self.overlay_zones.append((key, (hx1, hy1, hx2, hy2)))

        # ── STREETS — right edge of each row ──────────────────────────────────
        for row in range(1, 13):
            nums = logic.row_numbers(row)
            key  = ("street", tuple(sorted(nums)))
            # hot zone: right edge of the rightmost cell (col 3)
            x1, y1, x2, y2 = _num_rect(nums[2])
            hx1 = x2 - LINE_HIT
            hy1 = y1
            hx2 = x2 + LINE_HIT * 2    # extend a bit past cell
            hy2 = y2
            self.overlay_zones.append((key, (hx1, hy1, hx2, hy2)))

        # Draw subtle tick marks at street zone positions
        for row in range(1, 13):
            nums = logic.row_numbers(row)
            x1, y1, x2, y2 = _num_rect(nums[2])
            c.create_line(x2, y1 + 4, x2, y2 - 4,
                          fill=GOLD_LT, width=1, dash=(2, 4))

        # ── LINES — horizontal border between row pairs ────────────────────────
        for row in range(1, 12):
            nums = logic.line_numbers(row)
            key  = ("line", tuple(sorted(nums)))
            # hot zone: the right-edge strip between row and row+1
            r1_nums = logic.row_numbers(row)
            x1, y1, x2, y2 = _num_rect(r1_nums[2])   # right cell of top row
            hx1 = x2 - LINE_HIT
            hy1 = y2 - LINE_HIT
            hx2 = x2 + LINE_HIT * 2
            hy2 = y2 + LINE_HIT
            self.overlay_zones.append((key, (hx1, hy1, hx2, hy2)))

        # ── CORNERS ───────────────────────────────────────────────────────────
        for row in range(1, 12):
            for col in range(1, 3):   # col 1 or 2 (top-left of corner)
                nums = logic.corner_quad(row, col)
                key  = ("corner", nums)
                # hot zone: intersection of (row/row+1) and (col/col+1)
                cell_tl = _num_rect(logic.row_numbers(row)[col - 1])
                # intersection = bottom-right of top-left cell
                ix = cell_tl[2]   # right edge of top-left cell
                iy = cell_tl[3]   # bottom edge of top-left cell
                hx1, hy1 = ix - CORNER_HIT, iy - CORNER_HIT
                hx2, hy2 = ix + CORNER_HIT, iy + CORNER_HIT
                self.overlay_zones.append((key, (hx1, hy1, hx2, hy2)))

        # Draw corner dots
        for row in range(1, 12):
            for col in range(1, 3):
                cell_tl = _num_rect(logic.row_numbers(row)[col - 1])
                ix, iy = cell_tl[2], cell_tl[3]
                c.create_oval(ix - 3, iy - 3, ix + 3, iy + 3,
                              fill=GOLD_COLOR, outline="", tags="corner_dot")

    # ══════════════════════════════════════════════════════════════════════════
    # Chip overlay
    # ══════════════════════════════════════════════════════════════════════════
    def _redraw_chips(self):
        for items in self.chip_items.values():
            for iid in items:
                try:
                    self.canvas.delete(iid)
                except Exception:
                    pass
        self.chip_items = {}

        # Aggregate totals per unique bet key
        totals = {}
        indices = {}   # bet_key -> list of indices in placed_bets
        for i, bet in enumerate(self.placed_bets):
            k = self._bet_key(bet)
            totals[k]  = totals.get(k, 0) + bet["amount"]
            indices.setdefault(k, []).append(i)

        for key, amount in totals.items():
            cx, cy = self._chip_center(key)
            if cx is None:
                continue
            r   = 13
            col = self._chip_color(amount)
            oval = self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                           fill=col, outline="white", width=2,
                                           tags=("chip", f"chip_{key}"))
            txt  = self.canvas.create_text(cx, cy, text=f"${amount}",
                                           fill="white", font=self.f_chip,
                                           tags=("chip", f"chip_{key}"))
            self.chip_items[key] = [oval, txt]

            # Bind click-to-remove on chip
            for iid in (oval, txt):
                self.canvas.tag_bind(
                    iid, "<ButtonPress-1>",
                    lambda e, k=key: self._click_chip(e, k)
                )

    def _chip_center(self, key):
        """Return (cx, cy) for placing a chip for a given bet_key."""
        bet_type = key[0]

        if bet_type == "straight":
            n = key[1]
            if n == 0:
                r = _zero_rect(0)
            elif n == logic.DOUBLE_ZERO:
                r = _zero_rect(logic.DOUBLE_ZERO)
            else:
                r = _num_rect(n)
            return (r[0] + r[2]) // 2, (r[1] + r[3]) // 2

        if bet_type in ("split", "street", "corner", "line", "five"):
            # Find the matching overlay zone
            for (k, hr) in self.overlay_zones:
                if k == key:
                    return (hr[0] + hr[2]) // 2, (hr[1] + hr[3]) // 2
            return None, None

        # Outside / dozen / column
        if key in self.cell_coords:
            r = self.cell_coords[key]
            return (r[0] + r[2]) // 2, (r[1] + r[3]) // 2

        return None, None

    def _chip_color(self, amount):
        for d in sorted(CHIP_DENOMS, reverse=True):
            if amount >= d:
                return CHIP_COLORS[d]
        return CHIP_COLORS[1]

    def _bet_key(self, bet):
        sel = bet["selection"]
        if isinstance(sel, (list,)):
            sel = tuple(sorted(sel))
        return (bet["type"], sel)

    # ══════════════════════════════════════════════════════════════════════════
    # Right panel  (chips + bet mode + bets list)
    # ══════════════════════════════════════════════════════════════════════════
    def _build_panel(self, parent):
        panel = tk.Frame(parent, bg=PANEL_BG, padx=8, pady=8,
                         bd=2, relief="groove")
        panel.pack(side="right", fill="y", padx=(8, 0))

        # ── Chip tray ──────────────────────────────────────────────────────────
        tk.Label(panel, text="CHIPS — drag or click",
                 font=self.f_label, bg=PANEL_BG, fg=GOLD_COLOR).pack(pady=(0, 4))

        chip_frame = tk.Frame(panel, bg=PANEL_BG)
        chip_frame.pack()
        self.chip_btns = {}
        for i, d in enumerate(CHIP_DENOMS):
            btn = tk.Label(chip_frame, text=f"${d}",
                           font=self.f_chip, width=5,
                           bg=CHIP_COLORS[d], fg="white",
                           relief="raised", bd=2, cursor="hand2")
            btn.grid(row=i // 3, column=i % 3, padx=3, pady=3)
            btn.bind("<ButtonPress-1>",   lambda e, v=d: self._chip_press(e, v))
            btn.bind("<B1-Motion>",       self._chip_motion)
            btn.bind("<ButtonRelease-1>", self._chip_release)
            self.chip_btns[d] = btn
        self._select_chip(10)

        self._divider(panel)

        # ── Bet mode selector ──────────────────────────────────────────────────
        tk.Label(panel, text="BET TYPE (for click)",
                 font=self.f_label, bg=PANEL_BG, fg=GOLD_COLOR).pack(pady=(0, 2))

        mode_info = {
            "straight": "Straight  35:1",
            "split":    "Split     17:1",
            "street":   "Street    11:1",
            "corner":   "Corner     8:1",
            "five":     "Five       6:1",
            "line":     "Line       5:1",
            "dozen":    "Dozen      2:1",
            "column":   "Column     2:1",
            "color":    "Color      1:1",
            "parity":   "Even/Odd   1:1",
            "half":     "High/Low   1:1",
        }
        mode_frame = tk.Frame(panel, bg=PANEL_BG)
        mode_frame.pack(fill="x")
        self.mode_btns = {}
        for mi, (mode, label) in enumerate(mode_info.items()):
            btn = tk.Button(mode_frame, text=label,
                            font=self.f_small, width=14,
                            bg=FELT_DARK, fg=WHITE_COLOR,
                            activebackground=GOLD_COLOR,
                            relief="raised", bd=1,
                            command=lambda m=mode: self._set_bet_mode(m))
            btn.grid(row=mi, column=0, padx=2, pady=1, sticky="ew")
            self.mode_btns[mode] = btn
        self._set_bet_mode("straight")

        self._divider(panel)

        # ── Bets list ──────────────────────────────────────────────────────────
        tk.Label(panel, text="PLACED BETS",
                 font=self.f_label, bg=PANEL_BG, fg=GOLD_COLOR).pack()

        list_frame = tk.Frame(panel, bg=PANEL_BG)
        list_frame.pack(fill="both", expand=True, pady=3)
        sb = tk.Scrollbar(list_frame)
        sb.pack(side="right", fill="y")
        self.bets_listbox = tk.Listbox(list_frame,
                                       yscrollcommand=sb.set,
                                       bg="#0b1e0e", fg=WHITE_COLOR,
                                       selectbackground=GOLD_COLOR,
                                       selectforeground=BLACK_NUM,
                                       font=self.f_small,
                                       width=22, height=9,
                                       bd=0, highlightthickness=0)
        self.bets_listbox.pack(side="left", fill="both", expand=True)
        sb.config(command=self.bets_listbox.yview)

        self._divider(panel)

        tk.Button(panel, text="Remove Selected Bet",
                  font=self.f_btn, bg="#5a3a00", fg=GOLD_LT,
                  activebackground=GOLD_COLOR,
                  relief="raised", bd=2, pady=3,
                  command=self._remove_selected_bet).pack(fill="x", pady=2)

        tk.Button(panel, text="Clear All Bets",
                  font=self.f_btn, bg="#8b1a1a", fg=WHITE_COLOR,
                  activebackground=RED_BRIGHT,
                  relief="raised", bd=2, pady=3,
                  command=self._clear_bets).pack(fill="x", pady=2)

    def _divider(self, parent):
        tk.Frame(parent, bg=GOLD_COLOR, height=1).pack(fill="x", pady=5)

    def _select_chip(self, value):
        self.current_chip = value
        for d, btn in self.chip_btns.items():
            if d == value:
                btn.config(relief="sunken", highlightbackground=GOLD_LT,
                           highlightthickness=2)
            else:
                btn.config(relief="raised", highlightthickness=0)

    def _set_bet_mode(self, mode):
        self._bet_mode     = mode
        self._mode_pending = []
        for m, btn in self.mode_btns.items():
            btn.config(bg=GOLD_COLOR if m == mode else FELT_DARK,
                       fg=BLACK_NUM  if m == mode else WHITE_COLOR)

    # ══════════════════════════════════════════════════════════════════════════
    # Controls bar (bottom)
    # ══════════════════════════════════════════════════════════════════════════
    def _build_controls(self):
        bar = tk.Frame(self, bg=RESULT_BG, pady=7)
        bar.pack(fill="x", side="bottom")
        inner = tk.Frame(bar, bg=RESULT_BG)
        inner.pack()

        self.spin_btn = tk.Button(inner, text="  SPIN  ",
                                  font=self.f_btn, bg=GOLD_COLOR, fg=BLACK_NUM,
                                  activebackground=GOLD_LT,
                                  relief="raised", bd=3, padx=14, pady=5,
                                  command=self._do_spin)
        self.spin_btn.grid(row=0, column=0, padx=16)

        self.lbl_result = tk.Label(inner, text="Place your bets!",
                                   font=self.f_result, bg=RESULT_BG,
                                   fg=WHITE_COLOR, width=22)
        self.lbl_result.grid(row=0, column=1, padx=8)

        self.lbl_outcome = tk.Label(inner, text="",
                                    font=self.f_info, bg=RESULT_BG,
                                    fg=GOLD_LT, width=12)
        self.lbl_outcome.grid(row=0, column=2, padx=8)

    # ══════════════════════════════════════════════════════════════════════════
    # Canvas mouse handlers  (drag-from-chip AND click-on-canvas)
    # ══════════════════════════════════════════════════════════════════════════
    def _canvas_press(self, event):
        """Mouse pressed on canvas — could be start of drag from chip panel,
        or a regular click to place/interact."""
        self._canvas_start = (event.x, event.y)
        self._in_drag = False

    def _canvas_motion(self, event):
        self._in_drag = True

    def _canvas_release(self, event):
        """Mouse released on canvas."""
        if self.spinning:
            return
        x, y = event.x, event.y

        # If a chip is being dragged from the panel (global drag)
        if self._drag_value is not None:
            self._finish_drop(x, y)
            return

        # Otherwise: click interaction
        # 1. Check if clicked on an existing chip to remove it
        items = self.canvas.find_overlapping(x-2, y-2, x+2, y+2)
        for iid in reversed(items):
            tags = self.canvas.gettags(iid)
            for tag in tags:
                if tag.startswith("chip_"):
                    # extract the key from tag — but tag stringification loses tuple
                    # Use the chip_items dict instead
                    for key, ids in self.chip_items.items():
                        if iid in ids:
                            self._remove_bet_by_key(key)
                            return

        # 2. Not a chip click — place a bet
        self._click_place_bet(x, y)

    def _click_chip(self, event, key):
        """Chip label clicked directly — remove that bet group."""
        if self.spinning:
            return
        self._remove_bet_by_key(key)

    # ── Chip panel drag ────────────────────────────────────────────────────────
    def _chip_press(self, event, value):
        if self.spinning:
            return
        self._select_chip(value)
        self._drag_value = value
        self._in_drag    = False
        self._drag_win   = None

    def _chip_motion(self, event):
        if self._drag_value is None:
            return
        self._in_drag = True
        if self._drag_win is None:
            self._drag_win = tk.Toplevel(self)
            self._drag_win.overrideredirect(True)
            self._drag_win.attributes("-topmost", True)
            try:
                self._drag_win.attributes("-alpha", 0.80)
            except Exception:
                pass
            tk.Label(self._drag_win, text=f"${self._drag_value}",
                     font=self.f_chip,
                     bg=CHIP_COLORS[self._drag_value],
                     fg="white", relief="raised", bd=2,
                     padx=6, pady=6).pack()
        self._drag_win.geometry(f"+{event.x_root-16}+{event.y_root-16}")

    def _chip_release(self, event):
        if self._drag_win:
            self._drag_win.destroy()
            self._drag_win = None

        if not self._in_drag or self._drag_value is None:
            self._drag_value = None
            return

        # Convert root coords to canvas coords
        cx = self.canvas.winfo_rootx()
        cy = self.canvas.winfo_rooty()
        rel_x = event.x_root - cx
        rel_y = event.y_root - cy

        if (0 <= rel_x <= self.canvas.winfo_width() and
                0 <= rel_y <= self.canvas.winfo_height()):
            self._finish_drop(rel_x, rel_y)

        self._drag_value = None

    def _finish_drop(self, x, y):
        """Place a chip at canvas coords (x,y)."""
        key = self._find_bet_key(x, y)
        if key:
            self._place_bet_on_key(key, self._drag_value or self.current_chip)
        self._drag_value = None

    # ── Click-to-place ─────────────────────────────────────────────────────────
    def _click_place_bet(self, x, y):
        """Handle a click on canvas (no drag). Use _bet_mode to determine bet."""
        mode = self._bet_mode

        # For straight / outside bets: just find the cell and place
        if mode == "straight":
            key = self._find_straight_key(x, y)
            if key:
                self._place_bet_on_key(key, self.current_chip)
            return

        if mode in ("dozen", "column", "color", "parity", "half"):
            key = self._find_outside_key(x, y, mode)
            if key:
                self._place_bet_on_key(key, self.current_chip)
            return

        # Multi-number overlay bets: find nearest overlay zone matching mode
        key = self._find_overlay_key(x, y, mode)
        if key:
            self._place_bet_on_key(key, self.current_chip)

    def _find_bet_key(self, x, y):
        """Universal: find best bet key at (x,y) — prefers overlay zones."""
        # Check overlay zones first (they're narrower hot-zones)
        for (key, (hx1, hy1, hx2, hy2)) in self.overlay_zones:
            if hx1 <= x <= hx2 and hy1 <= y <= hy2:
                return key

        # Then check straight / outside cell coords
        for key, (x1, y1, x2, y2) in self.cell_coords.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key

        return None

    def _find_straight_key(self, x, y):
        for key, (x1, y1, x2, y2) in self.cell_coords.items():
            if key[0] == "straight" and x1 <= x <= x2 and y1 <= y <= y2:
                return key
        return None

    def _find_outside_key(self, x, y, mode):
        for key, (x1, y1, x2, y2) in self.cell_coords.items():
            if key[0] == mode and x1 <= x <= x2 and y1 <= y <= y2:
                return key
        return None

    def _find_overlay_key(self, x, y, mode):
        """Find overlay zone of given type nearest to (x,y)."""
        best_key  = None
        best_dist = 999999
        for (key, (hx1, hy1, hx2, hy2)) in self.overlay_zones:
            if key[0] != mode:
                continue
            # Check if inside zone
            if hx1 <= x <= hx2 and hy1 <= y <= hy2:
                return key
            # Otherwise find closest
            cx_ = (hx1 + hx2) / 2
            cy_ = (hy1 + hy2) / 2
            d   = (x - cx_) ** 2 + (y - cy_) ** 2
            if d < best_dist:
                best_dist = d
                best_key  = key
        return best_key

    # ══════════════════════════════════════════════════════════════════════════
    # Placing / removing bets
    # ══════════════════════════════════════════════════════════════════════════
    def _place_bet_on_key(self, key, chip_val):
        if self.spinning:
            return
        bet_type = key[0]
        sel      = key[1]
        if isinstance(sel, tuple) and bet_type not in ("dozen", "column"):
            sel = list(sel)

        total_after = sum(b["amount"] for b in self.placed_bets) + chip_val
        if not logic.validate_balance(self.balance, total_after):
            self._flash("Insufficient balance!")
            return

        if not logic.bets_placement(bet_type, sel, chip_val):
            return

        self.placed_bets.append({"type": bet_type, "selection": sel,
                                  "amount": chip_val})
        self._refresh()

    def _remove_bet_by_key(self, key):
        """Remove the most-recently-placed bet matching this key."""
        if self.spinning:
            return
        for i in range(len(self.placed_bets) - 1, -1, -1):
            if self._bet_key(self.placed_bets[i]) == key:
                del self.placed_bets[i]
                self._refresh()
                return

    def _remove_selected_bet(self):
        """Remove the bet selected in the listbox."""
        if self.spinning:
            return
        sel = self.bets_listbox.curselection()
        if not sel:
            self._flash("Select a bet in the list first.")
            return
        idx = sel[0]
        if 0 <= idx < len(self.placed_bets):
            del self.placed_bets[idx]
            self._refresh()

    def _clear_bets(self):
        if self.spinning:
            return
        self.placed_bets.clear()
        self._refresh()

    def _refresh(self):
        self._update_header()
        self._update_bets_list()
        self._redraw_chips()

    # ══════════════════════════════════════════════════════════════════════════
    # Spin
    # ══════════════════════════════════════════════════════════════════════════
    def _do_spin(self):
        if self.spinning:
            return
        if not self.placed_bets:
            self._flash("Place at least one bet first!")
            return
        total_bet = sum(b["amount"] for b in self.placed_bets)
        if not logic.validate_balance(self.balance, total_bet):
            self._flash("Bets exceed your balance!")
            return

        self.spinning = True
        self.spin_btn.config(state="disabled", bg="#888844")
        self.lbl_outcome.config(text="")
        self.lbl_result.config(text="Spinning…", fg=GOLD_LT)

        winning = logic.spin_wheel()

        N     = len(logic.WHEEL_ORDER)
        sweep = 360.0 / N
        try:
            widx = logic.WHEEL_ORDER.index(winning)
        except ValueError:
            widx = 0

        # The wheel will rotate; ball lands at pocket angle accounting for rotation
        # We'll spin ~8 full rotations + land on pocket
        total_wheel_rot = 360 * 8 + widx * sweep + sweep / 2
        target_ball_rel = -(360 * 12)    # ball spins opposite direction

        self._spin_total_wheel = total_wheel_rot
        self._spin_target_ball = target_ball_rel
        self._spin_winning     = winning
        self._spin_step        = 0
        self._spin_total_steps = 180      # ~7s at 16ms * 3 decel phases
        self._spin_start_wheel = self._wheel_angle
        self._spin_start_ball  = self._ball_angle

        self._animate_step()

    def _animate_step(self):
        step  = self._spin_step
        total = self._spin_total_steps

        if step >= total:
            # Calculate final angles
            final_wheel = (self._spin_start_wheel + self._spin_total_wheel) % 360
            # Ball pocket angle = wheel angle + winning pocket offset
            N     = len(logic.WHEEL_ORDER)
            sweep = 360.0 / N
            widx  = logic.WHEEL_ORDER.index(self._spin_winning)
            final_ball = (final_wheel + widx * sweep + sweep / 2) % 360

            self._wheel_angle = final_wheel
            self._ball_angle  = final_ball
            self._draw_wheel_frame()
            self._draw_ball(r_frac=0.74)
            self._finish_spin(self._spin_winning)
            return

        t = step / total   # 0..1

        # Ease-out cubic
        ease = 1 - (1 - t) ** 3

        self._wheel_angle = (self._spin_start_wheel +
                             self._spin_total_wheel * ease) % 360
        self._ball_angle  = (self._spin_start_ball +
                             self._spin_target_ball * ease) % 360

        self._draw_wheel_frame()
        self._draw_ball()

        # Variable delay: fast at start, slow at end
        delay = int(16 + 80 * t)
        self._spin_step += 1
        self._anim_id = self.after(delay, self._animate_step)

    def _finish_spin(self, n):
        color = logic.number_color(n)
        cmap  = {"red": "#ff5533", "black": "#cccccc", "green": "#44ff88"}
        lmap  = {"red": "RED",     "black": "BLACK",   "green": "GREEN"}
        disp  = logic.display_number(n)

        self.lbl_result.config(text=f"  {disp} — {lmap[color]}  ",
                               fg=cmap[color])
        self.lbl_wheel_num.config(text=disp, fg=cmap[color])

        total_bet = sum(b["amount"] for b in self.placed_bets)
        total_won = logic.resolve_bets(self.placed_bets, n)
        net       = total_won - total_bet
        self.balance += net

        if net > 0:
            self.lbl_outcome.config(text=f"+${net:,}", fg="#66ff66")
        elif net < 0:
            self.lbl_outcome.config(text=f"-${abs(net):,}", fg="#ff6666")
        else:
            self.lbl_outcome.config(text="Push", fg=GOLD_LT)

        self.placed_bets.clear()
        self._refresh()

        self.spinning = False
        self.spin_btn.config(state="normal", bg=GOLD_COLOR)

        if self.balance <= 0:
            self.balance = 0
            self._update_header()
            self.after(500, self._show_bankrupt)

    # ══════════════════════════════════════════════════════════════════════════
    # Bankruptcy screen
    # ══════════════════════════════════════════════════════════════════════════
    def _show_bankrupt(self):
        win = tk.Toplevel(self)
        win.title("Bankrupt")
        win.configure(bg="#080808")
        win.resizable(False, False)
        win.grab_set()
        win.transient(self)
        W, H = 500, 340
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        win.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")

        tk.Label(win, text="💸", font=tkfont.Font(size=52),
                 bg="#080808").pack(pady=(20, 0))
        tk.Label(win, text="B A N K R U P T",
                 font=self.f_bust, bg="#080808", fg=RED_COLOR).pack(pady=4)
        tk.Label(win,
                 text="You've lost everything.\nThe house always wins.",
                 font=self.f_info, bg="#080808", fg=WHITE_COLOR,
                 justify="center").pack(pady=8)

        bf = tk.Frame(win, bg="#080808")
        bf.pack(pady=16)

        def restart():
            self.balance = 1_000
            self._refresh()
            self.lbl_result.config(text="Place your bets!", fg=WHITE_COLOR)
            self.lbl_outcome.config(text="")
            self.lbl_wheel_num.config(text="?", fg=GOLD_COLOR)
            win.destroy()

        tk.Button(bf, text="▶  Play Again  ($1,000)",
                  font=self.f_btn, bg=GOLD_COLOR, fg=BLACK_NUM,
                  activebackground=GOLD_LT, relief="raised", bd=3,
                  padx=10, pady=6, command=restart).grid(row=0, column=0, padx=10)
        tk.Button(bf, text="Quit",
                  font=self.f_btn, bg="#8b1a1a", fg=WHITE_COLOR,
                  activebackground=RED_BRIGHT, relief="raised", bd=3,
                  padx=10, pady=6, command=self.destroy).grid(row=0, column=1, padx=10)

    # ══════════════════════════════════════════════════════════════════════════
    # Helpers
    # ══════════════════════════════════════════════════════════════════════════
    def _update_header(self):
        self.lbl_balance.config(text=f"${self.balance:,}")
        total = sum(b["amount"] for b in self.placed_bets)
        self.lbl_total_bet.config(text=f"${total:,}")

    def _update_bets_list(self):
        self.bets_listbox.delete(0, "end")
        for bet in self.placed_bets:
            t = bet["type"]
            s = bet["selection"]
            a = bet["amount"]
            if t == "straight":
                desc = f"#{logic.display_number(s)}"
            elif t == "color":
                desc = s.capitalize()
            elif t == "parity":
                desc = s.capitalize()
            elif t == "half":
                desc = "1-18" if s == "low" else "19-36"
            elif t == "dozen":
                desc = f"{s}{'st' if s==1 else 'nd' if s==2 else 'rd'} Dozen"
            elif t == "column":
                desc = f"Column {s}  (2:1)"
            elif t == "five":
                desc = "Five (0/00/1-3)"
            elif t in ("split", "street", "corner", "line"):
                nums = s if isinstance(s, (list, tuple)) else [s]
                desc = (f"{t.capitalize()}: "
                        + ",".join(logic.display_number(x) for x in nums))
            else:
                desc = t
            self.bets_listbox.insert("end", f"  {desc:<22} ${a}")

    def _flash(self, msg):
        orig    = self.lbl_result.cget("text")
        orig_fg = self.lbl_result.cget("fg")
        self.lbl_result.config(text=msg, fg="#ff9900")
        self.after(1600, lambda: self.lbl_result.config(text=orig, fg=orig_fg))


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = RouletteApp()
    app.mainloop()