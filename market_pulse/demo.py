"""Donnees reelles du riz (CBOT rough rice, mensuel) ou FICTIVES reproductibles."""
import numpy as np, csv
from pathlib import Path

def real_rice(path=None):
    p = Path(path or Path(__file__).resolve().parents[1] / "data" / "rice_zrusd_monthly.csv")
    return np.array([float(r["zr_close_usd_cwt"]) for r in csv.DictReader(p.open())])

def demo_prices(n=120, seed=7, start=450.0):
    rng = np.random.default_rng(seed); drift = {0: 0.0, 1: 0.012, 2: -0.012}; s = 0; out = [start]
    for _ in range(n - 1):
        if rng.random() < 0.08: s = int(rng.integers(0, 3))
        out.append(out[-1] * np.exp(drift[s] + rng.normal(0, 0.03)))
    return np.array(out)

def demo_eurusd(n=120, seed=8):
    return 1.10 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, 0.012, n)))
