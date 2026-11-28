"""Coût rendu estimé à Cotonou : FOB + fret + droits de douane.
Veille, pas une prédiction. Hypothèses dans config.LANDED_COST, à confirmer par devis.
"""
from __future__ import annotations
from typing import Any, Optional

from .config import LANDED_COST


def compute_landed_cost(product: str, fob_usd_t: Optional[float],
                        usd_xof: Optional[float]) -> Optional[dict[str, Any]]:
    cfg = LANDED_COST.get(product)
    if not cfg or fob_usd_t is None or fob_usd_t <= 0:
        return None
    duty = cfg["duty_rate"]
    tpf = cfg["tonnes_per_feu"]
    freight = {k: v / tpf for k, v in cfg["freight_usd_feu"].items()}
    cost = {k: (fob_usd_t + freight[k]) * (1.0 + duty) for k, v in freight.items()}
    sens = cfg["fx_sensitivity"]
    out = {
        "fob_usd": round(fob_usd_t, 2),
        "freight_usd_t": {k: round(v, 1) for k, v in freight.items()},
        "duty_rate": duty,
        "cost_usd_t": {k: round(v, 0) for k, v in cost.items()},
        "fx_mult": {"low": round(1 - sens, 2), "high": round(1 + sens, 2)},
        "note": cfg["note"],
        "warnings": [
            "Fret et droits = hypothèses à confirmer par devis et lignes tarifaires.",
            "Hors frais portuaires, transit, TVA et marge : coût partiel, pas un prix d'achat.",
        ],
    }
    if usd_xof:
        out["usd_xof"] = usd_xof
        out["cost_xof_t"] = {k: round(cost[k] * usd_xof, 0) for k in cost}
    return out
