import unittest

from budilnik.validation import InputError, parse_time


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


if __name__ == "__main__":
    unittest.main()
