import numpy as np

def log_returns(prices): return np.diff(np.log(np.asarray(prices, float)))

def price_features(prices):
    p = np.asarray(prices, float); r = log_returns(p)
    sigma = float(r.std()) if len(r) > 1 else 0.0
    mom3 = float(np.log(p[-1] / p[-4])) if len(p) >= 4 else 0.0
    mom12 = float(np.log(p[-1] / p[-13])) if len(p) >= 13 else 0.0
    mom_signal = float(np.tanh(mom3 / (sigma * np.sqrt(3) * 2))) if sigma > 0 else 0.0
    if len(r) > 12:
        roll = np.array([r[i - 6:i].std() for i in range(6, len(r) + 1)]); vol_rank = float((roll < roll[-1]).mean())
    else: vol_rank = 0.5
    med = np.median(r) if len(r) else 0.0; mad = np.median(np.abs(r - med)) if len(r) else 0.0
    z = float(np.clip((r[-1] - med) / (1.4826 * mad), -5, 5)) if mad > 0 else 0.0
    return {"n_obs": len(p), "sigma": sigma, "mom3": mom3, "mom12": mom12, "mom_signal": mom_signal,
            "vol_rank": vol_rank, "anomaly_z": z, "anomaly_signal": float(np.tanh(z / 3))}

def trade_signal(trade):
    if not trade or len(trade) < 2: return 0.0, None
    t = sorted(trade, key=lambda d: d["year"]); uv = [d["value"] / d["weight"] for d in t if d.get("weight")]
    if len(uv) < 2: return 0.0, None
    chg = uv[-1] / uv[-2] - 1
    return float(np.tanh(chg / 0.25)), float(chg)
