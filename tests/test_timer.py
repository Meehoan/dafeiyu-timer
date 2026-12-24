import unittest

from timer import PomodoroTimer


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.timer = PomodoroTimer(1, 2, self.clock)

    def test_focus_uses_deadline_and_enters_break_once(self):
        self.timer.start_focus()
        self.clock.advance(12.2)
        self.assertEqual(self.timer.remaining_seconds, 48)
        self.clock.advance(47.8)
        self.assertEqual(self.timer.tick(), "break_started")
        self.assertEqual(self.timer.phase, "break")
        self.assertEqual(self.timer.remaining_seconds, 120)
        self.assertIsNone(self.timer.tick())

    def test_pause_and_resume_preserve_the_active_phase(self):
        self.timer.start_focus()
        self.clock.advance(10)
        self.timer.pause()
        self.clock.advance(30)
        self.assertEqual(self.timer.remaining_seconds, 50)
        self.assertTrue(self.timer.paused)
        self.timer.resume()
        self.assertFalse(self.timer.paused)
        self.clock.advance(50)
        self.assertEqual(self.timer.tick(), "break_started")

    def test_break_completion_returns_ready_once(self):
        self.timer.start_focus()
        self.clock.advance(60)
        self.timer.tick()
        self.clock.advance(120)
        self.assertEqual(self.timer.tick(), "ready")
        self.assertEqual(self.timer.phase, "ready")
        self.assertEqual(self.timer.remaining_seconds, 60)
        self.assertIsNone(self.timer.tick())

    def test_skip_break_returns_to_ready(self):
        self.timer.start_focus()
        self.clock.advance(60)
        self.timer.tick()
        self.clock.advance(30)
        self.timer.skip_break()
        self.assertEqual(self.timer.phase, "ready")
        self.assertFalse(self.timer.paused)
        self.assertEqual(self.timer.remaining_seconds, 60)
        self.assertIsNone(self.timer.tick())

    def test_skip_break_ignores_other_phases(self):
        self.timer.skip_break()
        self.assertEqual(self.timer.phase, "ready")
        self.timer.start_focus()
        self.clock.advance(10)
        self.timer.skip_break()
        self.assertEqual(self.timer.phase, "focus")
        self.clock.advance(50)
        self.assertEqual(self.timer.tick(), "break_started")

    def test_configure_and_reset_use_new_focus_duration(self):
        self.timer.configure(30, 7)
        self.timer.start_focus()
        self.clock.advance(5)
        self.timer.reset()
        self.assertEqual(self.timer.phase, "ready")
        self.assertEqual(self.timer.remaining_seconds, 1800)

    def test_rejects_out_of_range_durations(self):
        for value in (0, 181, True, 2.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PomodoroTimer(value, 5, self.clock)


if __name__ == "__main__":
    unittest.main()
