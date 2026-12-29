import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import simulateur  # noqa: E402
from cinq import POSTS, best_five  # noqa: E402
from contrats import FEATURES, forecast_season, signings  # noqa: E402
from saisons import FEATURES as LEVEL  # noqa: E402


@pytest.fixture(scope='module')
def seasons():
    return pd.read_csv(BASE / 'donnees' / 'saisons.csv')


def test_reperage_des_nouveaux_contrats():
    df = pd.DataFrame({
        'Season': [2024] * 6 + [2025], 'Cap': 100e6, 'Pick': np.nan,
        'Salary':           [10e6, 10e6, 10e6, 10e6, 10e6, 10e6, 1e6],
        'Salary_Next_Year': [10.8e6, 20e6, 5e6, 12e6, 30e6, np.nan, np.nan],
        'Rookie':           [False, False, False, True, True, False, False],
        'Rookie_Year':      [np.nan, np.nan, np.nan, 2, 4, np.nan, np.nan]})
    # Hausse normale, vrai contrat, baisse, barème rookie, sortie de contrat rookie, inconnu, inconnu.
    assert signings(df)['New_Deal'].tolist() == [False, True, True, False, True, False, False]


def test_la_prevision_ignore_la_suite(seasons):
    """Changer tous les salaires signés après 2020 ne change pas les prévisions faites en 2020."""
    df = seasons[seasons['Season'] <= 2022]
    before = forecast_season(signings(df), 2020)
    changed = df.copy()
    changed.loc[changed['Season'] >= 2020, 'Salary_Next_Year'] *= 3
    changed.loc[changed['Season'] > 2020, 'Salary'] *= 3
    after = forecast_season(signings(changed), 2020)
    assert np.allclose(before, after)


def test_previsions_publiees(seasons):
    deals = pd.read_csv(BASE / 'donnees' / 'contrats.csv')
    scores = json.loads((BASE / 'donnees' / 'scores_contrats.json').read_text(encoding='utf-8'))
    assert not deals.duplicated(['id', 'Season']).any()
    past = deals.merge(signings(seasons), on=['id', 'Season'])
    past = past[past['New_Deal']]
    assert len(past) == scores['total']['all']['n']
    error = (past['Forecast'] - past['Salary_Next_Year']).abs()
    assert error.mean() == pytest.approx(scores['total']['all']['mae'], abs=1)
    # L'application annonce que 7 contrats sur 10 tombent dans la marge.
    assert .65 < (error <= past['Error']).mean() < .75
    # Le gain annoncé tient pour chaque saison, sur tous les contrats et sur les sorties de contrat rookie.
    for season in scores.values():
        for group in season.values():
            assert group['mae'] < group['general'] and group['mae'] < group['same']


def test_variables_connues_avant_la_signature():
    assert not {'Salary_Next_Year', 'Next_Share', 'Next_Cap', 'New_Deal'} & set(FEATURES)


@pytest.mark.parametrize('season', [2021, 2027])
def test_le_simulateur_retrouve_les_estimations(season):
    df = pd.read_csv(BASE / 'donnees' / 'previsions.csv').query('Season == @season')
    models = simulateur.load(BASE / 'donnees' / 'modeles.npz', season)
    for k, group in df.groupby('Fold'):
        estimate = simulateur.predict(models[k], group[LEVEL].fillna(0)) * group['Cap']
        assert np.allclose(estimate, group['Predicted_Salary'], atol=5)


def test_meilleur_cinq_exact():
    """Comparé à l'essai de toutes les combinaisons, avec et sans joueur imposé."""
    rng = np.random.default_rng(0)
    for _ in range(20):
        df = pd.DataFrame({'Pos': np.repeat(POSTS, 5), 'Salary': rng.integers(1, 50, 25) * 1.,
                           'Predicted_Salary': rng.integers(1, 50, 25) * 1.})
        for chosen in ({}, {'SG': 7}):
            groups = [[chosen[p]] if p in chosen else df.index[df['Pos'] == p] for p in POSTS]
            fits = [c for c in itertools.product(*groups) if df.loc[list(c), 'Salary'].sum() <= 90]
            best = max((df.loc[list(c), 'Predicted_Salary'].sum() for c in fits), default=None)
            five = best_five(df, 90, chosen)
            assert (five is None) == (best is None)
            if five:
                assert df.loc[five, 'Predicted_Salary'].sum() == best
                assert df.loc[five, 'Salary'].sum() <= 90
