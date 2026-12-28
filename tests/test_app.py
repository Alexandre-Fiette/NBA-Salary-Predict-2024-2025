import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

BASE = Path(__file__).resolve().parents[1]
SEASONS = range(2021, 2028)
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


def test_module_perime_recharge(monkeypatch):
    """Streamlit Cloud peut garder un ancien module en mémoire après une mise en ligne."""
    monkeypatch.delattr(ui, 'ATTACK')
    monkeypatch.setattr(ui, 'loaded_stamp', 0, raising=False)
    assert not AppTest.from_file(str(BASE / 'app_nba.py'), default_timeout=60).run().exception


def choose(app, year):
    app.session_state['saison'] = year
    return app.run()


@pytest.mark.parametrize('year', SEASONS)
def test_chaque_saison_s_affiche(app, year):
    choose(app, year)
    assert not app.exception
    page = html(app)
    assert f'jusqu’en {ui.season_label(year)}' in page
    assert all(f'<i>{pos}</i>' in page for pos in ui.POSITIONS)


def test_saison_en_cours_par_defaut_sans_resultat(app):
    assert any('Prévision' in m.value for m in app.markdown)
    assert any('sans contrat connu pour 2027-28' in s.value for s in app.subheader)
    assert 'oracle' not in [s.key for s in app.selectbox]


def test_oracle_d_une_saison_passee(app):
    assert 'Nikola Jokić' in choose(app, 2025).selectbox(key='oracle').options


def test_joueur_garde_ou_remplace_au_changement_de_saison(app):
    app.selectbox(key='joueur').set_value('Nikola Jokić').run()
    assert choose(app, 2022).selectbox(key='joueur').value == 'Nikola Jokić'
    app.selectbox(key='joueur').set_value('Carmelo Anthony').run()
    assert not choose(app, 2026).exception


# Profils variés, dont Ben Simmons, sans tir à 3 points.
@pytest.mark.parametrize('player', ['Nikola Jokić', 'Ben Simmons', 'Tidjane Salaün'])
def test_fiche_joueur(app, player):
    choose(app, 2025)
    app.selectbox(key='joueur').set_value(player).run()
    assert not app.exception
    assert f'<h2>{player}</h2>' in html(app)


def test_filtres_equipe_et_poste(app):
    choose(app, 2025)
    app.multiselect[0].set_value(['DEN'])
    app.multiselect[1].set_value(['C']).run()
    assert not app.exception
    df = pd.read_csv(BASE / 'donnees' / 'previsions.csv').query('Season == 2025')
    n = ((df['Team'] == 'DEN') & (df['Pos'] == 'C') & ~df['Rookie'] & ~df['Short_Deal']).sum()
    assert any(s.value.startswith(f'{n} contrats jugés') for s in app.subheader)


def test_filtres_sans_resultat(app):
    app.multiselect[0].set_value(['DEN'])
    app.slider[0].set_value((19, 19)).run()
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


def test_onglet_defense(app):
    choose(app, 2025)
    assert any("l'attaque pèse" in s.value for s in app.subheader)
    app.selectbox(key='poste_defense').set_value('C').run()
    assert not app.exception
    assert 'Impact défensif' in html(app)


def test_rang_des_points_encaisses_inverse():
    ref = pd.DataFrame({'DRTG': [-5., 0., 5.], 'DBPM': [-5., 0., 5.]})
    assert ui.percentile(ref, {'DRTG': -5.}, 'DRTG') == 100
    assert ui.percentile(ref, {'DBPM': 5.}, 'DBPM') == 100
    assert ui.format_stat({'DRTG': -3.2}, 'DRTG') == '−3,2'


def test_equipe_gardee_au_changement_de_saison(app):
    app.selectbox(key='equipe').set_value('LAL').run()
    assert '<h2>Los Angeles Lakers</h2>' in html(app)
    choose(app, 2023)
    assert not app.exception
    assert app.selectbox(key='equipe').value == 'LAL'
    assert '<h2>Los Angeles Lakers</h2>' in html(app)


@pytest.mark.parametrize('year', [2021, 2027])
def test_onglet_methode_lit_les_donnees(app, year):
    choose(app, year)
    past = pd.read_csv(BASE / 'donnees' / 'saisons.csv').query('Season < @year and not Rookie and not Short_Deal')
    assert f'{len(past):,}'.replace(',', '&nbsp;') + ' salaires' in html(app)
    assert any(f'/leagues/NBA_{year}_per_game.html' in m.value for m in app.markdown)


def test_poids_de_chaque_variable():
    page = ui.feature_weights(pd.DataFrame({'Base': [9e6, 9e6], 'PTS_3': [1e6, -1e6], 'BLK_3': [2e6, -4e6]}))
    assert page.index('Contres') < page.index('Points')
    assert '3,0' in page and '9,0' not in page
