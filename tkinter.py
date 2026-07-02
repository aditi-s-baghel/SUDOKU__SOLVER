"""
=====================================================================
   SUDOKU SOLVER  —  Tkinter Desktop Edition
=====================================================================
A portfolio-grade Sudoku application featuring:

  * A robust backtracking solver with an MRV (minimum-remaining-
    values) heuristic for fast solving and puzzle generation.
  * A true random puzzle generator that always produces a puzzle
    with exactly ONE unique solution, at a chosen difficulty.
  * Manual play tools: Check Solution, Hint, Restart, Clear.
  * Live rule validation (duplicate row/column/box highlighting).
  * A live timer, keyboard navigation, and a detailed status bar.
  * Legacy "auto-solve" tools (instant / animated) for demonstration.

The code is organised into three clear layers:
  1. CORE ENGINE   - pure Sudoku logic, no UI dependencies.
  2. SAMPLE DATA   - a few hand-picked demo puzzles.
  3. UI LAYER      - the Tkinter application itself.

Run with:  python sudoku_solver_tkinter.py
=====================================================================
"""

import random
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox


# =====================================================================
# 1. CORE ENGINE  (solver / generator / validator — no UI code here)
# =====================================================================

def is_valid(board, num, pos):
    """Return True if `num` can legally sit at `pos` (row, col)."""
    r, c = pos
    for j in range(9):
        if board[r][j] == num and j != c:
            return False
    for i in range(9):
        if board[i][c] == num and i != r:
            return False
    br, bc = (r // 3) * 3, (c // 3) * 3
    for i in range(br, br + 3):
        for j in range(bc, bc + 3):
            if board[i][j] == num and (i, j) != pos:
                return False
    return True


def find_empty(board):
    """First empty cell in row-major order, or None if the board is full."""
    for i in range(9):
        for j in range(9):
            if board[i][j] == 0:
                return (i, j)
    return None


def find_empty_mrv(board):
    """Empty cell with the fewest legal candidates (Minimum Remaining
    Values heuristic). Dramatically speeds up solving/generation on
    sparse boards by pruning the search tree early."""
    best_pos, best_candidates, best_len = None, None, 10
    for i in range(9):
        for j in range(9):
            if board[i][j] != 0:
                continue
            candidates = [n for n in range(1, 10) if is_valid(board, n, (i, j))]
            if len(candidates) < best_len:
                best_len, best_pos, best_candidates = len(candidates), (i, j), candidates
                if best_len <= 1:
                    return best_pos, best_candidates
    return best_pos, best_candidates


def solve_board(board, randomized=False):
    """Solve `board` in place using backtracking. Returns True/False."""
    empty = find_empty(board)
    if not empty:
        return True
    r, c = empty
    nums = list(range(1, 10))
    if randomized:
        random.shuffle(nums)
    for n in nums:
        if is_valid(board, n, (r, c)):
            board[r][c] = n
            if solve_board(board, randomized):
                return True
            board[r][c] = 0
    return False


def solve_generator(board):
    """Generator version of the solver, used to animate the solving
    process one placement at a time without freezing the GUI."""
    empty = find_empty(board)
    if not empty:
        yield True
        return
    row, col = empty
    for num in range(1, 10):
        if is_valid(board, num, (row, col)):
            board[row][col] = num
            yield ("place", row, col, num)
            solved = yield from solve_generator(board)
            if solved:
                yield True
                return
            board[row][col] = 0
            yield ("undo", row, col, 0)
    yield False


def count_solutions(board, limit=2):
    """Count solutions up to `limit` (early-exit). Used to guarantee
    every generated puzzle has exactly one unique solution."""
    count = 0

    def backtrack():
        nonlocal count
        if count >= limit:
            return
        pos, candidates = find_empty_mrv(board)
        if pos is None:
            count += 1
            return
        if not candidates:
            return
        r, c = pos
        for n in candidates:
            board[r][c] = n
            backtrack()
            board[r][c] = 0
            if count >= limit:
                return

    backtrack()
    return count


def generate_full_solution():
    """Produce a randomly-filled, fully valid 9x9 solution grid."""
    board = [[0] * 9 for _ in range(9)]
    solve_board(board, randomized=True)
    return board


def remove_cells(solution, target_clues, time_budget=6.0):
    """Dig holes into a complete `solution` until only `target_clues`
    numbers remain, verifying after every removal that the puzzle
    still has a UNIQUE solution. A time budget guards against rare
    pathological cases so the UI never hangs indefinitely."""
    puzzle = [row[:] for row in solution]
    cells = [(i, j) for i in range(9) for j in range(9)]
    random.shuffle(cells)
    clues_left = 81
    start = time.time()

    for (i, j) in cells:
        if clues_left <= target_clues:
            break
        if time.time() - start > time_budget:
            break
        backup = puzzle[i][j]
        puzzle[i][j] = 0
        test_board = [row[:] for row in puzzle]
        if count_solutions(test_board, limit=2) != 1:
            puzzle[i][j] = backup  # removing this cell breaks uniqueness
        else:
            clues_left -= 1

    return puzzle, clues_left


def generate_puzzle(difficulty):
    """Generate a brand-new, uniquely-solvable puzzle for `difficulty`."""
    target_clues = DIFFICULTY_CLUES[difficulty]
    solution = generate_full_solution()
    puzzle, clues_left = remove_cells(solution, target_clues)
    return puzzle, solution, clues_left


def get_conflicts(board):
    """Return the set of (row, col) cells that break Sudoku's row /
    column / 3x3-box uniqueness rule against another filled cell."""
    conflicts = set()
    for i in range(9):
        for j in range(9):
            v = board[i][j]
            if v == 0:
                continue
            for k in range(9):
                if k != j and board[i][k] == v:
                    conflicts.add((i, j))
                    conflicts.add((i, k))
                if k != i and board[k][j] == v:
                    conflicts.add((i, j))
                    conflicts.add((k, j))
            br, bc = (i // 3) * 3, (j // 3) * 3
            for x in range(br, br + 3):
                for y in range(bc, bc + 3):
                    if (x, y) != (i, j) and board[x][y] == v:
                        conflicts.add((i, j))
                        conflicts.add((x, y))
    return conflicts


def get_hint(board, solution):
    """Return (row, col, value) for one random empty cell, filled with
    its correct value — or None if the board has no empty cells."""
    empties = [(i, j) for i in range(9) for j in range(9) if board[i][j] == 0]
    if not empties:
        return None
    i, j = random.choice(empties)
    return i, j, solution[i][j]


DIFFICULTY_CLUES = {
    "Easy": 36,
    "Medium": 32,
    "Hard": 28,
    "Expert": 24,
}


# =====================================================================
# 2. SAMPLE DATA  (fixed demo puzzles, handy for a quick showcase)
# =====================================================================

SAMPLE_PUZZLES = {
    "Classic": [
        [5,3,0,0,7,0,0,0,0],
        [6,0,0,1,9,5,0,0,0],
        [0,9,8,0,0,0,0,6,0],
        [8,0,0,0,6,0,0,0,3],
        [4,0,0,8,0,3,0,0,1],
        [7,0,0,0,2,0,0,0,6],
        [0,6,0,0,0,0,2,8,0],
        [0,0,0,4,1,9,0,0,5],
        [0,0,0,0,8,0,0,7,9],
    ],
    "Easy Demo": [
        [1,0,0,4,8,9,0,0,6],
        [7,3,0,0,0,0,0,4,0],
        [0,0,0,0,0,1,2,9,5],
        [0,0,7,1,2,0,6,0,0],
        [5,0,0,7,0,3,0,0,8],
        [0,0,6,0,9,5,7,0,0],
        [9,1,4,6,0,0,0,0,0],
        [0,2,0,0,0,0,0,3,7],
        [8,0,0,5,1,2,0,0,4],
    ],
}


# =====================================================================
# 3. UI LAYER  (Tkinter application)
# =====================================================================

class SudokuApp:
    # ---- Palette (kept identical to the original dark theme) --------
    BG = "#0f1626"
    PANEL = "#161f36"
    ACCENT = "#3fd0c9"
    ACCENT_DIM = "#25877f"
    GOLD = "#f4c95d"
    HINT_FG = "#8ecae6"
    GIVEN_FG = "#e8ecf7"
    SOLVED_FG = "#3fd0c9"
    ERROR_FG = "#ff6b6b"
    ERROR_BG = "#3a1414"
    ENTRY_BG = "#1d2740"
    ENTRY_BG_ALT = "#212c4a"
    GRID_LINE = "#3a4668"
    THICK_LINE = "#f4c95d"

    def __init__(self, root):
        self.root = root
        self.root.title("Sudoku Solver Pro")
        self.root.configure(bg=self.BG)
        self.root.resizable(False, False)

        self.title_font = tkfont.Font(family="Segoe UI", size=22, weight="bold")
        self.cell_font = tkfont.Font(family="Segoe UI", size=16, weight="bold")
        self.ui_font = tkfont.Font(family="Segoe UI", size=11)
        self.small_font = tkfont.Font(family="Segoe UI", size=9)
        self.status_font = tkfont.Font(family="Segoe UI", size=10, weight="bold")

        # ---- Game state ------------------------------------------------
        self.entries = [[None] * 9 for _ in range(9)]
        self.board = [[0] * 9 for _ in range(9)]         # live values
        self.puzzle = [[0] * 9 for _ in range(9)]         # original givens
        self.solution = [[0] * 9 for _ in range(9)]       # full solution
        self.given_mask = [[False] * 9 for _ in range(9)]
        self.hint_mask = [[False] * 9 for _ in range(9)]
        self.wrong_mask = set()
        self.solved_state = False                         # auto-solved & locked?

        self.difficulty_var = tk.StringVar(value="Medium")
        self.speed = tk.IntVar(value=15)
        self.animating = False

        # ---- Timer -------------------------------------------------
        self.timer_running = False
        self.seconds_elapsed = 0
        self._timer_job = None

        self._build_layout()
        self.load_named_puzzle("Classic")

    # ------------------------------------------------------------------
    # LAYOUT
    # ------------------------------------------------------------------
    def _build_layout(self):
        header = tk.Frame(self.root, bg=self.BG)
        header.pack(padx=24, pady=(20, 8), fill="x")

        tk.Label(header, text="SUDOKU SOLVER", font=self.title_font,
                  bg=self.BG, fg=self.ACCENT).pack(side="left")
        tk.Label(header, text=" PRO", font=self.title_font,
                  bg=self.BG, fg=self.GOLD).pack(side="left")

        body = tk.Frame(self.root, bg=self.BG)
        body.pack(padx=24, pady=(8, 8))

        # ---- Grid panel --------------------------------------------
        grid_panel = tk.Frame(body, bg=self.PANEL, bd=0)
        grid_panel.grid(row=0, column=0, padx=(0, 20))
        grid_frame = tk.Frame(grid_panel, bg=self.THICK_LINE)
        grid_frame.pack(padx=14, pady=14)

        vcmd = (self.root.register(self._validate_keystroke), "%P")

        for br in range(3):
            for bc in range(3):
                block = tk.Frame(grid_frame, bg=self.GRID_LINE,
                                  highlightbackground=self.THICK_LINE,
                                  highlightthickness=2)
                block.grid(row=br, column=bc, padx=1, pady=1)
                for r in range(3):
                    for c in range(3):
                        i, j = br * 3 + r, bc * 3 + c
                        bg = self.ENTRY_BG if (r + c) % 2 == 0 else self.ENTRY_BG_ALT
                        e = tk.Entry(
                            block, width=2, font=self.cell_font, justify="center",
                            bd=0, bg=bg, fg=self.GIVEN_FG, insertbackground=self.ACCENT,
                            disabledbackground=bg, disabledforeground=self.GOLD,
                            highlightthickness=1, highlightbackground=self.GRID_LINE,
                            highlightcolor=self.ACCENT,
                            validate="key", validatecommand=vcmd,
                        )
                        e.grid(row=r, column=c, ipady=10, padx=1, pady=1)
                        e.bind("<KeyRelease>", lambda ev, ii=i, jj=j: self._on_key_release(ev, ii, jj))
                        e.bind("<Up>", lambda ev, ii=i, jj=j: self._on_arrow(ii, jj, -1, 0))
                        e.bind("<Down>", lambda ev, ii=i, jj=j: self._on_arrow(ii, jj, 1, 0))
                        e.bind("<Left>", lambda ev, ii=i, jj=j: self._on_arrow(ii, jj, 0, -1))
                        e.bind("<Right>", lambda ev, ii=i, jj=j: self._on_arrow(ii, jj, 0, 1))
                        self.entries[i][j] = e
                        self.base_bg = {}  # placeholder, set below

        # remember each cell's base (checkerboard) background for repainting
        self.base_bg_grid = [[None] * 9 for _ in range(9)]
        for br in range(3):
            for bc in range(3):
                for r in range(3):
                    for c in range(3):
                        i, j = br * 3 + r, bc * 3 + c
                        self.base_bg_grid[i][j] = self.ENTRY_BG if (r + c) % 2 == 0 else self.ENTRY_BG_ALT

        # ---- Control panel ------------------------------------------
        controls = tk.Frame(body, bg=self.BG)
        controls.grid(row=0, column=1, sticky="n")

        self._section_label(controls, "PUZZLES")
        for name in SAMPLE_PUZZLES:
            self._make_button(controls, name, lambda n=name: self.load_named_puzzle(n)).pack(fill="x", pady=3)

        diff_row = tk.Frame(controls, bg=self.BG)
        diff_row.pack(fill="x", pady=(6, 3))
        tk.OptionMenu(diff_row, self.difficulty_var, *DIFFICULTY_CLUES.keys()).pack(
            fill="x")
        self._make_button(controls, "🎲 Generate Random", self.generate_random).pack(fill="x", pady=(3, 16))

        self._section_label(controls, "PLAY")
        self._make_button(controls, "✔  Check Solution", self.check_solution, accent=True).pack(fill="x", pady=3)
        self._make_button(controls, "💡 Hint", self.give_hint).pack(fill="x", pady=3)
        self._make_button(controls, "↺  Restart Puzzle", self.restart_puzzle).pack(fill="x", pady=3)
        self._make_button(controls, "✕  Clear Board", self.clear_board).pack(fill="x", pady=(3, 16))

        self._section_label(controls, "AUTO-SOLVE")
        self._make_button(controls, "▶  Solve Instantly", self.solve_instant).pack(fill="x", pady=3)
        self._make_button(controls, "✦  Solve Animated", self.solve_animated).pack(fill="x", pady=3)
        tk.Scale(controls, from_=1, to=60, orient="horizontal", variable=self.speed,
                  bg=self.BG, fg=self.ACCENT, troughcolor=self.PANEL,
                  highlightthickness=0, font=self.small_font, showvalue=False).pack(fill="x", pady=(6, 0))
        tk.Label(controls, text="slow ────────── fast", font=self.small_font,
                  bg=self.BG, fg="#8b96b8").pack(anchor="w")

        # ---- Status bar -----------------------------------------------
        status_bar = tk.Frame(self.root, bg=self.PANEL)
        status_bar.pack(padx=24, pady=(4, 20), fill="x")

        self.lbl_difficulty = self._status_field(status_bar, "Difficulty")
        self.lbl_timer = self._status_field(status_bar, "Time")
        self.lbl_remaining = self._status_field(status_bar, "Empty")
        self.lbl_status = self._status_field(status_bar, "Status", stretch=True)

    def _section_label(self, parent, text):
        tk.Label(parent, text=text, font=self.ui_font, bg=self.BG, fg=self.GOLD).pack(
            anchor="w", pady=(10, 6))

    def _status_field(self, parent, caption, stretch=False):
        wrap = tk.Frame(parent, bg=self.PANEL)
        wrap.pack(side="left", padx=14, pady=10, fill="x", expand=stretch)
        tk.Label(wrap, text=caption.upper(), font=self.small_font, bg=self.PANEL,
                  fg="#8b96b8").pack(anchor="w")
        value = tk.Label(wrap, text="—", font=self.status_font, bg=self.PANEL, fg=self.ACCENT)
        value.pack(anchor="w")
        return value

    def _make_button(self, parent, text, command, accent=False):
        bg = self.ACCENT if accent else self.PANEL
        fg = self.BG if accent else self.ACCENT
        b = tk.Label(parent, text=text, font=self.ui_font, bg=bg, fg=fg,
                      bd=0, padx=10, pady=9, cursor="hand2")
        b.bind("<Button-1>", lambda e: command())
        b.bind("<Enter>", lambda e: b.config(bg=self.ACCENT_DIM if accent else self.ENTRY_BG))
        b.bind("<Leave>", lambda e: b.config(bg=bg))
        return b

    # ------------------------------------------------------------------
    # INPUT VALIDATION / NAVIGATION
    # ------------------------------------------------------------------
    def _validate_keystroke(self, proposed):
        """Tkinter 'validatecommand': only blank or a single digit 1-9
        is ever allowed to reach the Entry widget."""
        if proposed == "":
            return True
        return len(proposed) == 1 and proposed in "123456789"

    def _on_key_release(self, event, i, j):
        if self.given_mask[i][j] or self.hint_mask[i][j] or self.solved_state:
            return

        val = self.entries[i][j].get()
        new_val = int(val) if val.isdigit() else 0
        if self.board[i][j] != new_val:
            self.board[i][j] = new_val
            self.wrong_mask.discard((i, j))  # editing clears the "wrong" flag

        self._repaint_all()
        self._refresh_status()

        if event.keysym == "BackSpace":
            if val == "":
                self._focus_step(i, j, -1)
        elif val != "":
            self._focus_step(i, j, 1)

    def _on_arrow(self, i, j, di, dj):
        ni, nj = i + di, j + dj
        if 0 <= ni < 9 and 0 <= nj < 9:
            self.entries[ni][nj].focus_set()
        return "break"

    def _editable_cells_order(self):
        return [(i, j) for i in range(9) for j in range(9)
                if not (self.given_mask[i][j] or self.hint_mask[i][j])]

    def _focus_step(self, i, j, direction):
        """Move focus to the next/previous editable cell in row-major order."""
        order = self._editable_cells_order()
        if (i, j) not in order:
            return
        idx = order.index((i, j))
        idx += direction
        if 0 <= idx < len(order):
            ni, nj = order[idx]
            self.entries[ni][nj].focus_set()

    # ------------------------------------------------------------------
    # RENDERING
    # ------------------------------------------------------------------
    def _write_cell(self, i, j, val, fg, bg, disabled):
        e = self.entries[i][j]
        e.config(state="normal")
        e.delete(0, tk.END)
        if val:
            e.insert(0, str(val))
        e.config(fg=fg, bg=bg, disabledbackground=bg, disabledforeground=fg)
        if disabled:
            e.config(state="disabled")

    def _repaint_all(self):
        conflicts = get_conflicts(self.board)
        for i in range(9):
            for j in range(9):
                self._repaint_cell(i, j, conflicts)

    def _repaint_cell(self, i, j, conflicts=None):
        if conflicts is None:
            conflicts = get_conflicts(self.board)
        base_bg = self.base_bg_grid[i][j]
        val = self.board[i][j]

        if (i, j) in self.wrong_mask or (i, j) in conflicts:
            bg, fg = self.ERROR_BG, self.ERROR_FG
        elif self.given_mask[i][j]:
            bg, fg = base_bg, self.GOLD
        elif self.hint_mask[i][j]:
            bg, fg = base_bg, self.HINT_FG
        elif self.solved_state:
            bg, fg = base_bg, self.SOLVED_FG
        else:
            bg, fg = base_bg, self.GIVEN_FG

        disabled = self.given_mask[i][j] or self.hint_mask[i][j] or self.solved_state
        self._write_cell(i, j, val, fg, bg, disabled)

    def _refresh_status(self, message=None):
        remaining = sum(1 for i in range(9) for j in range(9) if self.board[i][j] == 0)
        self.lbl_difficulty.config(text=self.difficulty_var.get())
        self.lbl_timer.config(text=self._format_time(self.seconds_elapsed))
        self.lbl_remaining.config(text=str(remaining))
        if message is not None:
            self.lbl_status.config(text=message)

    @staticmethod
    def _format_time(seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02d}:{s:02d}"

    # ------------------------------------------------------------------
    # TIMER
    # ------------------------------------------------------------------
    def _start_timer(self, reset=True):
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None
        if reset:
            self.seconds_elapsed = 0
        self.timer_running = True
        self._tick()

    def _stop_timer(self):
        self.timer_running = False
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None

    def _tick(self):
        if not self.timer_running:
            return
        self.lbl_timer.config(text=self._format_time(self.seconds_elapsed))
        self.seconds_elapsed += 1
        self._timer_job = self.root.after(1000, self._tick)

    # ------------------------------------------------------------------
    # PUZZLE LOADING
    # ------------------------------------------------------------------
    def _load_board(self, puzzle, solution, difficulty_label):
        self.puzzle = [row[:] for row in puzzle]
        self.solution = [row[:] for row in solution]
        self.board = [row[:] for row in puzzle]
        self.given_mask = [[puzzle[i][j] != 0 for j in range(9)] for i in range(9)]
        self.hint_mask = [[False] * 9 for _ in range(9)]
        self.wrong_mask = set()
        self.solved_state = False
        self.difficulty_var.set(difficulty_label)
        self._repaint_all()
        self._start_timer(reset=True)
        self._refresh_status()

    def load_named_puzzle(self, name):
        puzzle = [row[:] for row in SAMPLE_PUZZLES[name]]
        solution = [row[:] for row in puzzle]
        solve_board(solution)  # compute the reference solution
        self._load_board(puzzle, solution, name)
        self._refresh_status(f"Loaded '{name}' puzzle. Good luck!")

    def generate_random(self):
        difficulty = self.difficulty_var.get()
        self._refresh_status(f"Generating a {difficulty} puzzle…")
        self.root.update_idletasks()
        puzzle, solution, clues_left = generate_puzzle(difficulty)
        self._load_board(puzzle, solution, difficulty)
        self._refresh_status(f"New {difficulty} puzzle ready ({clues_left} clues). Unique solution guaranteed.")

    # ------------------------------------------------------------------
    # PLAY ACTIONS
    # ------------------------------------------------------------------
    def restart_puzzle(self):
        self.board = [row[:] for row in self.puzzle]
        self.hint_mask = [[False] * 9 for _ in range(9)]
        self.wrong_mask = set()
        self.solved_state = False
        self._repaint_all()
        self._start_timer(reset=True)
        self._refresh_status("Puzzle restarted — original numbers restored.")

    def clear_board(self):
        self.board = [[0] * 9 for _ in range(9)]
        self.puzzle = [[0] * 9 for _ in range(9)]
        self.solution = [[0] * 9 for _ in range(9)]
        self.given_mask = [[False] * 9 for _ in range(9)]
        self.hint_mask = [[False] * 9 for _ in range(9)]
        self.wrong_mask = set()
        self.solved_state = False
        self._repaint_all()
        self._start_timer(reset=True)
        self._refresh_status("Board cleared. Type your own puzzle or load one.")

    def check_solution(self):
        remaining = sum(1 for i in range(9) for j in range(9) if self.board[i][j] == 0)
        if remaining > 0:
            messagebox.showinfo("Incomplete", "Puzzle is not completed.")
            self._refresh_status(f"Incomplete — {remaining} empty cell(s) left.")
            return

        if not self._has_reference_solution():
            messagebox.showwarning("No reference solution",
                                     "This board has no known solution to check against "
                                     "(it may be unsolvable). Try Auto-Solve instead.")
            return

        wrong = {(i, j) for i in range(9) for j in range(9)
                 if self.board[i][j] != self.solution[i][j]}

        if not wrong:
            self.wrong_mask = set()
            self._repaint_all()
            self._stop_timer()
            self._refresh_status(f"Solved correctly in {self._format_time(self.seconds_elapsed)}! 🎉")
            messagebox.showinfo("🎉 Congratulations!", "🎉 Congratulations! You solved the puzzle!")
        else:
            self.wrong_mask = wrong
            self._repaint_all()
            self._refresh_status(f"{len(wrong)} cell(s) incorrect — highlighted in red.")

    def _has_reference_solution(self):
        return any(v != 0 for row in self.solution for v in row)

    def give_hint(self):
        if not self._has_reference_solution():
            messagebox.showwarning("No hints available",
                                     "Load or generate a puzzle first so a solution is known.")
            return
        result = get_hint(self.board, self.solution)
        if result is None:
            self._refresh_status("Board is already full.")
            return
        i, j, val = result
        self.board[i][j] = val
        self.hint_mask[i][j] = True
        self.wrong_mask.discard((i, j))
        self._repaint_all()
        self._refresh_status(f"Hint placed at row {i+1}, column {j+1}.")

    # ------------------------------------------------------------------
    # AUTO-SOLVE
    # ------------------------------------------------------------------
    def solve_instant(self):
        if self.animating:
            return
        working = [row[:] for row in self.board]
        start = time.perf_counter()
        ok = solve_board(working)
        elapsed_ms = (time.perf_counter() - start) * 1000

        if ok:
            self.board = working
            self.solved_state = True
            self._repaint_all()
            self._stop_timer()
            self._refresh_status(f"Auto-solved in {elapsed_ms:.1f} ms.")
        else:
            self._refresh_status("No solution exists for this board.")

    def solve_animated(self):
        if self.animating:
            return
        board = [row[:] for row in self.board]
        self.animating = True
        self._refresh_status("Solving with animation…")
        gen = solve_generator(board)
        self._animate_step(gen, board)

    def _animate_step(self, gen, board):
        try:
            step = next(gen)
        except StopIteration:
            step = False

        if step is True:
            self.board = board
            self.solved_state = True
            self._repaint_all()
            self._stop_timer()
            self._refresh_status("Solved! ✔")
            self.animating = False
            return
        if step is False:
            self._refresh_status("No solution exists for this board.")
            self.animating = False
            return

        action, r, c, num = step
        self.board[r][c] = num if action == "place" else 0
        self._repaint_cell(r, c)
        delay = max(1, 65 - self.speed.get())
        self.root.after(delay, lambda: self._animate_step(gen, board))


def main():
    root = tk.Tk()
    SudokuApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()