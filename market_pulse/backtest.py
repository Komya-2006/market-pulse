"""Backtest walk-forward : modele vs reference naive, et Decision Score."""
import numpy as np
LEVELS = [.1, .25, .5, .75, .9]

def naive_forecaster(history, horizon, n=2000, seed=0):
    rng = np.random.default_rng(seed); r = np.diff(np.log(np.asarray(history, float)))
    end = history[-1] * np.exp(rng.choice(r, size=(n, horizon)).sum(axis=1))
    return {"p_up": float((end > history[-1]).mean()), "quantiles": np.percentile(end, [10, 25, 50, 75, 90]).tolist()}

def brier(p, y): return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))
def log_loss(p, y, eps=1e-6):
    p = np.clip(np.asarray(p, float), eps, 1 - eps); y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
def pinball(qs, a): return sum(max(l * (a - q), (l - 1) * (a - q)) for q, l in zip(qs, LEVELS)) / len(LEVELS)

def walk_forward(series, forecaster, horizon=3, min_history=36, step=1):
    s = np.asarray(series, float); P, Y, C, PB = [], [], [], []
    for t in range(min_history, len(s) - horizon, step):
        f = forecaster(s[:t + 1].tolist(), horizon); a = s[t + horizon]; q = f["quantiles"]
        P.append(f["p_up"]); Y.append(float(a > s[t])); C.append(float(q[0] <= a <= q[4])); PB.append(pinball(q, a) / s[t])
    return {"n": len(P), "brier": brier(P, Y), "log_loss": log_loss(P, Y), "coverage_10_90": float(np.mean(C)),
            "pinball_rel": float(np.mean(PB)), "base_rate_up": float(np.mean(Y))}

def compare(series, model, horizon=3, **kw):
    m = walk_forward(series, model, horizon, **kw); n = walk_forward(series, naive_forecaster, horizon, **kw)
    return {"model": m, "naive": n, "beats_naive_brier": m["brier"] < n["brier"], "beats_naive_pinball": m["pinball_rel"] < n["pinball_rel"]}

def decision_backtest(prices_usd, usd_xof, forecaster, horizon=3, min_history=36, threshold=0.55):
    p = np.asarray(prices_usd, float); fx = np.asarray(usd_xof, float); pol, now, wait = [], [], []
    for t in range(min_history, len(p) - horizon):
        f = forecaster(p[:t + 1].tolist(), horizon); c_now, c_wait = p[t] * fx[t], p[t + horizon] * fx[t + horizon]
        pol.append(c_now if f["p_up"] > threshold else c_wait); now.append(c_now); wait.append(c_wait)
    return {"n": len(pol), "policy_vs_now_pct": float(100 * (np.mean(pol) / np.mean(now) - 1)), "policy_vs_wait_pct": float(100 * (np.mean(pol) / np.mean(wait) - 1))}
