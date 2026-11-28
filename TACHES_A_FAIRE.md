# Market Pulse : tâches restantes (à confier à Vibe)

Lire d'abord `MARKET_PULSE_HANDOFF.md` (contexte) et `market_pulse_code.md` (code).

## Règles pour toutes les tâches
- Ne jamais inventer de données ni de chiffres. Si une donnée manque, le moteur répond `insufficient_data`.
- Garder les libellés honnêtes : « exploratoire, non calibré ». Tout texte utilisateur reste en français.
- Les 19 tests doivent continuer à passer (`python -m unittest tests.test_engine`). Ajouter des tests pour chaque tâche.
- Toute modification du score ou des règles doit être validée avec `python -m market_pulse.validation`
  (régénère `data/validation_report.json`). Ne pas garder un changement qui dégrade la validation.
- Éviter de régler les paramètres sur toutes les données puis de les tester sur les mêmes : calibrer sur la 1re moitié de l'historique, tester sur la 2e.

## Priorité 0 : tester le réseau (jamais exécuté)
1. `sources/alphavantage.py` : tester avec une vraie clé (`ALPHAVANTAGE_API_KEY`, limite 25 requêtes/jour). Vérifier les noms de fonctions
   (`BRENT`, `GOLD_SILVER_HISTORY` avec `symbol=GOLD`) et le format CSV renvoyé (colonnes `timestamp,value` pour Brent, `date,price` pour l'or).
2. `sources/world_bank.py` : l'URL par défaut du Pink Sheet change à chaque version de la Banque mondiale. Trouver l'URL actuelle,
   la mettre par défaut, vérifier les noms de colonnes (`Rice, Thai 5%`, `Cocoa`, `Coffee, Arabica`, `Cotton, A Index`).
3. `sources/ecb_fx.py` et `sources/comtrade.py` : mêmes vérifications.
4. `.github/workflows/update.yml` : premier lancement réel, corriger les erreurs. Rappel : GitHub Pages est public (dépôt public sur compte gratuit).
Critère : `python run_pulse.py --update --strict --product <p>` réussit pour riz, cacao, cafe, coton, petrole, or.

## 1. Devises (USD/XOF)
- État actuel : `fx/exchange_rate.py` déduit USD/XOF de l'EUR/USD avec la parité fixe 655,957 (valable tant que la parité tient).
  Le signal (`fx_signal`, momentum 3 mois) a le MÊME sens en import et en export : seul le texte change (`report.py`).
- À faire :
  a. Mode export : définir explicitement l'effet du change sur les recettes en FCFA d'un exportateur (dollar fort = recettes plus élevées),
     et l'effet sur le coût d'un importateur (dollar fort = coût plus élevé). Adapter pondération et libellés par mode. Mesurer l'impact avec `validation.py`.
  b. La prévision en FCFA (`local_forecast_xof_at_current_fx` dans `engine.py`) suppose un taux constant. Ajouter une sensibilité
     (par exemple ±5 % sur EUR/USD) plutôt qu'une prévision de change, et l'afficher dans le rapport et le dashboard.
  c. Option : comparer avec une source USD/XOF directe (Alpha Vantage FX_MONTHLY) pour vérifier la cohérence avec la parité.

## 2. Calibrage des probabilités
- Le Brier du modèle (0,252) est quasi identique au naïf (0,256) : tester si l'écart est significatif
  (test apparié par bootstrap par blocs sur les différences de Brier, dans `calibration.py` ou `validation.py`).
- Si non significatif, l'afficher clairement dans le rapport : « les probabilités ne battent pas la référence naïve ».

## 3. Double comptage du momentum
- Le momentum pèse dans le score composite ET dans l'état de marché (`probabilistic.py`). Auditer et proposer une version
  où il n'est compté qu'une fois. Valider avec `validation.py` (par produit, par moitié d'historique) avant adoption.

## 4. Calibrage des seuils de décision (75 / 60 / 40)
- Ce sont des hypothèses. Faire un backtest de coût : « sécuriser quand score >= X » contre « acheter à t+3 mois »,
  en mesurant le coût évité par rapport à toujours acheter maintenant et à toujours attendre.
- Grille de seuils calibrée sur la 1re moitié, testée sur la 2e. Stocker les seuils retenus dans `config.py`.

## 5. Données plus proches de la réalité du négociant
- Remplacer le prix international par des prix CFR/FOB Cotonou : prévoir des fichiers saisis à la main
  (`data/<produit>_manual_monthly.csv`, colonnes `month,price`, déjà prioritaires dans le chargement), un import du fret
  (`data/freight_proxy.csv`, minimum 2 observations pour entrer dans le score), et des chocs de politique (interdiction d'export,
  fermeture de frontière) sous forme d'événements datés à afficher en avertissement. Ne pas inventer de valeurs.

## 6. Pétrole et or
- Le signal (momentum) ne marche pas : pétrole inversé (≈ -6 points à 3 mois), or nul. Tester d'autres signaux
  (retour à la moyenne, écart à la moyenne mobile longue, niveau relatif) avec `validation.py`.
  Si rien ne fonctionne, afficher « signal non pertinent pour ce produit » et masquer la décision au lieu de la montrer.

## 7. Classement chiffré des pays acheteurs (export)
- `buyers.py` est une liste qualitative. Remplacer par un classement issu de Comtrade (importations par pays partenaire,
  produit au code HS de `products.py`), avec date et source affichées. Garder le texte d'avertissement.

## 8. Dashboard (design professionnel)
- Version actuelle : un fichier HTML léger généré par `build_dashboard.py` à partir de `web/template.html`.
- À ajouter : historique des scores par produit, comparaison entre produits, export PDF propre, audit d'accessibilité
  (WCAG AA : contrastes, clavier, lecteur d'écran) avec un vrai navigateur (Lighthouse ou axe), tests mobile et impression.
  Afficher la fiabilité du signal de façon très visible. Ne pas inventer de données.

## 9. Sucre IC45 (désactivé)
- `products.py` : `sucre_ic45` a `enabled: False` car seul le sucre brut est disponible gratuitement. Si des cotations IC45 réelles
  sont obtenues (devis fournisseur, Platts/Argus, ICE White Sugar n°5), les placer dans `data/sucre_ic45_manual_monthly.csv`
  (`month,price`, au moins 24 mois), mettre `enabled: True`, relancer validation et dashboard.

## Poids des signaux
- Un premier message proposait des poids incluant « météo » (n'existe pas dans le moteur). Ne pas les reprendre : conserver les poids du projet
  dans `config.py`, et documenter pourquoi.
