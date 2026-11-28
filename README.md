# Market Pulse — veille des coûts rendus (Afrique de l'Ouest)

Outil de veille des prix de matières premières pour un négociant basé au Bénin.
**C'est une veille, pas une prédiction** : il indique le coût rendu estimé à Cotonou,
ce qui a changé ce mois-ci et ce qui est à surveiller. Il ne dit pas « le prix va monter de X % ».

## Données (réelles uniquement)
- Prix FOB : World Bank Pink Sheet (riz Thaï 5%, cacao, café, coton) — vérifiés.
- Fallback cacao/café/coton : FRED (St. Louis Fed), sans clé.
- Change : EUR/USD BCE (Frankfurter) → USD/XOF.
- Pétrole et or : sources US (Alpha Vantage) exclues (données incohérentes). En attente d'une source vérifiée : le moteur répond `insufficient_data`, aucun chiffre inventé.
- Classement acheteurs : UN Comtrade (API publique, chiffres réels).

## Coût rendu (import riz)
FOB + fret océan (1800–4900 USD/FEU, 26 t) + TEC CEDEAO 10% (à confirmer) = **614–745 USD/t**
selon fourchette, ±5% sur le change pour la fourchette FCFA. Hypothèses dans `market_pulse/config.py` (`LANDED_COST`).

## Usage
```bash
pip install numpy pandas requests openpyxl
python run_pulse.py --offline --product riz --mode import
python -m unittest discover -s tests -v
```

## Décisions
Les actions (sécuriser / attendre / surveiller...) sont exploratoires, non calibrées.
Pour pétrole et or (`MASKED_DECISIONS`) : veille seule, aucune décision n'est produite.
Fiabilité de chaque signal dans `market_pulse/config.py` (`SIGNAL_RELIABILITY`), issue du backtest.

## Automatisation
- `.github/workflows/tests.yml` : tests à chaque push.
- `.github/workflows/update.yml` : mise à jour hebdomadaire des données + GitHub Pages (à activer).
