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

if __name__ == "__main__":
    unittest.main()
