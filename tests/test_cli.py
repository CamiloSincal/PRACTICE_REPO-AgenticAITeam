import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from split_bill.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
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


if __name__ == "__main__":
    unittest.main()
