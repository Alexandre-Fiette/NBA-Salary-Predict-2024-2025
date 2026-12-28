# 🏀 NBA Moneyball : quels joueurs sont payés à leur juste prix ?

Cette application compare le salaire 2024-25 de 489 joueurs NBA à celui que leurs statistiques laissent attendre, et explique chaque estimation.

**[Ouvrir l'application](https://nba-salary-predict-2024-2025-dc3ehknomqkajgstbf3dyz.streamlit.app/)** (si elle est en veille, un clic suffit pour la réveiller)

![Salaire réel et salaire estimé](docs/marche.png)

## Ce que montre l'application

- **Marché** : les joueurs les plus sous-payés et surpayés selon le modèle, avec des filtres par équipe, poste, âge et salaire.
- **Fiche joueur** : la contribution de chaque statistique à l'estimation, et le profil du joueur face aux autres joueurs de son poste.
- **Oracle 2025-26** : l'estimation comparée au salaire réel de 2025-26.

![Explication de l'estimation d'un joueur](docs/explication.png)

## Résultats

| Mesure, sur des joueurs non vus à l'entraînement | Valeur |
| --- | --- |
| Erreur moyenne du modèle | 4,6 M$ |
| Erreur en prédisant le salaire moyen pour tous | 9,4 M$ |
| R² | 0,70 |

Les points par match sont, de loin, la variable qui pèse le plus dans les estimations.

## Méthode

1. **Préparation.** Les statistiques et les salaires sont fusionnés, avec une ligne par joueur. Les noms sont rapprochés sans tenir compte des accents ni des suffixes.
2. **Modèle.** Une Random Forest estime le salaire à partir de 9 variables : âge, matchs joués, points, rebonds, passes, interceptions, contres et adresse aux tirs (totale et à 3 points).
3. **Évaluation.** Chaque joueur est estimé par des modèles qui ne l'ont pas vu à l'entraînement (validation croisée à 5 blocs, répétée 5 fois).
4. **Explication.** Les valeurs SHAP viennent de ces mêmes modèles : la moyenne de départ et les contributions s'additionnent pour donner l'estimation affichée.

## Limites

- Le modèle ignore le type de contrat (rookie, maximum), les blessures et la défense hors interceptions et contres. Un joueur « sous-payé » peut simplement être un jeune encore sous contrat rookie.
- Beaucoup de salaires 2025-26 viennent de contrats signés avant la saison 2024-25. L'onglet Oracle est donc une comparaison, pas une vraie prévision.
- Un écart inférieur à 4,6 M$ reste dans la marge d'erreur moyenne du modèle : l'application ne qualifie alors pas le joueur de sous-payé ni de surpayé.

## Lancer le projet

Testé avec Python 3.13.

```bash
pip install -r requirements.txt
streamlit run app_nba.py
```

Pour recalculer les données et le modèle, puis lancer les tests :

```bash
pip install -r requirements-dev.txt
python data_prep_final.py
python ml_logic.py
pytest
```

## Fichiers

| Fichier | Rôle |
| --- | --- |
| `data_prep_final.py` | Nettoie et fusionne les données dans `nba_final.csv` |
| `ml_logic.py` | Évalue le modèle, puis écrit les prédictions, les explications et les scores |
| `app_nba.py` | Application Streamlit : les trois onglets |
| `ui.py` | Styles, blocs HTML et graphiques |
| `tests/` | Tests des données et de l'interface |

Données : Basketball Reference et NBA Stats. Police : Barlow (licence OFL). Projet réalisé par Alexandre Fiette.
