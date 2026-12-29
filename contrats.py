"""Prévoit le prochain contrat d'un joueur, à partir des contrats signés par d'autres dans le passé.

Le modèle de saisons.py estime ce que la ligue paie aujourd'hui pour un certain niveau. Mais un salaire en cours a
souvent été négocié des années plus tôt. Ce second modèle n'apprend que sur des moments de signature : les
statistiques d'un joueur une saison, et le salaire de son nouveau contrat la saison suivante.

Le salaire actuel sert ici de variable, car il est connu avant la signature. Ce serait une fuite dans saisons.py,
qui cherche à le deviner.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from import_saisons import MINIMUM_SHARE
from ml_logic import margin_curve
from saisons import DATA, FEATURES as LEVEL, N_FOLDS, make_model, negotiated
from ui import season_label

NOW = ['PTS', 'AST', 'MP', 'MIN', 'DBPM', 'TS%', 'DRB']  # la seule saison qui précède la signature
FEATURES = [*LEVEL, *NOW, 'Log_Share', 'Leaver', 'Draft_Pick']
FIRST_TEST = 2021
N_MODELS = 3  # moyenne de trois tirages, pour une estimation moins sensible au hasard
SPLITS = (42, 1, 2)
# Dans un contrat, le salaire varie au plus de 8 % de la première année entre deux saisons.
RAISE, CUT = 1.085, 0.90


def signings(df):
    """Ajoute les variables du modèle et repère les nouveaux contrats de la saison suivante (New_Deal).

    Un salaire qui varie plus que ne le permet un contrat en cours signale un nouveau contrat. Une signature
    à un salaire presque égal passe donc inaperçue : ces cas manquent à l'apprentissage comme au test.
    """
    df = df.copy()
    caps = df.groupby('Season')['Cap'].first()
    df['Next_Cap'] = (df['Season'] + 1).map(caps)  # inconnu pour la saison en cours
    df['Next_Share'] = df['Salary_Next_Year'] / df['Next_Cap']
    df['Leaver'] = (df['Rookie_Year'] == 4).astype(int)
    df['Draft_Pick'] = df['Pick'].fillna(61).astype(float)
    df['Log_Share'] = np.log((df['Salary'] / df['Cap']).clip(lower=.001))
    change = df['Salary_Next_Year'] / df['Salary']
    # Pendant le contrat rookie, le barème monte de plus de 8 % : seule une baisse signale un nouveau contrat.
    scale = df['Rookie'] & (df['Leaver'] == 0)
    moved = (change < CUT) | ((change > RAISE) & ~scale)
    df['New_Deal'] = moved & (df['Next_Share'] >= MINIMUM_SHARE)
    return df


def folds(df, seed):
    ids = np.random.default_rng(seed).permutation(np.sort(df['id'].unique()))
    return df['id'].map({player: i % N_FOLDS for i, player in enumerate(ids)})


def forecast_season(df, season, seed=42):
    """Prévoit la saison suivante de chaque joueur présent en `season`.

    N'utilise que les contrats déjà connus en `season`, et ceux d'autres joueurs. Renvoie la prévision et sa marge,
    en part du plafond de la saison suivante, et la prévision du modèle général sur les mêmes joueurs.
    """
    X, fold = df[FEATURES].astype(float).fillna(0), folds(df, seed)
    now, past = df['Season'] == season, df['New_Deal'] & (df['Season'] < season)
    general_past = negotiated(df) & (df['Season'] < season)
    share = df['Salary'] / df['Cap']
    out = pd.DataFrame(np.nan, index=df.index, columns=['Forecast', 'General'])
    for k in range(N_FOLDS):
        train, unseen = past & (fold != k), (past | now) & (fold == k)
        runs = [make_model().set_params(random_seed=s, thread_count=1).fit(X[train], df.loc[train, 'Next_Share'])
                .predict(X[unseen]) for s in range(N_MODELS)]
        out.loc[unseen, 'Forecast'] = np.mean(runs, axis=0)
        train, mine = general_past & (fold != k), now & (fold == k)
        out.loc[mine, 'General'] = make_model().set_params(thread_count=1).fit(
            X.loc[train, LEVEL], share[train]).predict(X.loc[mine, LEVEL])
    out['Forecast'] = out['Forecast'].clip(lower=MINIMUM_SHARE)
    errors = (out['Forecast'] - df['Next_Share'])[past].abs()
    out['Error'] = np.interp(out['Forecast'], *margin_curve(out.loc[past, 'Forecast'], errors))
    return out[now]


def forecast(df, seasons, seeds=(42,)):
    """Une ligne par joueur, saison et répartition des joueurs."""
    jobs = [(s, seed) for seed in seeds for s in seasons]
    with ProcessPoolExecutor() as pool:
        parts = pool.map(forecast_season, [df] * len(jobs), *zip(*jobs))
        return pd.concat([df.join(p, how='inner').assign(Split=seed) for (_, seed), p in zip(jobs, parts)])


def in_dollars(pred):
    """Montants au plafond de la saison du contrat, ou de la saison en cours s'il n'est pas encore connu."""
    cap = pred['Next_Cap'].fillna(pred['Cap'])
    return pred.assign(Forecast=pred['Forecast'] * cap, General=pred['General'] * cap, Error=pred['Error'] * cap,
                       Same=pred['Salary'] / pred['Cap'] * cap)


def scores(pred):
    """Erreurs moyennes en dollars : ce modèle, le modèle général, et le salaire actuel reconduit (indexé sur le plafond)."""
    def errors(group):
        return {'n': len(group), **{name: float((group[column] - group['Salary_Next_Year']).abs().mean())
                                    for name, column in (('mae', 'Forecast'), ('general', 'General'), ('same', 'Same'))}}
    return {'all': errors(pred), 'leavers': errors(pred[pred['Leaver'] == 1])}


if __name__ == '__main__':
    data = signings(pd.read_csv(DATA / 'saisons.csv'))
    current = data['Season'].max()
    pred = in_dollars(forecast(data, range(FIRST_TEST, current + 1)))
    past = pred[pred['New_Deal']]
    # À prévoir : ni contrat connu, ni année restante du contrat rookie.
    waiting = pred[(pred['Season'] == current) & pred['Salary_Next_Year'].isna()
                   & (~pred['Rookie'] | (pred['Leaver'] == 1))]
    columns = ['id', 'Season', 'Forecast', 'General', 'Error']
    pd.concat([past, waiting])[columns].round(0).to_csv(DATA / 'contrats.csv', index=False)
    result = {int(s): scores(g) for s, g in past.groupby('Season')}
    result['total'] = scores(past)
    (DATA / 'scores_contrats.json').write_text(json.dumps(result, indent=2), encoding='utf-8')

    for season, r in result.items():
        a, b = r['all'], r['leavers']
        print(f"{season_label(season + 1) if season != 'total' else 'Total  '} : {a['n']} contrats, erreur {a['mae'] / 1e6:.2f} M$ "
              f"(modèle général {a['general'] / 1e6:.2f}, même salaire {a['same'] / 1e6:.2f}) | {b['n']} sorties de contrat rookie : "
              f"{b['mae'] / 1e6:.2f} (général {b['general'] / 1e6:.2f})")
