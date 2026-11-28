"""
Proxy fret conteneurs Asie → Afrique de l'Ouest (Cotonou / zone).

Il n'existe pas d'API gratuite stable et fine pour Shanghai→Cotonou.
On combine donc :
1. Une grille de référence manuelle (mise à jour périodique) basée sur
   les fourchettes publiées (China–Africa shipping indices, forwarders).
2. Un signal directionnel optionnel via un indice global (ex. variation
   relative) si une série est fournie dans data/freight_proxy.csv.

Unité : USD par conteneur 40' (FEU) indicatif, all-in approximatif.
Ce n'est PAS un devis transporteur.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any, Optional
import json
import datetime as dt

# Fourchettes indicatives Chine → ports AO (USD / 40HQ), ordre de grandeur 2026
# Sources publiques forwarders / index China-Africa (mises à jour manuelles)
REF_RATES_40HQ = {
    "cotonou": {"low": 1800, "mid": 3200, "high": 4900, "transit_days": "35-45"},
    "lome": {"low": 1800, "mid": 3100, "high": 4800, "transit_days": "30-40"},
    "abidjan": {"low": 1800, "mid": 3200, "high": 4750, "transit_days": "30-40"},
    "tema": {"low": 1800, "mid": 3000, "high": 4350, "transit_days": "30-35"},
    "lagos": {"low": 2500, "mid": 4500, "high": 7500, "transit_days": "30-40"},
    "dakar": {"low": 2000, "mid": 3400, "high": 4800, "transit_days": "30-40"},
}

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PROXY_CSV = DATA_DIR / "freight_proxy.csv"
PROXY_JSON = DATA_DIR / "freight_latest.json"


def reference_rate(port: str = "cotonou") -> dict[str, Any]:
    port = port.lower()
    if port not in REF_RATES_40HQ:
        port = "cotonou"
    r = REF_RATES_40HQ[port]
    return {
        "port": port,
        "unit": "USD / 40HQ (indicatif)",
        "low": r["low"],
        "mid": r["mid"],
        "high": r["high"],
        "transit_days": r["transit_days"],
        "note": "Fourchette indicative China→AO. Pas un devis. Mettre à jour manuellement.",
        "as_of": "2026-Q3/Q4 références publiques",
    }


def freight_signal_from_series(values: list[float], lookback: int = 3, scale: float = 0.15) -> float:
    """
    Signal [-1, 1] : hausse du fret → positif (tension sur coût d'import).
    values = série chronologique du proxy (le plus récent en dernier).
    """
    import numpy as np
    x = np.asarray(values, float)
    if len(x) <= lookback:
        return 0.0
    chg = np.log(x[-1] / max(x[-1 - lookback], 1e-6))
    return float(np.tanh(chg / scale))


def load_proxy_series() -> Optional[list[dict]]:
    if not PROXY_CSV.exists():
        return None
    import pandas as pd
    df = pd.read_csv(PROXY_CSV)
    if "value" not in df.columns:
        return None
    return df.to_dict(orient="records")


def save_manual_observation(value: float, port: str = "cotonou", note: str = "") -> dict:
    """Ajoute une observation manuelle (ex. devis reçu) pour construire une série."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    import pandas as pd
    row = {
        "date": dt.date.today().isoformat(),
        "port": port,
        "value": float(value),
        "note": note,
    }
    if PROXY_CSV.exists():
        df = pd.read_csv(PROXY_CSV)
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    else:
        df = pd.DataFrame([row])
    df.to_csv(PROXY_CSV, index=False)
    return row


def get_freight_context(port: str = "cotonou") -> dict[str, Any]:
    """Contexte fret à injecter dans le rapport / le score."""
    ref = reference_rate(port)
    series = load_proxy_series()
    sig = 0.0
    last_obs = None
    if series and len(series) >= 2:
        vals = [float(r["value"]) for r in series if r.get("value") is not None]
        sig = freight_signal_from_series(vals)
        last_obs = series[-1]
    ctx = {
        **ref,
        "signal": round(sig, 3),
        "last_observation": last_obs,
        "has_time_series": series is not None and len(series) >= 2,
    }
    PROXY_JSON.write_text(json.dumps(ctx, ensure_ascii=False, indent=2), encoding="utf-8")
    return ctx
