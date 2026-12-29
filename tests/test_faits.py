import sys
from pathlib import Path

import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import faits  # noqa: E402
import ui  # noqa: E402

DATA = pd.read_csv(BASE / 'donnees' / 'previsions.csv')


def season(year):
    df = DATA[DATA['Season'] == year].reset_index(drop=True)
    return df, df[(df['G'] >= round(20 * df['G'].max() / 82)) & ~df['Short_Deal']]


def test_prix_d_un_match_d_une_minute_et_d_un_point():
    p = {'Season': 2025, 'Salary': 8.2e6, 'MP': 20, 'PTS': 0}
    assert ui.prices(p) == (1e5, 5e3, None)
    assert ui.prices({**p, 'Season': 2021, 'Salary': 7.2e6, 'PTS': 10})[::2] == (1e5, 1e4)
    assert ui.dollars(762954.2) == '763\xa0000\xa0$'
    assert ui.dollars(1491.7) == '1\xa0490\xa0$'
    assert ui.dollars(85) == '85\xa0$'


@pytest.mark.parametrize('year', range(2021, 2028))
def test_chiffres_marquants(year):
    df, regulars = season(year)
    cards = faits.headlines(df, regulars, DATA[DATA['Season'] == year - 1])
    assert len(cards) == (5 if year == 2021 else 6)  # pas de hausse calculable pour la première saison
    assert not any('nan' in str(v) for c in cards for v in c.values())
    top = df.loc[df['Salary'].idxmax()]
    assert cards[0]['name'] == top['Player']


@pytest.mark.parametrize('year', range(2021, 2028))
def test_deux_tas_de_meme_poids(year):
    df, _ = season(year)
    rich, poor = faits.balance(df)
    assert len(rich) == faits.TOP and not set(rich.index) & set(poor.index)
    gap = rich['Salary'].sum() - poor['Salary'].sum()
    following = df.drop(rich.index).drop(poor.index)['Salary'].min()
    assert 0 <= gap < following


def test_jeu_sans_doublon_ni_contrat_court():
    df, regulars = season(2027)
    players = faits.game_players(df, regulars)
    assert len({p['name'] for p in players}) == len(players) == 140
    assert all(p['pay'] > 0 and bool(p['verdict']) == (p['css'] in ('under', 'over')) for p in players)
    assert sum(p['css'] in ('under', 'over') for p in players) > 30  # assez de questions « surpayé ou sous-payé »
    assert sum(p['point'] > 0 for p in players) > 100
