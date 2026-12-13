import unittest

from budilnik.validation import InputError, format_days, parse_days, parse_time


class ParseTimeTest(unittest.TestCase):
    def test_accepts_time(self):
        self.assertEqual(parse_time("07:30"), "07:30")
        self.assertEqual(parse_time(" 7:05 "), "07:05")
        self.assertEqual(parse_time("23:59"), "23:59")
        self.assertEqual(parse_time("0:00"), "00:00")

    def test_rejects_wrong_time(self):
        for text in ("", "7", "7:5", "24:00", "12:60", "12.30", "-1:30", "утром", "12:30:00"):
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_time(text)


class DaysTest(unittest.TestCase):
    def test_accepts_days(self):
        self.assertEqual(parse_days("пн, СР пт"), {0, 2, 4})
        self.assertEqual(parse_days("пн-чт"), {0, 1, 2, 3})
        self.assertEqual(parse_days("сб-вт"), {5, 6, 0, 1})
        self.assertEqual(parse_days("выходные ср"), {2, 5, 6})

    def test_rejects_unknown_words(self):
        for text in ("", "понедельник", "8", "пн-", "-пт", "пн-пт-вс"):
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_days(text)

    def test_format(self):
        self.assertEqual(format_days(set()), "один раз")
        self.assertEqual(format_days({0, 1, 2, 3, 4}), "будни")
        self.assertEqual(format_days({4, 0}), "пн, пт")


if __name__ == "__main__":
    unittest.main()
