import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

import ui  # noqa: E402


@pytest.fixture
def app():
    return AppTest.from_file(str(BASE / 'app_nba.py'), default_timeout=60).run()


def html(app):
    return ' '.join(e.proto.body for e in app.get('html'))


def test_app_demarre_sans_exception(app):
    assert not app.exception
    assert 'NBA Moneyball' in html(app)


def test_jokic_dans_oracle(app):
    assert 'Nikola Jokic' in app.selectbox(key='oracle').options


def test_cinq_de_depart_complet(app):
    page = html(app)
    assert all(f'<i>{pos}</i>' in page for pos in ui.POSITIONS)


# Profils variés, dont Ben Simmons, sans tir à 3 points.
@pytest.mark.parametrize('player', ['Nikola Jokic', 'Ben Simmons', 'Tidjane Salaün'])
def test_fiche_joueur(app, player):
    app.selectbox(key='joueur').set_value(player).run()
    assert not app.exception
    assert f'<h2>{player}</h2>' in html(app)


def test_filtres_equipe_et_poste(app):
    app.multiselect[0].set_value(['DEN'])
    app.multiselect[1].set_value(['C']).run()
    assert not app.exception
    df = pd.read_csv(BASE / 'nba_predictions.csv')
    n = ((df['Team'] == 'DEN') & (df['Pos'] == 'C') & ~df['Rookie'] & ~df['Short_Deal']).sum()
    assert any(s.value.startswith(f'{n} contrats jugés') for s in app.subheader)


def test_filtres_sans_resultat(app):
    app.multiselect[0].set_value(['DEN'])
    app.slider[0].set_value((40, 40)).run()
    assert not app.exception
    assert app.info


def test_verdict_selon_la_marge_d_erreur():
    def css(diff, rookie=False, short=False):
        return ui.verdict({'Difference': diff, 'Margin': 4.6, 'Rookie': rookie, 'Short_Deal': short})[1]
    assert [css(d) for d in (5, 3, -3, -5)] == ['under', 'fair', 'fair', 'over']
    assert css(30, rookie=True) == 'rookie'
    assert css(30, short=True) == 'fair'


def test_montants_en_francais():
    assert ui.money(27668130) == '27,7\xa0M$'
    assert ui.money(-1200000, signed=True) == '−1,2\xa0M$'
