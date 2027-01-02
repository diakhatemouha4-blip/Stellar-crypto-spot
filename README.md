# Stellar Crypto Spot V1 — PAPER

Stellar Crypto Spot est un prototype de scanner et de simulation pour Binance Spot.

## Sécurité
- `MODE=PAPER`
- `LIVE_TRADING_ENABLED=false`
- Aucune clé API privée requise.
- Aucun ordre réel n'est envoyé.
- Aucune fonctionnalité Futures, Margin, levier, short ou retrait.
- La whitelist `APPROVED_SYMBOLS` est vide par défaut. Aucun actif n'est approuvé automatiquement.

## Ce que fait cette V1
1. Récupère les paires Spot cotées en USDT via les données publiques Binance.
2. Classe l'univers selon le volume coté sur 24 h.
3. Analyse en profondeur les 20 paires les plus liquides (réglable).
4. Calcule EMA 9/21/50, RSI 14, ATR 14 et moyenne de volume.
5. Évalue les signaux selon un score et recherche les configurations de tendance, pullback ou cassure.
6. Simule au maximum une position à la fois, uniquement sur les symboles de la whitelist.
7. Estime les frais et le slippage; utilise un stop et un trailing ATR.

## Limites connues
- V1: analyse détaillée des 20 paires les plus liquides, pas des centaines de paires une par une. Le scanner classe d'abord l'univers complet via le ticker 24 h.
- Whitelist vide: aucune transaction papier n'est ouverte. Les candidats sont seulement affichés.
- Le score 80, les indicateurs et les multiplicateurs ATR sont des paramètres initiaux à tester, pas une preuve de rentabilité.
- Le moteur PAPER est un prototype: pas de carnet d'ordres, de remplissages partiels, ni de simulation tick par tick.
- L'état PAPER (solde, position, historique, compteurs de risque) est sauvegardé dans `paper_state.db` sur le volume Railway. Sans volume, le programme refuse de démarrer sur Railway.
- Au redémarrage, la position reprend avec son dernier stop sauvegardé, comparé au prix actuel. Les mouvements de prix pendant l'arrêt ne sont pas rejoués.
- Le seuil de 5.50 USDT est un garde-fou de simulation, pas une validation universelle des filtres de chaque paire.
- Les frais configurés sont une hypothèse de simulation (0,10 % par côté par défaut), pas le tarif réel du compte.

## Déploiement Railway
1. Créer un dépôt GitHub privé.
2. Ajouter tous les fichiers de cette archive à la racine du dépôt.
3. Dans Railway, ouvrir le projet et sélectionner Deploy from GitHub Repo.
4. Sélectionner le dépôt `stellar-crypto-spot`.
5. Railway détecte `requirements.txt` et le `Procfile`; le service démarre en worker.
6. Vérifier les logs: `MODE=PAPER` et `LIVE_TRADING_ENABLED=false`.

## Variables Railway
Les valeurs par défaut sont dans `config.py`. Tu peux ajouter les variables listées dans `.env.example` depuis l'onglet Variables Railway.
Ne renseigne pas de clé API Binance dans cette V1.

## Étape suivante
Tester la stabilité, les limites API, les signaux, les frais, le drawdown et les redémarrages; ensuite seulement améliorer la persistance et le backtest historique.
