"""UN Comtrade - API publique 'preview' (sans cle, 500 lignes max). Riz = SH 1006."""
import os

BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
REPORTERS = {"benin": 204, "cote_divoire": 384, "ghana": 288, "nigeria": 566, "togo": 768, "senegal": 686, "cameroun": 120}
HS = {"riz": "1006", "cacao": "1801", "cafe": "0901", "coton": "5201", "cuivre": "7403", "petrole": "2709"}

def parse_comtrade(payload: dict) -> list:
    out = []
    for d in payload.get("data", []):
        if d.get("primaryValue") and d.get("netWgt"):
            out.append({"year": int(d["period"]), "value": float(d["primaryValue"]), "weight": float(d["netWgt"])})
    return sorted(out, key=lambda x: x["year"])

def fetch_trade(product="riz", country="benin", flow="M", years=range(2018, 2026), timeout=60):
    import requests
    params = {"reporterCode": REPORTERS[country], "cmdCode": HS[product], "flowCode": flow,
              "period": ",".join(str(y) for y in years), "partnerCode": 0}
    headers = {}
    if os.environ.get("COMTRADE_API_KEY"): headers["Ocp-Apim-Subscription-Key"] = os.environ["COMTRADE_API_KEY"]
    r = requests.get(BASE, params=params, headers=headers, timeout=timeout); r.raise_for_status()
    return parse_comtrade(r.json())


# Classement des importateurs mondiaux (partenaire "World").
# NB : l'API publique tronque les grosses réponses ; recharger via le pipeline si besoin.
def fetch_importers_ranking(product="cacao", year=2024, top=15, timeout=60):
    import requests
    import datetime as _dt
    params = {"cmdCode": HS[product], "flowCode": "M", "period": str(year), "partnerCode": 0,
              "partner2Code": 0, "frequency": "A"}
    headers = {}
    if os.environ.get("COMTRADE_API_KEY"):
        headers["Ocp-Apim-Subscription-Key"] = os.environ["COMTRADE_API_KEY"]
    r = requests.get(BASE, params=params, headers=headers, timeout=timeout)
    r.raise_for_status()
    rows = []
    for d in r.json().get("data", []):
        if d.get("reporterDesc") and d.get("primaryValue"):
            rows.append({"country": d["reporterDesc"], "value_usd": float(d["primaryValue"])})
    rows.sort(key=lambda x: -x["value_usd"])
    return {"product": product, "year": year, "source": "UN Comtrade (API publique)",
            "fetched": _dt.date.today().isoformat(), "ranking": rows[:top]}
