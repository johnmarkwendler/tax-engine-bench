import unittest
from compare import rounded_money
class RoundingTest(unittest.TestCase):
    def test_half_up(self):
        self.assertEqual(rounded_money(100.499),100)
        self.assertEqual(rounded_money(100.50),101)
    def test_not_finite(self):
        with self.assertRaises(ValueError):
            rounded_money(float("nan"))
