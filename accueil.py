"""Composants animés de l'accueil : terrain en 3D, cartes de chiffres marquants et jeu « Money Time ».

Tout se joue dans le navigateur, sans relancer l'application ; seul le clic sur un joueur revient à Python.
"""
from html import escape
from pathlib import Path

import streamlit as st

import ui

FRONT = Path(__file__).resolve().parent / 'front'
SCENE = Path(__file__).resolve().parent / 'static' / 'scene.js'
APP_URL = 'https://nba-salary-predict-2024-2025-dc3ehknomqkajgstbf3dyz.streamlit.app/'

_mounts = {}


def _mount(name):
    """Déclare le composant front/<name>.js au premier affichage : à l'import, Streamlit n'est pas toujours démarré."""
    if name not in _mounts:
        shared = (FRONT / 'commun.js').read_text(encoding='utf-8').replace('JERSEY', ui.JERSEY)
        code = (FRONT / f'{name}.js').read_text(encoding='utf-8')
        box = {'accueil': 'hero-box', 'cartes': 'cards', 'jeu': 'game'}[name]
        _mounts[name] = st.components.v2.component(name, html=f'<div class="{box}"></div>', js=shared + code, isolate_styles=False)
    return _mounts[name]


def _version():
    """Change avec static/scene.js, pour que le navigateur ne garde pas une ancienne scène."""
    return str(SCENE.stat().st_mtime_ns)


def _safe(value):
    """Les textes sont insérés dans du HTML par le navigateur."""
    if isinstance(value, dict):
        return {k: _safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_safe(v) for v in value]
    return escape(value) if isinstance(value, str) else value


def hero(five, metrics, season, on_open, on_play):
    """Bandeau : le texte et le terrain dessiné arrivent en HTML, la 3D remplace le terrain quand elle est prête."""
    players = []
    for post in ui.PASSES:  # ordre des passes
        for _, p in five[five['Pos'] == post].iterrows():
            color, accent = ui.team_colors(p['Team'])
            gap = ui.money(p['Difference'])
            players.append(dict(x=ui.SPOTS[post][0], y=ui.SPOTS[post][1], team=p['Team'], color=color, accent=accent,
                                full=p['Player'], name=ui.short_name(p['Player']), gap=f'+{gap}', said=f'il lui manque {gap}'))
    _mount('accueil')(key='bandeau', data=dict(html=ui.hero(five, metrics, season), players=_safe(players), version=_version()),
                      on_open_change=on_open, on_play_change=on_play)


def cards(items, on_open):
    _mount('cartes')(key='chiffres', data=_safe(items), on_open_change=on_open)


def game(players, season, daily, on_open):
    """daily : propose aussi le défi du jour, réservé à la saison en cours pour que tout le monde ait les mêmes questions."""
    _mount('jeu')(key='jeu', on_open_change=on_open, data=dict(
        season=season, daily=daily, players=_safe(players), version=_version(), url=APP_URL))


def scales(rich, poor, total):
    """Deux tas de ballons de même surface totale : l'aire de chaque ballon est proportionnelle au salaire."""
    def pile(players, css=''):
        return f'<div class="pile {css}" aria-hidden="true">' + ''.join(
            f'<i style="--s:{(p.Salary / 1e6) ** .5:.2f};--i:{i % 40}" title="{escape(p.Player)}, {ui.money(p.Salary)}"></i>'
            for i, p in enumerate(players.itertuples())) + '</div>'
    sums = [players['Salary'].sum() for players in (rich, poor)]
    weight = f'{ui.decimal(sums[0] / 1e9, 2)} milliard de dollars' if sums[0] >= 1e9 else ui.money(sums[0])
    first, last = rich.iloc[0], rich.iloc[-1]
    return (
        f'<section class="scales"><h2>{len(rich)} joueurs gagnent autant que {len(poor)} autres réunis</h2>'
        f'<p>Chaque ballon est un joueur, et sa surface est son salaire. Les deux tas pèsent {weight} '
        f'chacun, à {ui.money(sums[0] - sums[1])} près.</p><div class="piles">'
        f'<div>{pile(rich, 'big-pile')}<p><b>Les {len(rich)} plus gros salaires</b>De {escape(ui.short_name(first["Player"]))} ({ui.money(first["Salary"])}) '
        f'à {escape(ui.short_name(last["Player"]))} ({ui.money(last["Salary"])}).</p></div>'
        f'<div>{pile(poor)}<p><b>Les {len(poor)} plus petits</b>Soit {len(poor) / total * 100:.0f} % des {total} joueurs étudiés. '
        f'Aucun ne dépasse {ui.money(poor["Salary"].max())}.</p></div></div></section>')
