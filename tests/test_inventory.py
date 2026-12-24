import unittest
from supplychainiq.inventory import InventoryPosition, calendar_daily_mean, reorder_point


class InventoryTests(unittest.TestCase):
    def test_available_and_position(self):
        stock = InventoryPosition(100, 20, 35)
        self.assertEqual(stock.available, 80)
        self.assertEqual(stock.position, 115)
        self.assertEqual(stock.days_of_cover(10), 8)

    def test_zero_demand_and_stock(self):
        self.assertIsNone(InventoryPosition(0, 0, 0).days_of_cover(0))
        self.assertEqual(InventoryPosition(0, 0, 0).days_of_cover(5), 0)

    def test_calendar_window_includes_zero_days(self):
        self.assertEqual(calendar_daily_mean([14, 14], 7), 4)
        for days in (7, 28, 56):
            self.assertEqual(calendar_daily_mean([float(days)], days), 1)

    def test_invalid_inputs(self):
        for stock in (InventoryPosition(-1, 0, 0), InventoryPosition(1, 2, 0),
                      InventoryPosition(1, 0, -1)):
            with self.assertRaises(ValueError):
                _ = stock.position
        with self.assertRaises(ValueError):
            calendar_daily_mean([1, 2], 1)
        with self.assertRaises(ValueError):
            InventoryPosition(1, 0, 0).days_of_cover(float("nan"))

    def test_reorder_point(self):
        self.assertEqual(reorder_point(5, 10, 12), 62)
        self.assertEqual(reorder_point(5, 10, 12, 2), 82)
        self.assertEqual(InventoryPosition(100, 20, 35, 10).position, 105)
        self.assertEqual(InventoryPosition(0, 0, 0, 5).position, -5)
        with self.assertRaises(ValueError):
            reorder_point(-1, 10, 12)


if __name__ == "__main__":
    unittest.main()
