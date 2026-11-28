"""BCE - taux de reference EUR/USD mensuel. Sert a deduire USD/XOF (parite fixe 655,957)."""
import io
import pandas as pd

URL = "https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A?format=csvdata"

def parse_ecb_csv(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    s = pd.Series(df["OBS_VALUE"].astype(float).values, index=pd.PeriodIndex(df["TIME_PERIOD"].astype(str), freq="M"))
    return s.sort_index().rename("EURUSD")

def fetch_eurusd_monthly(timeout=60) -> pd.Series:
    import requests
    r = requests.get(URL, timeout=timeout); r.raise_for_status()
    return parse_ecb_csv(r.text)
