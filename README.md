# Market Pulse — veille des coûts rendus (7 pays, 13 produits)

Outil de veille des prix de matières premières pour des négociants en Afrique de l'Ouest
(Bénin, Togo, Sénégal, Côte d'Ivoire, Cameroun, Ghana, Nigéria).
**C'est une veille, pas une prédiction** : coût rendu estimé, ce qui a changé, ce qui est à surveiller.

## Produits (13)
- **Import** : riz Thaï 5%, blé US HRW, sucre brut n°11, huile de palme, huile de soja, poulet congelé (+ pétrole et urée/DAP configurés, données en attente de source vérifiée).
- **Export** : cacao, café Arabica, coton, arachide, soja (+ or : en attente).
- Pétrole et or (MASKED_DECISIONS) : veille seule, aucune décision produite.

## Sources (réelles uniquement)
- Pink Sheet Banque mondiale (riz, cacao, café, coton, urée, DAP) — vérifiés.
- FRED/FMI sans clé : blé, sucre, huiles, poulet, arachide, soja (fredgraph.csv).
- Change : EUR/USD BCE (Frankfurter) → FCFA (parité XOF/XAF 655,957). Ghana/Nigéria : USD/t seulement (pas de source gratuite vérifiée).
- Acheteurs : UN Comtrade (API publique).

## Coût rendu
FOB + fret (1800–4900 USD/FEU, 26 t, fourchette régionale commune) + TEC CEDEAO 10% (à confirmer),
±5% sur le change pour la fourchette FCFA. Config : `config.LANDED_COST` et `config.COUNTRIES`.

## Usage
```bash
pip install numpy pandas requests openpyxl
python run_pulse.py --offline --product riz --mode import
python -m unittest discover -s tests -v
```

## Automatisation
- `.github/workflows/tests.yml` : tests à chaque push.
- `.github/workflows/update.yml` : mise à jour des données + Pages (à activer).
