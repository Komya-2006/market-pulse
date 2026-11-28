"""
Decision Engine : transforme score + état de marché en action commerciale.
Adapté aux états du moteur : equilibre / tension / detente.
Exploratoire, non calibré. Outil de veille, pas une recommandation.
"""
from __future__ import annotations
from typing import Any

MARKET_MODES = ("import", "export")


def classify_risk(score: float) -> str:
    if score >= 75:
        return "high"
    if score >= 60:
        return "medium"
    return "low"


def _d(action: str, message: str, risk: str) -> dict[str, Any]:
    return {"action": action, "message": message, "risk": risk}


def import_decision(score: float, state: str) -> dict[str, Any]:
    risk = classify_risk(score)
    if risk == "high" or (state == "tension" and risk == "medium"):
        return _d("secure_volume",
                  "Risque de hausse. Sécuriser une partie des volumes.", risk)
    if state == "detente" and score <= 40:
        return _d("wait",
                  "Conditions favorables à l'attente ou aux achats opportunistes.", risk)
    return _d("monitor", "Pas de signal fort. Surveiller l'évolution du marché.", risk)


def export_decision(score: float, state: str) -> dict[str, Any]:
    risk = classify_risk(score)
    if score >= 75:
        return _d("search_buyers",
                  "Fenêtre favorable. Chercher activement des acheteurs.", risk)
    if state == "tension":
        return _d("hold",
                  "Conserver les stocks, conditions potentiellement meilleures.", risk)
    if state == "detente" and score <= 40:
        return _d("sell_progressively",
                  "Prix en détente. Écouler progressivement pour limiter le risque.", risk)
    return _d("monitor", "Surveiller le marché.", risk)


def generate_decision(mode: str, score: float, state: str, product: str | None = None) -> dict[str, Any]:
    if mode not in MARKET_MODES:
        raise ValueError(f"mode doit être parmi {MARKET_MODES}, reçu : {mode!r}")
    from .config import SIGNAL_RELIABILITY, DEFAULT_RELIABILITY, MASKED_DECISIONS
    if product in MASKED_DECISIONS:
        level, why = SIGNAL_RELIABILITY.get(product, DEFAULT_RELIABILITY)
        return {"action": "veille",
                "message": "Signal non validé pour ce produit : veille seulement, aucune décision d'achat/vente n'est produite.",
                "risk": "low", "reliability": level, "reliability_note": why}
    fn = export_decision if mode == "export" else import_decision
    d = fn(float(score), state)
    level, why = SIGNAL_RELIABILITY.get(product, DEFAULT_RELIABILITY)
    d["reliability"], d["reliability_note"] = level, why
    return d
