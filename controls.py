"""Focusable Tk control card and small presentation helpers."""

import tkinter as tk


SURFACE = "#f3f7ff"
INK = "#26385a"
MUTED_INK = "#64748b"
ACCENT = "#9dc6f6"
ACCENT_ACTIVE = "#7cafea"
BREAK_ACCENT = "#b1c5e6"


def format_time(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    return f"{minutes:02d}:{seconds:02d}"


def format_stats(today_sessions, today_minutes, all_time_sessions, all_time_minutes):
    return (
        f"今日：{today_sessions} 次 · {today_minutes} 分钟\n"
        f"累计：{all_time_sessions} 次 · {all_time_minutes} 分钟"
    )


def parse_minutes(text, previous):
    try:
        value = int(text)
    except ValueError:
        value = 0
    if not 1 <= value <= 180:
        return previous, "请输入 1–180 的整数"
    return value, ""


def rounded_rectangle(canvas, x1, y1, x2, y2, radius=18, **options):
    points = (
        x1 + radius,
        y1,
        x2 - radius,
        y1,
        x2,
        y1,
        x2,
        y1 + radius,
        x2,
        y2 - radius,
        x2,
        y2,
        x2 - radius,
        y2,
        x1 + radius,
        y2,
        x1,
        y2,
        x1,
        y2 - radius,
        x1,
        y1 + radius,
        x1,
        y1,
    )
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **options)


class ControlCard:
    """Expose timer controls through callbacks supplied by ``DorodoroApp``."""
    def __init__(
        self,
        root,
        on_primary,
        on_reset,
        on_mute,
        on_quit,
        on_durations_changed,
        on_toggle_walk,
        on_skip_break,
    ):
        self.root = root
        self.on_durations_changed = on_durations_changed
        self.on_toggle_walk = on_toggle_walk
        self._skip_shown = False
        self.window = tk.Toplevel(root)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg=INK)

        panel = tk.Frame(self.window, bg=SURFACE, padx=18, pady=16)
        panel.pack(padx=2, pady=2, fill="both", expand=True)
        tk.Label(
            panel,
            text="大肥鱼 · 番茄钟",
            bg=SURFACE,
            fg=INK,
            font=("Segoe UI Variable Display", 16, "bold"),
        ).pack(anchor="w")
        tk.Label(
            panel,
            text="陪你专注，也记得休息。",
            bg=SURFACE,
            fg=MUTED_INK,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 8))
        self.stats_var = tk.StringVar()
        tk.Label(
            panel,
            textvariable=self.stats_var,
            justify="left",
            bg=SURFACE,
            fg=MUTED_INK,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 14))

        self.focus_var = tk.StringVar()
        self.break_var = tk.StringVar()
        self._duration_row(panel, "专注", self.focus_var).pack(fill="x", pady=3)
        self._duration_row(panel, "休息", self.break_var).pack(fill="x", pady=3)
        self._walk_row(panel).pack(fill="x", pady=(9, 3))

        self.error_var = tk.StringVar()
        tk.Label(
            panel,
            textvariable=self.error_var,
            bg=SURFACE,
            fg="#b7463c",
            font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(5, 2))

        self.skip_button = self._button(
            panel,
            "跳过休息",
            on_skip_break,
            bg=BREAK_ACCENT,
            activebackground="#7b6c9f",
            fg="#281e20",
            highlightcolor="#5d5080",
            font=("Segoe UI Variable Display", 10, "bold"),
        )

        self.primary_button = self._button(
            panel,
            "开始专注",
            on_primary,
            bg=ACCENT,
            activebackground=ACCENT_ACTIVE,
            fg="#281e20",
            font=("Segoe UI Variable Display", 10, "bold"),
        )
        self.primary_button.pack(fill="x", ipady=7, pady=(3, 10))

        actions = tk.Frame(panel, bg=SURFACE)
        actions.pack(fill="x")
        self._button(actions, "重置", on_reset).pack(
            side="left", expand=True, fill="x", padx=(0, 4)
        )
        self.mute_button = self._button(actions, "静音", on_mute)
        self.mute_button.pack(side="left", expand=True, fill="x", padx=4)
        self._button(actions, "退出", on_quit).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        self.window.bind("<Escape>", lambda _event: self.hide())
        self.window.bind("<Return>", lambda _event: on_primary())
        self.window.bind(
            "<FocusOut>", lambda _event: self.root.after(80, self._hide_if_unfocused)
        )

    @property
    def visible(self):
        return self.window.state() != "withdrawn"

    def _duration_row(self, parent, label, variable):
        row = tk.Frame(parent, bg=SURFACE)
        tk.Label(
            row,
            text=label,
            width=8,
            anchor="w",
            bg=SURFACE,
            fg=INK,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")
        self._button(row, "−", lambda: self._step_minutes(variable, -1), width=3).pack(
            side="left"
        )
        entry = tk.Entry(
            row,
            textvariable=variable,
            width=4,
            justify="center",
            relief="flat",
            bd=0,
            bg="#ffffff",
            fg=INK,
            insertbackground=INK,
            highlightthickness=2,
            highlightbackground="#d7cbc0",
            highlightcolor=BREAK_ACCENT,
            font=("Segoe UI Variable Display", 14, "bold"),
            takefocus=True,
        )
        entry.pack(side="left", ipady=5, padx=5)
        entry.bind("<FocusOut>", lambda _event: self.commit_durations())
        self._button(row, "+", lambda: self._step_minutes(variable, 1), width=3).pack(
            side="left"
        )
        tk.Label(row, text="分钟", bg=SURFACE, fg=MUTED_INK, font=("Segoe UI", 8)).pack(
            side="left", padx=(7, 0)
        )
        return row

    def _walk_row(self, parent):
        row = tk.Frame(parent, bg=SURFACE)
        tk.Label(
            row,
            text="散步",
            width=8,
            anchor="w",
            bg=SURFACE,
            fg=INK,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")
        self.walk_button = self._button(row, "休息时", self.on_toggle_walk, width=10)
        self.walk_button.pack(side="left")
        return row

    def _button(self, parent, text, command, width=0, font=("Segoe UI", 9, "bold"), **colors):
        return tk.Button(
            parent,
            text=text,
            command=command,
            width=width,
            relief="flat",
            bd=0,
            bg=colors.get("bg", "#e1ebf9"),
            activebackground=colors.get("activebackground", "#d1def0"),
            fg=colors.get("fg", INK),
            activeforeground=colors.get("fg", INK),
            highlightthickness=2,
            highlightbackground=SURFACE,
            highlightcolor=BREAK_ACCENT,
            font=font,
            takefocus=True,
        )

    def show(self, focus_minutes, break_minutes):
        self._focus_minutes = focus_minutes
        self._break_minutes = break_minutes
        self.focus_var.set(str(focus_minutes))
        self.break_var.set(str(break_minutes))
        self.error_var.set("")
        self.window.deiconify()
        self.window.lift()
        self.primary_button.focus_set()

    def hide(self):
        self.window.withdraw()
        self.root.focus_set()

    def _hide_if_unfocused(self):
        if not self.visible:
            return
        focused = self.window.focus_get()
        if focused is None or not str(focused).startswith(str(self.window)):
            self.hide()

    def place(self, companion_bounds, work_area):
        companion_x, companion_y, companion_width, companion_height = companion_bounds
        left, top, right, bottom = work_area
        self.window.update_idletasks()
        card_width = self.window.winfo_reqwidth()
        card_height = self.window.winfo_reqheight()
        x = min(max(left, companion_x + companion_width - card_width), right - card_width)
        above = companion_y - card_height - 10
        y = above if above >= top else min(bottom - card_height, companion_y + companion_height + 10)
        self.window.geometry(f"+{x}+{y}")

    def _read_minutes(self, variable, previous):
        value, error = parse_minutes(variable.get(), previous)
        if error:
            variable.set(str(previous))
        self.error_var.set(error)
        return value

    def commit_durations(self):
        focus = self._read_minutes(self.focus_var, self._focus_minutes)
        rest = self._read_minutes(self.break_var, self._break_minutes)
        self._focus_minutes = focus
        self._break_minutes = rest
        self.on_durations_changed(focus, rest)

    def _step_minutes(self, variable, amount):
        previous = self._focus_minutes if variable is self.focus_var else self._break_minutes
        try:
            current = int(variable.get())
        except ValueError:
            current = previous
        variable.set(str(min(180, max(1, current + amount))))
        self.commit_durations()

    def set_primary_label(self, text):
        self.primary_button.configure(text=text)

    def set_walk(self, enabled):
        self.walk_button.configure(text="休息时" if enabled else "不散步")

    def set_break_phase(self, active):
        """Show or hide the skip control; return True when visibility changed."""
        if active == self._skip_shown:
            return False
        self._skip_shown = active
        if active:
            self.skip_button.pack(
                fill="x", ipady=6, pady=(6, 0), before=self.primary_button
            )
        else:
            self.skip_button.pack_forget()
        return True

    def set_stats(self, today_sessions, today_minutes, all_time_sessions, all_time_minutes):
        self.stats_var.set(
            format_stats(today_sessions, today_minutes, all_time_sessions, all_time_minutes)
        )

    def set_muted(self, muted):
        self.mute_button.configure(text="取消静音" if muted else "静音")

    def show_error(self, text):
        self.error_var.set(text)

    def destroy(self):
        self.window.destroy()
