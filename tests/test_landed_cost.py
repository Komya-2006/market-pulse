import unittest
from market_pulse.landed_cost import compute_landed_cost


class TestLandedCost(unittest.TestCase):
    def test_riz_cost(self):
        r = compute_landed_cost("riz", fob_usd_t=489.0, usd_xof=585.0)
        self.assertIsNotNone(r)
        # fret mid 3200/26 = 123.08 -> (489+123.08)*1.10 = 673.3
        self.assertAlmostEqual(r["cost_usd_t"]["mid"], 673.0, delta=1.5)
        self.assertAlmostEqual(r["cost_usd_t"]["low"], 614.0, delta=1.5)
        self.assertAlmostEqual(r["cost_usd_t"]["high"], 745.0, delta=1.5)
        self.assertIn("usd_xof", r)
        self.assertAlmostEqual(r["cost_xof_t"]["mid"], 673.3 * 585, delta=200)

    def test_fx_band(self):
        r = compute_landed_cost("riz", 489.0, 585.0)
        self.assertEqual(r["fx_mult"]["low"], 0.95)
        self.assertEqual(r["fx_mult"]["high"], 1.05)

    def test_unknown_product_and_bad_fob(self):
        self.assertIsNone(compute_landed_cost("cacao", 3000.0, 585.0))
        self.assertIsNone(compute_landed_cost("riz", None, 585.0))
        self.assertIsNone(compute_landed_cost("riz", 0.0, 585.0))


if __name__ == "__main__":
    unittest.main()
