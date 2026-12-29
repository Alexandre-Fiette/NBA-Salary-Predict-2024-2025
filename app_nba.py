"""NBA Moneyball : application Streamlit."""
import importlib
import json
from html import unescape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import accueil
import cinq
import equipes
import faits
import simulateur
import ui

# Après une mise en ligne, le serveur peut garder l'ancienne version de ces modules en mémoire.
FRONT = Path(__file__).resolve().parent / 'front'
for module in (ui, faits, accueil, equipes, simulateur, cinq):
    stamp = max(f.stat().st_mtime_ns for f in (Path(module.__file__), *FRONT.iterdir()))
    if getattr(module, 'loaded_stamp', None) != stamp:
        importlib.reload(module)
        module.loaded_stamp = stamp
team_balance, season_label = equipes.team_balance, ui.season_label

DATA = Path(__file__).resolve().parent / 'donnees'
CHART = dict(width='stretch', theme=None, config={'displayModeBar': False})
TABS = ['À la une', 'Marché', 'Joueurs', 'Équipes', 'Contrats', 'Défense', 'Atelier', 'Méthode']
SOURCE = 'https://www.basketball-reference.com'
REPO = 'https://github.com/Alexandre-Fiette/NBA-Salary-Predict-2024-2025'
MIN_GAMES = 20  # sur 82, pour figurer dans les classements et les comparaisons par poste
MIN_MINUTES = 15  # par match, pour figurer dans le classement défensif
RADAR = ['PTS', 'AST', 'TS%', 'DRB', 'STL', 'BLK', 'DBPM']
DEFENSE_NOTE = ("L'impact défensif (DBPM) et les points encaissés (Defensive Rating) se lisent pour 100 possessions, par rapport à "
                'la moyenne de la ligue : un impact positif et des points encaissés négatifs sont bons. Ils se '
                'calculent à partir des statistiques de match et dépendent aussi des coéquipiers : '
                'ils ne voient ni le marquage ni les tirs gênés.')


@st.cache_data
def load_data(version):
    """version (date des fichiers) invalide le cache quand les données changent."""
    try:
        df = pd.read_csv(DATA / 'previsions.csv')
        explanations = pd.read_csv(DATA / 'explications.csv').set_index(['Season', 'id'])
        metrics = json.loads((DATA / 'scores.json').read_text(encoding='utf-8'))
        history = pd.read_csv(DATA / 'saisons.csv', usecols=['Season', 'Rookie', 'Short_Deal'])
        deals = pd.read_csv(DATA / 'contrats.csv')
        deal_scores = json.loads((DATA / 'scores_contrats.json').read_text(encoding='utf-8'))
    except FileNotFoundError as e:
        st.error(f"Fichier manquant : {Path(e.filename).name}. "
                 "Lance saisons.py puis contrats.py.")
        st.stop()
    return df, explanations, metrics, history, deals, deal_scores


@st.cache_data
def load_models(version, year):
    return simulateur.load(DATA / 'modeles.npz', year)


def salary_limit(*columns):
    """Haut de l'échelle des graphiques, en dollars, arrondi aux 5 M$ supérieurs."""
    return (max(c.max() for c in columns) // 5e6 + 1) * 5e6


def min_games(df):
    """Équivalent de MIN_GAMES à ce stade de la saison."""
    return round(MIN_GAMES * df['G'].max() / 82)


def open_player(name):
    """Ouvre la fiche d'un joueur et remonte la page jusqu'aux onglets."""
    st.session_state.update(vue='Joueurs', joueur=name, remonter=True)


def open_search():
    if st.session_state['recherche']:
        open_player(st.session_state['recherche'])
        st.session_state['recherche'] = None


def player_list(place, name, players, amounts, blocks):
    """Une ligne par joueur : son nom ouvre sa fiche, un montant à droite, puis un bloc HTML.

    name distingue les listes d'une même page ; amounts : (texte, classe CSS) de chaque joueur.
    """
    with place:
        if players.empty:
            st.write('Aucun joueur dans cette sélection.')
        for (_, p), (amount, css), block in zip(players.iterrows(), amounts, blocks):
            with st.container(key=f'ligne_{name}_{p["id"]}', gap=None):
                with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='center', wrap=False):
                    st.button(f'**{p["Player"]}** :gray[{p["Team"]}, {ui.POSITIONS[p["Pos"]].lower()}]', type='tertiary',
                              key=f'fiche_{name}_{p["id"]}', on_click=open_player, args=(p['Player'],))
                    st.html(f'<strong class="amount {css}">{amount}</strong>', width='content')
                st.html(block)


def two_columns(name, players, amounts, blocks):
    """La même liste sur deux colonnes, à lire de haut en bas."""
    half = (len(players) + 1) // 2
    for i, place in enumerate(st.columns(2, gap='large')):
        part = slice(half) if i == 0 else slice(half, None)
        if len(players.iloc[part]):
            player_list(place, name, players.iloc[part], amounts[part], blocks[part])


def dollars(values, css):
    return [(ui.money(abs(v)), css) for v in values]


def leaderboard(place, title, note, players, css, limit):
    color = {'under': ui.UNDER, 'over': ui.OVER, 'rookie': ui.ROOKIE}[css]
    place.html(ui.board_title(title, note))
    player_list(place, css, players, dollars(players['Difference'], css),
                [ui.pay_track(p['Salary'], p['Predicted_Salary'], limit, color) for _, p in players.iterrows()])


def open_from(key):
    """Ouvre la fiche du joueur touché dans un composant de l'accueil."""
    if name := st.session_state[key].get('open'):
        open_player(unescape(name))


def go(tab, **state):
    st.session_state.update(vue=tab, remonter=True, **state)


def home_tab(df, before, season, daily):
    """Accueil : de quoi s'étonner, jouer, puis choisir où aller."""
    regulars = df[(df['G'] >= min_games(df)) & ~df['Short_Deal']]
    accueil.game(faits.game_players(df, regulars), season, daily, lambda: open_from('jeu'))

    st.subheader(f'Les chiffres fous de {season}')
    accueil.cards(faits.headlines(df, regulars, before), lambda: open_from('chiffres'))
    st.caption('Touche une carte pour ouvrir la fiche du joueur. Le prix d’un match est le salaire annuel divisé par le nombre de '
               f'matchs de la saison ; celui d’un point ne concerne que les joueurs à plus de {faits.MIN_MINUTES} minutes par match.')

    rich, poor = faits.balance(df)
    st.html(accueil.scales(rich, poor, len(df)))

    st.subheader('À toi de jouer')
    names = regulars.nlargest(2, 'Salary')['Player'].tolist()
    c1, c2, c3 = st.columns(3)
    c1.button('Composer mon cinq avec un budget', icon=':material/sports_basketball:', width='stretch', on_click=go, args=('Atelier',))
    c2.button('Voir si mon équipe dépense bien', icon=':material/groups:', width='stretch', on_click=go, args=('Équipes',))
    c3.button(f'Comparer {ui.short_name(names[0])} et {ui.short_name(names[1])}', icon=':material/compare_arrows:', width='stretch',
              on_click=go, args=('Joueurs',), kwargs=dict(joueur=names[0], rival=names[1]))


def market_tab(df, metrics, season):
    limit = salary_limit(df['Salary'], df['Predicted_Salary'])
    with st.container(key='duo_filtres'):
        c1, c2, c3, c4 = st.columns([1.3, 1.3, 1, 1], gap='medium')
        teams = c1.multiselect('Équipe', sorted(df['Team'].unique(), key=ui.team_name),
                               format_func=ui.team_name, placeholder='Toutes', key='equipes', persist_state='session')
        positions = c2.multiselect('Poste', list(ui.POSITIONS), format_func=ui.POSITIONS.get, placeholder='Tous', key='postes', persist_state='session')
        ages = c3.slider('Âge', int(df['Age'].min()), int(df['Age'].max()),
                         (int(df['Age'].min()), int(df['Age'].max())))
        top = int(df['Salary'].max() // 1e6) + 1
        pay = c4.slider('Salaire (M$)', 0, top, (0, top))

    view = df[df['Age'].between(*ages) & df['Salary'].between(pay[0] * 1e6, pay[1] * 1e6)]
    if teams:
        view = view[view['Team'].isin(teams)]
    if positions:
        view = view[view['Pos'].isin(positions)]
    if view.empty:
        st.info('Aucun joueur ne correspond à ces filtres. Élargis la sélection.')
        return

    judged = view[~view['Rookie'] & ~view['Short_Deal']]
    under = (judged['Difference'] > judged['Margin']).sum()
    over = (judged['Difference'] < -judged['Margin']).sum()
    st.subheader(f'{len(judged)} contrats jugés : {under} sous-payés, {over} surpayés, '
                 f'{len(judged) - under - over} dans la marge')
    st.write(f"{len(view)} joueurs affichés, dont {view['Rookie'].sum()} sous contrat rookie et "
             f"{view['Short_Deal'].sum()} sous contrat court, qui ne sont pas jugés.")
    picked = st.plotly_chart(ui.salary_scatter(view, 'Salary', f'Salaire {season}', metrics, limit), **CHART,
                             key='nuage', on_select='rerun', selection_mode='points').selection.points
    if picked and picked[0].get('customdata'):
        name = picked[0]['customdata'][0]
        st.button(f'Ouvrir la fiche de {name}', type='primary', on_click=open_player, args=(name,))
    st.caption("Pour ouvrir la fiche d'un joueur, clique sur son point (sur un téléphone, touche-le deux fois). "
               'Sur la diagonale, le salaire correspond au niveau du joueur sur trois saisons. Dans la bande grise, '
               "l'écart est trop faible pour conclure ; elle s'élargit avec le salaire, car le modèle se trompe plus "
               'sur les gros contrats. Un contrat rookie est fixé par le rang de draft. Un contrat court est payé '
               'moins que le minimum annuel.')

    regulars = view[(view['G'] >= min_games(df)) & ~view['Short_Deal']]
    negotiated, rookies = regulars[~regulars['Rookie']], regulars[regulars['Rookie']]
    left, right, third = st.columns(3, gap='large')
    leaderboard(left, 'Les plus sous-payés', "Ce qu'il manque à leur salaire selon le modèle",
                negotiated[negotiated['Difference'] > 0].nlargest(5, 'Difference'), 'under', limit)
    leaderboard(right, 'Les plus surpayés', 'Ce que leur salaire a de trop selon le modèle',
                negotiated[negotiated['Difference'] < 0].nsmallest(5, 'Difference'), 'over', limit)
    leaderboard(third, 'Les rookies les plus rentables', "Ce qu'ils vaudraient en plus sur le marché",
                rookies[rookies['Difference'] > 0].nlargest(5, 'Difference'), 'rookie', limit)
    st.caption(f'Rond vide : salaire réel. Rond plein : estimation. Joueurs ayant disputé au moins {min_games(df)} matchs, '
               'hors contrats courts. '
               'Un contrat rookie couvre les quatre premières saisons des choix du premier tour de draft.')


def roster_section(players, limit):
    """Effectif d'une équipe : les contrats jugés d'abord, du plus sous-payé au plus surpayé."""
    judged = ~players['Rookie'] & ~players['Short_Deal']
    for name, title, note, mask in (
            ('juges', 'Contrats jugés', "Écart entre l'estimation et le salaire", judged),
            ('rookies', 'Contrats rookie', 'Salaire fixé par le rang de draft', players['Rookie']),
            ('courts', 'Contrats courts', 'Payés moins que le minimum annuel, non jugés', players['Short_Deal'])):
        part = players[mask].sort_values('Difference', ascending=False)
        if part.empty:
            continue
        st.html(ui.board_title(title, note))
        verdicts = [ui.verdict(p) for _, p in part.iterrows()]
        two_columns(name, part, [('' if name == 'courts' else ui.money(p['Difference'], signed=True), css)
                                 for (_, p), (_, css, _) in zip(part.iterrows(), verdicts)],
                    [ui.pay_track(p['Salary'], p['Predicted_Salary'], limit, color)
                     for (_, p), (_, _, color) in zip(part.iterrows(), verdicts)])


def team_tab(df, season):
    teams = team_balance(df)
    verdicts = teams.apply(lambda t: ui.team_verdict(t)[1], axis=1).value_counts()
    good, bad = verdicts.get('under', 0), verdicts.get('over', 0)
    st.subheader(f"{ui.count(good, 'équipe a bien dépensé', 'équipes ont bien dépensé')}, "
                 f"{ui.count(bad, 'a trop dépensé', 'ont trop dépensé')}, {len(teams) - good - bad} sont dans la marge")
    st.write("Pour chaque équipe, l'écart entre ce que valent ses contrats selon le modèle et ce qu'elle les paie. "
             'Les contrats rookie et les contrats courts ne comptent pas dans cet écart.')
    st.plotly_chart(ui.team_chart(teams), **CHART)
    mean = teams['Difference'].mean()
    if abs(mean) >= 5e6:
        # Le modèle voit toute la ligue trop haut ou trop bas : une partie des verdicts vient de là.
        relative = teams['Difference'] - mean
        st.write(f"**À lire avec prudence.** En {season}, le modèle estime les contrats de toute la ligue plus "
                 f"{'haut' if mean > 0 else 'bas'} que les salaires, de {ui.md_money(abs(mean))} par équipe en moyenne. "
                 f"Par rapport à cette moyenne (ligne pointillée), "
                 f"{ui.count((relative > teams['Margin']).sum(), 'équipe a bien dépensé', 'équipes ont bien dépensé')} et "
                 f"{ui.count((relative < -teams['Margin']).sum(), 'a trop dépensé', 'ont trop dépensé')}.")
    st.caption("Le trait autour de chaque point est la marge d'erreur de l'équipe : s'il touche zéro, on ne peut pas "
               'conclure. Ce classement décrit les contrats, il ne prouve pas qu’une équipe est mieux gérée : '
               'les mêmes contrats répartis au hasard donneraient des écarts aussi grands. '
               'Un joueur longtemps blessé est estimé bas et pèse sur son équipe.')

    names = sorted(teams['Team'], key=ui.team_name)
    if st.session_state.get('equipe') not in names:
        st.session_state['equipe'] = teams.at[0, 'Team']
    code = st.selectbox('Équipe', names, format_func=ui.team_name, key='equipe', persist_state='session')
    st.html(ui.team_card(teams[teams['Team'] == code].iloc[0], season))
    roster_section(df[df['Team'] == code], salary_limit(df['Salary'], df['Predicted_Salary']))
    st.caption('Un joueur transféré est compté dans sa dernière équipe de la saison, avec tout son salaire. '
               "Les joueurs qui n'ont disputé aucun match n'apparaissent pas : le total diffère de la masse salariale officielle.")


def keep_or(names, default, key):
    """Garde le joueur déjà choisi s'il figure dans la liste ; renvoie la position de celui par défaut."""
    if key in st.session_state and st.session_state[key] not in names:
        del st.session_state[key]
    return names.index(default) if default in names else 0


def similar_players(df, player, n=5):
    """Joueurs sous contrat négocié au profil le plus proche, chaque statistique ramenée à la même échelle.

    L'âge et les points comptent double : ce sont, avec le temps de jeu, les premiers critères d'une négociation.
    """
    weights = pd.Series({'Age': 2, 'MIN_3': 1, 'MP_3': 2, 'PTS_3': 2, 'AST_3': 1, 'ORB_3': 1, 'DRB_3': 1,
                         'TS%_3': 1, 'STL_3': 1, 'BLK_3': 1})
    pool = df[~df['Rookie'] & ~df['Short_Deal'] & (df['id'] != player['id'])]
    gaps = (pool[weights.index] - player[weights.index].astype(float)) / df[weights.index].std()
    return pool.loc[(gaps ** 2 * weights).sum(axis=1).nsmallest(n).index]


def player_tab(data, df, explanations, deals, season, default):
    names = sorted(df['Player'])
    start = keep_or(names, default, 'joueur')
    c1, c2 = st.container(key='duo_joueurs').columns(2, gap='medium')
    name = c1.selectbox('Joueur', names, start, key='joueur', format_func=ui.plain, bind='query-params')
    others = [n for n in names if n != name]
    if st.session_state.get('rival') and st.session_state['rival'] not in others:
        st.session_state['rival'] = None
    other = c2.selectbox('Comparer avec', others, index=None, placeholder='Autre joueur', format_func=ui.plain, key='rival',
                         bind='query-params')
    player = df[df['Player'] == name].iloc[0]
    if other:
        rival = df[df['Player'] == other].iloc[0]
        st.html(ui.versus([ui.player_card(p, season) for p in (player, rival)]))
        duel_section(df, player, rival)
        return
    st.html(ui.player_card(player, season))

    career = data[data['id'] == player['id']].sort_values('Season')
    deal = deals[(deals['id'] == player['id']) & (deals['Season'] == player['Season'])]
    left, right = st.columns([1.35, 1], gap='large')
    with left:
        st.subheader('Son salaire et sa valeur, saison par saison')
        st.plotly_chart(ui.career_chart(career, None if deal.empty else deal.iloc[0]), **CHART)
        if not deal.empty:
            deal, following = deal.iloc[0], season_label(player['Season'] + 1)
            text = (f"**Prochain contrat.** Le modèle de l'onglet Contrats prévoit {ui.md_money(deal['Forecast'])} pour {following}, "
                    f"à ± {ui.md_money(deal['Error'])} près")
            signed = player['Salary_Next_Year']
            st.write(text + ('.' if pd.isna(signed) else f". Il a obtenu {ui.md_money(signed)}."))
        st.caption('Une saison manque si le joueur n’a pas joué ou si son salaire est inconnu. '
                   "Pour chaque estimation, le modèle n’a appris que sur les salaires des saisons précédentes.")
    with right:
        st.subheader('Ceux qui lui ressemblent')
        similar = similar_players(df, player)
        player_list(right, 'proches', similar, dollars(similar['Salary'], 'ink'), [
            f'<div class="row-bottom">{int(p["Age"])} ans, {ui.decimal(p["PTS_3"])} points, {ui.decimal(p["AST_3"])} passes, '
            f'{ui.decimal(p["DRB_3"] + p["ORB_3"])} rebonds</div>' for _, p in similar.iterrows()])
        st.caption(f"Les cinq profils les plus proches sur trois saisons, hors contrats rookie. Leur salaire médian : "
                   f"{ui.md_money(similar['Salary'].median())}.")

    st.subheader("D'où vient cette estimation\xa0?")
    st.plotly_chart(ui.explanation_chart(player, explanations.loc[player['id']]), **CHART)
    st.caption("Chaque statistique est une moyenne sur trois saisons, la plus récente comptant le plus. Le point de départ "
               "est l'estimation moyenne du modèle. En bleu, ce qui augmente l'estimation ; en rouge, ce qui la réduit (valeurs SHAP). "
               'Ces contributions décrivent le raisonnement du modèle, pas la cause réelle du salaire.')

    st.subheader(f'Son profil {season} face aux autres joueurs du poste ({ui.POSITIONS[player["Pos"]].lower()})')
    ref = df[(df['Pos'] == player['Pos']) & (df['G'] >= min_games(df))]
    ranks = {f: ui.percentile(ref, player, f) for f in ui.ATTACK + ui.DEFENSE}
    left, right = st.columns(2, gap='large', vertical_alignment='center')
    left.plotly_chart(ui.radar_chart(name, {f: ranks[f] for f in RADAR}), **CHART)
    right.html(ui.stats_table(player, ranks))
    right.caption(f'Un rang de 80 signifie que le joueur égale ou dépasse 80 % des {len(ref)} joueurs du poste '
                  f'ayant disputé au moins {min_games(df)} matchs. ' + DEFENSE_NOTE)
    st.markdown(f"[Ses statistiques et ses salaires sur Basketball Reference]({SOURCE}/players/{player['id'][0]}/{player['id']}.html)")


def duel_section(df, a, b):
    """Deux joueurs comparés à toute la ligue, car ils ne jouent pas forcément au même poste."""
    ref = df[df['G'] >= min_games(df)]
    ranks = [{f: ui.percentile(ref, p, f) for f in ui.ATTACK + ui.DEFENSE} for p in (a, b)]
    gap = a['Predicted_Salary'] - b['Predicted_Salary']
    best, worst = (a, b) if gap > 0 else (b, a)
    if abs(gap) > (a['Margin'] ** 2 + b['Margin'] ** 2) ** .5:
        st.subheader(f"Selon le modèle, {best['Player']} vaut {ui.md_money(abs(gap))} de plus que {worst['Player']}")
    else:
        st.subheader('Selon le modèle, leurs valeurs sont trop proches pour les départager')
    left, right = st.columns(2, gap='large', vertical_alignment='center')
    left.plotly_chart(ui.radar_chart(a['Player'], {f: ranks[0][f] for f in RADAR},
                                     (b['Player'], {f: ranks[1][f] for f in RADAR})), **CHART)
    right.html(ui.duel_table(a, b, *ranks))
    right.caption(f'La longueur des barres donne le rang parmi les {len(ref)} joueurs de la ligue ayant disputé au moins '
                  f'{min_games(df)} matchs. En gras, le mieux classé des deux. ' + DEFENSE_NOTE)


def defense_tab(df, explanations, season):
    regulars = df[(df['G'] >= min_games(df)) & (df['MP'] >= MIN_MINUTES) & ~df['Short_Deal']]
    weight = {name: explanations[[f'{f}_3' for f in stats]].sum(axis=1).abs().mean()
              for name, stats in (('attack', ui.ATTACK), ('defense', ui.DEFENSE))}
    st.subheader(f"Dans les estimations, l'attaque pèse {ui.decimal(weight['attack'] / weight['defense'])} fois plus que la défense")
    st.write(f"En {season}, l'attaque fait varier l'estimation d'un joueur de {ui.md_money(weight['attack'])} en moyenne, "
             f"et la défense de {ui.md_money(weight['defense'])}. Le graphique situe chaque joueur : plus il est haut, "
             'mieux il défend ; plus il est à gauche, moins il coûte.')
    st.plotly_chart(ui.defense_chart(regulars), **CHART)

    st.subheader('Les 10 meilleurs défenseurs, par impact défensif')
    position = st.selectbox('Poste', [None, *ui.POSITIONS], key='poste_defense', persist_state='session',
                            format_func=lambda p: ui.POSITIONS.get(p, 'Tous les postes'))
    best = regulars[regulars['Pos'] == position] if position else regulars
    best = best.nlargest(10, 'DBPM')
    two_columns('defense', best, [(ui.format_stat(p, 'DBPM'), 'ink') for _, p in best.iterrows()],
                [ui.defender_line(p) for _, p in best.iterrows()])
    st.caption(f'Joueurs ayant disputé au moins {min_games(df)} matchs et {MIN_MINUTES} minutes par match, hors contrats courts. '
               + DEFENSE_NOTE)


def deals_tab(df, deals, scores, year, current):
    """Prévision du prochain contrat : vérifiée sur une saison passée, ouverte pour la saison en cours."""
    following = season_label(year + 1)
    view = df.merge(deals.drop(columns='Season'), on='id')
    total = scores['total']
    if year == current:
        view = view[view['G'] >= min_games(df)]
        st.subheader(f'{len(view)} joueurs attendent un contrat pour {following}')
        st.write('Un second modèle, entraîné seulement sur des contrats au moment de leur signature, prévoit ce que chacun peut '
                 'obtenir. Les montants sont au niveau du plafond salarial actuel : le prochain n’est pas encore fixé.')
        c1, c2 = st.container(key='duo_contrats').columns(2, gap='medium')
        position = c1.selectbox('Poste', [None, *ui.POSITIONS], key='poste_contrats', persist_state='session',
                                format_func=lambda p: ui.POSITIONS.get(p, 'Tous les postes'))
        kind = c2.selectbox('Joueurs', ['Tous', 'En fin de contrat rookie'], key='type_contrats', persist_state='session')
        if position:
            view = view[view['Pos'] == position]
        if kind != 'Tous':
            view = view[view['Rookie']]
        best = view.nlargest(16, 'Forecast')
        if best.empty:
            st.info('Aucun joueur ne correspond à ces filtres.')
        else:
            limit = salary_limit(best['Salary'], best['Forecast'] + best['Error'])
            two_columns('contrats', best, dollars(best['Forecast'], 'under'), [ui.forecast_track(p, limit) for _, p in best.iterrows()])
        st.caption(f'Rond vide : salaire actuel. Rond plein : contrat prévu. Bande claire : marge d’erreur, où tombent 7 contrats sur 10. Joueurs ayant disputé au '
                   f'moins {min_games(df)} matchs, sans salaire connu pour {following}. Certains ont une option ou '
                   'pourront prolonger avant l’été.')
        st.subheader('Peut-on s’y fier\xa0?')
        st.write(f"Sur les {total['all']['n']} nouveaux contrats des six dernières saisons, prévus sans connaître la suite :")
        errors, leavers = total['all'], total['leavers']
    else:
        errors, leavers = scores[str(year)]['all'], scores[str(year)]['leavers']
        st.subheader(f"{errors['n']} nouveaux contrats en {following}, prévus à {ui.md_money(errors['mae'])} près en moyenne")
        st.write(f'Un second modèle, entraîné seulement sur des contrats au moment de leur signature, prévoit le salaire {following} à '
                 f"partir de ce qu'on savait en {season_label(year)}. Voici ce que chaque joueur a vraiment obtenu.")

    st.html(ui.kpis([
        (ui.money(errors['mae']), 'd’erreur moyenne avec ce modèle'),
        (ui.money(errors['general']), 'avec le modèle des autres onglets'),
        (ui.money(errors['same']), 'en reconduisant le salaire actuel'),
    ]))
    if year == current:
        st.write(f"Les {leavers['n']} joueurs qui sortaient de leur contrat rookie sont les plus durs à prévoir : "
                 f"{ui.md_money(leavers['mae'])} d'erreur, contre {ui.md_money(leavers['general'])} avec l'autre modèle.")
        st.caption('Choisis une saison passée, en haut de la page, pour voir ces prévisions face aux contrats signés.')
        return

    only = st.toggle(f"Seulement les {leavers['n']} sorties de contrat rookie", key='sorties', persist_state='session')
    if only:
        view = view[view['Rookie_Year'] == 4]
        st.write(f"Erreur moyenne : {ui.md_money(leavers['mae'])}, contre {ui.md_money(leavers['general'])} avec l'autre modèle. "
                 'L’échantillon est petit : le résultat est une indication, pas une preuve.')
    chart = view.assign(Predicted_Salary=view['Forecast'], Margin=view['Error'], Difference=view['Forecast'] - view['Salary_Next_Year'])
    curve = view.sort_values('Forecast')
    st.plotly_chart(ui.salary_scatter(chart, 'Salary_Next_Year', f'Salaire obtenu en {following}',
                                      {'margin_x': curve['Forecast'].tolist(), 'margin_y': curve['Error'].tolist()},
                                      salary_limit(chart['Salary_Next_Year'], chart['Predicted_Salary']), market=False), **CHART)
    limit = salary_limit(chart['Salary_Next_Year'], chart['Predicted_Salary'])
    left, right = st.columns(2, gap='large')
    for place, title, note, part, css, color in (
            (left, 'Ils ont obtenu plus que prévu', 'Ce que la prévision a manqué', chart.nsmallest(5, 'Difference'), 'over', ui.OVER),
            (right, 'Ils ont obtenu moins que prévu', 'Ce que la prévision a de trop', chart.nlargest(5, 'Difference'), 'under', ui.UNDER)):
        place.html(ui.board_title(title, note))
        player_list(place, css, part, dollars(part['Difference'], css),
                    [ui.pay_track(p['Salary_Next_Year'], p['Predicted_Salary'], limit, color, ('Obtenu', 'prévu'))
                     for _, p in part.iterrows()])
    st.caption('Un nouveau contrat est repéré quand le salaire change plus que ne le permet un contrat en cours. Une signature '
               'à un salaire presque égal passe donc inaperçue. Certains joueurs avaient déjà signé pendant la saison.')


def five_section(df, season):
    st.subheader('Le meilleur cinq pour ton budget')
    st.write('Fixe un budget et impose les joueurs que tu veux. L’application cherche, parmi toutes les combinaisons, '
             'le cinq qui a la plus grande valeur estimée.')
    c1, c2 = st.columns([1.6, 1], gap='large', vertical_alignment='bottom')
    budget = c1.slider('Budget pour cinq joueurs (M$)', 15, 250, 100, 5, key='budget', persist_state='session')
    rookies = c2.toggle('Accepter les contrats rookie', key='avec_rookies', persist_state='session')
    pool = df[~df['Short_Deal'] & (df['G'] >= min_games(df)) & (rookies | ~df['Rookie'])]
    chosen = {}
    for place, post in zip(st.container(key='duo_cinq').columns(5), cinq.POSTS):
        options = pool[pool['Pos'] == post].sort_values('Player')
        key = f'cinq_{post}'
        if st.session_state.get(key) not in options['Player'].tolist():
            st.session_state[key] = None
        name = place.selectbox(ui.POSITIONS[post], options['Player'], index=None, placeholder='Au mieux', format_func=ui.plain, key=key,
                               persist_state='session')
        if name:
            chosen[post] = options.index[options['Player'] == name][0]
    five = cinq.best_five(pool, budget * 1e6, chosen)
    if five is None:
        st.warning('Aucun cinq ne tient dans ce budget. Augmente-le ou retire un joueur imposé.')
        return
    team = pool.loc[five]
    paid, value = team['Salary'].sum(), team['Predicted_Salary'].sum()
    left, right = st.columns([1.15, 1], gap='large', vertical_alignment='center')
    left.html(f'<div class="floor">{ui.court(team, "Le meilleur cinq pour ce budget", lambda p: ui.money(p["Salary"]))}</div>')
    right.html(f'<div class="big under">{ui.money(value)}<small>de valeur estimée, pour {ui.money(paid)} de salaires</small></div>')
    player_list(right, 'cinq', team, dollars(team['Salary'], 'ink'),
                [f'<div class="row-bottom">Estimé {ui.money(p["Predicted_Salary"])}, {int(p["Age"])} ans</div>'
                 for _, p in team.iterrows()])
    st.caption(f'Salaires et estimations {season}, joueurs ayant disputé au moins {min_games(df)} matchs. La valeur additionne cinq '
               'estimations individuelles : elle ignore l’entente entre joueurs, et favorise ceux que le modèle estime trop haut.')


WHAT_IF = {  # variable du modèle : (minimum, maximum, pas)
    'PTS_3': (0., 36., .1), 'AST_3': (0., 12., .1), 'MP_3': (5., 40., 1.), 'Matchs': (1., 82., 1.), 'Age': (18., 44., 1.),
    'TS%_3': (40., 75., .1), 'DRB_3': (0., 12., .1), 'ORB_3': (0., 6., .1), 'STL_3': (0., 3., .1), 'BLK_3': (0., 4., .1)}


def what_if_label(feature):
    return 'Matchs joués sur 82' if feature == 'Matchs' else ui.FEATURES[ui.base_stat(feature)]


def altered(player, columns, changes):
    """Variables du modèle après les changements demandés (différences avec la valeur de départ).

    Les totaux de minutes et de titularisations suivent les matchs joués et les minutes par match.
    """
    x = player[columns].fillna(0).astype(float).copy()
    minutes, games = max(x['MP_3'], 1), max(x['MIN_3'] / max(x['MP_3'], 1), 1)
    for feature, change in changes.items():
        if feature != 'Matchs':
            x[feature] += change / 100 if feature == 'TS%_3' else change
    more_games = (games + changes.get('Matchs', 0)) / games
    x['MIN_3'] *= more_games * max(x['MP_3'], 1) / minutes
    x['GS_3'] = min(x['GS_3'] * more_games, 82)
    return x


def simulator_section(df, columns, version, year, season, default):
    st.subheader('Et si ce joueur changeait de niveau\xa0?')
    st.write('Pars d’un vrai joueur, déplace les curseurs, et regarde comment son estimation réagit.')
    names = sorted(df['Player'])
    name = st.selectbox('Joueur de départ', names, keep_or(names, default, 'depart'), key='depart', format_func=ui.plain, persist_state='session')
    player = df[df['Player'] == name].iloc[0]
    model = load_models(version, year)[int(player['Fold'])]  # celui qui n'a jamais vu ce joueur
    cap = player['Cap']
    result = st.container(key='resultat')  # reste visible en haut de l'écran pendant les réglages
    left, right = st.columns([1.15, 1], gap='large')

    start = {f: float(player[f]) if f != 'Matchs' else player['MIN_3'] / max(player['MP_3'], 1) for f in WHAT_IF}
    start['TS%_3'] = 0 if np.isnan(start['TS%_3']) else start['TS%_3'] * 100
    prefix = f'si_{year}_{player["id"]}_'
    if left.button('Revenir au vrai joueur', icon=':material/undo:'):
        for f in WHAT_IF:
            st.session_state.pop(prefix + f, None)
    changes = {}
    places = left.container(key='duo_curseurs').columns(2, gap='large')
    for i, (f, (low, high, step)) in enumerate(WHAT_IF.items()):
        first = round(min(max(start[f], low), high), 1 if step < 1 else 0)
        value = places[i % 2].slider(what_if_label(f), low, high, first, step, key=prefix + f,
                                     format='%.1f' if step < 1 else '%.0f')
        if abs(value - first) > 1e-9:
            changes[f] = value - first

    def estimate(rows):
        return np.maximum(simulateur.predict(model, rows) * cap, 0)

    before = player['Predicted_Salary']
    after = float(estimate(altered(player, columns, changes))[0]) if changes else before
    gap = after - before
    css = 'ink' if abs(gap) < 5e4 else 'under' if gap > 0 else 'over'
    said = 'Estimation actuelle. Déplace un curseur.' if not changes else f'{ui.money(gap, signed=True)} par rapport au vrai {name}'
    result.html(f'<div class="big {css}">{ui.money(after)}<small>{said}</small></div>')
    with right:
        feature = st.selectbox('Voir l’effet de', list(WHAT_IF), format_func=what_if_label, key='effet', persist_state='session')
        low, high, _ = WHAT_IF[feature]
        grid = np.linspace(low, high, 80)
        rows = [altered(player, columns, {**changes, feature: v - start[feature]}) for v in grid]
        now = start[feature] + changes.get(feature, 0)
        st.plotly_chart(ui.what_if_chart(grid, estimate(np.array(rows)), (now, after), what_if_label(feature)), **CHART)
        near = df[~df['Rookie'] & ~df['Short_Deal'] & (df['id'] != player['id'])]
        near = near.loc[(near['Salary'] - after).abs().nsmallest(3).index, 'Player'].tolist()
        st.write(f'En {season}, {near[0]}, {near[1]} et {near[2]} gagnent à peu près ce montant.')
    st.caption('Chaque curseur règle une moyenne sur trois saisons. Le modèle répond par paliers, car il pose des questions du type '
               '« plus de 20 points ? ». Il décrit ce que la ligue a payé, pas ce qui ferait vraiment monter un salaire. '
               'Un profil qui n’existe pas en NBA donne une estimation peu fiable.')


def workshop_tab(df, columns, version, year, season, default):
    mode = st.segmented_control('Atelier', ['Meilleur cinq', 'Simulateur'], default='Meilleur cinq', required=True, key='outil',
                                label_visibility='collapsed', bind='query-params')
    if mode == 'Simulateur':
        simulator_section(df, columns, version, year, season, default)
    else:
        five_section(df, season)


def method_tab(df, explanations, metrics, history, deal_scores, year, current):
    """Le modèle expliqué simplement, son erreur, et l'origine des données."""
    season = season_label(year)
    past = history[(history['Season'] < year) & ~history['Rookie'] & ~history['Short_Deal']]
    first, last = season_label(past['Season'].min()), season_label(past['Season'].max())
    score = metrics[str(year)]

    st.subheader('Comment le modèle estime un salaire')
    st.html(f"""<ol class="steps">
<li><b>Il observe des contrats passés.</b> Pour {season}, il a appris sur {f'{len(past):,}'.replace(',', '&nbsp;')} salaires, de {first} à {last}. Les contrats
rookie, fixés par le rang de draft, et les contrats courts n'en font pas partie.</li>
<li><b>Il résume chaque joueur en {explanations.shape[1] - 1} chiffres</b> : son âge, son temps de jeu, son attaque et sa défense. Hors l'âge,
chaque chiffre est une moyenne sur trois saisons, où la plus récente compte le plus.</li>
<li><b>Il enchaîne des centaines de petits arbres de décision.</b> Chaque arbre pose quelques questions, par exemple « plus de 20 points par
match ? », et corrige l'erreur des précédents. Cette méthode s'appelle CatBoost.</li>
<li><b>Il raisonne en part du plafond salarial</b>, le budget que la ligue fixe chaque saison ({ui.money(df['Cap'].iloc[0])} en {season}).
La hausse générale des salaires n'est donc pas prise pour un progrès des joueurs.</li>
<li><b>Il ne connaît jamais la réponse.</b> Le joueur estimé est toujours absent des contrats qui ont servi à apprendre.</li>
</ol>""")

    st.subheader('Un second modèle pour les contrats à venir')
    every, leavers = deal_scores['total']['all'], deal_scores['total']['leavers']
    st.write('Un salaire en cours a souvent été négocié des années plus tôt. Pour l’onglet Contrats, un second modèle CatBoost '
             'n’apprend donc que sur des moments de signature : les statistiques d’une saison, puis le salaire du nouveau contrat la '
             f"saison suivante. Sur {every['n']} contrats jamais vus, son erreur est de {ui.md_money(every['mae'])}, contre "
             f"{ui.md_money(every['general'])} avec le premier modèle. Pour les {leavers['n']} sorties de contrat rookie, elle passe de "
             f"{ui.md_money(leavers['general'])} à {ui.md_money(leavers['mae'])}. Il utilise le salaire actuel, connu avant la signature.")

    left, right = st.columns(2, gap='large')
    with left:
        st.subheader("Ce qui pèse dans l'estimation")
        st.write(f"De combien chaque chiffre fait monter ou descendre l'estimation d'un joueur, en moyenne, en {season}. "
                 'En ocre, la défense.')
        st.html(ui.feature_weights(explanations))
    with right:
        st.subheader('De combien il se trompe')
        st.write(f"En {season}, l'estimation s'écarte en moyenne de {ui.md_money(score['mae'])} du vrai salaire. "
                 f"En donnant à tous le salaire moyen des saisons passées, l'écart serait de {ui.md_money(score['baseline_mae'])}.")
        st.html(ui.error_table(metrics, year))
        st.caption("Le modèle ne voit ni les blessures à venir, ni le marquage, ni la popularité d'un joueur. Un joueur qui "
                   'progresse vite est estimé trop bas, un joueur en déclin trop haut.')

    st.subheader("D'où viennent les données")
    salaries = (f'[contrats en cours]({SOURCE}/contracts/players.html)' if year == current
                else f'pages des équipes, à ouvrir depuis la [saison {season}]({SOURCE}/leagues/NBA_{year}.html)')
    st.markdown(f"""Toutes les données viennent de [Basketball Reference]({SOURCE}/). Voici les pages utilisées pour {season} :

- **Attaque et temps de jeu** : [moyennes par match]({SOURCE}/leagues/NBA_{year}_per_game.html)
- **Défense et réussite au tir** : [statistiques avancées]({SOURCE}/leagues/NBA_{year}_advanced.html) et [pour 100 possessions]({SOURCE}/leagues/NBA_{year}_per_poss.html)
- **Salaires** : {salaries}
- **Contrats rookie** : [draft {year - 1}]({SOURCE}/draft/NBA_{year - 1}.html) et les précédentes
- **Plafond salarial** : [historique]({SOURCE}/contracts/salary-cap-history.html)

Chaque fiche joueur renvoie aussi vers sa page d'origine. Le calcul complet est dans le [code du projet]({REPO}).""")
    own = df[['Player', 'Predicted_Salary', 'Margin']].sort_values('Predicted_Salary', ascending=False).astype(
        {'Predicted_Salary': 'int64', 'Margin': 'int64'}).set_axis(['Joueur', 'Estimation ($)', "Marge d'erreur ($)"], axis=1)
    st.download_button(f'Télécharger les estimations {season} (CSV)', own.to_csv(index=False, sep=';').encode('utf-8-sig'),
                       f'estimations-{season}.csv', 'text/csv', on_click='ignore')
    st.caption('Le fichier contient les résultats du modèle. Les statistiques et les salaires se consultent sur Basketball Reference, '
               "dont les [conditions](https://www.sports-reference.com/data_use.html) limitent la réutilisation des données.")


st.set_page_config(page_title='NBA Moneyball', page_icon='🏀', layout='wide')
st.html(ui.CSS)

version = tuple(f.stat().st_mtime for f in sorted(DATA.glob('*.*')))
data, shap_values, scores, history, deals, deal_scores = load_data(version)
years = sorted(data['Season'].unique().tolist(), reverse=True)
current = years[0]
header = st.container()

c1, c2 = st.columns([2, 1], gap='large', vertical_alignment='bottom')
year = c1.segmented_control('Saison', years, default=current, key='saison', required=True, bind='query-params',
                            format_func=season_label, wrap=True)
season = season_label(year)
df, metrics = data[data['Season'] == year].reset_index(drop=True), scores[str(year)]
c2.selectbox('Chercher un joueur', sorted(df['Player']), index=None, placeholder='Nom du joueur', format_func=ui.plain, key='recherche',
             on_change=open_search, icon=':material/search:')

regulars = df[~df['Rookie'] & (df['G'] >= min_games(df)) & ~df['Short_Deal']]
starters = regulars.sort_values('Difference', ascending=False).drop_duplicates('Pos')
with header:
    accueil.hero(starters, metrics, season, lambda: open_from('bandeau'), lambda: st.session_state.update(vue='À la une', jouer=True))
default = starters.iloc[0]['Player']  # le joueur le plus sous-payé de la saison
if year == current:
    st.caption(f"Saison en cours : les statistiques s'arrêtent à {df['G'].max()} matchs au plus, les estimations bougeront encore.")
else:
    st.caption(f"Saison passée : le modèle n'a appris que sur les saisons d'avant {season}, puis il est comparé aux vrais salaires.")

home, market, scout, team, contracts, defense, workshop, method = st.tabs(TABS, key='vue', bind='query-params', on_change='rerun')
if st.session_state.pop('remonter', False):
    # Le numéro change à chaque fois, sinon le navigateur ne relancerait pas le script.
    st.session_state['saut'] = st.session_state.get('saut', 0) + 1
    st.html(f"""<script>/* {st.session_state['saut']} */
        setTimeout(() => document.querySelector('.st-key-vue')?.scrollIntoView({{block: 'start'}}), 200)</script>""",
            unsafe_allow_javascript=True)
if st.session_state.pop('jouer', False):
    st.session_state['saut'] = st.session_state.get('saut', 0) + 1
    st.html(f"""<script>/* {st.session_state['saut']} */
        let essais = 0;
        const attente = setInterval(() => {{
            const jeu = document.querySelector('.game');
            if (jeu?.begin) {{ jeu.scrollIntoView({{block: 'start'}}); jeu.begin(); }}
            if (jeu?.begin || ++essais > 50) clearInterval(attente);
        }}, 100)</script>""", unsafe_allow_javascript=True)
# Seul l'onglet ouvert est calculé : la page répond plus vite.
if home.open:
    with home:
        home_tab(df, data[data['Season'] == year - 1], season, year == current)
if market.open:
    with market:
        market_tab(df, metrics, season)
if scout.open:
    with scout:
        player_tab(data, df, shap_values.loc[year], deals, season, default)
if team.open:
    with team:
        team_tab(df, season)
if contracts.open:
    with contracts:
        deals_tab(df, deals[deals['Season'] == year], deal_scores, year, current)
if defense.open:
    with defense:
        defense_tab(df, shap_values.loc[year], season)
if workshop.open:
    with workshop:
        workshop_tab(df, shap_values.columns.drop('Base').tolist(), version, year, season, default)
if method.open:
    with method:
        method_tab(df, shap_values.loc[year], scores, history, deal_scores, year, current)

st.html(ui.FOOTER)
