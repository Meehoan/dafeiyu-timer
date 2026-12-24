"""Tk-independent, monotonic-deadline Pomodoro timer model."""

import math
import time


def _minutes(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 180:
        raise ValueError("minutes must be a whole number from 1 to 180")
    return value


class PomodoroTimer:
    """Track focus and break phases without relying on UI tick frequency.

    ``tick()`` advances an expired phase and returns its transition event;
    callers render ``remaining_seconds`` whenever convenient.
    """

    def __init__(self, focus_minutes=25, break_minutes=5, clock=time.monotonic):
        self._clock = clock
        self.configure(focus_minutes, break_minutes)
        self.reset()

    def configure(self, focus_minutes, break_minutes):
        """Set future phase durations without changing an active deadline."""
        self.focus_minutes = _minutes(focus_minutes)
        self.break_minutes = _minutes(break_minutes)
        if getattr(self, "phase", "ready") == "ready":
            self._remaining = self.focus_minutes * 60.0

    @property
    def paused(self):
        return self._paused

    @property
    def remaining_seconds(self):
        """Return rounded-up remaining time, never a negative value."""
        remaining = self._remaining if self._deadline is None else self._deadline - self._clock()
        return max(0, math.ceil(remaining))

    def start_focus(self):
        if self.phase != "ready":
            return
        self.phase = "focus"
        self._paused = False
        self._remaining = self.focus_minutes * 60.0
        self._deadline = self._clock() + self._remaining

    def pause(self):
        if self.phase == "ready" or self._paused:
            return
        self._remaining = max(0.0, self._deadline - self._clock())
        self._deadline = None
        self._paused = True

    def resume(self):
        if self.phase == "ready" or not self._paused:
            return
        self._deadline = self._clock() + self._remaining
        self._paused = False

    def reset(self):
        self.phase = "ready"
        self._paused = False
        self._deadline = None
        self._remaining = self.focus_minutes * 60.0

    def skip_break(self):
        """End an in-progress break immediately and return to ready."""
        if self.phase != "break":
            return
        self.reset()

    def tick(self):
        """Advance one expired phase and return its event, if any."""
        if self.phase == "ready" or self._paused or self.remaining_seconds:
            return None
        if self.phase == "focus":
            self.phase = "break"
            self._remaining = self.break_minutes * 60.0
            self._deadline = self._clock() + self._remaining
            return "break_started"
        self.reset()
        return "ready"
