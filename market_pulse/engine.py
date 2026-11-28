"""Orchestrateur : Données → Features → Moteur probabiliste → Score Market Pulse → Rapport."""
from __future__ import annotations
import numpy as np
from .config import DEFAULT_MARKET, MarketConfig
from .features import price_features, trade_signal
from .probabilistic import ProbabilisticEngine
from .fx.exchange_rate import usd_xof_from_eurusd, fx_signal
from .report import build_report
from .decision_engine import generate_decision


class MarketPulseEngine:
    def __init__(self, market: MarketConfig | None = None):
        self.market = market or DEFAULT_MARKET
        self.prob = ProbabilisticEngine()

    def run(
        self,
        prices,
        eurusd=None,
        trade=None,
        horizon=None,
        n_sims=None,
        seed=None,
        with_report: bool = True,
        mode: str = "import",
        freight_signal: float | None = None,
        product: str | None = None,
    ):
        """
        Exécute le pipeline complet.

        Retourne un dict contenant :
        - les sorties techniques (score, probabilités, forecast, drivers…)
        - et, si with_report=True, une clé "report" avec le rapport narratif métier.
        """
        h = horizon or self.market.horizon_months
        prices = np.asarray(prices, float)
        feat = price_features(prices)

        t_sig, t_chg = trade_signal(trade)
        usd_xof = usd_xof_from_eurusd(eurusd) if eurusd is not None else None
        f_sig = fx_signal(usd_xof) if usd_xof is not None else 0.0

        res = self.prob.analyze(prices, h, t_sig, f_sig, n_sims, seed)

        # Composantes du score composite
        comps = {
            "price": feat["mom_signal"],
            # la volatilité amplifie la direction du momentum (ne pousse plus la tension à elle seule)
            "volatility": (2 * feat["vol_rank"] - 1) * float(np.sign(feat["mom_signal"])),
        }
        if trade and t_chg is not None:
            comps["trade"] = t_sig
        if usd_xof is not None:
            comps["fx"] = f_sig
        if freight_signal is not None:
            comps["logistics"] = float(freight_signal)

        wts = self.market.weights
        used = {k: wts[k] for k in comps if k in wts}
        if used:
            score = 50 + 50 * sum(wts[k] * v for k, v in comps.items()) / sum(used.values())
        else:
            score = 50.0

        res["pulse_score"] = round(float(np.clip(score, 0, 100)), 1)
        res["components"] = {k: round(float(v), 3) for k, v in comps.items()}
        res["missing_components"] = [k for k in wts if k not in comps]
        res["horizon"] = h
        res["mode"] = mode
        res["product"] = product
        res["decision"] = generate_decision(mode, res["pulse_score"], res["market_state"], product)
        if mode == "export" and product:
            from .buyers import potential_buyers
            res["buyers"] = potential_buyers(product)

        if usd_xof is not None:
            fx0 = float(usd_xof[-1])
            res["usd_xof"] = round(fx0, 2)
            res["local_forecast_xof_at_current_fx"] = {
                k: round(v * fx0, 2) for k, v in res["forecast"].items()
            }

        if with_report:
            res["report"] = build_report(
                res,
                market_name=self.market.display_name,
                horizon=h,
                current_price=float(prices[-1]),
            )

        return res
