import unittest

from app import clamp_position, next_walk_x
from controls import format_stats, format_time, parse_minutes


class UiHelperTests(unittest.TestCase):
    def test_format_time(self):
        self.assertEqual(format_time(1500), "25:00")
        self.assertEqual(format_time(61), "01:01")
        self.assertEqual(format_time(0), "00:00")

    def test_format_stats_shows_today_and_all_time(self):
        self.assertEqual(
            format_stats(2, 75, 10, 340),
            "今日：2 次 · 75 分钟\n累计：10 次 · 340 分钟",
        )

    def test_clamp_position_keeps_widget_visible(self):
        self.assertEqual(clamp_position(-20, 900, 220, 180, 1920, 1080), (0, 900))
        self.assertEqual(clamp_position(1900, 1070, 220, 180, 1920, 1080), (1700, 900))

    def test_walk_reverses_at_screen_edges(self):
        self.assertEqual(next_walk_x(4, -1, 0, 100, 4), (0, -1))
        self.assertEqual(next_walk_x(0, -1, 0, 100, 4), (4, 1))
        self.assertEqual(next_walk_x(100, 1, 0, 100, 4), (96, -1))

    def test_parse_minutes_accepts_range_and_restores_invalid_values(self):
        self.assertEqual(parse_minutes("45", 25), (45, ""))
        for text in ("nope", "0", "181"):
            with self.subTest(text=text):
                self.assertEqual(
                    parse_minutes(text, 25),
                    (25, "请输入 1–180 的整数"),
                )


if __name__ == "__main__":
    unittest.main()
