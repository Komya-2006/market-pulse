"""Banque mondiale - Pink Sheet (prix mensuels). URL surchargeable par WORLD_BANK_PINK_SHEET_URL."""
import io, os
import pandas as pd

DEFAULT_URL = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
PRODUCTS = {"riz": "Rice, Thai 5%", "cacao": "Cocoa", "cafe": "Coffee, Arabica", "coton": "Cotton, A Index",
            "cuivre": "Copper", "petrole": "Crude oil, Brent", "or": "Gold"}

def parse_pink_sheet(content: bytes, column_prefix: str) -> pd.Series:
    raw = pd.read_excel(io.BytesIO(content), sheet_name="Monthly Prices", header=None)
    hdr = col = None
    for i in range(min(len(raw), 15)):
        for j, v in enumerate(raw.iloc[i]):
            if isinstance(v, str) and v.strip().startswith(column_prefix): hdr, col = i, j; break
        if hdr is not None: break
    if hdr is None: raise ValueError(f"Colonne introuvable : {column_prefix}")
    rows = raw.iloc[hdr + 1:]; mask = rows.iloc[:, 0].astype(str).str.match(r"^\d{4}M\d{2}$")
    s = pd.to_numeric(rows.loc[mask].iloc[:, col], errors="coerce")
    s.index = pd.PeriodIndex(rows.loc[mask].iloc[:, 0].astype(str).str.replace("M", "-"), freq="M")
    return s.dropna().rename(column_prefix)

def fetch_pink_sheet(product="riz", url=None, timeout=60, column=None) -> pd.Series:
    import requests
    r = requests.get(url or os.environ.get("WORLD_BANK_PINK_SHEET_URL") or DEFAULT_URL, timeout=timeout)
    r.raise_for_status()
    return parse_pink_sheet(r.content, column or PRODUCTS.get(product, product))
