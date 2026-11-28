"""Génère web/Market_Pulse.html (autonome) à partir des données locales. Usage : python build_dashboard.py"""
import json, datetime as dt
from pathlib import Path
from market_pulse.pipeline import run_pulse, load_local_prices, source_label
from market_pulse.products import PRODUCTS, ENABLED
from market_pulse.decision_engine import generate_decision
from market_pulse.buyers import potential_buyers
ROOT = Path(__file__).parent; out = {}
for k, pr in ((k, PRODUCTS[k]) for k in ENABLED):
    r = run_pulse(product=k, use_online_if_needed=False)
    if r.get("status") == "insufficient_data":
        out[k] = {"label": pr["label"], "unit": pr["unit"], "status": "no_data", "message": r["message"]}; continue
    rep = r["report"]; s = load_local_prices(k).tail(48)
    out[k] = {"label": pr["label"], "unit": pr["unit"], "proxy": pr["proxy"], "status": "ok", "source": source_label(k),
              "dates": [str(i) for i in s.index], "prices": [round(float(v), 3) for v in s.values],
              "score": rep["score"], "state": rep["state"], "probs": rep["probabilities"], "p_up": rep["p_up"],
              "monthly": r["monthly_percentiles"], "horizon": r["horizon"], "drivers": rep["drivers"], "warnings": rep["warnings"],
              "default_mode": pr["default_mode"],
              "decisions": {m: generate_decision(m, rep["score"], rep["state"], k) for m in ("import", "export")},
              "buyers": potential_buyers(k)["buyers"]}
data = {"generated": dt.date.today().isoformat(), "products": out}
html = (ROOT / "web" / "template.html").read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(data, ensure_ascii=False))
(ROOT / "web" / "Market_Pulse.html").write_text(html, encoding="utf-8"); print("OK", len(html), "octets")
