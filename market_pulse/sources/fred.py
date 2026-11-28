"""FRED (St. Louis Fed) : prix mensuels réels, fallback sans clé Alpha Vantage.
Séries : PCOCOUSDM (cacao, USD/t), PCOFFOTMUSDM (café, cents/lb), PCOTTINDUSDM (coton, cents/lb),
POILBRETEUSDM (Brent, USD/bbl), PGOLDUSDM (or, USD/t oz). Téléchargement : fredgraph.csv (sans clé).
"""
import io
import datetime as dt

import pandas as pd

FRED_SERIES = {
    "cacao":   ("PCOCOUSDM", "usd_t"),
    "cafe":    ("PCOFFOTMUSDM", "cents_lb"),
    "coton":   ("PCOTTINDUSDM", "cents_lb"),
    "petrole": ("POILBRETEUSDM", "usd_bbl"),
    "or":      ("PGOLDUSDM", "usd_oz"),
}
LB_PER_KG = 0.45359237
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"


def parse_fred_csv(text: str) -> pd.Series:
    """Parse un CSV FRED (colonnes DATE, <SID> ; valeurs '.' = manquantes)."""
    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "value"]
    df = df[df["value"] != "."]
    df["value"] = pd.to_numeric(df["value"])
    idx = pd.PeriodIndex(pd.to_datetime(df["date"]), freq="M")
    return pd.Series(df["value"].values, index=idx).sort_index()


def to_usd_kg(s: pd.Series, unit: str) -> pd.Series:
    """Convertit en USD/kg (unité du produit)."""
    if unit == "usd_t":
        return s / 1000.0
    if unit == "cents_lb":
        return s * 0.01 / LB_PER_KG
    if unit in ("usd_bbl", "usd_oz"):
        return s  # unité métier conservée
    raise ValueError(f"unité inconnue : {unit}")


def fetch_series(product: str, timeout: int = 60) -> pd.Series:
    import requests
    if product not in FRED_SERIES:
        raise ValueError(f"{product} : pas de série FRED configurée")
    sid, unit = FRED_SERIES[product]
    r = requests.get(URL.format(sid=sid), timeout=timeout)
    r.raise_for_status()
    return to_usd_kg(parse_fred_csv(r.text), unit)


def fetch_and_store(product: str, data_dir) -> pd.Series:
    s = fetch_series(product)
    out = f"{data_dir}/{product}_fred_monthly.csv"
    df = pd.DataFrame({"month": s.index.astype(str), "price": s.values})
    df.to_csv(out, index=False)
    return s
