import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import ui  # noqa: E402
from equipes import team_balance  # noqa: E402

SEASONS = range(2021, 2028)


@pytest.fixture(scope='module')
def pred():
    return pd.read_csv(BASE / 'donnees' / 'previsions.csv')


def test_bilan_sur_un_exemple():
    df = pd.DataFrame({
        'id': list('abcde'), 'Team': ['X', 'X', 'X', 'X', 'Y'], 'Salary': [10., 20., 5., 1., 8.],
        'Predicted_Salary': [16., 24., 30., 9., 2.], 'Margin': [3., 4., 9., 9., 7.],
        'Rookie': [False, False, True, False, False], 'Short_Deal': [False, False, False, True, False]})
    df['Difference'] = df['Predicted_Salary'] - df['Salary']
    teams = team_balance(df).set_index('Team')
    x = teams.loc['X']
    assert (x['Salary'], x['Predicted_Salary'], x['Difference'], x['Margin']) == (30, 40, 10, 5)
    assert (x['Players'], x['Judged'], x['Rookies'], x['Short']) == (4, 2, 1, 1)
    assert (x['Rookie_Salary'], x['Rookie_Predicted']) == (5, 30)
    assert teams.loc['Y', 'Rookies'] == 0  # équipe sans rookie
    assert [ui.team_verdict(teams.loc[t])[1] for t in 'XY'] == ['under', 'fair']


@pytest.mark.parametrize('season', SEASONS)
def test_trente_equipes_et_aucun_joueur_perdu(pred, season):
    df = pred[pred['Season'] == season]
    teams = team_balance(df)
    assert set(teams['Team']) == set(ui.TEAMS)
    assert (teams['Judged'] + teams['Rookies'] + teams['Short'] == teams['Players']).all()
    assert teams['Players'].sum() == len(df)
    assert teams['Difference'].is_monotonic_decreasing


def test_la_marge_d_equipe_est_aussi_fiable_que_celle_des_joueurs(pred):
    """Additionner les carrés suppose des erreurs indépendantes : les données doivent le confirmer."""
    teams = pd.concat([team_balance(df) for _, df in pred.groupby('Season')])
    judged = pred[~pred['Rookie'] & ~pred['Short_Deal']]
    inside = [(d['Difference'].abs() <= d['Margin']).mean() for d in (teams, judged)]
    assert inside[0] == pytest.approx(inside[1], abs=.1)


def test_ecarts_comparables_au_hasard(pred):
    """L'application affirme que des contrats répartis au hasard donneraient des écarts aussi grands."""
    rng = np.random.default_rng(0)
    for _, df in pred[~pred['Rookie'] & ~pred['Short_Deal']].groupby('Season'):
        real = df.groupby('Team')['Difference'].sum().std()
        random = [pd.Series(rng.permutation(df['Difference'])).groupby(df['Team'].to_numpy()).sum().std()
                  for _ in range(200)]
        assert real < np.quantile(random, .95)
