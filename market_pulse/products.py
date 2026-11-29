"""
Registre des produits. Chaque produit déclare sa source de prix et son mode par défaut.

IMPORTANT (honnêteté des données) :
- riz, cacao, café, coton : séries Pink Sheet (Banque mondiale), automatiques.
- sucre IC45 : IC45 = sucre blanc raffiné (Londres n°5). Le Pink Sheet n'a que le sucre brut
  ("Sugar, world"). On l'utilise comme PROXY de tendance, pas comme prix IC45. Idéal : saisir
  les cotations IC45 réelles dans data/sucre_ic45_manual_monthly.csv (prioritaire si présent).
- pétrole Brent, or : Pink Sheet (automatique). Bénin : importateur net de produits pétroliers.
"""
from __future__ import annotations

PRODUCTS = {
    "riz": {"label": "Riz (Thai 5 %)", "hs": "1006", "pink": "Rice, Thai 5%",
            "unit": "USD / tonne (Pink Sheet – Rice Thai 5 %)", "default_mode": "import", "proxy": False},
    "cacao": {"label": "Cacao", "hs": "1801", "pink": "Cocoa",
              "unit": "USD / kg (Pink Sheet – Cocoa)", "default_mode": "export", "proxy": False},
    "cafe": {"label": "Café Arabica", "hs": "0901", "pink": "Coffee, Arabica",
             "unit": "USD / kg (Pink Sheet – Arabica)", "default_mode": "export", "proxy": False},
    "coton": {"label": "Coton (A Index)", "hs": "5201", "pink": "Cotton, A Index",
              "unit": "USD / kg (Pink Sheet – Cotton A Index)", "default_mode": "export", "proxy": False},
    "sucre_ic45": {"label": "Sucre IC45 (blanc raffiné)", "hs": "170199", "pink": "Sugar, world",
                   "unit": "USD / kg (proxy : sucre brut mondial, PAS le prix IC45)",
                   "default_mode": "import", "proxy": True, "enabled": False},
    "ble": {"label": "Blé (US HRW)", "hs": "1001", "pink": "Wheat, US HRW",
             "unit": "USD / tonne", "default_mode": "import", "proxy": False, "fred": "PWHEAMTUSDM"},
    "sucre": {"label": "Sucre brut (n°11 monde)", "hs": "1701", "pink": "Sugar, world",
              "unit": "USD / tonne (FMI/FRED, cents/lb convertis)", "default_mode": "import", "proxy": False, "fred": "PSUGAISAUSDM"},
    "huile_palme": {"label": "Huile de palme", "hs": "1511", "pink": "Palm oil",
                    "unit": "USD / tonne", "default_mode": "import", "proxy": False, "fred": "PPOILUSDM"},
    "huile_soja": {"label": "Huile de soja", "hs": "1507", "pink": "Soybean oil",
                   "unit": "USD / tonne", "default_mode": "import", "proxy": False, "fred": "PSOILUSDM"},
    "poulet": {"label": "Poulet congelé", "hs": "0207", "pink": "Chicken **",
               "unit": "USD / kg (FMI/FRED, cents/kg convertis)", "default_mode": "import", "proxy": False, "fred": "PPOULTUSDM"},
    "arachide": {"label": "Arachide (coques)", "hs": "1202", "pink": "Groundnuts",
                 "unit": "USD / tonne", "default_mode": "export", "proxy": False, "fred": "PGNUTSUSDM"},
    "soja": {"label": "Soja", "hs": "1201", "pink": "Soybeans",
             "unit": "USD / tonne", "default_mode": "export", "proxy": False, "fred": "PSOYBUSDM"},
    "petrole": {"label": "Pétrole Brent", "hs": "2709", "pink": "Crude oil, Brent",
                "unit": "USD / baril (Brent)", "default_mode": "import", "proxy": False, "av": "BRENT"},
    "or": {"label": "Or", "hs": "7108", "pink": "Gold",
           "unit": "USD / once troy (or)", "default_mode": "export", "proxy": False, "av": "GOLD"},
}

ENABLED = [k for k, v in PRODUCTS.items() if v.get("enabled", True)]  # sucre IC45 désactivé : pas de vraie source IC45
MIN_OBS = 24  # en dessous, le moteur refuse de calculer plutôt que d'inventer


def get_product(key: str) -> dict:
    if key not in PRODUCTS:
        raise ValueError(f"Produit inconnu : {key!r}. Disponibles : {', '.join(PRODUCTS)}")
    return {"key": key, **PRODUCTS[key]}
