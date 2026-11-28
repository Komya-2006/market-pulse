"""
Pays acheteurs potentiels (mode export). Liste QUALITATIVE de pistes de prospection,
construite à partir de la structure connue des flux. À valider avec ITC Trade Map / Comtrade
avant toute démarche : ce n'est ni un classement chiffré ni une garantie de débouché.
"""
from __future__ import annotations

BUYERS = {
    "cacao": [
        {"country": "Pays-Bas", "role": "broyage / port d'entrée UE", "route": "maritime direct (Amsterdam)", "tier": 1},
        {"country": "Allemagne", "role": "broyage / chocolatiers", "route": "via Hambourg / Rotterdam", "tier": 1},
        {"country": "Belgique", "role": "chocolatiers", "route": "via Anvers", "tier": 1},
        {"country": "États-Unis", "role": "broyage / confiserie", "route": "maritime", "tier": 2},
        {"country": "Malaisie", "role": "broyage Asie", "route": "maritime", "tier": 2},
        {"country": "Turquie", "role": "confiserie", "route": "maritime", "tier": 3},
    ],
    "cafe": [
        {"country": "Allemagne", "role": "torréfacteurs / négoce", "route": "via Hambourg", "tier": 1},
        {"country": "Italie", "role": "torréfaction", "route": "via Gênes / Trieste", "tier": 1},
        {"country": "France", "role": "torréfaction", "route": "via Le Havre", "tier": 2},
        {"country": "États-Unis", "role": "torréfaction", "route": "maritime", "tier": 2},
        {"country": "Maroc", "role": "marché régional (café vert)", "route": "maritime / routier", "tier": 3},
    ],
    "coton": [
        {"country": "Bangladesh", "role": "filature / confection", "route": "maritime Asie", "tier": 1},
        {"country": "Vietnam", "role": "filature", "route": "maritime Asie", "tier": 1},
        {"country": "Inde", "role": "filature", "route": "maritime Asie", "tier": 1},
        {"country": "Pakistan", "role": "filature", "route": "maritime Asie", "tier": 2},
        {"country": "Turquie", "role": "filature", "route": "maritime", "tier": 2},
        {"country": "Chine", "role": "filature", "route": "maritime Asie", "tier": 2},
    ],
    # Réexportation régionale (Bénin = hub de transit)
    "riz": [
        {"country": "Nigeria", "role": "réexportation (frontière)", "route": "routier", "tier": 1},
        {"country": "Niger", "role": "marché sahélien", "route": "corridor routier", "tier": 1},
        {"country": "Burkina Faso", "role": "marché sahélien", "route": "corridor routier", "tier": 2},
        {"country": "Mali", "role": "marché sahélien", "route": "corridor routier", "tier": 3},
    ],
    "sucre_ic45": [
        {"country": "Nigeria", "role": "réexportation (frontière)", "route": "routier", "tier": 1},
        {"country": "Niger", "role": "marché sahélien", "route": "corridor routier", "tier": 1},
        {"country": "Burkina Faso", "role": "marché sahélien", "route": "corridor routier", "tier": 2},
        {"country": "Mali", "role": "marché sahélien", "route": "corridor routier", "tier": 3},
    ],
    "or": [
        {"country": "Émirats arabes unis", "role": "raffinage / négoce (Dubaï)", "route": "aérien", "tier": 1},
        {"country": "Suisse", "role": "raffinage", "route": "aérien", "tier": 1},
        {"country": "Inde", "role": "bijouterie / raffinage", "route": "aérien", "tier": 2},
    ],
}

DISCLAIMER = ("Pistes qualitatives non chiffrées. Vérifier droits de douane, restrictions sanitaires/"
              "d'importation et réglementation de chaque pays (ex. Nigeria) avant toute démarche.")


def potential_buyers(product: str, max_tier: int = 3) -> dict:
    lst = [b for b in BUYERS.get(product, []) if b["tier"] <= max_tier]
    return {"product": product, "buyers": lst, "ranking": "qualitatif", "disclaimer": DISCLAIMER}
