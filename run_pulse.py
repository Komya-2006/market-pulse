#!/usr/bin/env python3
"""
Point d'entrée opérationnel Market Pulse.

Usage :
  python run_pulse.py                  # calcule avec données locales (ou met à jour si besoin)
  python run_pulse.py --update         # force la mise à jour des données en ligne
  python run_pulse.py --horizon 3
  python run_pulse.py --offline        # n'utilise que les fichiers locaux
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

# Assure que le package est importable
sys.path.insert(0, str(Path(__file__).resolve().parent))

from market_pulse.pipeline import update_all, run_pulse, load_score_history
from market_pulse.report import report_to_markdown


def main():
    parser = argparse.ArgumentParser(description="Market Pulse – pipeline opérationnel")
    parser.add_argument("--update", action="store_true", help="Force la mise à jour des données en ligne")
    parser.add_argument("--offline", action="store_true", help="N'utilise que les données locales")
    parser.add_argument("--horizon", type=int, default=3, help="Horizon de prévision en mois (défaut: 3)")
    parser.add_argument("--product", default="riz", help="riz, cacao, cafe, coton, sucre_ic45, petrole, or")
    parser.add_argument("--mode", choices=["import", "export"], default=None, help="Point de vue : import ou export")
    parser.add_argument("--port", default="cotonou", help="Port pour le fret (défaut: cotonou)")
    parser.add_argument("--strict", action="store_true", help="Avec --update : code de sortie 1 si une source de prix échoue")
    parser.add_argument("--json", action="store_true", help="Affiche le résultat JSON complet")
    args = parser.parse_args()

    if args.update:
        print("→ Mise à jour des données…")
        status = update_all(product=args.product, try_online=True)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        print()
        if args.strict and not status["sources"].get("pink_sheet", {}).get("ok"):
            sys.exit("ÉCHEC : Pink Sheet non téléchargé (URL à mettre à jour via WORLD_BANK_PINK_SHEET_URL ?)")

    print("→ Calcul Market Pulse…")
    result = run_pulse(
        product=args.product,
        horizon=args.horizon,
        use_online_if_needed=not args.offline,
        mode=args.mode,
        port=args.port,
    )

    if result.get("status") == "insufficient_data":
        print(result["message"])
        return
    report = result["report"]
    print(report_to_markdown(report))
    print()
    print(f"Source données : {result.get('data_source')}")
    d = result["decision"]
    print(f"Décision ({result['mode']}) : {d['action']} — {d['message']}")
    print(f"Prix utilisé   : {result.get('last_price')} ({report.get('unit', '')})")
    print(f"Rapport JSON   : data/latest_report.json")
    print(f"Rapport MD     : data/latest_report.md")
    print(f"Snapshots      : data/snapshots.jsonl")

    hist = load_score_history()
    if len(hist) > 0:
        print(f"Historique     : {len(hist)} point(s) dans data/score_history.csv")

    if args.json:
        print("\n--- JSON ---")
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
