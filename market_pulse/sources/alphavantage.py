"""
Alpha Vantage (matières premières). Clé gratuite : variable d'environnement ALPHAVANTAGE_API_KEY.
Écrit data/<produit>_alphavantage_monthly.csv (month,price). Mois en cours exclu (incomplet).
NON TESTÉ en réseau réel depuis cet environnement : les fonctions BRENT / GOLD_SILVER_HISTORY
suivent la doc Alpha Vantage ; à vérifier au premier lancement (échec visible avec --strict).
"""
from __future__ import annotations
import io, os, datetime as dt
import pandas as pd

URL = "https://www.alphavantage.co/query"


def have_key() -> bool:
    return bool(os.environ.get("ALPHAVANTAGE_API_KEY"))


def parse_monthly(csv_text: str, date_col: str, value_col: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(csv_text))
    if date_col not in df.columns:
        raise ValueError("Réponse Alpha Vantage inattendue : " + csv_text[:200])
    d = pd.to_datetime(df[date_col]); v = pd.to_numeric(df[value_col], errors="coerce")
    s = pd.Series(v.values, index=d.dt.to_period("M")).dropna().sort_index()
    return s[s.index < pd.Period(dt.date.today(), "M")]   # exclut le mois en cours


def fetch_series(fn: str, timeout: int = 60) -> pd.Series:
    import requests
    params = {"apikey": os.environ["ALPHAVANTAGE_API_KEY"], "datatype": "csv", "interval": "monthly", "function": fn}
    if fn == "GOLD":
        params.update(function="GOLD_SILVER_HISTORY", symbol="GOLD")
    r = requests.get(URL, params=params, timeout=timeout); r.raise_for_status()
    return parse_monthly(r.text, "date" if fn == "GOLD" else "timestamp", "price" if fn == "GOLD" else "value")


def fetch_and_store(product: str, data_dir) -> pd.Series:
    from ..products import get_product
    s = fetch_series(get_product(product)["av"])
    pd.DataFrame({"month": s.index.astype(str), "price": s.values}).to_csv(data_dir / f"{product}_alphavantage_monthly.csv", index=False)
    return s
