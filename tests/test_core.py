import unittest

from split_bill.core import format_euros, parse_amount, parse_person, split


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

    def test_non_ascii_digits_are_rejected_with_clear_message(self):
        for text in ["²", "١٢", "1,²"]:
            with self.subTest(text=text), self.assertRaises(ValueError) as context:
                parse_amount(text)
            self.assertTrue(str(context.exception).startswith("Importe no válido"),
                            str(context.exception))

    def test_zero_total_is_rejected_with_clear_message(self):
        for text in ["0", "0,00", "0.0", "00"]:
            with self.subTest(text=text), self.assertRaises(ValueError) as context:
                parse_amount(text)
            message = str(context.exception)
            self.assertTrue(message.startswith("Importe no válido"), message)
            self.assertIn("mayor que 0", message)

    def test_negative_total_is_rejected_with_clear_message(self):
        for text in ["-5", "-0,01", "-0", " -12,50 "]:
            with self.subTest(text=text), self.assertRaises(ValueError) as context:
                parse_amount(text)
            message = str(context.exception)
            self.assertTrue(message.startswith("Importe no válido"), message)
            self.assertIn("mayor que 0", message)

    def test_non_number_total_is_rejected_with_clear_message(self):
        for text in ["abc", "", "doce", "--5", "-abc", "nan", "inf"]:
            with self.subTest(text=text), self.assertRaises(ValueError) as context:
                parse_amount(text)
            message = str(context.exception)
            self.assertTrue(message.startswith("Importe no válido"), message)
            self.assertIn("debe ser un número", message)

    def test_smallest_positive_total_is_accepted(self):
        self.assertEqual(parse_amount("0,01"), 1)


class ParsePersonTests(unittest.TestCase):
    def test_name_without_weight_counts_as_one(self):
        self.assertEqual(parse_person("Ana"), ("Ana", 1))

    def test_name_with_weight(self):
        self.assertEqual(parse_person("Luis:2"), ("Luis", 2))

    def test_weight_is_int(self):
        _, weight = parse_person("Luis:2")
        self.assertIsInstance(weight, int)

    def test_invalid_weights_are_rejected_with_clear_message(self):
        for text in ["Luis:0", "Luis:-1", "Luis:1.5", "Luis:abc", "Luis:", "Luis: 2"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError) as context:
                    parse_person(text)
                message = str(context.exception)
                self.assertTrue(message.startswith("Peso no válido"), message)
                self.assertIn(text, message)

    def test_empty_name_is_rejected(self):
        with self.assertRaises(ValueError) as context:
            parse_person(":2")
        self.assertTrue(str(context.exception).startswith("Nombre no válido"))

    def test_whitespace_only_name_is_rejected_with_clear_message(self):
        for text in ["  ", "  :2"]:
            with self.subTest(text=text), self.assertRaises(ValueError) as context:
                parse_person(text)
            self.assertTrue(str(context.exception).startswith("Nombre no válido"),
                            str(context.exception))

    def test_name_with_inner_spaces_is_kept_unchanged(self):
        self.assertEqual(parse_person("Ana María"), ("Ana María", 1))
        self.assertEqual(parse_person("Ana María:2"), ("Ana María", 2))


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

    def test_single_person_pays_whole_total(self):
        self.assertEqual(split(1234, ["Ana"]), {"Ana": 1234})

    def test_single_person_with_weight_pays_whole_total(self):
        self.assertEqual(split(1234, ["Ana"], [5]), {"Ana": 1234})

    def test_zero_total_gives_zero_shares(self):
        self.assertEqual(split(0, ["Ana", "Luis"], [1, 2]),
                         {"Ana": 0, "Luis": 0})

    def test_weights_example_from_request(self):
        # python -m split_bill 60 Ana Luis:2 Marta
        people = ["Ana", "Luis", "Marta"]
        weights = [parse_person(text)[1] for text in ["Ana", "Luis:2", "Marta"]]
        self.assertEqual(split(6000, people, weights),
                         {"Ana": 1500, "Luis": 3000, "Marta": 1500})

    def test_weighted_split_with_leftover_cents(self):
        self.assertEqual(split(1000, ["Ana", "Luis"], [1, 2]),
                         {"Ana": 333, "Luis": 667})

    def test_three_equal_weights_with_leftover_cent(self):
        self.assertEqual(split(100, ["Ana", "Luis", "Marta"], [1, 1, 1]),
                         {"Ana": 34, "Luis": 33, "Marta": 33})

    def test_tie_goes_to_first_person_in_list_order(self):
        self.assertEqual(split(100, ["Marta", "Ana", "Luis"], [1, 1, 1]),
                         {"Marta": 34, "Ana": 33, "Luis": 33})

    def test_leftover_goes_to_largest_remainder_not_first_in_list(self):
        # 5 * 2/3 = 3.33 (rest 1), 5 * 1/3 = 1.67 (rest 2): Luis gets the cent.
        self.assertEqual(split(5, ["Ana", "Luis"], [2, 1]),
                         {"Ana": 3, "Luis": 2})

    def test_weighted_shares_add_up_to_total_for_many_totals(self):
        weight_sets = [[1, 1, 1], [1, 2], [3, 1, 1], [7, 5, 2, 1], [1]]
        for weights in weight_sets:
            people = [f"P{i}" for i in range(len(weights))]
            for total in range(0, 301):
                with self.subTest(total=total, weights=weights):
                    shares = split(total, people, weights)
                    self.assertEqual(sum(shares.values()), total)
                    for cents in shares.values():
                        self.assertIsInstance(cents, int)

    def test_shares_are_int_for_weighted_split(self):
        shares = split(1001, ["Ana", "Luis", "Marta"], [3, 1, 1])
        for cents in shares.values():
            self.assertIsInstance(cents, int)

    def test_result_keeps_list_order(self):
        self.assertEqual(list(split(1000, ["Marta", "Ana", "Luis"], [1, 2, 1])),
                         ["Marta", "Ana", "Luis"])

    def test_weight_length_must_match_people(self):
        with self.assertRaises(ValueError):
            split(1000, ["Ana", "Luis"], [1])

    def test_zero_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            split(1000, ["Ana", "Luis"], [0, 1])

    def test_negative_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            split(1000, ["Ana", "Luis"], [-1, 1])

    def test_repeated_person_is_rejected(self):
        with self.assertRaises(ValueError) as context:
            split(1000, ["Ana", "Ana"])
        message = str(context.exception)
        self.assertIn("Persona repetida", message)
        self.assertIn("Ana", message)

    def test_repeated_person_with_surrounding_spaces_is_rejected(self):
        with self.assertRaises(ValueError) as context:
            split(1000, ["Ana", " Ana "])
        self.assertIn("Persona repetida", str(context.exception))

    def test_names_differing_only_in_case_are_different_people(self):
        self.assertEqual(split(1000, ["Ana", "ana"]), {"Ana": 500, "ana": 500})


class FormatEurosTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_euros(1250), "12,50 €")

    def test_small_amounts(self):
        self.assertEqual(format_euros(5), "0,05 €")
        self.assertEqual(format_euros(0), "0,00 €")


if __name__ == "__main__":
    unittest.main()
