"""
Suivi de calibration au fil des semaines.

Chaque run de run_pulse archive un score.
Ce module compare les scores passés aux réalisations de prix
pour mesurer si le signal était directionnellement correct.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any
import json
import datetime as dt

import numpy as np
import pandas as pd

from .pipeline import DATA_DIR, HISTORY_CSV, load_local_prices

CALIB_REPORT = DATA_DIR / "calibration_report.json"


def load_history() -> pd.DataFrame:
    if not HISTORY_CSV.exists():
        return pd.DataFrame()
    df = pd.read_csv(HISTORY_CSV)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def directional_hit_rate(history: pd.DataFrame, prices: pd.Series, horizon_months: int = 3) -> dict[str, Any]:
    """
    Pour chaque score historique, regarde si p_up > 0.5 et si le prix a effectivement
    monté horizon_months plus tard (approx mensuelle).
    """
    if history.empty or prices is None or len(prices) < horizon_months + 5:
        return {"n": 0, "hit_rate": None, "note": "Pas assez d'historique scores × prix"}

    # Aligner sur mois
    price_by_month = prices.copy()
    if not isinstance(price_by_month.index, pd.PeriodIndex):
        try:
            price_by_month.index = pd.PeriodIndex(price_by_month.index.astype(str), freq="M")
        except Exception:
            return {"n": 0, "hit_rate": None, "note": "Index prix non alignable"}

    hits = []
    for _, row in history.iterrows():
        try:
            d = pd.Timestamp(row["date"])
            # mois de la prédiction
            m0 = pd.Period(d, freq="M")
            m1 = m0 + horizon_months
            if m0 not in price_by_month.index or m1 not in price_by_month.index:
                continue
            p0 = float(price_by_month.loc[m0])
            p1 = float(price_by_month.loc[m1])
            predicted_up = float(row.get("p_up", 0.5)) >= 0.5
            actual_up = p1 > p0
            hits.append(1.0 if predicted_up == actual_up else 0.0)
        except Exception:
            continue

    if not hits:
        return {"n": 0, "hit_rate": None, "note": "Aucun couple score/prix appariable encore"}

    return {
        "n": len(hits),
        "hit_rate": float(np.mean(hits)),
        "horizon_months": horizon_months,
        "note": "Hit rate directionnel exploratoire (p_up≥0.5 vs hausse réalisée)",
    }


def run_calibration_check(product: str = "riz") -> dict[str, Any]:
    history = load_history()
    prices = load_local_prices(product)
    dir_stats = directional_hit_rate(history, prices, horizon_months=3) if prices is not None else {"n": 0}

    report = {
        "product": product,
        "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "n_scores_logged": len(history),
        "directional": dir_stats,
        "recommendation": (
            "Continuer à archiver chaque semaine. "
            "Après 12–20 points, on pourra ajuster les poids de vraisemblance."
            if dir_stats.get("n", 0) < 12
            else "Assez de points pour un premier ajustement des seuils / poids."
        ),
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CALIB_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
