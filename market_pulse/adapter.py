"""Adaptateur : interface my_forecaster(history, horizon) attendue par backtest.py."""
from .probabilistic import ProbabilisticEngine

def make_forecaster(n_sims=2000, seed=0, engine=None):
    eng = engine or ProbabilisticEngine()
    def my_forecaster(history, horizon):
        r = eng.analyze(history, horizon, n_sims=n_sims, seed=seed); f = r["forecast"]
        return {"p_up": r["p_up"], "quantiles": [f["p10"], f["p25"], f["p50"], f["p75"], f["p90"]]}
    return my_forecaster
