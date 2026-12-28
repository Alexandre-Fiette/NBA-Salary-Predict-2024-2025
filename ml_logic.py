"""Estime chaque salaire avec un modèle qui n'a jamais vu le joueur concerné."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold, cross_val_predict

BASE = Path(__file__).resolve().parent
FEATURES = ['Age', 'G', 'PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']
TARGET = 'Salary'
N_FOLDS = 5
N_REPEATS = 5


def make_model():
    return RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)


def out_of_fold(X, y):
    """Une colonne de prédictions hors échantillon par répétition."""
    return np.column_stack([
        cross_val_predict(make_model(), X, y,
                          cv=KFold(N_FOLDS, shuffle=True, random_state=seed))
        for seed in range(N_REPEATS)
    ])


def compute_metrics(y, runs):
    """Moyenne des scores de chaque répétition, et erreur d'une référence naïve."""
    return {
        'n_players': len(y),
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

    runs = out_of_fold(X, y)
    df['Predicted_Salary'] = runs.mean(axis=1)
    df['Difference'] = df['Predicted_Salary'] - df['Salary']
    df.to_csv(BASE / 'nba_predictions.csv', index=False)

    metrics = compute_metrics(y, runs)
    (BASE / 'metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')

    # Modèle final, entraîné sur tous les joueurs : pour estimer de NOUVEAUX joueurs seulement.
    joblib.dump(make_model().fit(X, y), BASE / 'nba_model.pkl')

    print(f"✅ {metrics['n_players']} joueurs | erreur moyenne {metrics['mae'] / 1e6:.1f} M$ "
          f"(référence naïve {metrics['baseline_mae'] / 1e6:.1f} M$) | R² {metrics['r2']:.2f}")
