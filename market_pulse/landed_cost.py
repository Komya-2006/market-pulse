"""Coût rendu estimé par pays (7 ports d'Afrique de l'Ouest et du Golfe de Guinée).
FOB + fret + droits de douane. Veille, pas une prédiction. Hypothèses dans config.LANDED_COST
et config.COUNTRIES, à confirmer par devis et lignes tarifaires.
"""
from __future__ import annotations
from typing import Any, Optional

from .config import COUNTRIES, LANDED_COST


def compute_landed_cost(product: str, fob_usd_t: Optional[float], country: str = "benin",
                        usd_xof: Optional[float] = None) -> Optional[dict[str, Any]]:
    cfg = LANDED_COST.get(product)
    ctry = COUNTRIES.get(country)
    if not cfg or not ctry or fob_usd_t is None or fob_usd_t <= 0:
        return None
    duty = cfg.get("duty_rate", ctry["duty_rate"])
    tpf = cfg.get("tonnes_per_feu", 26)
    freight = {k: v / tpf for k, v in _freight_usd_feu(cfg).items()}
    cost = {k: (fob_usd_t + freight[k]) * (1.0 + duty) for k in freight}
    out = {
        "product": product, "country": ctry["name"], "port": ctry["port"],
        "fob_usd": round(fob_usd_t, 2),
        "freight_usd_t": {k: round(v, 1) for k, v in freight.items()},
        "duty_rate": duty,
        "cost_usd_t": {k: round(v, 0) for k, v in cost.items()},
        "note": cfg["note"],
        "fx_source": ctry["fx"] or "non couvert par une source gratuite vérifiée : montants en USD/t seulement",
        "warnings": [
            "Fret : fourchette régionale commune (1800-4900 USD/FEU, "
            f"{tpf} t), à affiner par devis pour {ctry['port']}.",
            f"Droits : TEC CEDEAO {duty*100:.0f}% (à confirmer pour {ctry['name']}"
            + (", le Nigéria applique des surtaxes et restrictions propres" if country == "nigeria" else "") + ").",
            "Hors frais portuaires, transit, TVA et marge : coût partiel, pas un prix d'achat.",
        ],
    }
    fx = usd_xof if ctry["fx"] else None
    if fx:
        out["fx_local"] = round(fx, 2)
        out["currency"] = ctry["currency"]
        out["cost_local_t"] = {k: round(cost[k] * fx, 0) for k in cost}
    return out


def _freight_usd_feu(cfg):
    """Bande de fret (USD/FEU), identique pour tous les produits faute de devis par port."""
    return {"low": 1800.0, "mid": 3200.0, "high": 4900.0}
