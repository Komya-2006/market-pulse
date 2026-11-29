import unittest
from market_pulse.landed_cost import compute_landed_cost


class TestLandedCost(unittest.TestCase):
    def test_riz_benin(self):
        r = compute_landed_cost("riz", fob_usd_t=489.0, country="benin", usd_xof=585.0)
        self.assertIsNotNone(r)
        # fret mid 3200/26 = 123.08 -> (489+123.08)*1.10 = 673.3
        self.assertAlmostEqual(r["cost_usd_t"]["mid"], 673.0, delta=1.5)
        self.assertAlmostEqual(r["cost_usd_t"]["low"], 614.0, delta=1.5)
        self.assertAlmostEqual(r["cost_usd_t"]["high"], 745.0, delta=1.5)
        self.assertEqual(r["port"], "Cotonou")
        self.assertAlmostEqual(r["cost_local_t"]["mid"], 673.3 * 585, delta=200)

    def test_meme_fob_meme_cout_usd_tous_pays(self):
        for c in ("togo", "senegal", "cote_divoire", "cameroun", "ghana", "nigeria"):
            r = compute_landed_cost("riz", 489.0, country=c)
            self.assertEqual(r["cost_usd_t"]["mid"], 673)
            self.assertIn("port", r)

    def test_sans_fx_pour_ghana_nigeria(self):
        self.assertIsNone(compute_landed_cost("riz", 489.0, "ghana").get("cost_local_t"))
        self.assertIsNone(compute_landed_cost("riz", 489.0, "nigeria").get("cost_local_t"))

    def test_produit_non_configure_et_fob_invalide(self):
        self.assertIsNone(compute_landed_cost("cacao", 3000.0, "benin"))
        self.assertIsNone(compute_landed_cost("riz", None, "benin"))
        self.assertIsNone(compute_landed_cost("riz", 0.0, "benin"))


if __name__ == "__main__":
    unittest.main()
