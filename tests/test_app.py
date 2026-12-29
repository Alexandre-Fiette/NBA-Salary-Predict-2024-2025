import json
import re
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
    parts = [json.loads(e.proto.json) for e in app.get('bidi_component') if e.proto.component_name == 'accueil']
    return ' '.join([*(p['html'] for p in parts), *(e.proto.body for e in app.get('html'))])


def test_app_demarre_sans_exception(app):
    assert not app.exception
    assert 'NBA Moneyball' in html(app)


def test_module_perime_recharge(monkeypatch):
    """Streamlit Cloud peut garder un ancien module en mémoire après une mise en ligne."""
    monkeypatch.delattr(ui, 'ATTACK')
    monkeypatch.setattr(ui, 'loaded_stamp', 0, raising=False)
    assert not AppTest.from_file(str(BASE / 'app_nba.py'), default_timeout=60).run().exception


def choose(app, year=None, tab=None):
    if year:
        app.session_state['saison'] = year
    if tab:
        app.session_state['vue'] = tab
    return app.run()


def open_tab(tab, year=2027, **state):
    """Application neuve : AppTest ne sait pas changer deux fois d'onglet dans la même session."""
    app = AppTest.from_file(str(BASE / 'app_nba.py'), default_timeout=60)
    for key, value in {'vue': tab, 'saison': year, **state}.items():
        app.session_state[key] = value
    app.run()
    assert not app.exception
    assert app.session_state['vue'] == tab
    return app


@pytest.mark.parametrize('year', SEASONS)
@pytest.mark.parametrize('tab, sign', [
    ('À la une', 'À toi de jouer'), ('Marché', 'contrats jugés'), ('Joueurs', 'saison par saison'), ('Équipes', 'bien dépensé'), ('Contrats', 'contrat'),
    ('Défense', "l'attaque pèse"), ('Atelier', 'meilleur cinq'), ('Méthode', 'second modèle')])
def test_chaque_onglet_de_chaque_saison(tab, sign, year):
    app = open_tab(tab, year)
    assert any(sign in s.value for s in app.subheader)
    # Deux « $ » sans barre oblique deviendraient une formule mathématique.
    for text in (*app.markdown, *app.caption, *app.subheader):
        assert len(re.findall(r'(?<!\\)\$', text.value)) < 2, text.value
    page = html(app)
    assert f'à chaque poste en <span class="season">{ui.season_label(year)}</span>' in page
    assert all(f'<i>{pos}</i>' in page for pos in ui.POSITIONS)


def test_saison_en_cours_par_defaut_sans_resultat(app):
    choose(app, tab='Contrats')
    assert any('Saison en cours' in c.value for c in app.caption)
    assert any('attendent un contrat pour 2027-28' in s.value for s in app.subheader)
    assert not app.toggle


def test_contrats_d_une_saison_passee(app):
    choose(app, 2024, 'Contrats')
    assert any('nouveaux contrats en 2024-25' in s.value for s in app.subheader)
    app.toggle(key='sorties').set_value(True).run()
    assert not app.exception
    assert any("L’échantillon est petit" in m.value for m in app.markdown)


def test_joueur_garde_ou_remplace_au_changement_de_saison(app):
    choose(app, tab='Joueurs').selectbox(key='joueur').set_value('Nikola Jokić').run()
    assert choose(app, 2022).selectbox(key='joueur').value == 'Nikola Jokić'
    app.selectbox(key='joueur').set_value('Carmelo Anthony').run()
    assert not choose(app, 2026).exception


# Profils variés, dont Ben Simmons, sans tir à 3 points.
@pytest.mark.parametrize('player', ['Nikola Jokić', 'Ben Simmons', 'Tidjane Salaün'])
def test_fiche_joueur(app, player):
    choose(app, 2025, 'Joueurs')
    app.selectbox(key='joueur').set_value(player).run()
    assert not app.exception
    assert f'<h2>{player}</h2>' in html(app)


def test_comparaison_de_deux_joueurs(app):
    choose(app, 2025, 'Joueurs').selectbox(key='joueur').set_value('Nikola Jokić').run()
    app.selectbox(key='rival').set_value('Stephen Curry').run()
    assert not app.exception
    page = html(app)
    assert '<h2>Nikola Jokić</h2>' in page and '<h2>Stephen Curry</h2>' in page and 'class="duel"' in page


def test_un_nom_ouvre_la_fiche(app):
    choose(app, tab='Marché')
    button = next(b for b in app.button if b.key.startswith('fiche_under_'))
    button.click().run()
    assert app.session_state['vue'] == 'Joueurs'
    assert f"<h2>{app.session_state['joueur']}</h2>" in html(app)


def test_recherche_ouvre_la_fiche(app):
    app.selectbox(key='recherche').set_value('Nikola Jokić').run()
    assert not app.exception
    assert '<h2>Nikola Jokić</h2>' in html(app)
    assert app.selectbox(key='recherche').value is None


def test_noms_sans_accents_uniques():
    df = pd.read_csv(BASE / 'donnees' / 'previsions.csv')
    names = df['Player'].map(ui.plain)
    assert ui.plain('Nikola Jokić') == 'Nikola Jokic'
    assert not pd.DataFrame({'s': df['Season'], 'n': names}).duplicated().any()


def test_meilleur_cinq_avec_joueur_impose(app):
    choose(app, 2025, 'Atelier').selectbox(key='cinq_C').set_value('Nikola Jokić').run()
    assert not app.exception
    assert 'Jokić' in html(app)
    app.slider(key='budget').set_value(15).run()
    assert app.warning


def test_simulateur(app):
    app.session_state['outil'] = 'Simulateur'
    choose(app, 2025, 'Atelier').selectbox(key='depart').set_value('Nikola Jokić').run()
    assert 'Estimation actuelle' in html(app)
    points = next(s for s in app.slider if s.label == 'Points')
    points.set_value(5.0).run()
    assert not app.exception
    assert '−' in html(app).split('par rapport au vrai')[0][-20:]


def test_filtres_equipe_et_poste(app):
    choose(app, 2025, 'Marché')
    app.multiselect[0].set_value(['DEN'])
    app.multiselect[1].set_value(['C']).run()
    assert not app.exception
    df = pd.read_csv(BASE / 'donnees' / 'previsions.csv').query('Season == 2025')
    n = ((df['Team'] == 'DEN') & (df['Pos'] == 'C') & ~df['Rookie'] & ~df['Short_Deal']).sum()
    assert any(s.value.startswith(f'{n} contrats jugés') for s in app.subheader)


def test_filtres_sans_resultat(app):
    choose(app, tab='Marché')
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


def test_onglet_defense():
    app = open_tab('Défense', 2025, poste_defense='C')
    assert len([b for b in app.button if b.key.startswith('fiche_defense_')]) == 10
    assert all('pivot' in b.label for b in app.button if b.key.startswith('fiche_defense_'))


def test_effectif_complet_d_une_equipe():
    app = open_tab('Équipes', 2025, equipe='LAL')
    df = pd.read_csv(BASE / 'donnees' / 'previsions.csv').query('Season == 2025 and Team == "LAL"')
    shown = {b.key.rsplit('_', 1)[1] for b in app.button if b.key.startswith('fiche_')}
    assert shown == set(df['id'])


def test_rang_des_points_encaisses_inverse():
    ref = pd.DataFrame({'DRTG': [-5., 0., 5.], 'DBPM': [-5., 0., 5.]})
    assert ui.percentile(ref, {'DRTG': -5.}, 'DRTG') == 100
    assert ui.percentile(ref, {'DBPM': 5.}, 'DBPM') == 100
    assert ui.format_stat({'DRTG': -3.2}, 'DRTG') == '−3,2'


def test_equipe_gardee_au_changement_de_saison(app):
    choose(app, tab='Équipes').selectbox(key='equipe').set_value('LAL').run()
    assert '<h2>Los Angeles Lakers</h2>' in html(app)
    choose(app, 2023)
    assert not app.exception
    assert app.selectbox(key='equipe').value == 'LAL'
    assert '<h2>Los Angeles Lakers</h2>' in html(app)


@pytest.mark.parametrize('year', [2021, 2027])
def test_onglet_methode_lit_les_donnees(app, year):
    choose(app, year, 'Méthode')
    past = pd.read_csv(BASE / 'donnees' / 'saisons.csv').query('Season < @year and not Rookie and not Short_Deal')
    assert f'{len(past):,}'.replace(',', '&nbsp;') + ' salaires' in html(app)
    assert any(f'/leagues/NBA_{year}_per_game.html' in m.value for m in app.markdown)


def test_poids_de_chaque_variable():
    page = ui.feature_weights(pd.DataFrame({'Base': [9e6, 9e6], 'PTS_3': [1e6, -1e6], 'BLK_3': [2e6, -4e6]}))
    assert page.index('Contres') < page.index('Points')
    assert '3,0' in page and '9,0' not in page


def test_accueil_mene_aux_autres_onglets(app):
    next(b for b in app.button if b.label.startswith('Comparer')).click().run()
    assert not app.exception
    assert 'class="duel"' in html(app)
