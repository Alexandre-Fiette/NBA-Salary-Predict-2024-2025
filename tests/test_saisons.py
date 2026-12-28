import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from data_prep_final import name_key  # noqa: E402
from import_saisons import FIRST, CURRENT, RATES, VOLUMES, read_table, recent_level, rookie_contracts  # noqa: E402
from saisons import DEFENSE, FEATURES, MIN_TRAIN_SEASONS, negotiated, walk_forward  # noqa: E402
from ui import season_label  # noqa: E402


@pytest.fixture(scope='module')
def df():
    return pd.read_csv(BASE / 'donnees' / 'saisons.csv')


@pytest.fixture(scope='module')
def pred():
    return pd.read_csv(BASE / 'donnees' / 'previsions.csv')


@pytest.fixture
def ligue():
    """Données fictives : 40 joueurs par saison, salaire proportionnel aux points et au plafond."""
    rng = np.random.default_rng(0)
    df = pd.DataFrame({f: rng.uniform(0, 30, 160) for f in FEATURES})
    df['id'] = [f'joueur{i % 40}' for i in range(160)]
    df['Season'] = np.repeat([2022, 2023, 2024, 2025], 40)
    df['Cap'] = df['Season'].map({2022: 100e6, 2023: 110e6, 2024: 120e6, 2025: 130e6})
    df['Rookie'] = df['Short_Deal'] = False
    df['Salary'] = df['PTS_3'] / 100 * df['Cap']
    return df


def test_libelle():
    assert [season_label(y) for y in (2000, 2025, 2027)] == ['1999-00', '2024-25', '2026-27']


def test_aucune_fuite_du_futur(ligue):
    """Changer les salaires de 2024 et après ne change ni l'estimation ni la marge de 2024."""
    avant = walk_forward(ligue, 2)[0].query('Season == 2024')
    ligue.loc[ligue['Season'] >= 2024, 'Salary'] = 1.0
    apres = walk_forward(ligue, 2)[0].query('Season == 2024')
    for column in ('Predicted_Salary', 'Margin', 'Baseline'):
        assert np.allclose(avant[column], apres[column])


def test_un_joueur_n_apprend_pas_de_ses_propres_salaires(ligue):
    avant = walk_forward(ligue, 2)[0].query('id == "joueur7"')
    ligue.loc[ligue['id'] == 'joueur7', 'Salary'] = 9e9
    apres = walk_forward(ligue, 2)[0].query('id == "joueur7"')
    assert np.allclose(avant['Predicted_Salary'], apres['Predicted_Salary'])


def test_niveau_sur_trois_saisons():
    """Moyennes pondérées par les minutes ; une saison manquée compte zéro, sauf avant les débuts."""
    stats = pd.DataFrame({'id': ['a', 'a', 'a', 'b', 'c', 'c', 'c'], 'Season': [2022, 2023, 2024, 2024, 2022, 2024, 2025],
                          'G': 82, **{c: 0. for c in RATES + VOLUMES}})
    stats['MIN'] = [1000., 2000., 1000., 1500., 600., 600., 0.]
    stats['PTS'] = [10., 20., 30., 7., 5., 8., np.nan]
    out = recent_level(stats).set_index(['id', 'Season'])
    assert out.at[('a', 2022), 'PTS_3'] == 10  # le futur ne compte pas
    assert out.at[('a', 2024), 'PTS_3'] == pytest.approx((5 * 30 + 8 * 20 + 3 * 10) / 16, abs=.001)
    assert out.at[('b', 2024), 'MIN_3'] == 1500
    assert out.at[('c', 2024), 'MIN_3'] == pytest.approx((5 * 600 + 3 * 600) / 12)
    assert out.at[('c', 2025), 'PTS_3'] == 8  # saison sans statistique ignorée


def test_defense_presente_chaque_saison(df):
    columns = DEFENSE + [c.removesuffix('_3') for c in DEFENSE]
    assert df[columns].notna().all().all()
    # Écart à la moyenne de la ligue : nul une fois pondéré par les minutes (les joueurs sans salaire manquent).
    mean = df.groupby('Season').apply(lambda g: np.average(g['DRTG'], weights=g['MIN']))
    assert mean.abs().max() < .3
    assert df[df['Season'] == 2024].nlargest(8, 'BLK')['Player'].str.contains('Wembanyama').any()


def test_saison_sans_salaire(ligue):
    ligue.loc[ligue['Season'] == 2025, 'Salary'] = np.nan
    out = walk_forward(ligue, 2)[0].query('Season == 2025')
    assert out['Predicted_Salary'].notna().all() and out['Difference'].isna().all()


def test_trop_peu_de_saisons_refuse(ligue):
    with pytest.raises(ValueError):
        walk_forward(ligue, 4)


def test_lecture_d_un_tableau():
    html = ('<table id="t"><tr><th data-stat="player">Player</th></tr><tr><td data-stat="player">'
            '<a href="/players/j/jokicni01.html">Nikola Jokić</a></td><td data-stat="salary">$1,000</td></tr></table>')
    assert read_table(html, 't').to_dict('records') == [
        {'player': 'Nikola Jokić', 'salary': '$1,000', 'id': 'jokicni01'}]


def test_option_rookie_refusee():
    """Un salaire en baisse met fin au contrat rookie, comme la quatrième saison."""
    paid = pd.DataFrame({'id': ['a'] * 5 + ['b'] * 4, 'Season': [2020, 2021, 2022, 2023, 2024, 2020, 2021, 2022, 2023],
                         'Salary': [1, 2, 3, 4, 9, 5, 6, 2, 7]})
    picks = pd.DataFrame({'id': ['a', 'b'], 'Draft_Year': [2019, 2019], 'Pick': [1, 2]})
    out = rookie_contracts(paid, picks)
    assert out.groupby('id')['Season'].max().to_dict() == {'a': 2023, 'b': 2021}


def test_toutes_les_saisons(df, pred):
    assert sorted(df['Season'].unique()) == list(range(FIRST, CURRENT + 1))
    assert sorted(pred['Season'].unique()) == list(range(FIRST + MIN_TRAIN_SEASONS, CURRENT + 1))
    assert (df.groupby('Season').size() > 380).all()
    assert not df.duplicated(['Season', 'Player']).any()


def test_contrats_en_cours_comptes_une_fois(df):
    """Lillard, coupé puis signé ailleurs, a deux lignes qui donnent le même total."""
    now = df[df['Season'] == CURRENT].set_index('Player')
    assert now.loc['Damian Lillard', 'Salary'] == 35915403
    assert now['Salary'].max() == now.loc['Stephen Curry', 'Salary']


def test_2024_25_conforme_aux_anciennes_donnees(df):
    """Deux sources indépendantes : les fichiers d'origine et l'import."""
    old = pd.read_csv(BASE / 'nba_final.csv')
    new = df[df['Season'] == 2025]
    both = old.assign(key=old['Player'].map(name_key)).merge(
        new.assign(key=new['Player'].map(name_key)), on='key', suffixes=('', '_new'))
    assert len(both) >= 488
    assert ((both['Salary'] - both['Salary_new']).abs() > 1).sum() <= 1
    assert (both['Rookie'] == both['Rookie_new']).all()


def test_le_modele_bat_le_salaire_moyen(pred):
    scores = json.loads((BASE / 'donnees' / 'scores.json').read_text(encoding='utf-8'))
    for season, group in pred.groupby('Season'):
        market = group[negotiated(group)]
        assert len(market) == scores[str(season)]['n_judged']
        assert scores[str(season)]['mae'] == pytest.approx(market['Difference'].abs().mean(), abs=1)
        assert scores[str(season)]['mae'] < 0.5 * scores[str(season)]['baseline_mae']


def test_explications_retombent_sur_les_previsions(pred):
    reasons = pd.read_csv(BASE / 'donnees' / 'explications.csv')
    assert reasons['id'].tolist() == pred['id'].tolist()
    total = reasons.drop(columns=['id', 'Season']).sum(axis=1)
    assert (total - pred['Predicted_Salary']).abs().max() < 100
