# 🏀 NBA Moneyball : quels joueurs sont payés à leur juste prix ?

[![Tests](https://github.com/Alexandre-Fiette/NBA-Salary-Predict-2024-2025/actions/workflows/tests.yml/badge.svg)](https://github.com/Alexandre-Fiette/NBA-Salary-Predict-2024-2025/actions/workflows/tests.yml)

Cette application compare le salaire 2024-25 de 489 joueurs NBA à celui que leurs statistiques laissent attendre, et explique chaque estimation.

**[Ouvrir l'application](https://nba-salary-predict-2024-2025-dc3ehknomqkajgstbf3dyz.streamlit.app/)** (si elle est en veille, un clic suffit pour la réveiller)

![Salaire réel et salaire estimé](docs/marche.png)

## Ce que montre l'application

- **Marché** : les joueurs les plus sous-payés et surpayés selon le modèle, avec des filtres par équipe, poste, âge et salaire. Les contrats rookie sont présentés à part.
- **Fiche joueur** : la contribution de chaque statistique à l'estimation, et le profil du joueur face aux autres joueurs de son poste.
- **Oracle 2025-26** : l'estimation comparée au premier salaire négocié des joueurs qui sortent de leur contrat rookie.

![Explication de l'estimation d'un joueur](docs/explication.png)

## Résultats

| Mesure sur 379 contrats négociés, joueurs non vus à l'entraînement | Valeur |
| --- | --- |
| Erreur moyenne du modèle | 5,0 M$ |
| Erreur en prédisant le salaire moyen pour tous | 10,9 M$ |
| R² | 0,73 |

**Test sur la saison suivante.** 23 joueurs draftés en 2021 sont passés de leur contrat rookie à un nouveau salaire en 2025-26. L'estimation s'en écarte de 6,5 M$ en moyenne, contre 14,6 M$ en reprenant leur salaire 2024-25. L'échantillon est petit, mais le modèle n'avait vu aucun salaire de rookie.

Les points par match sont, de loin, la variable qui pèse le plus dans les estimations.

## Méthode

1. **Préparation.** Les statistiques et les salaires sont fusionnés, avec une ligne par joueur. Les noms sont rapprochés sans tenir compte des accents ni des suffixes.
2. **Contrats.** 110 joueurs sont sous contrat rookie : leur salaire dépend de leur rang de draft, pas de leurs statistiques. Le modèle apprend donc seulement sur les contrats négociés, puis estime ce que vaudraient les rookies sur ce marché.
3. **Modèle.** Une Random Forest estime le salaire à partir de 9 variables : âge, matchs joués, points, rebonds, passes, interceptions, contres et adresse aux tirs (totale et à 3 points).
4. **Évaluation.** Chaque joueur est estimé par des modèles qui ne l'ont pas vu à l'entraînement (validation croisée à 5 blocs, répétée 5 fois).
5. **Explication.** Les valeurs SHAP viennent de ces mêmes modèles : la moyenne de départ et les contributions s'additionnent pour donner l'estimation affichée.

## Limites

- Le modèle ignore les blessures et la défense hors interceptions et contres.
- Le contrat maximum n'est pas une variable du modèle : il se déduit du salaire, donc il lui donnerait la réponse.
- Un écart inférieur à 5,0 M$ reste dans la marge d'erreur moyenne du modèle : l'application ne qualifie alors pas le joueur de sous-payé ni de surpayé.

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
| `rookie_contracts.csv` | Choix du premier tour 2021 à 2024 et leur salaire 2024-25 selon le barème |
| `tests/` | Tests des données et de l'interface |

Données : Basketball Reference et NBA Stats. Contrats rookie : Hoops Rumors ([2021](https://hoopsrumors.com/2021/08/rookie-scale-salaries-for-2021-nba-first-round-picks.html), [2022](https://www.hoopsrumors.com/2022/07/rookie-scale-salaries-for-2022-nba-first-round-picks.html), [2023](https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html), [2024](https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html), [options 2024-25](https://www.hoopsrumors.com/2023/11/recap-of-2024-25-rookie-scale-option-decisions.html)). Police : Barlow (licence OFL). Projet réalisé par Alexandre Fiette.
