"""Change USD/XOF. Le FCFA (XOF) est arrime a l'euro : 1 EUR = 655,957 XOF."""
import numpy as np
XOF_PER_EUR = 655.957

def usd_xof_from_eurusd(eurusd): return XOF_PER_EUR / np.asarray(eurusd, float)
def local_cost(price_usd, usd_xof): return np.asarray(price_usd, float) * np.asarray(usd_xof, float)

def fx_signal(usd_xof, lookback=3, scale=0.05):
    x = np.asarray(usd_xof, float)
    if len(x) <= lookback: return 0.0
    return float(np.tanh(np.log(x[-1] / x[-1 - lookback]) / scale))
