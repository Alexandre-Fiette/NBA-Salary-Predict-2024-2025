import sys
from pathlib import Path

import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from data_prep_final import (build_dataset, name_key, one_salary_per_key,  # noqa: E402
                             parse_salary, repair_key)


@pytest.fixture(scope='module')
def df():
    return build_dataset()


def test_un_joueur_par_ligne(df):
    assert df['Player'].is_unique
    assert df['Player'].map(name_key).is_unique


def test_salaires_numeriques_et_positifs(df):
    assert pd.api.types.is_numeric_dtype(df['Salary'])
    assert (df['Salary'] > 0).all()


@pytest.mark.parametrize('player, next_salary', [
    ('Nikola Jokic', 55224526), ('Bradley Beal', 59020270)])
def test_salaires_2025_connus(df, player, next_salary):
    assert df.set_index('Player').loc[player, 'Salary_Next_Year'] == next_salary


@pytest.mark.parametrize('player', [
    'Luka Doncic', 'Alperen Sengun', 'Kristaps Porzingis', 'Nikola Jović', 'Tidjane Salaün'])
def test_noms_accentues_retrouves(df, player):
    assert df.set_index('Player').loc[player, 'Salary_Next_Year'] > 0


def test_joueur_transfere_garde_le_total(df):
    assert df.set_index('Player').loc['Luka Doncic', 'G'] == 50


def test_parse_salary():
    assert parse_salary(pd.Series(['$35,859,950 ', None]))[0] == 35859950


def test_nom_ambigu_non_repare():
    assert repair_key('jo?', {'joe', 'jon'}) == 'jo?'


def test_salaires_contradictoires_refuses():
    with pytest.raises(ValueError):
        one_salary_per_key(pd.DataFrame({'key': ['a', 'a'], 'Salary': [1, 2]}), 'Salary')


def test_predictions_a_jour_et_hors_echantillon(df):
    pred = pd.read_csv(BASE / 'nba_predictions.csv')
    assert pred['Player'].tolist() == df['Player'].tolist()
    # Sur les données d'entraînement, l'erreur tomberait vers 1,5 M$.
    assert pred.loc[~pred['Rookie'], 'Difference'].abs().mean() > 3e6


def test_explications_retombent_sur_les_predictions():
    pred = pd.read_csv(BASE / 'nba_predictions.csv').set_index('Player')
    expl = pd.read_csv(BASE / 'nba_explanations.csv').set_index('Player')
    assert expl.index.tolist() == pred.index.tolist()
    ecart = (expl.sum(axis=1) - pred['Predicted_Salary']).abs()
    assert ecart.max() < 100  # arrondi au dollar par variable


def test_equipe_de_fin_de_saison(df):
    assert df.set_index('Player').loc['Luka Doncic', 'Team'] == 'LAL'
    assert not df['Team'].str.endswith('TM').any()


def test_contrats_rookie(df):
    d = df.set_index('Player')
    assert d['Rookie'].sum() == 110
    assert d.loc['Trey Murphy III', ['Draft_Year', 'Pick']].tolist() == [2021, 17]
    assert not d.loc['Anthony Edwards', 'Rookie']  # prolongation déjà en cours
    assert not d.loc['Keon Johnson', 'Rookie']     # option 2024-25 refusée


def test_bareme_rookie_confirme_par_les_salaires(df):
    bareme = pd.read_csv(BASE / 'rookie_contracts.csv')
    bareme['key'] = bareme['Player'].map(name_key)
    d = df[df['Rookie']].assign(key=lambda x: x['Player'].map(name_key)).merge(bareme[['key', 'Scale_Salary']], on='key')
    # Springer et Roddy, coupés puis signés ailleurs en cours de saison, ont touché un peu plus.
    assert (d['Salary'] == d['Scale_Salary']).sum() == 108


def test_contrats_courts_sous_le_minimum_annuel(df):
    assert df['Short_Deal'].sum() == 57
    assert df.loc[df['Short_Deal'], 'Salary'].max() < 1_157_153
    assert not (df['Short_Deal'] & df['Rookie']).any()


def test_marge_croissante_avec_l_estimation():
    pred = pd.read_csv(BASE / 'nba_predictions.csv').sort_values('Predicted_Salary')
    assert pred['Margin'].is_monotonic_increasing
    assert pred['Margin'].min() > 0
