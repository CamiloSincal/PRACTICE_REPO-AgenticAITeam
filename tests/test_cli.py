import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from unittest import mock

from split_bill import history
from split_bill.cli import main

_tmp_dir = None


def setUpModule():
    # Safety net: if a test forgets history_path, it must never touch the
    # real history.json, so the default path points to a temporary folder.
    global _tmp_dir
    _tmp_dir = tempfile.TemporaryDirectory()
    patcher = mock.patch.object(
        history, "DEFAULT_PATH", os.path.join(_tmp_dir.name, "default-history.json"))
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)
    unittest.addModuleCleanup(_tmp_dir.cleanup)


def run(argv, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv, **kwargs)
    return code, out.getvalue(), err.getvalue()


class MainTests(unittest.TestCase):
    def test_one_line_per_person(self):
        code, out, _ = run(["60", "Ana", "Luis", "Marta"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "Ana: 20,00 €\nLuis: 20,00 €\nMarta: 20,00 €\n")

    def test_decimal_amount(self):
        code, out, _ = run(["12,50", "Ana", "Luis"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "Ana: 6,25 €\nLuis: 6,25 €\n")

    def test_non_ascii_digit_amount_returns_2_with_empty_stdout(self):
        code, out, err = run(["²", "Ana"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Importe no válido", err)

    def test_missing_people(self):
        code, out, err = run(["60"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Uso", err)

    def test_invalid_amount(self):
        code, out, err = run(["abc", "Ana"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Importe no válido", err)

    def test_single_person_pays_whole_total(self):
        code, out, _ = run(["12,34", "Ana"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "Ana: 12,34 €\n")

    def test_weights_example_from_request(self):
        code, out, err = run(["60", "Ana", "Luis:2", "Marta"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out, "Ana: 15,00 €\nLuis: 30,00 €\nMarta: 15,00 €\n")

    def test_three_people_ten_euros_adds_up_exactly(self):
        code, out, _ = run(["10", "Ana", "Luis", "Marta"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "Ana: 3,34 €\nLuis: 3,33 €\nMarta: 3,33 €\n")

    def test_weighted_split_with_decimal_amount_adds_up_exactly(self):
        code, out, _ = run(["0,10", "Ana", "Luis:2"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "Ana: 0,03 €\nLuis: 0,07 €\n")

    def test_invalid_weights_return_2_with_empty_stdout(self):
        for weight_text in ["Luis:0", "Luis:-1", "Luis:1.5", "Luis:abc", "Luis:", "Luis: 2"]:
            with self.subTest(weight=weight_text):
                code, out, err = run(["60", "Ana", weight_text])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Peso no válido", err)

    def test_empty_name_returns_2_with_empty_stdout(self):
        code, out, err = run(["60", ":2", "Ana"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Nombre no válido", err)

    def test_repeated_person_returns_2_with_empty_stdout(self):
        for people in [["Ana", "Ana"], ["Ana", "Ana:2"]]:
            with self.subTest(people=people):
                code, out, err = run(["60", *people])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Persona repetida", err)

    def test_zero_total_returns_2_with_clear_message(self):
        for total in ["0", "0,00"]:
            with self.subTest(total=total):
                code, out, err = run([total, "Ana", "Luis"])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Importe no válido", err)
                self.assertIn("mayor que 0", err)

    def test_negative_total_returns_2_with_clear_message(self):
        for total in ["-5", "-12,50"]:
            with self.subTest(total=total):
                code, out, err = run([total, "Ana", "Luis"])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("mayor que 0", err)

    def test_non_number_total_returns_2_with_clear_message(self):
        for total in ["abc", "12,345", "1e3"]:
            with self.subTest(total=total):
                code, out, err = run([total, "Ana", "Luis"])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("debe ser un número", err)

    def test_repeated_person_message_names_the_person(self):
        code, out, err = run(["60", "Ana", "Luis", "Ana:3"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Persona repetida: 'Ana'", err)
        self.assertIn("una sola vez", err)


class HistoryCliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "history.json")

    def run_cli(self, argv, now=None):
        return run(argv, history_path=self.path, now=now)

    def test_save_prints_split_and_stores_it(self):
        now = datetime(2026, 12, 17, 20, 30)
        code, out, err = self.run_cli(["--save", "60", "Ana", "Luis:2", "Marta"], now)
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out, "Ana: 15,00 €\nLuis: 30,00 €\nMarta: 15,00 €\n"
                              "Reparto guardado en el historial.\n")
        self.assertEqual(history.load_history(self.path), [{
            "date": "2026-12-17T20:30:00",
            "total": 6000,
            "shares": [{"name": "Ana", "cents": 1500},
                       {"name": "Luis", "cents": 3000},
                       {"name": "Marta", "cents": 1500}],
        }])

    def test_without_save_nothing_is_stored(self):
        code, _, _ = self.run_cli(["60", "Ana", "Luis"])
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(self.path))

    def test_invalid_split_with_save_stores_nothing(self):
        code, out, err = self.run_cli(["--save", "abc", "Ana"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Importe no válido", err)
        self.assertFalse(os.path.exists(self.path))

    def test_history_empty(self):
        code, out, err = self.run_cli(["--history"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out, "No hay repartos guardados.\n")

    def test_history_lists_date_total_and_each_share(self):
        self.run_cli(["--save", "60", "Ana", "Luis:2", "Marta"],
                     datetime(2026, 12, 17, 20, 30))
        self.run_cli(["--save", "10", "Íñigo", "Ana María"],
                     datetime(2026, 12, 18, 9, 5))
        code, out, err = self.run_cli(["--history"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out,
                         "17/12/2026 20:30 - Total: 60,00 €\n"
                         "  Ana: 15,00 €\n"
                         "  Luis: 30,00 €\n"
                         "  Marta: 15,00 €\n"
                         "\n"
                         "18/12/2026 09:05 - Total: 10,00 €\n"
                         "  Íñigo: 5,00 €\n"
                         "  Ana María: 5,00 €\n")

    def test_history_with_corrupt_file_reports_error(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("[{")
        code, out, err = self.run_cli(["--history"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("dañado", err)

    def test_save_with_corrupt_file_reports_error_and_keeps_file(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("[{")
        code, out, err = self.run_cli(["--save", "10", "Ana"])
        self.assertEqual(code, 1)
        self.assertEqual(out, "Ana: 10,00 €\n")
        self.assertIn("No se pudo guardar", err)
        with open(self.path, encoding="utf-8") as file:
            self.assertEqual(file.read(), "[{")

    def test_misplaced_or_combined_flags_show_usage(self):
        for argv in [["--history", "60", "Ana"], ["60", "Ana", "--save"],
                     ["--save", "--history"], ["--save", "60"], ["--save"]]:
            with self.subTest(argv=argv):
                code, out, err = self.run_cli(argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Uso", err)
                self.assertFalse(os.path.exists(self.path))

    def test_default_path_is_used_when_none_given(self):
        code, _, _ = run(["--save", "10", "Ana"])
        self.assertEqual(code, 0)
        with open(history.DEFAULT_PATH, encoding="utf-8") as file:
            self.assertEqual(json.load(file)[0]["total"], 1000)


if __name__ == "__main__":
    unittest.main()
