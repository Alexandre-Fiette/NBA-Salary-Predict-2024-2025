"""Prévision saison par saison : chaque saison est estimée sans connaître la suite.

Le modèle d'une saison n'apprend que sur les saisons précédentes, et sur d'autres joueurs que celui estimé.
Le salaire est appris en part du plafond salarial (salary cap), sinon la hausse du plafond passerait pour
une hausse de valeur. Le modèle a été choisi avec comparaison.py.
Une saison est désignée par son année de fin (2025 pour 2024-25).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score

import simulateur
from ml_logic import margin_curve
from ui import season_label

DATA = Path(__file__).resolve().parent / 'donnees'
MIN_TRAIN_SEASONS = 3
N_FOLDS = 5
# Niveau sur trois saisons (voir import_saisons.recent_level). L'ancienneté est écartée : elle ferait sous-estimer
# les joueurs qui sortent de leur contrat rookie, car les contrats négociés aussi tôt sont surtout de petits contrats.
ATTACK = ['PTS_3', 'ORB_3', 'AST_3', 'TS%_3']
DEFENSE = ['DRB_3', 'STL_3', 'BLK_3', 'DBPM_3', 'DRTG_3']
FEATURES = ['Age', 'MIN_3', 'GS_3', 'MP_3', *ATTACK, *DEFENSE]


def make_model():
    """Arbres de décision corrigés l'un après l'autre. Viser l'erreur absolue évite que
    quelques très gros contrats tirent toutes les estimations vers le haut."""
    from catboost import CatBoostRegressor  # seulement pour recalculer : l'application n'en a pas besoin
    return CatBoostRegressor(loss_function='MAE', iterations=400, learning_rate=.04, depth=5, l2_leaf_reg=5,
                             random_seed=42, verbose=0, allow_writing_files=False)


def negotiated(df):
    """Contrats qui reflètent un prix de marché : ni rookie, ni signés pour quelques semaines."""
    return ~df['Rookie'] & ~df['Short_Deal'] & df['Salary'].notna()


def walk_forward(df, min_train=MIN_TRAIN_SEASONS, explain=None, features=FEATURES, model_maker=make_model, seed=42, keep=None):
    """Estime chaque saison en n'apprenant que sur les saisons précédentes des autres joueurs.

    Les joueurs sont répartis en N_FOLDS groupes. Chaque groupe est estimé par un modèle qui ne l'a
    vu dans aucune saison : sinon, le modèle retrouverait l'ancien salaire du joueur, pas la valeur
    de ses statistiques. Les mêmes modèles, testés sur les saisons passées, donnent la marge d'erreur.

    keep, un dictionnaire vide, reçoit les modèles par (saison, groupe) pour le simulateur.
    explain(modèle, X) renvoie le point de départ et les contributions, en part du plafond.
    Renvoie les prévisions, les courbes de marge par saison et les explications.
    """
    seasons = sorted(df['Season'].unique())
    if len(seasons) <= min_train:
        raise ValueError(f'Il faut plus de {min_train} saisons.')
    ids = np.random.default_rng(seed).permutation(np.sort(df['id'].unique()))
    fold = df['id'].map({player: i % N_FOLDS for i, player in enumerate(ids)})
    X, share = df[features].fillna(0), df['Salary'] / df['Cap']
    parts, reasons, curves = [], [], {}
    for season in seasons[min_train:]:
        past = (df['Season'] < season) & negotiated(df)
        now = df[df['Season'] == season].copy()
        cap = float(now['Cap'].iloc[0])
        predicted = pd.Series(np.nan, index=df.index)
        reason = pd.DataFrame(0.0, index=now.index, columns=['Base', *features])
        for k in range(N_FOLDS):
            model = model_maker().fit(X[past & (fold != k)], share[past & (fold != k)])
            if keep is not None:
                keep[int(season), k] = model
            unseen = (past | (df['Season'] == season)) & (fold == k)
            predicted[unseen] = model.predict(X[unseen])
            rows = now.index[fold[now.index] == k]
            if explain:
                base, contributions = explain(model, X.loc[rows])
                reason.loc[rows, 'Base'] = base * cap
                reason.loc[rows, features] = contributions * cap
        errors = (predicted - share)[past]
        levels, margins = margin_curve(predicted[past], errors.abs())
        squares = margin_curve(predicted[past], errors ** 2)[1]
        now['Fold'] = fold[now.index]
        now['Predicted_Salary'] = predicted[now.index] * cap
        now['Baseline'] = share[past].mean() * cap
        now['Margin'] = np.interp(predicted[now.index], levels, margins) * cap
        # Erreur quadratique : elle seule s'additionne (au carré) pour donner la marge d'une équipe.
        now['Spread'] = np.sqrt(np.interp(predicted[now.index], levels, squares)) * cap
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
    """Valeurs SHAP calculées par CatBoost : une colonne par variable, puis le point de départ."""
    from catboost import Pool
    values = model.get_feature_importance(Pool(X), type='ShapValues')
    return values[0, -1], values[:, :-1]


if __name__ == '__main__':
    path = DATA / 'saisons.csv'
    if not path.exists():
        raise SystemExit("❌ donnees/saisons.csv est absent : lance d'abord import_saisons.py")
    models = {}
    pred, curves, reasons = walk_forward(pd.read_csv(path), explain=shap_explain, keep=models)
    simulateur.save(DATA / 'modeles.npz', models)
    metrics = scores(pred, curves)
    pred.round({'Predicted_Salary': 0, 'Difference': 0, 'Baseline': 0, 'Margin': 0, 'Spread': 0}).to_csv(DATA / 'previsions.csv', index=False)
    reasons.round(0).to_csv(DATA / 'explications.csv', index=False)
    (DATA / 'scores.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    for season, m in metrics.items():
        print(f"{season_label(season)} : {m['n_judged']} contrats, erreur {m['mae'] / 1e6:.1f} M$ "
              f"(sans modèle {m['baseline_mae'] / 1e6:.1f}), R² {m['r2']:.2f}")
