import unittest, tempfile, csv
from pathlib import Path
from modules.trading.agent import analyse_rows
from core.registry import get_plugins

class CoreTests(unittest.TestCase):
    def test_five_plugins_registered(self):
        self.assertEqual(len(get_plugins()), 5)
    def test_trading_requires_21_rows(self):
        with self.assertRaises(ValueError):
            analyse_rows([{"date":"x","close":"1","high":"1","volume":"1"}] * 20)
    def test_trading_calculates_sma(self):
        rows = [{"date":str(i),"open":"1","high":str(i+2),"low":"1","close":str(i+1),"volume":"100"} for i in range(21)]
        result = analyse_rows(rows)
        self.assertIn("signal", result)
        self.assertEqual(result["sma20"], 11.5)

if __name__ == "__main__":
    unittest.main()
