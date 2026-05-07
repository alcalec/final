# Darker, quicker, new
"""
roulette_gui.py
---------------
Tkinter GUI for European Roulette.
Imports all game logic from roulette_logic.py.

Run this file to start the game:
    python roulette_gui.py
"""

import tkinter as tk
from tkinter import messagebox, font as tkfont

import roulette_logic as logic

# ── Style constants ────────────────────────────────────────────────────────────
BG_COLOR        = "#0d1f0f"   # very dark green outer background
FELT_COLOR      = "#1a5c2a"   # casino felt green
FELT_DARK       = "#154d23"   # darker felt for alternating cells
GOLD_COLOR      = "#c9a84c"   # gold accent
GOLD_LT         = "#f0d080"   # light gold for highlights
WHITE_COLOR     = "#f5f0e8"   # warm white text
RED_COLOR       = "#cc2200"   # number red
RED_HOVER       = "#e03010"
BLACK_COLOR     = "#1a1a1a"   # number black
BLACK_HOVER     = "#333333"
GREEN_COLOR     = "#1a7a30"   # zero green
HEADER_BG       = "#0a1a0c"
PANEL_BG        = "#122918"
RESULT_BG       = "#0a1a0c"

CHIP_COLORS = {
    1:   "#e8e8e8",
    5:   "#e05c5c",
    10:  "#4a90d9",
    25:  "#4db84a",
    50:  "#c47de0",
    100: "#e0a030",
}
CHIP_DENOMS = [1, 5, 10, 25, 50, 100]

CELL_W = 52   # pixels per number cell width
CELL_H = 42   # pixels per number cell height
ZERO_W = 52
OUTSIDE_H = 36

# Grid layout: numbers 1-36 in 3 rows × 12 columns (col=1..12, row=1..3)
# Row 1: 3,6,9,...,36  Row 2: 2,5,8,...,35  Row 3: 1,4,7,...,34
def _grid_pos(n):
    """Return (col, row) 1-indexed for number n (1-36) on the betting grid."""
    col = (n - 1) // 3 + 1   # 1..12
    row = 3 - ((n - 1) % 3)  # row 3=bottom(1,4,7..), row 2=mid, row 1=top
    return col, row


class RouletteApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roulette Table")
        self.configure(bg=BG_COLOR)
        self.resizable(True, True)
        self.minsize(960, 680)

        # ── Game state ─────────────────────────────────────────────────────────
        self.balance       = 1000
        self.placed_bets   = []   # list of {"type","selection","amount","key"}
        self.current_chip  = 10
        self.spinning      = False
        self.chip_items    = {}   # canvas_key -> list of canvas oval ids

        # ── Build UI ───────────────────────────────────────────────────────────
        self._build_fonts()
        self._build_header()
        self._build_main()
        self._build_controls()
        self._update_header()

    # ── Fonts ──────────────────────────────────────────────────────────────────
    def _build_fonts(self):
        self.f_title   = tkfont.Font(family="Georgia", size=18, weight="bold")
        self.f_label   = tkfont.Font(family="Georgia", size=11)
        self.f_small   = tkfont.Font(family="Georgia", size=9)
        self.f_num     = tkfont.Font(family="Courier",  size=10, weight="bold")
        self.f_btn     = tkfont.Font(family="Georgia", size=11, weight="bold")
        self.f_chip    = tkfont.Font(family="Courier",  size=8,  weight="bold")
        self.f_result  = tkfont.Font(family="Georgia", size=15, weight="bold")
        self.f_info    = tkfont.Font(family="Georgia", size=12)

    # ── Header ─────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self, bg=HEADER_BG, pady=8)
        hdr.pack(fill="x", side="top")

        tk.Label(hdr, text="✦  EUROPEAN  ROULETTE  ✦",
                 font=self.f_title, bg=HEADER_BG, fg=GOLD_COLOR).pack()

        info = tk.Frame(hdr, bg=HEADER_BG)
        info.pack(pady=(4, 0))

        tk.Label(info, text="BALANCE:", font=self.f_label,
                 bg=HEADER_BG, fg=GOLD_COLOR).grid(row=0, column=0, padx=8)
        self.lbl_balance = tk.Label(info, text="$1,000",
                                    font=self.f_btn, bg=HEADER_BG, fg=WHITE_COLOR)
        self.lbl_balance.grid(row=0, column=1, padx=4)

        tk.Label(info, text="  |  TOTAL BET:", font=self.f_label,
                 bg=HEADER_BG, fg=GOLD_COLOR).grid(row=0, column=2, padx=8)
        self.lbl_total_bet = tk.Label(info, text="$0",
                                       font=self.f_btn, bg=HEADER_BG, fg=WHITE_COLOR)
        self.lbl_total_bet.grid(row=0, column=3, padx=4)

    # ── Main area ──────────────────────────────────────────────────────────────
    def _build_main(self):
        main = tk.Frame(self, bg=BG_COLOR)
        main.pack(fill="both", expand=True, padx=12, pady=8)

        # Left: table canvas
        table_frame = tk.Frame(main, bg=BG_COLOR)
        table_frame.pack(side="left", fill="both", expand=True)

        # Canvas size: zero cell + 12 number columns + outside column
        # Width: ZERO_W + 12*CELL_W + OUTSIDE_H  Height: 3*CELL_H + 2*OUTSIDE_H
        cw = ZERO_W + 12 * CELL_W + OUTSIDE_H + 4
        ch = 3 * CELL_H + 2 * OUTSIDE_H + 4
        self.canvas = tk.Canvas(table_frame, bg=FELT_COLOR,
                                width=cw, height=ch,
                                bd=0, highlightthickness=2,
                                highlightbackground=GOLD_COLOR)
        self.canvas.pack(padx=8, pady=8)
        self._draw_table()

        # Right: betting panel
        self._build_panel(main)

    # ── Draw table ─────────────────────────────────────────────────────────────
    def _draw_table(self):
        c = self.canvas
        c.delete("all")
        self.cell_coords = {}  # key -> (x1,y1,x2,y2) for chip placement

        ox = 2   # origin x
        oy = 2   # origin y

        # ── Zero ──────────────────────────────────────────────────────────────
        x1 = ox
        y1 = oy
        x2 = ox + ZERO_W
        y2 = oy + 3 * CELL_H
        self._draw_cell(c, x1, y1, x2, y2, "0", GREEN_COLOR, "straight", 0)

        # ── Numbers 1-36 ──────────────────────────────────────────────────────
        for n in range(1, 37):
            col, row = _grid_pos(n)
            x1 = ox + ZERO_W + (col - 1) * CELL_W
            y1 = oy + (3 - row) * CELL_H     # row 1=top visually
            x2 = x1 + CELL_W
            y2 = y1 + CELL_H
            color = RED_COLOR if n in logic.RED_NUMBERS else BLACK_COLOR
            self._draw_cell(c, x1, y1, x2, y2, str(n), color, "straight", n)

        # ── Column bets (right side) ───────────────────────────────────────────
        cx1 = ox + ZERO_W + 12 * CELL_W
        cx2 = cx1 + OUTSIDE_H
        for col_num, label in [(3, "2:1"), (2, "2:1"), (1, "2:1")]:
            row = 4 - col_num   # col 3 → row 1 (top), col 1 → row 3 (bottom)
            y1 = oy + (row - 1) * CELL_H
            y2 = y1 + CELL_H
            self._draw_cell(c, cx1, y1, cx2, y2, label, FELT_DARK,
                            "column", col_num, text_color=GOLD_LT)

        # ── Dozen bets (below number grid) ────────────────────────────────────
        dy1 = oy + 3 * CELL_H
        dy2 = dy1 + OUTSIDE_H
        dozen_labels = [(1, "1st 12"), (2, "2nd 12"), (3, "3rd 12")]
        for dozen_num, label in dozen_labels:
            dx1 = ox + ZERO_W + (dozen_num - 1) * 4 * CELL_W
            dx2 = dx1 + 4 * CELL_W
            self._draw_cell(c, dx1, dy1, dx2, dy2, label, FELT_DARK,
                            "dozen", dozen_num, text_color=GOLD_LT)

        # ── Outside bets row ──────────────────────────────────────────────────
        ey1 = oy + 3 * CELL_H + OUTSIDE_H
        ey2 = ey1 + OUTSIDE_H
        outside = [
            ("1-18",  "half",   "low"),
            ("EVEN",  "parity", "even"),
            ("RED",   "color",  "red"),
            ("BLACK", "color",  "black"),
            ("ODD",   "parity", "odd"),
            ("19-36", "half",   "high"),
        ]
        slot_w = (12 * CELL_W) // 6
        for i, (label, bet_type, sel) in enumerate(outside):
            ex1 = ox + ZERO_W + i * slot_w
            ex2 = ex1 + slot_w
            if label == "RED":
                bg = RED_COLOR
            elif label == "BLACK":
                bg = BLACK_COLOR
            else:
                bg = FELT_DARK
            self._draw_cell(c, ex1, ey1, ex2, ey2, label, bg,
                            bet_type, sel, text_color=WHITE_COLOR)

        # ── Redraw chip overlays ───────────────────────────────────────────────
        self._redraw_chips()

    def _draw_cell(self, canvas, x1, y1, x2, y2, text, bg,
                   bet_type, selection, text_color=WHITE_COLOR):
        """Draw one betting cell and bind click."""
        key = (bet_type, selection)
        self.cell_coords[key] = (x1, y1, x2, y2)

        rect = canvas.create_rectangle(x1, y1, x2, y2,
                                       fill=bg, outline=GOLD_COLOR, width=1)
        lbl = canvas.create_text((x1 + x2) // 2, (y1 + y2) // 2,
                                  text=text, fill=text_color,
                                  font=self.f_num)

        for item in (rect, lbl):
            canvas.tag_bind(item, "<Button-1>",
                            lambda e, k=key: self._place_bet_on_key(k))
            canvas.tag_bind(item, "<Enter>",
                            lambda e, r=rect, orig=bg: canvas.itemconfig(r, fill=GOLD_COLOR))
            canvas.tag_bind(item, "<Leave>",
                            lambda e, r=rect, orig=bg: canvas.itemconfig(r, fill=orig))

    # ── Chip overlay ───────────────────────────────────────────────────────────
    def _redraw_chips(self):
        """Repaint chip circles on the canvas for all current bets."""
        # Remove old chip drawings
        for items in self.chip_items.values():
            for iid in items:
                self.canvas.delete(iid)
        self.chip_items = {}

        # Tally amounts per cell key
        totals = {}
        for bet in self.placed_bets:
            k = (bet["type"], bet["selection"])
            totals[k] = totals.get(k, 0) + bet["amount"]

        for key, amount in totals.items():
            if key not in self.cell_coords:
                continue
            x1, y1, x2, y2 = self.cell_coords[key]
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            r = 12
            # Pick chip color by closest denomination
            chip_col = self._chip_color_for_amount(amount)
            oval = self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                           fill=chip_col, outline="white", width=2)
            txt = self.canvas.create_text(cx, cy, text=f"${amount}",
                                          fill="white", font=self.f_chip)
            self.chip_items[key] = [oval, txt]

    def _chip_color_for_amount(self, amount):
        for d in sorted(CHIP_DENOMS, reverse=True):
            if amount >= d:
                return CHIP_COLORS[d]
        return CHIP_COLORS[1]

    # ── Betting panel ──────────────────────────────────────────────────────────
    def _build_panel(self, parent):
        panel = tk.Frame(parent, bg=PANEL_BG, padx=12, pady=10,
                         bd=2, relief="groove")
        panel.pack(side="right", fill="y", padx=(8, 0))

        tk.Label(panel, text="SELECT CHIP", font=self.f_label,
                 bg=PANEL_BG, fg=GOLD_COLOR).pack(pady=(0, 4))

        chip_frame = tk.Frame(panel, bg=PANEL_BG)
        chip_frame.pack()
        self.chip_btns = {}
        for i, d in enumerate(CHIP_DENOMS):
            btn = tk.Button(chip_frame, text=f"${d}",
                            font=self.f_chip, width=5,
                            bg=CHIP_COLORS[d], fg="white",
                            activebackground=GOLD_LT,
                            relief="raised", bd=2,
                            command=lambda v=d: self._select_chip(v))
            btn.grid(row=i // 3, column=i % 3, padx=3, pady=3)
            self.chip_btns[d] = btn
        self._select_chip(10)

        tk.Frame(panel, bg=GOLD_COLOR, height=1).pack(fill="x", pady=10)

        # Bets list
        tk.Label(panel, text="PLACED BETS", font=self.f_label,
                 bg=PANEL_BG, fg=GOLD_COLOR).pack()

        list_frame = tk.Frame(panel, bg=PANEL_BG)
        list_frame.pack(fill="both", expand=True, pady=4)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.bets_listbox = tk.Listbox(list_frame,
                                       yscrollcommand=scrollbar.set,
                                       bg="#0d2210", fg=WHITE_COLOR,
                                       selectbackground=GOLD_COLOR,
                                       font=self.f_small,
                                       width=20, height=10,
                                       bd=0, highlightthickness=0)
        self.bets_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.bets_listbox.yview)

        tk.Frame(panel, bg=GOLD_COLOR, height=1).pack(fill="x", pady=6)

        tk.Button(panel, text="Clear All Bets",
                  font=self.f_btn, bg="#8b1a1a", fg=WHITE_COLOR,
                  activebackground="#cc2200",
                  relief="raised", bd=2, pady=4,
                  command=self._clear_bets).pack(fill="x", pady=2)

    def _select_chip(self, value):
        self.current_chip = value
        for d, btn in self.chip_btns.items():
            if d == value:
                btn.config(relief="sunken", bd=3,
                           highlightbackground=GOLD_LT,
                           highlightthickness=2)
            else:
                btn.config(relief="raised", bd=2,
                           highlightbackground=PANEL_BG,
                           highlightthickness=0)

    # ── Controls bar ───────────────────────────────────────────────────────────
    def _build_controls(self):
        bar = tk.Frame(self, bg=RESULT_BG, pady=10)
        bar.pack(fill="x", side="bottom")

        inner = tk.Frame(bar, bg=RESULT_BG)
        inner.pack()

        self.spin_btn = tk.Button(inner, text="  SPIN  ",
                                  font=self.f_btn, bg=GOLD_COLOR, fg=BLACK_COLOR,
                                  activebackground=GOLD_LT,
                                  relief="raised", bd=3, padx=16, pady=6,
                                  command=self._do_spin)
        self.spin_btn.grid(row=0, column=0, padx=20)

        self.lbl_result = tk.Label(inner, text="Place your bets!",
                                   font=self.f_result, bg=RESULT_BG, fg=WHITE_COLOR,
                                   width=18)
        self.lbl_result.grid(row=0, column=1, padx=10)

        self.lbl_outcome = tk.Label(inner, text="",
                                    font=self.f_info, bg=RESULT_BG, fg=GOLD_LT,
                                    width=14)
        self.lbl_outcome.grid(row=0, column=2, padx=10)

    # ── Place bet ──────────────────────────────────────────────────────────────
    def _place_bet_on_key(self, key):
        if self.spinning:
            return
        bet_type, selection = key
        amount = self.current_chip

        total_after = sum(b["amount"] for b in self.placed_bets) + amount
        if not logic.validate_balance(self.balance, total_after):
            messagebox.showwarning("Insufficient Balance",
                                   f"You only have ${self.balance} available.")
            return

        if not logic.bets_placement(bet_type, selection, amount):
            return

        self.placed_bets.append({
            "type":      bet_type,
            "selection": selection,
            "amount":    amount,
        })
        self._update_bets_list()
        self._update_header()
        self._redraw_chips()

    def _clear_bets(self):
        if self.spinning:
            return
        self.placed_bets.clear()
        self._update_bets_list()
        self._update_header()
        self._redraw_chips()

    # ── Spin ───────────────────────────────────────────────────────────────────
    def _do_spin(self):
        if self.spinning:
            return
        if not self.placed_bets:
            messagebox.showwarning("No Bets", "Please place at least one bet before spinning.")
            return
        total_bet = sum(b["amount"] for b in self.placed_bets)
        if not logic.validate_balance(self.balance, total_bet):
            messagebox.showwarning("Insufficient Balance",
                                   "Your bets exceed your balance.")
            return

        self.spinning = True
        self.spin_btn.config(state="disabled", bg="#888844")
        self.lbl_outcome.config(text="")

        winning_number = logic.spin_wheel()
        self._animate_spin(winning_number, steps=28, delay=60)

    def _animate_spin(self, final, steps, delay):
        if steps <= 0:
            # Land on final
            self._finish_spin(final)
            return

        # Show a random wheel number during animation
        n = logic.WHEEL_ORDER[steps % len(logic.WHEEL_ORDER)]
        color = logic.number_color(n)
        color_map = {"red": "#ff4444", "black": "#aaaaaa", "green": "#44ff88"}
        self.lbl_result.config(text=f"  {n}  ", fg=color_map[color])

        # Slow down near the end
        new_delay = delay + max(0, (28 - steps) * 8)
        self.after(new_delay, lambda: self._animate_spin(final, steps - 1, delay))

    def _finish_spin(self, n):
        color = logic.number_color(n)
        color_map = {"red": "#ff4444", "black": "#cccccc", "green": "#44ff88"}
        label_color = {"red": "RED", "black": "BLACK", "green": "GREEN"}

        self.lbl_result.config(
            text=f"  {n} — {label_color[color]}  ",
            fg=color_map[color]
        )

        total_bet = sum(b["amount"] for b in self.placed_bets)
        total_won = logic.resolve_bets(self.placed_bets, n)
        net = total_won - total_bet

        self.balance += net

        if net > 0:
            self.lbl_outcome.config(text=f"+${net}", fg="#66ff66")
        elif net < 0:
            self.lbl_outcome.config(text=f"-${abs(net)}", fg="#ff6666")
        else:
            self.lbl_outcome.config(text="Push (even)", fg=GOLD_LT)

        self.placed_bets.clear()
        self._update_bets_list()
        self._update_header()
        self._redraw_chips()

        self.spinning = False
        self.spin_btn.config(state="normal", bg=GOLD_COLOR)

        if self.balance <= 0:
            self.balance = 0
            self._update_header()
            again = messagebox.askyesno(
                "Game Over",
                "You've run out of money!\nWould you like to reset with $1,000?"
            )
            if again:
                self.balance = 1000
                self._update_header()
                self.lbl_result.config(text="Place your bets!", fg=WHITE_COLOR)
                self.lbl_outcome.config(text="")

    # ── Helpers ────────────────────────────────────────────────────────────────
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
                desc = f"#{s}"
            elif t == "color":
                desc = s.upper()
            elif t == "parity":
                desc = s.upper()
            elif t == "half":
                desc = "1-18" if s == "low" else "19-36"
            elif t == "dozen":
                desc = f"{s}st/nd/rd 12"
            elif t == "column":
                desc = f"Col {s}"
            else:
                desc = f"{t} {s}"
            self.bets_listbox.insert("end", f" {desc:<12} ${a}")


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = RouletteApp()
    app.mainloop()
