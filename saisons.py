"""Prévision saison par saison : chaque saison est estimée sans connaître la suite.

Le modèle d'une saison n'apprend que sur les saisons précédentes, et sur d'autres joueurs que celui estimé. Le salaire est appris en part du
plafond salarial (salary cap), sinon la hausse du plafond passerait pour une hausse de valeur.
Une saison est désignée par son année de fin (2025 pour 2024-25).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score

from ml_logic import make_model, margin_curve
from ui import season_label

DATA = Path(__file__).resolve().parent / 'donnees'
MIN_TRAIN_SEASONS = 3
N_FOLDS = 5
# G_82 : matchs ramenés à une saison complète, pour comparer une saison en cours aux autres.
FEATURES = ['Age', 'G_82', 'PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']


def negotiated(df):
    """Contrats qui reflètent un prix de marché : ni rookie, ni signés pour quelques semaines."""
    return ~df['Rookie'] & ~df['Short_Deal'] & df['Salary'].notna()


def walk_forward(df, min_train=MIN_TRAIN_SEASONS, explain=None):
    """Estime chaque saison en n'apprenant que sur les saisons précédentes des autres joueurs.

    Les joueurs sont répartis en N_FOLDS groupes. Chaque groupe est estimé par un modèle qui ne l'a
    vu dans aucune saison : sinon, le modèle retrouverait l'ancien salaire du joueur, pas la valeur
    de ses statistiques. Les mêmes modèles, testés sur les saisons passées, donnent la marge d'erreur.

    explain(modèle, X) renvoie le point de départ et les contributions, en part du plafond.
    Renvoie les prévisions, les courbes de marge par saison et les explications.
    """
    seasons = sorted(df['Season'].unique())
    if len(seasons) <= min_train:
        raise ValueError(f'Il faut plus de {min_train} saisons.')
    ids = np.random.default_rng(42).permutation(np.sort(df['id'].unique()))
    fold = df['id'].map({player: i % N_FOLDS for i, player in enumerate(ids)})
    X, share = df[FEATURES].fillna(0), df['Salary'] / df['Cap']
    parts, reasons, curves = [], [], {}
    for season in seasons[min_train:]:
        past = (df['Season'] < season) & negotiated(df)
        now = df[df['Season'] == season].copy()
        cap = float(now['Cap'].iloc[0])
        predicted = pd.Series(np.nan, index=df.index)
        reason = pd.DataFrame(0.0, index=now.index, columns=['Base', *FEATURES])
        for k in range(N_FOLDS):
            model = make_model().fit(X[past & (fold != k)], share[past & (fold != k)])
            unseen = (past | (df['Season'] == season)) & (fold == k)
            predicted[unseen] = model.predict(X[unseen])
            rows = now.index[fold[now.index] == k]
            if explain:
                base, contributions = explain(model, X.loc[rows])
                reason.loc[rows, 'Base'] = base * cap
                reason.loc[rows, FEATURES] = contributions * cap
        levels, margins = margin_curve(predicted[past], (predicted - share)[past].abs())
        now['Predicted_Salary'] = predicted[now.index] * cap
        now['Baseline'] = share[past].mean() * cap
        now['Margin'] = np.interp(predicted[now.index], levels, margins) * cap
        curves[int(season)] = {'margin_x': [x * cap for x in levels], 'margin_y': [y * cap for y in margins]}
        parts.append(now)
        reason.insert(0, 'Season', season)
        reason.insert(0, 'id', now['id'])
        reasons.append(reason)
    result = pd.concat(parts, ignore_index=True)
    result['Difference'] = result['Predicted_Salary'] - result['Salary']
    return result, curves, pd.concat(reasons, ignore_index=True) if explain else None


def scores(pred, curves):
    """Erreur de chaque saison sur les contrats négociés, comparée au salaire moyen pour tous."""
    out = {}
    for season, group in pred.groupby('Season'):
        market = group[negotiated(group)]
        y = market['Salary']
        out[int(season)] = {
            'n_players': len(group), 'n_judged': len(market),
            'n_rookies': int(group['Rookie'].sum()), 'n_short': int(group['Short_Deal'].sum()),
            'mae': float(mean_absolute_error(y, market['Predicted_Salary'])),
            'r2': float(r2_score(y, market['Predicted_Salary'])),
            'baseline_mae': float(mean_absolute_error(y, market['Baseline'])),
            **curves[int(season)],
        }
    return out


def shap_explain(model, X):
    import shap  # seulement pour recalculer : l'application n'en a pas besoin
    explainer = shap.TreeExplainer(model)
    return np.ravel(explainer.expected_value)[0], explainer.shap_values(X)


if __name__ == '__main__':
    path = DATA / 'saisons.csv'
    if not path.exists():
        raise SystemExit("❌ donnees/saisons.csv est absent : lance d'abord import_saisons.py")
    pred, curves, reasons = walk_forward(pd.read_csv(path), explain=shap_explain)
    metrics = scores(pred, curves)
    pred.round({'Predicted_Salary': 0, 'Difference': 0, 'Baseline': 0, 'Margin': 0}).to_csv(DATA / 'previsions.csv', index=False)
    reasons.round(0).to_csv(DATA / 'explications.csv', index=False)
    (DATA / 'scores.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    for season, m in metrics.items():
        print(f"{season_label(season)} : {m['n_judged']} contrats, erreur {m['mae'] / 1e6:.1f} M$ "
              f"(sans modèle {m['baseline_mae'] / 1e6:.1f}), R² {m['r2']:.2f}")
