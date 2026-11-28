"""Moteur probabiliste : equilibre / tension / detente + Monte-Carlo. Probabilites EXPLORATOIRES, NON CALIBREES."""
import numpy as np
from .config import PROB, STATES
from .features import price_features, log_returns

class ProbabilisticEngine:
    def __init__(self, cfg=None):
        self.cfg = cfg or PROB; self.P = np.array(self.cfg["transition"], float)
        assert np.allclose(self.P.sum(axis=1), 1.0)

    def state_probabilities(self, feat, trade_sig=0.0, fx_sig=0.0):
        L = self.cfg["likelihood"]; shrink = min(1.0, feat["n_obs"] / self.cfg["min_history"])
        mom, an, vr = feat["mom_signal"], feat["anomaly_signal"], feat["vol_rank"]; pos = lambda x: max(x, 0.0)
        parts = {
            "tension": {"momentum haussier": L["momentum"] * pos(mom), "anomalie haussiere": L["anomaly"] * pos(an),
                        "momentum x volatilite": L["vol_interaction"] * pos(mom) * vr,
                        "commerce (valeur unitaire)": L["trade"] * pos(trade_sig), "change USD/XOF defavorable": L["fx"] * pos(fx_sig)},
            "detente": {"momentum baissier": L["momentum"] * pos(-mom), "anomalie baissiere": L["anomaly"] * pos(-an),
                        "momentum x volatilite": L["vol_interaction"] * pos(-mom) * vr,
                        "commerce (valeur unitaire)": L["trade"] * pos(-trade_sig), "change USD/XOF favorable": L["fx"] * pos(-fx_sig)}}
        logit = {s: np.log(self.cfg["prior"][s]) for s in STATES}; drivers = []
        for s, d in parts.items():
            for name, v in d.items():
                v *= shrink; logit[s] += v
                if v > 1e-3: drivers.append({"state": s, "driver": name, "contribution": round(float(v), 3)})
        z = np.array([logit[s] for s in STATES]); e = np.exp(z - z.max()); p = e / e.sum()
        drivers.sort(key=lambda d: -d["contribution"])
        return dict(zip(STATES, map(float, p))), drivers, shrink

    def simulate(self, history, state_probs, horizon, n_sims=None, seed=None):
        n = n_sims or self.cfg["n_sims"]; rng = np.random.default_rng(self.cfg["seed"] if seed is None else seed)
        r = log_returns(history); rc = r - r.mean(); sigma = r.std()
        mult = self.cfg["regime_drift_vol_mult"]; drift = np.array([mult[s] * sigma for s in STATES])
        state = rng.choice(3, size=n, p=[state_probs[s] for s in STATES]); logp = np.zeros(n); months = np.zeros((n, horizon))
        for h in range(horizon):
            logp = logp + rng.choice(rc, n) + drift[state]; months[:, h] = logp
            cum = self.P[state].cumsum(axis=1); state = np.minimum((rng.random(n)[:, None] > cum).sum(axis=1), 2)
        return float(history[-1]) * np.exp(months)

    def analyze(self, history, horizon=3, trade_sig=0.0, fx_sig=0.0, n_sims=None, seed=None):
        h = np.asarray(history, float); feat = price_features(h)
        probs, drivers, shrink = self.state_probabilities(feat, trade_sig, fx_sig)
        paths = self.simulate(h, probs, horizon, n_sims, seed); q = self.cfg["quantiles"]; p0 = h[-1]; end = paths[:, -1]
        pct = np.percentile(end, q)
        return {"market_state": max(probs, key=probs.get), "probabilities": {k: round(v, 4) for k, v in probs.items()},
                "forecast": {f"p{x}": round(float(v), 2) for x, v in zip(q, pct)},
                "monthly_percentiles": {f"m{i+1}": [round(float(v), 2) for v in np.percentile(paths[:, i], q)] for i in range(horizon)},
                "p_up": float((end > p0).mean()), "p_up_5pct": float((end >= p0 * 1.05).mean()), "p_down_5pct": float((end <= p0 * 0.95).mean()),
                "history_coverage": round(shrink, 3), "drivers": drivers[:5], "calibrated": False, "features": feat}
