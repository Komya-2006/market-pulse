import os, tempfile, unittest, numpy as np
from market_pulse.demo import demo_prices, demo_eurusd, real_rice
from market_pulse.engine import MarketPulseEngine
from market_pulse.probabilistic import ProbabilisticEngine
from market_pulse.fx.exchange_rate import usd_xof_from_eurusd, fx_signal
from market_pulse.adapter import make_forecaster
from market_pulse.backtest import compare, brier
from market_pulse.snapshots import save_snapshot, load_snapshots
from market_pulse.sources.comtrade import parse_comtrade
from market_pulse.sources.ecb_fx import parse_ecb_csv
from market_pulse.decision_engine import generate_decision
from market_pulse.products import get_product, PRODUCTS
from market_pulse.buyers import potential_buyers
from market_pulse.pipeline import run_pulse
from market_pulse.report import build_report, report_to_markdown


class T(unittest.TestCase):
    def setUp(self):
        self.p = demo_prices()
        self.e = ProbabilisticEngine()

    def test_prob_sum(self):
        self.assertAlmostEqual(sum(self.e.analyze(self.p)["probabilities"].values()), 1.0, places=3)

    def test_quantiles_ordered(self):
        f = list(self.e.analyze(self.p)["forecast"].values())
        self.assertEqual(f, sorted(f))

    def test_reproducible(self):
        self.assertEqual(self.e.analyze(self.p), self.e.analyze(self.p))

    def test_short_history(self):
        self.assertLess(self.e.analyze(self.p[:14])["history_coverage"], 1.0)

    def test_fx_sign(self):
        self.assertGreater(fx_signal(usd_xof_from_eurusd([1.1, 1.1, 1.1, 1.0])), 0)

    def test_peg(self):
        self.assertAlmostEqual(float(usd_xof_from_eurusd(1.0)), 655.957)

    def test_engine(self):
        r = MarketPulseEngine().run(self.p, demo_eurusd())
        self.assertTrue(0 <= r["pulse_score"] <= 100)
        self.assertIn("logistics", r["missing_components"])
        self.assertIn("report", r)
        self.assertIn("tension_label", r["report"])
        self.assertIn("actions", r["report"])

    def test_report_structure(self):
        r = MarketPulseEngine().run(self.p, demo_eurusd(), with_report=True)
        report = r["report"]
        self.assertIn("situation", report)
        self.assertIn("drivers", report)
        self.assertIn("consequences", report)
        self.assertIn("actions", report)
        self.assertIn("importateurs", report["actions"])
        md = report_to_markdown(report)
        self.assertIn("Market Pulse", md)
        self.assertIn("Actions suggérées", md)

    def test_backtest(self):
        c = compare(self.p, make_forecaster(500))
        self.assertEqual(c["model"]["n"], c["naive"]["n"])
        self.assertEqual(brier([1, 0], [1, 0]), 0.0)

    def test_real_data(self):
        self.assertEqual(len(real_rice()), 143)

    def test_snapshots(self):
        path = os.path.join(tempfile.mkdtemp(), "s.jsonl")
        save_snapshot({"a": 1}, path)
        save_snapshot({"a": 2}, path)
        self.assertEqual([x["a"] for x in load_snapshots(path)], [1, 2])

    def test_parsers(self):
        self.assertEqual(
            parse_comtrade({"data": [{"period": "2023", "primaryValue": 3.4e8, "netWgt": 5.9e8}]})[0]["year"],
            2023,
        )
        self.assertAlmostEqual(
            parse_ecb_csv("KEY,TIME_PERIOD,OBS_VALUE\nx,2026-10,1.12\n").iloc[0], 1.12
        )


    def test_decision_modes(self):
        self.assertEqual(generate_decision("import", 80, "tension")["action"], "secure_volume")
        self.assertEqual(generate_decision("export", 80, "tension")["action"], "search_buyers")
        self.assertEqual(generate_decision("export", 55, "tension")["action"], "hold")
        self.assertEqual(generate_decision("import", 30, "detente")["action"], "wait")
        with self.assertRaises(ValueError):
            generate_decision("autre", 50, "equilibre")

    def test_engine_decision_and_freight(self):
        r = MarketPulseEngine().run(self.p, demo_eurusd(), mode="export")
        self.assertEqual(r["mode"], "export")
        self.assertIn("action", r["decision"])
        base = MarketPulseEngine().run(self.p, demo_eurusd())
        hi = MarketPulseEngine().run(self.p, demo_eurusd(), freight_signal=1.0)
        self.assertNotIn("logistics", base["components"])
        self.assertIn("logistics", hi["components"])
        self.assertNotIn("logistics", hi["missing_components"])

    def test_products_registry(self):
        for k in ("riz", "cacao", "cafe", "coton", "sucre_ic45", "petrole", "or"):
            self.assertIn(k, PRODUCTS)
        with self.assertRaises(ValueError):
            get_product("inconnu")

    def test_buyers(self):
        for k in PRODUCTS:
            b = potential_buyers(k)
            if k != "petrole":  # produit d'import : pas de prospection acheteurs
                self.assertTrue(len(b["buyers"]) > 0)
            self.assertEqual(b["ranking"], "qualitatif")

    def test_no_invented_data(self):
        r = run_pulse(product="sucre_ic45", use_online_if_needed=False)
        self.assertEqual(r["status"], "insufficient_data")

    def test_export_report_has_exporters_and_reliability(self):
        r = MarketPulseEngine().run(self.p, demo_eurusd(), mode="export", product="cacao")
        self.assertIn("exportateurs", r["report"]["actions"])
        self.assertEqual(r["decision"]["reliability"], "faible")
        self.assertIn("buyers", r)

    def test_vol_is_directional(self):
        # volatilité = (2*vol_rank-1) orientée dans le sens du momentum : elle amplifie ou atténue, sans inverser
        for series in (self.p, self.p[::-1].copy()):
            r = MarketPulseEngine().run(series, with_report=False)
            c, f = r["components"], r["features"]
            self.assertAlmostEqual(c["volatility"], (2 * f["vol_rank"] - 1) * np.sign(f["mom_signal"]), places=2)


if __name__ == "__main__":
    unittest.main()
