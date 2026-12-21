"""
Sira — mise à jour automatique des prix FOB.
Télécharge le fichier officiel de la Banque mondiale (Pink Sheet, données mensuelles),
lit la dernière valeur disponible de chaque produit et réécrit dans le HTML :
  - le champ `fob`   (prix d'affichage, dans l'unité du produit)
  - le champ `fobT`  (prix normalisé en USD/tonne, utilisé par le calcul)
  - la constante `LAST_UPDATE` (AAAA-MM)

Usage:
    python update_prices.py Sira.html
    python update_prices.py Sira.html --strict   # échoue si un produit est introuvable
ou, dans GitHub Actions, le fichier HTML est passé en argument avec --strict.

Dépendances : pandas, openpyxl, requests
    pip install pandas openpyxl requests
"""
import io
import re
import sys

import pandas as pd
import requests

# ---- URL stable du fichier officiel Banque mondiale (Pink Sheet mensuel) ----
WB_URL = ("https://thedocs.worldbank.org/en/doc/"
          "74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
          "related/CMO-Historical-Data-Monthly.xlsx")

# ---- Correspondance produit Sira -> libellé Banque mondiale ----
# La clé est l'id du produit dans le HTML ; la valeur, un mot-clé recherché
# (insensible à la casse) dans la première colonne du fichier Banque mondiale.
PRODUCT_MAP = {
    "ble":         "Wheat, US HRW",
    "sucre":       "Sugar, world",
    "coton":       "Cotton, A Index",
    "soja":        "Soybeans",
    "poulet":      "Chicken",
    "riz":         "Rice, Thai 5%",
    "huile_soja":  "Soybean oil",
    "cacao":       "Cocoa",
    "huile_palme": "Palm oil",
    "cafe":        "Coffee, Arabica",
    "arachide":    "Groundnuts",
}

# Unité d'affichage attendue par Sira pour chaque produit (sert à dériver `fob`).
DISPLAY_UNIT = {
    "ble": "$/t", "sucre": "$/t", "coton": "$/kg", "soja": "$/t",
    "poulet": "$/kg", "riz": "$/t", "huile_soja": "$/t", "cacao": "$/kg",
    "huile_palme": "$/t", "cafe": "$/kg", "arachide": "$/t",
}

LB_TO_KG = 0.45359237


def to_usd_per_tonne(value, unit):
    """Convertit une valeur Pink Sheet en USD par tonne selon son unité."""
    u = unit.lower().replace(" ", "")
    if u in ("$/mt", "$/t", "$/dmt", "usd/mt", "usd/t"):
        return value
    if u in ("$/kg", "usd/kg"):
        return value * 1000.0
    if u in ("¢/kg", "c/kg", "cents/kg"):
        return value / 100.0 * 1000.0
    if u in ("¢/lb", "c/lb", "cents/lb"):
        return value / 100.0 / LB_TO_KG * 1000.0
    # Unité inconnue : on renvoie la valeur brute, le log signalera l'anomalie.
    print(f"  ! Unité non reconnue '{unit}' : valeur laissée telle quelle")
    return value


def download_workbook():
    print("Téléchargement du fichier Banque mondiale…")
    r = requests.get(WB_URL, timeout=120)
    r.raise_for_status()
    return io.BytesIO(r.content)


def load_prices():
    """Renvoie {id_produit: (valeur_usd_par_tonne, 'AAAA-MM')}."""
    xls = download_workbook()
    df = pd.read_excel(xls, sheet_name="Monthly Prices", header=None)

    # Trouver la ligne d'en-tête : celle qui contient "Commodity" et "Unit".
    header_row = None
    for i in range(min(20, len(df))):
        row = [str(x).strip().lower() for x in df.iloc[i].tolist()]
        if "commodity" in row and "unit" in row:
            header_row = i
            break
    if header_row is None:
        raise RuntimeError("Ligne d'en-tête 'Commodity/Unit' introuvable.")

    # Colonnes de dates = tout ce qui ressemble à 1960M01, 2026M10, etc.
    date_cols = []
    for c in range(2, df.shape[1]):
        v = str(df.iloc[header_row, c]).strip()
        if re.match(r"^\d{4}M\d{2}$", v):
            date_cols.append((c, v))
    if not date_cols:
        raise RuntimeError("Aucune colonne de date (AAAAMxx) trouvée.")

    last_col, last_label = date_cols[-1]
    year, month = last_label.split("M")
    ref_month = f"{year}-{month}"
    print(f"Dernière période de données disponible : {ref_month}")

    result = {}
    for i in range(header_row + 1, len(df)):
        name = str(df.iloc[i, 0]).strip()
        unit = str(df.iloc[i, 1]).strip()
        if not name:
            continue
        for pid, keyword in PRODUCT_MAP.items():
            if pid in result:
                continue
            if keyword.lower() in name.lower():
                raw = df.iloc[i, last_col]
                if pd.isna(raw):
                    print(f"  ! {pid}: valeur absente pour {ref_month}, prix non mis à jour")
                    continue
                usd_t = to_usd_per_tonne(float(raw), unit)
                result[pid] = (round(usd_t, 2), ref_month)

    return result


def rewrite_html(path, prices):
    with open(path, encoding="utf-8") as f:
        content = f.read()

    updated = {}
    new_lines = []
    for line in content.splitlines(keepends=True):
        m = re.search(r'id:"([a-z_]+)"', line)
        if m and m.group(1) in prices:
            pid = m.group(1)
            usd_t, _ = prices[pid]
            # fobT = prix en USD/tonne
            fobT = round(usd_t, 2)
            # fob = prix d'affichage selon l'unité du produit
            if DISPLAY_UNIT[pid] == "$/kg":
                fob = round(fobT / 1000.0, 4)
            else:
                fob = round(fobT, 2)
            if "fob:" in line and "fobT:" in line:
                line = re.sub(r'fob:[\d.]+', f'fob:{fob:g}', line, count=1)
                line = re.sub(r'fobT:[\d.]+', f'fobT:{fobT:g}', line, count=1)
                updated[pid] = (fob, fobT)
        new_lines.append(line)

    # Mettre à jour LAST_UPDATE avec la période la plus récente
    ref_months = [v[1] for v in prices.values()]
    if ref_months:
        newest = max(ref_months)
        content = "".join(new_lines)
        content = re.sub(r'const LAST_UPDATE = "[^"]*";',
                         f'const LAST_UPDATE = "{newest}";', content)
        new_lines = content.splitlines(keepends=True)

    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(new_lines))

    return updated


def main():
    args = [a for a in sys.argv[1:] if a != "--strict"]
    strict = "--strict" in sys.argv
    if len(args) < 1:
        print("Usage : python update_prices.py <fichier.html> [--strict]")
        sys.exit(1)
    html_path = args[0]

    prices = load_prices()
    print(f"{len(prices)} produits reconnus sur {len(PRODUCT_MAP)}.")
    missing = set(PRODUCT_MAP) - set(prices)
    if missing:
        print("  ! Non trouvés dans le fichier source :", ", ".join(sorted(missing)))
        if strict:
            print("Mode strict : échec du script (un produit n'est plus reconnu).")
            sys.exit(2)

    updated = rewrite_html(html_path, prices)
    print(f"Fichier mis à jour : {html_path}")
    for pid, (fob, fobT) in sorted(updated.items()):
        print(f"  - {pid:12s} fob={fob:<10g} fobT={fobT:g}")


if __name__ == "__main__":
    main()
