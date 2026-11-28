"""Configuration centrale. Tous les paramètres sont des HYPOTHÈSES de départ, non calibrées."""
from dataclasses import dataclass, field
from typing import Dict

STATES = ("equilibre", "tension", "detente")


@dataclass(frozen=True)
class MarketConfig:
    """Configuration d'un marché pilote."""
    name: str = "rice_benin_import"
    display_name: str = "Riz – Bénin (importations)"
    currency: str = "USD"
    local_currency: str = "XOF"
    unit: str = "USD / quintal (CBOT)"
    horizon_months: int = 3
    # Poids des composantes du score (doivent sommer à ~1.0)
    weights: Dict[str, float] = field(default_factory=lambda: {
        "price": 0.30,
        "volatility": 0.20,
        "trade": 0.20,
        "logistics": 0.15,
        "fx": 0.15,
    })


# Paramètres du moteur probabiliste (exploratoires)
PROB = {
    "prior": {"equilibre": 0.60, "tension": 0.20, "detente": 0.20},
    "transition": [
        [0.80, 0.10, 0.10],   # depuis équilibre
        [0.15, 0.75, 0.10],   # depuis tension
        [0.15, 0.10, 0.75],   # depuis détente
    ],
    "regime_drift_vol_mult": {
        "equilibre": 0.0,
        "tension": 0.35,
        "detente": -0.35,
    },
    "likelihood": {
        "momentum": 1.2,
        "anomaly": 0.5,
        "vol_interaction": 0.6,
        "trade": 0.4,
        "fx": 0.5,
    },
    "min_history": 36,
    "n_sims": 5000,
    "seed": 42,
    "quantiles": [10, 25, 50, 75, 90],
}

DEFAULT_MARKET = MarketConfig()


# Fiabilité du signal d'ACHAT/HAUSSE, issue de data/validation_report.json (walk-forward 1960-2026,
# horizon 3 mois, IC par bootstrap par blocs). Régénérer : python -m market_pulse.validation
SIGNAL_RELIABILITY = {
    "riz":   ("faible", "Effet positif mais non significatif, s'inverse sur la 2e moitié de l'historique."),
    "cacao": ("faible", "Effet positif mais non significatif, s'inverse sur la 2e moitié de l'historique."),
    "cafe":  ("moyenne", "Effet positif et stable sur les deux moitiés ; significatif selon la variante."),
    "coton": ("moyenne", "Effet positif et stable sur les deux moitiés ; significatif selon la variante."),
    "petrole": ("non évaluée", "Données Brent réelles non encore récupérées : signal non évalué. Veille seulement."),
    "or":      ("non évaluée", "Données or réelles non encore récupérées : signal non évalué. Veille seulement."),
}
DEFAULT_RELIABILITY = ("non évaluée", "Pas d'historique suffisant pour valider ce signal. Usage indicatif seulement.")

# --- Coût rendu à Cotonou (veille) : HYPOTHÈSES à confirmer par devis et lignes tarifaires ---
LANDED_COST = {
    "riz": {
        "duty_rate": 0.10,  # TEC CEDEAO, à confirmer
        "tonnes_per_feu": 26,
        "freight_usd_feu": {"low": 1800.0, "mid": 3200.0, "high": 4900.0},
        "fx_sensitivity": 0.05,
        "note": "FOB riz Thaï 5% (Pink Sheet). Fret : fourchette 1800-4900 USD/FEU sur 26 t. Droits : TEC CEDEAO 10% (à confirmer). Hors frais portuaires, transit et TVA.",
    },
}
# Produits dont la décision est masquée (signal non validé) : veille seule.
MASKED_DECISIONS = ("petrole", "or")
VEILLE_NOTE = "Market Pulse est un outil de veille : il indique le coût rendu, ce qui a changé et ce qui est à surveiller. Il ne prédit pas les prix."
