"""Estime la valeur de marché de chaque joueur avec un modèle qui ne l'a jamais vu.

Le modèle apprend seulement sur les contrats négociés : le salaire d'un contrat rookie
est fixé par le rang de draft, pas par les statistiques. Le contrat maximum n'est pas
une variable : il se déduit du salaire, donc il donnerait la réponse au modèle.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold

BASE = Path(__file__).resolve().parent
FEATURES = ['Age', 'G', 'PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']
TARGET = 'Salary'
N_FOLDS = 5
N_REPEATS = 5


def make_model():
    return RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)


def out_of_fold(X, y, rookie):
    """Prédit et explique chaque joueur avec des modèles qui ne l'ont pas vu.

    Renvoie les prédictions (une colonne par répétition), le point de départ moyen
    et la contribution SHAP moyenne de chaque variable, en dollars.
    Pour chaque joueur : départ + somme des contributions = prédiction moyenne.
    """
    runs = np.zeros((len(X), N_REPEATS))
    base = np.zeros(len(X))
    contributions = np.zeros(X.shape)
    for seed in range(N_REPEATS):
        folds = KFold(N_FOLDS, shuffle=True, random_state=seed)
        for train, test in folds.split(X):
            train = train[~rookie[train]]
            model = make_model().fit(X.iloc[train], y.iloc[train])
            runs[test, seed] = model.predict(X.iloc[test])
            explainer = shap.TreeExplainer(model)
            contributions[test] += explainer.shap_values(X.iloc[test]) / N_REPEATS
            base[test] += np.ravel(explainer.expected_value)[0] / N_REPEATS
    return runs, base, contributions


def margin_curve(predicted, errors, n_groups=5):
    """Erreur moyenne selon le niveau de l'estimation, de la plus basse à la plus haute.

    On part de l'estimation et non du salaire : c'est la seule valeur connue pour tout joueur.
    """
    groups = pd.qcut(predicted, n_groups, labels=False)
    levels = pd.DataFrame({'x': predicted, 'e': errors}).groupby(groups).mean()
    return levels['x'].tolist(), np.maximum.accumulate(levels['e']).tolist()


def compute_metrics(y, runs):
    """Scores moyens des répétitions, et erreur d'une référence naïve (contrats d'une saison entière)."""
    return {
        'n_judged': len(y),
        'mae': float(np.mean([mean_absolute_error(y, run) for run in runs.T])),
        'r2': float(np.mean([r2_score(y, run) for run in runs.T])),
        'baseline_mae': float(mean_absolute_error(y, np.full(len(y), y.mean()))),
    }


if __name__ == '__main__':
    path = BASE / 'nba_final.csv'
    if not path.exists():
        raise SystemExit("❌ nba_final.csv est absent : lance d'abord data_prep_final.py")

    df = pd.read_csv(path)
    X, y = df[FEATURES].fillna(0), df[TARGET]

    rookie = df['Rookie'].to_numpy(dtype=bool)

    runs, base, contributions = out_of_fold(X, y, rookie)
    df['Predicted_Salary'] = runs.mean(axis=1)
    df['Difference'] = df['Predicted_Salary'] - df['Salary']

    # Scores et marge : seulement les contrats négociés d'une saison entière.
    judged = ~rookie & ~df['Short_Deal'].to_numpy(dtype=bool)
    levels, margins = margin_curve(df.loc[judged, 'Predicted_Salary'], df.loc[judged, 'Difference'].abs())
    df['Margin'] = np.interp(df['Predicted_Salary'], levels, margins)
    df.to_csv(BASE / 'nba_predictions.csv', index=False)

    explanations = pd.DataFrame(contributions, columns=FEATURES)
    explanations.insert(0, 'Base', base)
    explanations.insert(0, 'Player', df['Player'])
    explanations.round(0).to_csv(BASE / 'nba_explanations.csv', index=False)

    metrics = {'n_players': len(df), 'n_rookies': int(rookie.sum()), 'n_short': int(df['Short_Deal'].sum()),
               **compute_metrics(y[judged], runs[judged]), 'margin_x': levels, 'margin_y': margins}
    (BASE / 'metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')

    # Modèle final, entraîné sur tous les contrats négociés : pour estimer de NOUVEAUX joueurs seulement.
    joblib.dump(make_model().fit(X[~rookie], y[~rookie]), BASE / 'nba_model.pkl')

    print(f"✅ {metrics['n_judged']} contrats jugés | erreur moyenne {metrics['mae'] / 1e6:.1f} M$ "
          f"(référence naïve {metrics['baseline_mae'] / 1e6:.1f} M$) | R² {metrics['r2']:.2f}")
