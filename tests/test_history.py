import json
import os
import tempfile
import unittest
from datetime import datetime

from split_bill.history import load_history, make_entry, save_entry

NOW = datetime(2026, 12, 17, 20, 30, 5)


class HistoryFileTestCase(unittest.TestCase):
    """Every test works on a history.json inside its own temporary folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.path = os.path.join(self.dir, "history.json")

    def write_raw(self, text):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write(text)


class MakeEntryTests(unittest.TestCase):
    def test_entry_keeps_date_total_and_shares_in_order(self):
        entry = make_entry(6000, {"Marta": 1500, "Ana": 3000, "Luis": 1500}, NOW)
        self.assertEqual(entry, {
            "date": "2026-12-17T20:30:05",
            "total": 6000,
            "shares": [
                {"name": "Marta", "cents": 1500},
                {"name": "Ana", "cents": 3000},
                {"name": "Luis", "cents": 1500},
            ],
        })

    def test_default_date_is_now(self):
        before = datetime.now().replace(microsecond=0)
        entry = make_entry(100, {"Ana": 100})
        after = datetime.now()
        self.assertTrue(before <= datetime.fromisoformat(entry["date"]) <= after)


class LoadHistoryTests(HistoryFileTestCase):
    def test_missing_file_is_empty_history(self):
        self.assertEqual(load_history(self.path), [])
        self.assertFalse(os.path.exists(self.path))

    def test_invalid_json_raises_clear_error(self):
        self.write_raw("{no es json")
        with self.assertRaises(ValueError) as context:
            load_history(self.path)
        self.assertIn("dañado", str(context.exception))

    def test_unexpected_format_raises_clear_error(self):
        bad_contents = [
            {"date": "x"},
            [{"date": "2026-12-17T20:30:05", "total": "60", "shares": []}],
            [{"date": "2026-12-17T20:30:05", "total": 60.0, "shares": []}],
            [{"date": "ayer", "total": 6000, "shares": []}],
            [{"date": "2026-12-17T20:30:05", "total": 6000,
              "shares": [{"name": "Ana", "cents": 1.5}]}],
            [{"date": "2026-12-17T20:30:05", "total": 6000, "shares": {"Ana": 6000}}],
        ]
        for content in bad_contents:
            with self.subTest(content=content):
                self.write_raw(json.dumps(content))
                with self.assertRaises(ValueError) as context:
                    load_history(self.path)
                self.assertIn("dañado", str(context.exception))


class SaveEntryTests(HistoryFileTestCase):
    def test_save_creates_file_and_round_trips(self):
        entry = make_entry(6000, {"Ana": 1500, "Luis": 3000, "Marta": 1500}, NOW)
        save_entry(entry, self.path)
        self.assertEqual(load_history(self.path), [entry])

    def test_save_appends_in_order(self):
        first = make_entry(1000, {"Ana": 334, "Luis": 333, "Marta": 333}, NOW)
        second = make_entry(50, {"Ana": 50}, datetime(2026, 12, 18, 9, 0))
        save_entry(first, self.path)
        save_entry(second, self.path)
        self.assertEqual(load_history(self.path), [first, second])

    def test_money_is_stored_as_int_cents(self):
        save_entry(make_entry(1001, {"Ana": 334, "Luis": 667}, NOW), self.path)
        with open(self.path, encoding="utf-8") as file:
            data = json.load(file)
        self.assertIsInstance(data[0]["total"], int)
        for share in data[0]["shares"]:
            self.assertIsInstance(share["cents"], int)

    def test_non_ascii_names_are_kept(self):
        entry = make_entry(100, {"Ana María": 50, "Íñigo": 50}, NOW)
        save_entry(entry, self.path)
        self.assertEqual(load_history(self.path), [entry])
        with open(self.path, encoding="utf-8") as file:
            self.assertIn("Íñigo", file.read())

    def test_corrupt_file_is_not_overwritten(self):
        self.write_raw("{no es json")
        with self.assertRaises(ValueError):
            save_entry(make_entry(100, {"Ana": 100}, NOW), self.path)
        with open(self.path, encoding="utf-8") as file:
            self.assertEqual(file.read(), "{no es json")

    def test_no_temporary_files_are_left_behind(self):
        save_entry(make_entry(100, {"Ana": 100}, NOW), self.path)
        self.assertEqual(os.listdir(self.dir), ["history.json"])


if __name__ == "__main__":
    unittest.main()
