"""
Pipeline opérationnel Market Pulse.

- Mise à jour des données (Pink Sheet, EUR/USD, optionnel Comtrade)
- Calcul du score + rapport
- Archivage snapshot
- Génération du rapport Markdown / JSON
"""
from __future__ import annotations
import json
import datetime as dt
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from .config import DEFAULT_MARKET, MarketConfig
from .engine import MarketPulseEngine
from .report import build_report, report_to_markdown
from .snapshots import save_snapshot
from .fx.exchange_rate import usd_xof_from_eurusd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SNAPSHOTS_PATH = DATA_DIR / "snapshots.jsonl"
LATEST_JSON = DATA_DIR / "latest_report.json"
LATEST_MD = DATA_DIR / "latest_report.md"
HISTORY_CSV = DATA_DIR / "score_history.csv"


def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def fetch_and_store_prices(product: str = "riz") -> pd.Series:
    """Télécharge Pink Sheet (prix de référence export) et sauvegarde en CSV."""
    from .sources.world_bank import fetch_pink_sheet
    ensure_data_dir()
    from .products import get_product
    col = get_product(product)["pink"]
    if col is None:
        raise ValueError(f"{product} : pas de source automatique, utiliser data/{product}_manual_monthly.csv")
    s = fetch_pink_sheet(product, column=col)
    out = DATA_DIR / f"{product}_pinksheet_monthly.csv"
    df = pd.DataFrame({"month": s.index.astype(str), "price_usd_mt": s.values})
    df.to_csv(out, index=False)
    return s


def fetch_and_store_fx() -> pd.Series:
    """Télécharge EUR/USD mensuel BCE et sauvegarde."""
    from .sources.ecb_fx import fetch_eurusd_monthly
    ensure_data_dir()
    fx = fetch_eurusd_monthly()
    out = DATA_DIR / "eurusd_monthly.csv"
    df = pd.DataFrame({"month": fx.index.astype(str), "eurusd": fx.values})
    df.to_csv(out, index=False)
    return fx


def price_file(product: str):
    """Ordre de priorité : saisie manuelle > Alpha Vantage > Pink Sheet."""
    for suffix in ("manual", "alphavantage", "fred", "pinksheet"):
        p = DATA_DIR / f"{product}_{suffix}_monthly.csv"
        if p.exists() and len(pd.read_csv(p)) > 0:
            return p
    return None


def source_label(product: str) -> str:
    p = price_file(product)
    return {"manual": "Saisie manuelle", "alphavantage": "Alpha Vantage", "fred": "FRED (St. Louis Fed)", "pinksheet": "World Bank Pink Sheet"}.get(
        p.stem.split("_")[1] if p else "", "n/a")


def load_local_prices(product: str = "riz") -> Optional[pd.Series]:
    path = price_file(product)
    if path is None:
        return None
    df = pd.read_csv(path)
    col = "price_usd_mt" if "price_usd_mt" in df.columns else "price"
    s = pd.Series(df[col].values, index=pd.PeriodIndex(df["month"], freq="M"))
    return s.dropna().sort_index()


def load_local_fx() -> Optional[pd.Series]:
    path = DATA_DIR / "eurusd_monthly.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    if "month" in df.columns:
        idx = pd.PeriodIndex(df["month"].astype(str), freq="M")
    else:
        idx = pd.PeriodIndex(df.iloc[:, 0].astype(str), freq="M")
    col = "eurusd" if "eurusd" in df.columns else df.columns[-1]
    s = pd.Series(df[col].values, index=idx)
    return s.dropna().sort_index()


def load_cbot_fallback() -> np.ndarray:
    """Ancien fichier CBOT (USD/cwt) en secours."""
    from .demo import real_rice
    return real_rice()


def update_all(product: str = "riz", try_online: bool = True) -> dict[str, Any]:
    """
    Met à jour les données locales.
    Retourne un résumé de ce qui a été fait.
    """
    ensure_data_dir()
    status = {"product": product, "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "sources": {}}

    if try_online:
        try:
            from .products import get_product as _gp
            from .sources.alphavantage import fetch_and_store, have_key
            if _gp(product).get("av") and have_key():
                s = fetch_and_store(product, DATA_DIR)
            else:
                s = fetch_and_store_prices(product)
            status["sources"]["pink_sheet"] = {"ok": True, "n": len(s), "last": float(s.iloc[-1]), "last_month": str(s.index[-1])}
        except Exception as e:
            status["sources"]["pink_sheet"] = {"ok": False, "error": str(e)}

        try:
            fx = fetch_and_store_fx()
            status["sources"]["ecb_fx"] = {"ok": True, "n": len(fx), "last": float(fx.iloc[-1]), "last_month": str(fx.index[-1])}
        except Exception as e:
            status["sources"]["ecb_fx"] = {"ok": False, "error": str(e)}

        try:
            from .sources.comtrade import fetch_trade
            trade = fetch_trade(product, "benin")
            path = DATA_DIR / f"{product}_comtrade_benin.json"
            path.write_text(json.dumps(trade, ensure_ascii=False, indent=2), encoding="utf-8")
            status["sources"]["comtrade"] = {"ok": True, "n": len(trade)}
        except Exception as e:
            status["sources"]["comtrade"] = {"ok": False, "error": str(e)}
    else:
        status["note"] = "Mode hors-ligne : aucune requête réseau"

    return status


def run_pulse(
    product: str = "riz",
    horizon: int = 3,
    market: MarketConfig | None = None,
    use_online_if_needed: bool = True,
    mode: str | None = None,
    port: str = "cotonou",
) -> dict[str, Any]:
    """
    Pipeline complet :
    1. Charge (ou met à jour) les données
    2. Aligne prix + FX
    3. Calcule score + rapport
    4. Archive snapshot + historique
    5. Écrit latest_report.json / .md
    """
    from .products import get_product, MIN_OBS
    ensure_data_dir()
    prod = get_product(product)
    mode = mode or prod["default_mode"]
    market = market or DEFAULT_MARKET
    if market is DEFAULT_MARKET and product != "riz":
        market = MarketConfig(name=f"{product}_benin", display_name=f"{prod['label']} – Bénin")

    prices_s = load_local_prices(product)
    fx_s = load_local_fx()

    if use_online_if_needed and (prices_s is None or fx_s is None or len(prices_s) < 36):
        update_all(product, try_online=True)
        prices_s = load_local_prices(product)
        fx_s = load_local_fx()

    if product != "riz" and (prices_s is None or len(prices_s) < MIN_OBS):
        return {"status": "insufficient_data", "product": product, "mode": mode,
                "message": (f"{prod['label']} : moins de {MIN_OBS} observations mensuelles disponibles. "
                            f"Lancer `python run_pulse.py --update --product {product}` ou renseigner "
                            f"data/{product}_manual_monthly.csv (colonnes month,price)."),
                "n_obs": 0 if prices_s is None else len(prices_s)}

    # Fallback CBOT si Pink Sheet indisponible (riz uniquement)
    used_source = "pink_sheet"
    if prices_s is None or len(prices_s) < 24:
        prices = load_cbot_fallback()
        eurusd = None
        used_source = "cbot_fallback"
        trade = None
    else:
        if fx_s is not None:
            common = prices_s.index.intersection(fx_s.index)
            prices_s = prices_s.loc[common]
            fx_s = fx_s.loc[common]
            eurusd = fx_s.values
        else:
            eurusd = None
        prices = prices_s.values.astype(float)

        trade = None
        trade_path = DATA_DIR / f"{product}_comtrade_benin.json"
        if trade_path.exists():
            try:
                trade = json.loads(trade_path.read_text(encoding="utf-8"))
            except Exception:
                trade = None

    from .sources.freight import get_freight_context
    freight = get_freight_context(port)
    # Le fret n'entre dans le score que si une vraie série (>= 2 obs) existe
    f_sig = freight["signal"] if freight["has_time_series"] else None

    engine = MarketPulseEngine(market=market)
    result = engine.run(prices, eurusd=eurusd, trade=trade, horizon=horizon,
                        with_report=False, mode=mode, freight_signal=f_sig, product=product)
    result["freight"] = freight
    result["data_source"] = used_source
    result["n_obs"] = len(prices)
    result["last_price"] = float(prices[-1])
    if eurusd is not None:
        result["last_eurusd"] = float(eurusd[-1])

    result["unit_local"] = prod["unit"].split("(")[0].replace("USD", "FCFA").strip() if used_source == "pink_sheet" else "FCFA / quintal"
    report = build_report(
        result,
        market_name=market.display_name,
        horizon=horizon,
        current_price=float(prices[-1]),
    )
    report["data_source"] = used_source
    report["unit"] = prod["unit"] if used_source == "pink_sheet" else "USD / quintal (CBOT)"
    report["product"] = product
    result["report"] = report

    # Snapshot
    snap = {
        "market_state": report["state"],
        "pulse_score": report["score"],
        "probabilities": report["probabilities"],
        "forecast": report["forecast"],
        "tension_label": report["tension_label"],
        "data_source": used_source,
        "last_price": result["last_price"],
    }
    save_snapshot(snap, str(SNAPSHOTS_PATH))

    # Historique des scores (append)
    hist_row = {
        "date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "score": report["score"],
        "state": report["state"],
        "p_up": report["p_up"],
        "last_price": result["last_price"],
        "source": used_source,
    }
    hist_df = pd.DataFrame([hist_row])
    if HISTORY_CSV.exists():
        old = pd.read_csv(HISTORY_CSV)
        hist_df = pd.concat([old, hist_df], ignore_index=True)
    hist_df.to_csv(HISTORY_CSV, index=False)

    # Fichiers latest
    LATEST_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    LATEST_MD.write_text(report_to_markdown(report), encoding="utf-8")

    return result


def load_score_history() -> pd.DataFrame:
    if not HISTORY_CSV.exists():
        return pd.DataFrame()
    return pd.read_csv(HISTORY_CSV)


def fetch_and_store_fred(product: str) -> "pd.Series":
    """Télécharge la série FRED (fallback sans clé Alpha Vantage) et sauvegarde."""
    from .sources.fred import fetch_and_store as fred_fetch
    ensure_data_dir()
    return fred_fetch(product, DATA_DIR)


def attach_landed_cost(report: dict, product: str, country: str = "benin") -> dict:
    """Ajoute le coût rendu estimé (par défaut Cotonou ; 7 pays disponibles)."""
    from .landed_cost import compute_landed_cost
    landed = compute_landed_cost(product,
                                 fob_usd_t=report.get("last_price_usd_mt"),
                                 country=country,
                                 usd_xof=report.get("usd_xof"))
    if landed:
        report["landed"] = landed
    return report


def fetch_importers_ranking(product: str, year: int = 2024) -> dict:
    """Classement des importateurs mondiaux (UN Comtrade). Sauvegardé en JSON."""
    from .sources.comtrade import fetch_importers_ranking as _fetch
    ensure_data_dir()
    ranking = _fetch(product, year=year)
    out = DATA_DIR / f"{product}_comtrade_importers.json"
    out.write_text(json.dumps(ranking, ensure_ascii=False, indent=1), encoding="utf-8")
    return ranking
