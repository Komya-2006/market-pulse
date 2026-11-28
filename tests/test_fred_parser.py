import unittest
import pandas as pd
from market_pulse.sources.fred import parse_fred_csv, to_usd_kg


class TestFredParser(unittest.TestCase):
    CSV = "DATE,PCOCOUSDM\n2025-01-01,7500.5\n2025-02-01,.\n2025-03-01,7600.0\n"

    def test_parse(self):
        s = parse_fred_csv(self.CSV)
        self.assertEqual(len(s), 2)
        self.assertEqual(str(s.index[0]), "2025-01")
        self.assertAlmostEqual(s.iloc[0], 7500.5)

    def test_units(self):
        s = pd.Series([1000.0], index=pd.PeriodIndex(["2025-01"], freq="M"))
        self.assertAlmostEqual(to_usd_kg(s, "usd_t").iloc[0], 1.0)
        c = pd.Series([100.0], index=s.index)  # cents/lb
        self.assertAlmostEqual(to_usd_kg(c, "cents_lb").iloc[0], 0.01 / 0.45359237, places=8)


if __name__ == "__main__":
    unittest.main()
