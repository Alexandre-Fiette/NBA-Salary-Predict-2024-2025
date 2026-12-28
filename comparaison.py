"""Compare des modèles sur les saisons passées, dans les conditions de l'application.

Chaque saison est estimée par un modèle qui n'a appris que sur les saisons d'avant et sur d'autres joueurs.
L'erreur est donnée en part du plafond salarial, comparable d'une saison à l'autre, et en dollars.
Trois répartitions des joueurs sont essayées : un écart plus petit que leur variation ne prouve rien.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import ml_logic
from saisons import DATA, DEFENSE, FEATURES, make_model, negotiated, walk_forward

SPLITS = (42, 1, 2)
ONE_SEASON = ['Age', 'G_82', 'PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']  # variables de la première version
WITHOUT_DEFENSE = [f for f in FEATURES if f not in DEFENSE]


def ridge():
    return make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 4, 12)))


def extra_trees():
    return ExtraTreesRegressor(n_estimators=200, min_samples_leaf=2, max_features=.5, random_state=42)


def squared_error():
    return make_model().set_params(loss_function='RMSE')


MODELS = {
    'Random Forest, une saison (ancien modèle)': (ml_logic.make_model, ONE_SEASON),
    'CatBoost, une saison': (make_model, ONE_SEASON),
    'Régression linéaire (ridge), trois saisons': (ridge, FEATURES),
    'Random Forest, trois saisons': (ml_logic.make_model, FEATURES),
    'Extra Trees, trois saisons': (extra_trees, FEATURES),
    'CatBoost, erreur quadratique, trois saisons': (squared_error, FEATURES),
    'CatBoost, trois saisons, sans défense': (make_model, WITHOUT_DEFENSE),
    'CatBoost, trois saisons (modèle retenu)': (make_model, FEATURES),
}


def score(name, seed):
    model, features = MODELS[name]
    pred = walk_forward(pd.read_csv(DATA / 'saisons.csv'), features=features, model_maker=model, seed=seed)[0]
    market = pred[negotiated(pred)]
    by_season = market.assign(share=market['Difference'].abs() / market['Cap'] * 100,
                              dollars=market['Difference'].abs() / 1e6).groupby('Season')[['share', 'dollars']].mean()
    leavers = pred[(pred['Rookie_Year'] == 4) & (pred['Salary_Next_Year'] > 0) & (pred['Season'] < pred['Season'].max())]
    oracle = (leavers['Predicted_Salary'] - leavers['Salary_Next_Year']).abs().mean() / 1e6
    return {'modèle': name, '% plafond': by_season['share'].mean(), 'M$': by_season['dollars'].mean(), 'sortie rookie M$': oracle}


if __name__ == '__main__':
    jobs = [(name, seed) for name in MODELS for seed in SPLITS]
    with ProcessPoolExecutor(2) as pool:
        rows = pd.DataFrame(pool.map(score, *zip(*jobs)))
    table = rows.groupby('modèle', sort=False).mean()
    table['variation'] = rows.groupby('modèle', sort=False)['% plafond'].agg(lambda s: s.max() - s.min())
    print(table.round(2).to_string())
