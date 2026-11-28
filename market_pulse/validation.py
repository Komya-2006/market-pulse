"""
Validation walk-forward des RÈGLES DE DÉCISION (pas seulement des probabilités).

Pour chaque date t (sans regarder le futur) on calcule score + état + décision,
puis on mesure le rendement log réalisé à t+h quand la règle se déclenche,
comparé au reste du temps. IC par bootstrap par blocs (fenêtres qui se chevauchent).
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from .config import DEFAULT_MARKET
from .features import price_features
from .probabilistic import ProbabilisticEngine
from .fx.exchange_rate import usd_xof_from_eurusd, fx_signal
from .decision_engine import generate_decision

DATA = Path(__file__).resolve().parents[1] / "data"


def score_at(hist, fx_hist=None, drop=(), weights=None, directional_vol=False):
    """Même formule que engine.py, sans Monte-Carlo (rapide). `drop` = composantes retirées."""
    w = weights or DEFAULT_MARKET.weights
    feat = price_features(hist)
    vol = 2 * feat["vol_rank"] - 1
    if directional_vol:
        vol *= float(np.sign(feat["mom_signal"]))  # volatilité amplifie la direction, ne la remplace pas
    comps = {"price": feat["mom_signal"], "volatility": vol}
    f_sig = 0.0
    if fx_hist is not None:
        f_sig = fx_signal(usd_xof_from_eurusd(fx_hist))
        comps["fx"] = f_sig
    comps = {k: v for k, v in comps.items() if k not in drop}
    used = {k: w[k] for k in comps}
    s = 50 + 50 * sum(w[k] * v for k, v in comps.items()) / sum(used.values())
    return float(np.clip(s, 0, 100)), feat, f_sig


def block_bootstrap_diff(a, b, n=2000, block=6, seed=0):
    """IC 95 % de mean(a) - mean(b) ; a et b sont des séries alignées dans le temps (NaN = absent)."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    T = len(a); diffs = []
    for _ in range(n):
        starts = rng.integers(0, T - block, size=T // block + 1)
        idx = np.concatenate([np.arange(s, s + block) for s in starts])[:T]
        ma, mb = np.nanmean(a[idx]) if np.isfinite(a[idx]).any() else np.nan, np.nanmean(b[idx]) if np.isfinite(b[idx]).any() else np.nan
        diffs.append(ma - mb)
    d = np.array(diffs); d = d[np.isfinite(d)]
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def run_validation(prices, eurusd_aligned=None, horizon=3, min_history=36, drop=(), mode="import", directional_vol=False):
    p = np.asarray(prices, float); eng = ProbabilisticEngine()
    rows = []
    for t in range(min_history, len(p) - horizon):
        fxh = None
        if eurusd_aligned is not None:
            seg = eurusd_aligned[: t + 1]; ok = np.isfinite(seg)
            k = len(seg) - (np.where(~ok)[0].max() + 1 if (~ok).any() else 0)  # segment final sans NaN
            fxh = seg[-k:] if k >= 4 else None
        score, feat, f_sig = score_at(p[: t + 1], fxh, drop, directional_vol=directional_vol)
        probs, _, _ = eng.state_probabilities(feat, 0.0, f_sig)
        state = max(probs, key=probs.get)
        act = generate_decision(mode, score, state)["action"]
        rows.append((t, score, state, act, float(np.log(p[t + horizon] / p[t]))))
    return rows


def summarize(rows, trigger_actions):
    r = np.array([x[4] for x in rows]); trig = np.array([x[3] in trigger_actions for x in rows])
    a = np.where(trig, r, np.nan); b = np.where(~trig, r, np.nan)
    out = {"n": len(rows), "trigger_rate": float(trig.mean()),
           "mean_fwd_ret_when_triggered_pct": float(100 * r[trig].mean()) if trig.any() else None,
           "mean_fwd_ret_otherwise_pct": float(100 * r[~trig].mean()),
           "base_up_rate": float((r > 0).mean())}
    if trig.sum() >= 10:
        lo, hi = block_bootstrap_diff(a, b)
        out["diff_pct"] = float(100 * (np.nanmean(a) - np.nanmean(b)))
        out["diff_ci95_pct"] = [100 * lo, 100 * hi]
        out["significant"] = bool(lo > 0 or hi < 0)
    else:
        out["note"] = "moins de 10 déclenchements : non concluant"
    return out


def split_halves(rows, trigger_actions):
    h = len(rows) // 2
    return {"1re_moitie": summarize(rows[:h], trigger_actions), "2e_moitie": summarize(rows[h:], trigger_actions)}


def load_product(product):
    import pandas as pd
    from .pipeline import load_local_prices
    s = load_local_prices(product)
    fx = pd.read_csv(DATA / "eurusd_monthly.csv"); fx = pd.Series(fx["eurusd"].values, index=pd.PeriodIndex(fx["month"].astype(str), freq="M"))
    fx = fx.reindex(s.index)
    return s.values.astype(float), fx.values.astype(float)


if __name__ == "__main__":
    report = {}
    for prod in ["riz", "cacao", "cafe", "coton", "petrole", "or"]:
        p, fx = load_product(prod)
        rep = {"n_months": len(p)}
        for variant, drop, dv in [("complet", (), False), ("sans_volatilite", ("volatility",), False), ("vol_directionnelle", (), True)]:
            rows = run_validation(p, fx, drop=drop, directional_vol=dv)
            sc = np.array([x[1] for x in rows])
            rep[variant] = {
                "score_min_max_p95": [float(sc.min()), float(sc.max()), float(np.percentile(sc, 95))],
                "actions": {k: sum(1 for x in rows if x[3] == k) for k in {x[3] for x in rows}},
                "import_secure_volume": summarize(rows, {"secure_volume"}),
            }
            rep[variant]["import_halves"] = {k: {a: v.get(a) for a in ("diff_pct", "significant", "trigger_rate")} for k, v in split_halves(rows, {"secure_volume"}).items()}
            rows_e = run_validation(p, fx, drop=drop, mode="export", directional_vol=dv)
            rep[variant]["export_search_buyers_or_hold"] = summarize(rows_e, {"search_buyers", "hold"})
        report[prod] = rep
    (DATA / "validation_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))
