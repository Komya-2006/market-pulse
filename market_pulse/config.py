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

# --- Pays couverts (coût rendu) : mêmes hypothèses de fret régional, ports différents ---
COUNTRIES = {
    "benin":        {"name": "Bénin", "port": "Cotonou", "currency": "FCFA (XOF)", "duty_rate": 0.10, "fx": "BCE (EUR/USD -> XOF)"},
    "togo":         {"name": "Togo", "port": "Lomé", "currency": "FCFA (XOF)", "duty_rate": 0.10, "fx": "BCE (EUR/USD -> XOF)"},
    "senegal":      {"name": "Sénégal", "port": "Dakar", "currency": "FCFA (XOF)", "duty_rate": 0.10, "fx": "BCE (EUR/USD -> XOF)"},
    "cote_divoire": {"name": "Côte d'Ivoire", "port": "Abidjan", "currency": "FCFA (XOF)", "duty_rate": 0.10, "fx": "BCE (EUR/USD -> XOF)"},
    "cameroun":     {"name": "Cameroun", "port": "Douala", "currency": "FCFA (XAF)", "duty_rate": 0.10, "fx": "BCE (EUR/USD -> XAF, même parité)"},
    "ghana":        {"name": "Ghana", "port": "Tema", "currency": "Cedi (GHS)", "duty_rate": 0.10, "fx": None},
    "nigeria":      {"name": "Nigéria", "port": "Lagos (Apapa)", "currency": "Naira (NGN)", "duty_rate": 0.10, "fx": None},
}
# Ghana/Nigéria : pas de source de change gratuite vérifiée -> montants en USD/t seulement.

# --- Coût rendu : HYPOTHÈSES à confirmer par devis et lignes tarifaires ---
_FREIGHT_USD_FEU = {"low": 1800.0, "mid": 3200.0, "high": 4900.0}
LANDED_COST = {
    "riz": {"duty_rate": 0.10, "tonnes_per_feu": 26,
            "note": "FOB riz Thaï 5% (Pink Sheet). Fret 1800-4900 USD/FEU sur 26 t. TEC CEDEAO 10% (à confirmer)."},
    "ble": {"duty_rate": 0.10, "tonnes_per_feu": 26,
            "note": "FOB blé US HRW (FMI/FRED). Fret conteneur, à confirmer (blé souvent en vrac : borne haute)."},
    "sucre": {"duty_rate": 0.10, "tonnes_per_feu": 26,
              "note": "FOB sucre brut n°11 monde (FMI/FRED). TEC CEDEAO 10% (à confirmer)."},
    "huile_palme": {"duty_rate": 0.10, "tonnes_per_feu": 26,
                    "note": "FOB huile de palme (FMI/FRED). TEC CEDEAO 10% (à confirmer)."},
    "huile_soja": {"duty_rate": 0.10, "tonnes_per_feu": 26,
                   "note": "FOB huile de soja (FMI/FRED). TEC CEDEAO 10% (à confirmer)."},
    "poulet": {"duty_rate": 0.10, "tonnes_per_feu": 26,
               "note": "FOB poulet congelé (FMI/FRED). Conteneur réfrigéré : fret réel souvent supérieur. À confirmer."},
}
MASKED_DECISIONS = ("petrole", "or")
VEILLE_NOTE = "Market Pulse est un outil de veille : il indique le coût rendu, ce qui a changé et ce qui est à surveiller. Il ne prédit pas les prix."
