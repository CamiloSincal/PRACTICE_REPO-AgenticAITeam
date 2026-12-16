import unittest

from split_bill.core import format_euros, parse_amount, split


class ParseAmountTests(unittest.TestCase):
    def test_comma_decimal(self):
        self.assertEqual(parse_amount("12,50"), 1250)

    def test_dot_decimal_one_digit(self):
        self.assertEqual(parse_amount("12.5"), 1250)

    def test_integer(self):
        self.assertEqual(parse_amount("60"), 6000)

    def test_returns_int(self):
        self.assertIsInstance(parse_amount("0,01"), int)

    def test_invalid_values(self):
        for text in ["", "abc", "12,", ",50", "12,345", "-5", "1.2.3", "1e3"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_amount(text)


class SplitTests(unittest.TestCase):
    def test_even_split(self):
        self.assertEqual(split(6000, ["Ana", "Luis", "Marta"]),
                         {"Ana": 2000, "Luis": 2000, "Marta": 2000})

    def test_uneven_split_gives_leftover_cents_to_first_people(self):
        self.assertEqual(split(1000, ["Ana", "Luis", "Marta"]),
                         {"Ana": 334, "Luis": 333, "Marta": 333})

    def test_uneven_split_adds_up_to_total(self):
        shares = split(1000, ["Ana", "Luis", "Marta"])
        self.assertEqual(sum(shares.values()), 1000)

    def test_no_people(self):
        with self.assertRaises(ValueError):
            split(1000, [])


class FormatEurosTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_euros(1250), "12,50 €")

    def test_small_amounts(self):
        self.assertEqual(format_euros(5), "0,05 €")
        self.assertEqual(format_euros(0), "0,00 €")


if __name__ == "__main__":
    unittest.main()
