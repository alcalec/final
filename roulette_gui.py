"""
roulette_gui.py
---------------
Tkinter GUI for European Roulette.
Run this file to start the game.
Requires roulette_logic.py in the same directory.
No external dependencies — standard library only.
"""

from tkinter import *
from tkinter import messagebox
import roulette_logic as logic

# ── Style Constants ────────────────────────────────────────────────────────────
FELT_GREEN   = "#1a5c2a"
FELT_DARK    = "#134820"
FELT_BORDER  = "#0d3018"
GOLD         = "#c9a84c"
GOLD_LIGHT   = "#f0d080"
WHITE        = "#f5f0e8"
CREAM        = "#d4c9a8"
BG_DARK      = "#0d1b12"
HEADER_BG    = "#0d1b12"

RED_COL      = "#c0392b"
RED_HOVER    = "#e74c3c"
BLACK_COL    = "#1a1a1a"
BLACK_HOVER  = "#333333"
GREEN_COL    = "#27ae60"

CHIP_COLORS  = {
    1:   "#e8e8e8",   # white-ish
    5:   "#e05c5c",   # red
    10:  "#5c9ee0",   # blue
    25:  "#7dbf7d",   # green
    50:  "#c47de0",   # purple
    100: "#e8d44d",   # gold
}

FONT_TITLE   = ("Georgia", 20, "bold")
FONT_HEADER  = ("Georgia", 13, "bold")
FONT_LABEL   = ("Georgia", 11)
FONT_SMALL   = ("Georgia", 9)
FONT_NUM     = ("Courier",  9, "bold")
FONT_BTN     = ("Georgia", 11, "bold")
FONT_CHIP    = ("Courier",  8, "bold")
FONT_RESULT  = ("Georgia", 16, "bold")

# Table cell dimensions
CELL_W = 52
CELL_H = 40

# Starting balance
START_BALANCE = 1000


# ── Main Application ───────────────────────────────────────────────────────────

class RouletteApp(Tk):
    def __init__(self):
        super().__init__()
        self.title("Roulette Table")
        self.configure(bg=BG_DARK)
        self.resizable(True, True)
        self.minsize(980, 680)

        # ── Game State ─────────────────────────────────────────────────────────
        self.balance        = START_BALANCE
        self.current_chip   = 10          # active chip denomination
        self.placed_bets    = []          # list of bet dicts
        self.spinning       = False
        self.cell_tags      = {}          # tag → bet dict (type, selection)
        self.chip_canvas_ids= []          # canvas item ids for chip overlays

        self._build_ui()
        self._refresh_header()

    # ── UI Construction ────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Header ─────────────────────────────────────────────────────────────
        hdr = Frame(self, bg=HEADER_BG, pady=6)
        hdr.pack(fill=X)

        Label(hdr, text="✦  EUROPEAN  ROULETTE  ✦",
              font=FONT_TITLE, bg=HEADER_BG, fg=GOLD).pack()

        info_row = Frame(hdr, bg=HEADER_BG)
        info_row.pack()

        self.lbl_balance = Label(info_row, text="", font=FONT_HEADER,
                                 bg=HEADER_BG, fg=GOLD_LIGHT, padx=20)
        self.lbl_balance.pack(side=LEFT)

        self.lbl_total_bet = Label(info_row, text="", font=FONT_HEADER,
                                   bg=HEADER_BG, fg=CREAM, padx=20)
        self.lbl_total_bet.pack(side=LEFT)

        # ── Main body ──────────────────────────────────────────────────────────
        body = Frame(self, bg=BG_DARK)
        body.pack(fill=BOTH, expand=True, padx=10, pady=6)

        # Left: table canvas
        table_frame = Frame(body, bg=FELT_BORDER, bd=2, relief=RIDGE)
        table_frame.pack(side=LEFT, fill=BOTH, expand=True)

        self.canvas = Canvas(table_frame, bg=FELT_GREEN,
                             highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill=BOTH, expand=True)
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        # Right: betting panel
        side = Frame(body, bg=BG_DARK, width=220)
        side.pack(side=RIGHT, fill=Y, padx=(8, 0))
        side.pack_propagate(False)
        self._build_side_panel(side)

        # ── Bottom controls ────────────────────────────────────────────────────
        ctrl = Frame(self, bg=FELT_DARK, pady=8)
        ctrl.pack(fill=X, side=BOTTOM)

        self.btn_spin = Button(ctrl, text="SPIN", font=("Georgia", 14, "bold"),
                               bg=GOLD, fg=BG_DARK, activebackground=GOLD_LIGHT,
                               relief=FLAT, padx=30, pady=6,
                               command=self._do_spin, cursor="hand2")
        self.btn_spin.pack(side=LEFT, padx=20)

        self.btn_clear = Button(ctrl, text="Clear Bets", font=FONT_BTN,
                                bg="#555", fg=WHITE, activebackground="#777",
                                relief=FLAT, padx=12, pady=6,
                                command=self._clear_bets, cursor="hand2")
        self.btn_clear.pack(side=LEFT, padx=6)

        res_frame = Frame(ctrl, bg=FELT_DARK)
        res_frame.pack(side=LEFT, padx=30)

        self.lbl_result = Label(res_frame, text="Place your bets and spin!",
                                font=FONT_RESULT, bg=FELT_DARK, fg=CREAM,
                                width=22, anchor=W)
        self.lbl_result.pack()

        self.lbl_outcome = Label(res_frame, text="",
                                 font=FONT_HEADER, bg=FELT_DARK, fg=GOLD_LIGHT,
                                 anchor=W)
        self.lbl_outcome.pack()

        # Draw the table after layout
        self.after(50, self._draw_table)

    def _build_side_panel(self, parent):
        Label(parent, text="SELECT CHIP", font=("Georgia", 10, "bold"),
              bg=BG_DARK, fg=GOLD).pack(pady=(10, 4))

        chip_frame = Frame(parent, bg=BG_DARK)
        chip_frame.pack()
        self.chip_buttons = {}
        denoms = [1, 5, 10, 25, 50, 100]
        for i, d in enumerate(denoms):
            col = CHIP_COLORS[d]
            btn = Button(chip_frame, text=f"${d}", font=FONT_CHIP,
                         bg=col, fg=BG_DARK if d in (1, 25, 50, 100) else WHITE,
                         width=5, relief=FLAT, bd=0, pady=4,
                         command=lambda v=d: self._select_chip(v),
                         cursor="hand2")
            btn.grid(row=i // 3, column=i % 3, padx=3, pady=3)
            self.chip_buttons[d] = btn
        self._select_chip(10)

        sep = Frame(parent, bg=GOLD, height=1)
        sep.pack(fill=X, pady=10, padx=8)

        Label(parent, text="CURRENT BETS", font=("Georgia", 10, "bold"),
              bg=BG_DARK, fg=GOLD).pack()

        list_frame = Frame(parent, bg=BG_DARK)
        list_frame.pack(fill=BOTH, expand=True, padx=6, pady=4)

        scrollbar = Scrollbar(list_frame, bg=BG_DARK, troughcolor=FELT_DARK)
        scrollbar.pack(side=RIGHT, fill=Y)

        self.bet_listbox = Listbox(list_frame, font=("Courier", 9),
                                   bg=FELT_DARK, fg=CREAM,
                                   selectbackground=GOLD,
                                   selectforeground=BG_DARK,
                                   relief=FLAT, bd=0,
                                   yscrollcommand=scrollbar.set)
        self.bet_listbox.pack(fill=BOTH, expand=True)
        scrollbar.config(command=self.bet_listbox.yview)

        self.lbl_bet_total = Label(parent, text="Total: $0",
                                   font=FONT_LABEL, bg=BG_DARK, fg=GOLD_LIGHT)
        self.lbl_bet_total.pack(pady=4)

        btn_reset = Button(parent, text="New Game ($1000)",
                           font=("Georgia", 9), bg="#333", fg=CREAM,
                           relief=FLAT, pady=4,
                           command=self._reset_game, cursor="hand2")
        btn_reset.pack(fill=X, padx=8, pady=(4, 10))

    # ── Table Drawing ──────────────────────────────────────────────────────────

    def _draw_table(self):
        self.canvas.delete("all")
        self.cell_tags.clear()
        self.chip_canvas_ids.clear()

        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw < 10 or ch < 10:
            self.after(50, self._draw_table)
            return

        # Calculate cell size to fit canvas
        # Grid: 13 cols (0 col + 12 number cols) × 4 rows (3 number rows + outside)
        # Plus bottom outside bets row and right outside bets column
        n_cols = 13   # col for 0 + 12 number columns
        n_rows = 5    # 3 number rows + dozen row + extra outside row

        cell_w = max(36, min(CELL_W, (cw - 120) // n_cols))
        cell_h = max(28, min(CELL_H, (ch - 80) // n_rows))

        ox = (cw - (cell_w * n_cols + 80)) // 2
        oy = 20

        self._cell_w = cell_w
        self._cell_h = cell_h
        self._ox = ox
        self._oy = oy

        self._draw_number_grid(ox, oy, cell_w, cell_h)
        self._draw_outside_bets(ox, oy, cell_w, cell_h)

        # Re-draw any existing chip overlays
        for bet in self.placed_bets:
            tag = bet.get("_tag")
            if tag and tag in self.cell_tags:
                info = self.cell_tags[tag]
                self._draw_chip_on_cell(info["cx"], info["cy"])

    def _draw_number_grid(self, ox, oy, cw, ch):
        """Draw the 0 cell and 1–36 number grid."""
        canvas = self.canvas

        # ── Zero cell (spans 3 rows on the left) ──────────────────────────────
        x0, y0 = ox, oy
        x1, y1 = ox + cw, oy + ch * 3
        tag = "cell_straight_0"
        canvas.create_rectangle(x0, y0, x1, y1,
                                 fill=GREEN_COL, outline=GOLD, width=1, tags=tag)
        canvas.create_text((x0+x1)//2, (y0+y1)//2, text="0",
                            font=("Courier", 11, "bold"), fill=WHITE, tags=tag)
        self.cell_tags[tag] = {
            "type": "straight", "selection": 0,
            "cx": (x0+x1)//2, "cy": (y0+y1)//2
        }
        canvas.tag_bind(tag, "<Button-1>", self._on_cell_click)
        canvas.tag_bind(tag, "<Enter>",
                        lambda e, t=tag: self._hover(t, True))
        canvas.tag_bind(tag, "<Leave>",
                        lambda e, t=tag: self._hover(t, False))

        # ── Numbers 1–36 (3 rows × 12 cols) ───────────────────────────────────
        # Layout: row 0 = top row (3,6,9,…36), row 1 = middle (2,5,8,…35),
        #         row 2 = bottom (1,4,7,…34)
        for num in range(1, 37):
            col = (num - 1) // 3        # 0–11
            row = 2 - ((num - 1) % 3)  # 0=top(3,6…), 2=bottom(1,4…)

            x0 = ox + cw + col * cw
            y0 = oy + row * ch
            x1 = x0 + cw
            y1 = y0 + ch

            color = logic.number_color(num)
            fill  = RED_COL if color == "red" else BLACK_COL

            tag = f"cell_straight_{num}"
            canvas.create_rectangle(x0, y0, x1, y1,
                                     fill=fill, outline=GOLD, width=1, tags=tag)
            canvas.create_text((x0+x1)//2, (y0+y1)//2, text=str(num),
                                font=FONT_NUM, fill=WHITE, tags=tag)
            self.cell_tags[tag] = {
                "type": "straight", "selection": num,
                "cx": (x0+x1)//2, "cy": (y0+y1)//2
            }
            canvas.tag_bind(tag, "<Button-1>", self._on_cell_click)
            canvas.tag_bind(tag, "<Enter>",
                            lambda e, t=tag: self._hover(t, True))
            canvas.tag_bind(tag, "<Leave>",
                            lambda e, t=tag: self._hover(t, False))

    def _draw_outside_bets(self, ox, oy, cw, ch):
        """Draw dozen, column, and even-money outside bet cells."""
        canvas = self.canvas

        grid_right = ox + cw * 13   # right edge of number grid
        grid_bottom = oy + ch * 3   # bottom of number rows

        # ── 2-to-1 Column bets (right side, one per row) ──────────────────────
        col_labels = {1: "2:1", 2: "2:1", 3: "2:1"}
        col_rows   = {1: 0, 2: 1, 3: 2}   # row 0=top(cols of 3,6,9…)
        for col_num, label in col_labels.items():
            row = col_rows[col_num]
            x0 = grid_right
            y0 = oy + row * ch
            x1 = x0 + 48
            y1 = y0 + ch
            tag = f"cell_column_{col_num}"
            canvas.create_rectangle(x0, y0, x1, y1,
                                     fill=FELT_DARK, outline=GOLD, width=1, tags=tag)
            canvas.create_text((x0+x1)//2, (y0+y1)//2, text=label,
                                font=("Georgia", 8, "bold"), fill=GOLD, tags=tag)
            self.cell_tags[tag] = {
                "type": "column", "selection": col_num,
                "cx": (x0+x1)//2, "cy": (y0+y1)//2
            }
            canvas.tag_bind(tag, "<Button-1>", self._on_cell_click)
            canvas.tag_bind(tag, "<Enter>",
                            lambda e, t=tag: self._hover(t, True))
            canvas.tag_bind(tag, "<Leave>",
                            lambda e, t=tag: self._hover(t, False))

        # ── Dozen bets (below number grid, 3 equal sections) ──────────────────
        dozen_w = cw * 4   # each dozen spans 4 number columns
        dozen_labels = {1: "1st 12\n(1–12)", 2: "2nd 12\n(13–24)", 3: "3rd 12\n(25–36)"}
        for doz in range(1, 4):
            x0 = ox + cw + (doz - 1) * dozen_w
            y0 = grid_bottom
            x1 = x0 + dozen_w
            y1 = y0 + ch
            tag = f"cell_dozen_{doz}"
            canvas.create_rectangle(x0, y0, x1, y1,
                                     fill=FELT_DARK, outline=GOLD, width=1, tags=tag)
            canvas.create_text((x0+x1)//2, (y0+y1)//2,
                                text=dozen_labels[doz],
                                font=("Georgia", 8, "bold"), fill=GOLD, tags=tag)
            self.cell_tags[tag] = {
                "type": "dozen", "selection": doz,
                "cx": (x0+x1)//2, "cy": (y0+y1)//2
            }
            canvas.tag_bind(tag, "<Button-1>", self._on_cell_click)
            canvas.tag_bind(tag, "<Enter>",
                            lambda e, t=tag: self._hover(t, True))
            canvas.tag_bind(tag, "<Leave>",
                            lambda e, t=tag: self._hover(t, False))

        # ── Even-money bets (below dozens, 6 cells) ───────────────────────────
        em_y0 = grid_bottom + ch
        em_y1 = em_y0 + ch
        total_em_w = cw * 12
        em_w = total_em_w // 6
        em_x_start = ox + cw   # start after zero column

        em_bets = [
            ("half",   "low",   "1–18",    FELT_DARK),
            ("parity", "even",  "EVEN",    FELT_DARK),
            ("color",  "red",   "RED",     RED_COL),
            ("color",  "black", "BLACK",   BLACK_COL),
            ("parity", "odd",   "ODD",     FELT_DARK),
            ("half",   "high",  "19–36",   FELT_DARK),
        ]
        for i, (btype, sel, label, fill) in enumerate(em_bets):
            x0 = em_x_start + i * em_w
            y0 = em_y0
            x1 = x0 + em_w
            y1 = em_y1
            tag = f"cell_{btype}_{sel}"
            canvas.create_rectangle(x0, y0, x1, y1,
                                     fill=fill, outline=GOLD, width=1, tags=tag)
            canvas.create_text((x0+x1)//2, (y0+y1)//2, text=label,
                                font=("Georgia", 9, "bold"), fill=WHITE, tags=tag)
            self.cell_tags[tag] = {
                "type": btype, "selection": sel,
                "cx": (x0+x1)//2, "cy": (y0+y1)//2
            }
            canvas.tag_bind(tag, "<Button-1>", self._on_cell_click)
            canvas.tag_bind(tag, "<Enter>",
                            lambda e, t=tag: self._hover(t, True))
            canvas.tag_bind(tag, "<Leave>",
                            lambda e, t=tag: self._hover(t, False))

    def _on_canvas_resize(self, event):
        self.after(30, self._draw_table)

    # ── Chip Overlay ───────────────────────────────────────────────────────────

    def _draw_chip_on_cell(self, cx, cy):
        """Draw a chip circle at canvas coordinates (cx, cy)."""
        r = 10
        color = CHIP_COLORS.get(self.current_chip, "#ffffff")
        cid1 = self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                                        fill=color, outline=WHITE, width=1)
        cid2 = self.canvas.create_text(cx, cy, text=f"{self.current_chip}",
                                        font=("Courier", 7, "bold"), fill=BG_DARK)
        self.chip_canvas_ids.extend([cid1, cid2])

    # ── Interaction ────────────────────────────────────────────────────────────

    def _on_cell_click(self, event):
        if self.spinning:
            return
        # Find which tag was clicked
        tags = self.canvas.gettags(CURRENT)
        clicked_tag = None
        for t in tags:
            if t in self.cell_tags:
                clicked_tag = t
                break
        if not clicked_tag:
            return

        info = self.cell_tags[clicked_tag]

        # Check balance
        total_so_far = sum(b["amount"] for b in self.placed_bets)
        if not logic.validate_balance(self.balance, total_so_far + self.current_chip):
            messagebox.showwarning("Insufficient Funds",
                                   f"Not enough balance!\nBalance: ${self.balance}\nNeeded: ${total_so_far + self.current_chip}")
            return

        # Add bet
        bet = {
            "type":      info["type"],
            "selection": info["selection"],
            "amount":    self.current_chip,
            "_tag":      clicked_tag,
        }
        self.placed_bets.append(bet)
        self._draw_chip_on_cell(info["cx"], info["cy"])
        self._refresh_bet_list()
        self._refresh_header()

    def _hover(self, tag, entering):
        if tag not in self.cell_tags:
            return
        # Slightly lighten cell on hover
        items = self.canvas.find_withtag(tag)
        for item in items:
            if self.canvas.type(item) == "rectangle":
                if entering:
                    self.canvas.itemconfig(item, outline=GOLD_LIGHT, width=2)
                else:
                    self.canvas.itemconfig(item, outline=GOLD, width=1)

    def _select_chip(self, denom):
        self.current_chip = denom
        for d, btn in self.chip_buttons.items():
            if d == denom:
                btn.config(relief=SOLID, bd=2)
            else:
                btn.config(relief=FLAT, bd=0)

    def _clear_bets(self):
        if self.spinning:
            return
        self.placed_bets.clear()
        # Remove chip overlays from canvas
        for cid in self.chip_canvas_ids:
            self.canvas.delete(cid)
        self.chip_canvas_ids.clear()
        self._refresh_bet_list()
        self._refresh_header()
        self.lbl_result.config(text="Bets cleared.", fg=CREAM)
        self.lbl_outcome.config(text="")

    def _reset_game(self):
        if self.spinning:
            return
        self.balance = START_BALANCE
        self._clear_bets()
        self.lbl_result.config(text="Place your bets and spin!", fg=CREAM)
        self.lbl_outcome.config(text="")
        self._refresh_header()

    # ── Spin Logic ─────────────────────────────────────────────────────────────

    def _do_spin(self):
        if self.spinning:
            return
        if not self.placed_bets:
            messagebox.showwarning("No Bets", "Please place at least one bet before spinning!")
            return

        total_bet = sum(b["amount"] for b in self.placed_bets)
        if not logic.validate_balance(self.balance, total_bet):
            messagebox.showwarning("Insufficient Funds",
                                   f"Total bets (${total_bet}) exceed balance (${self.balance}).")
            return

        self.spinning = True
        self.btn_spin.config(state=DISABLED, bg="#888")
        self.btn_clear.config(state=DISABLED)
        self.lbl_outcome.config(text="")

        winning_number = logic.spin_wheel()
        self._animate_spin(winning_number, steps=28, delay=60)

    def _animate_spin(self, winning_number, steps, delay):
        """Animate the spinning wheel by cycling through numbers."""
        wheel = logic.WHEEL_ORDER
        if steps > 0:
            show = wheel[steps % len(wheel)]
            color = logic.number_color(show)
            fg = RED_COL if color == "red" else (GREEN_COL if color == "green" else WHITE)
            self.lbl_result.config(text=f"  {show:>2}  ", fg=fg)

            # Slow down as we approach the end
            new_delay = delay + max(0, (28 - steps) * 8)
            self.after(new_delay, lambda: self._animate_spin(winning_number, steps - 1, new_delay))
        else:
            self._finish_spin(winning_number)

    def _finish_spin(self, winning_number):
        color = logic.number_color(winning_number)
        color_name = color.upper()
        fg = RED_COL if color == "red" else (GREEN_COL if color == "green" else WHITE)
        self.lbl_result.config(text=f"  {winning_number}  —  {color_name}  ", fg=fg)

        # Resolve bets
        # resolve_bets returns net: winning bets give profit, losing bets deduct stake
        net = logic.resolve_bets(self.placed_bets, winning_number)
        total_bet = sum(b["amount"] for b in self.placed_bets)
        # Deduct all stakes, then add back winnings (net handles profit side)
        self.balance = self.balance - total_bet + net

        if net > 0:
            self.lbl_outcome.config(text=f"  +${net}  YOU WIN! 🎉", fg="#7dbf7d")
        elif net < 0:
            self.lbl_outcome.config(text=f"  -${abs(net)}  Better luck next time.", fg="#e05c5c")
        else:
            self.lbl_outcome.config(text="  Push — bets returned.", fg=CREAM)

        # Clear bets for next round (visual chips stay briefly, then clear)
        self.placed_bets.clear()
        self._refresh_bet_list()
        self._refresh_header()

        self.spinning = False
        self.btn_spin.config(state=NORMAL, bg=GOLD)
        self.btn_clear.config(state=NORMAL)

        # Remove chip visuals
        for cid in self.chip_canvas_ids:
            self.canvas.delete(cid)
        self.chip_canvas_ids.clear()

        # Check game over
        if self.balance <= 0:
            self.balance = 0
            self._refresh_header()
            self.after(400, self._game_over)

    def _game_over(self):
        result = messagebox.askquestion("Game Over",
                                        "You've run out of chips!\nWould you like to start a new game with $1,000?")
        if result == "yes":
            self._reset_game()

    # ── Refresh Helpers ────────────────────────────────────────────────────────

    def _refresh_header(self):
        self.lbl_balance.config(text=f"Balance:  ${self.balance:,}")
        total = sum(b["amount"] for b in self.placed_bets)
        self.lbl_total_bet.config(text=f"Total Bet:  ${total:,}")
        self.lbl_bet_total.config(text=f"Total: ${total:,}")

    def _refresh_bet_list(self):
        self.bet_listbox.delete(0, END)
        for i, bet in enumerate(self.placed_bets, 1):
            btype = bet["type"].capitalize()
            sel   = bet["selection"]
            amt   = bet["amount"]
            payout = logic.bet_payout(bet["type"])
            line = f"{i:>2}. {btype:<9} {str(sel):<8}  ${amt}  ({payout}:1)"
            self.bet_listbox.insert(END, line)
        total = sum(b["amount"] for b in self.placed_bets)
        self.lbl_bet_total.config(text=f"Total: ${total:,}")


# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = RouletteApp()
    app.mainloop()