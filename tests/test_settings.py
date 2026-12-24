import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from settings import (
    DEFAULT_SETTINGS,
    focus_stats,
    load_settings,
    record_focus_completion,
    save_settings,
)


class SettingsTests(unittest.TestCase):
    def test_missing_and_malformed_settings_use_defaults(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            self.assertEqual(load_settings(path), DEFAULT_SETTINGS)
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(load_settings(path), DEFAULT_SETTINGS)
            path.write_bytes(b"\xff")
            self.assertEqual(load_settings(path), DEFAULT_SETTINGS)

    def test_settings_are_validated_and_saved(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            values = {**DEFAULT_SETTINGS, "focus_minutes": 45, "break_minutes": 10, "x": 80}
            save_settings(values, path)
            self.assertEqual(load_settings(path), values)
            path.write_text(json.dumps({"focus_minutes": 0, "break_minutes": 9}), encoding="utf-8")
            self.assertEqual(load_settings(path)["focus_minutes"], 25)
            self.assertEqual(load_settings(path)["break_minutes"], 9)

    def test_invalid_pet_and_boolean_positions_use_defaults(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text(
                json.dumps({"pet": "missing", "x": True, "y": False}), encoding="utf-8"
            )
            settings = load_settings(path)
            self.assertEqual(settings["pet"], "dafeiyu")
            self.assertIsNone(settings["x"])
            self.assertIsNone(settings["y"])

    def test_walk_on_break_round_trips_and_rejects_non_booleans(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            values = {**DEFAULT_SETTINGS, "walk_on_break": False}
            save_settings(values, path)
            self.assertIs(load_settings(path)["walk_on_break"], False)
            path.write_text(json.dumps({"walk_on_break": "no"}), encoding="utf-8")
            self.assertIs(load_settings(path)["walk_on_break"], True)

    def test_pet_path_outside_the_pet_root_uses_default(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text(json.dumps({"pet": "../doro"}), encoding="utf-8")
            self.assertEqual(load_settings(path)["pet"], "dafeiyu")

    def test_completed_focus_stats_keep_today_and_all_time_totals(self):
        settings = DEFAULT_SETTINGS.copy()
        record_focus_completion(settings, 25, "2026-08-07")
        record_focus_completion(settings, 50, "2026-08-07")
        self.assertEqual(focus_stats(settings, "2026-08-07"), (2, 75, 2, 75))
        self.assertEqual(focus_stats(settings, "2026-08-08"), (0, 0, 2, 75))
        record_focus_completion(settings, 25, "2026-08-08")
        self.assertEqual(focus_stats(settings, "2026-08-08"), (1, 25, 3, 100))

    def test_malformed_saved_stats_use_defaults(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text(
                json.dumps(
                    {
                        "stats_date": "not-a-date",
                        "today_sessions": -1,
                        "today_focus_minutes": True,
                        "all_time_sessions": "many",
                        "all_time_focus_minutes": -5,
                    }
                ),
                encoding="utf-8",
            )
            settings = load_settings(path)
            self.assertEqual(focus_stats(settings, "2026-08-07"), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
