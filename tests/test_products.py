import unittest
from market_pulse.products import PRODUCTS, ENABLED


class TestProducts(unittest.TestCase):
    def test_nouveaux_produits(self):
        for p in ("ble", "sucre", "huile_palme", "huile_soja", "poulet", "arachide", "soja"):
            self.assertIn(p, PRODUCTS, p)
            self.assertIn(p, ENABLED, p)

    def test_modes(self):
        for p in ("ble", "sucre", "huile_palme", "huile_soja", "poulet"):
            self.assertEqual(PRODUCTS[p]["default_mode"], "import")
        for p in ("arachide", "soja"):
            self.assertEqual(PRODUCTS[p]["default_mode"], "export")

    def test_pas_de_doublon_hs(self):
        self.assertEqual(PRODUCTS["ble"]["hs"], "1001")
        self.assertEqual(PRODUCTS["arachide"]["hs"], "1202")


if __name__ == "__main__":
    unittest.main()
