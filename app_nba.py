"""NBA Moneyball : application Streamlit."""
import importlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import equipes
import ui

# Après une mise en ligne, le serveur peut garder l'ancienne version de ces modules en mémoire.
for module in (ui, equipes):
    stamp = Path(module.__file__).stat().st_mtime_ns
    if getattr(module, 'loaded_stamp', None) != stamp:
        importlib.reload(module)
        module.loaded_stamp = stamp
team_balance, season_label = equipes.team_balance, ui.season_label

DATA = Path(__file__).resolve().parent / 'donnees'
CHART = dict(width='stretch', config={'displayModeBar': False})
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
    except FileNotFoundError as e:
        st.error(f"Fichier manquant : {Path(e.filename).name}. "
                 "Lance import_saisons.py puis saisons.py.")
        st.stop()
    return df, explanations, metrics, history


def salary_limit(*columns):
    """Haut de l'échelle des graphiques, en dollars, arrondi aux 5 M$ supérieurs."""
    return (max(c.max() for c in columns) // 5e6 + 1) * 5e6


def min_games(df):
    """Équivalent de MIN_GAMES à ce stade de la saison."""
    return round(MIN_GAMES * df['G'].max() / 82)


def market_tab(df, metrics, season):
    limit = salary_limit(df['Salary'], df['Predicted_Salary'])
    with st.container(key='filtres'):
        c1, c2, c3, c4 = st.columns([1.3, 1.3, 1, 1], gap='medium')
        teams = c1.multiselect('Équipe', sorted(df['Team'].unique(), key=ui.team_name),
                               format_func=ui.team_name, placeholder='Toutes')
        positions = c2.multiselect('Poste', list(ui.POSITIONS), format_func=ui.POSITIONS.get, placeholder='Tous')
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
    st.plotly_chart(ui.salary_scatter(view, 'Salary', f'Salaire {season}', metrics, limit), **CHART)
    st.caption("Sur la diagonale, le salaire correspond au niveau du joueur sur trois saisons. Dans la bande grise, "
               "l'écart est trop faible pour conclure ; elle s'élargit avec le salaire, car le modèle se trompe plus "
               'sur les gros contrats. Un contrat rookie est fixé par le rang de draft. Un contrat court est payé '
               'moins que le minimum annuel.')

    regulars = view[(view['G'] >= min_games(df)) & ~view['Short_Deal']]
    negotiated, rookies = regulars[~regulars['Rookie']], regulars[regulars['Rookie']]
    left, right, third = st.columns(3, gap='large')
    left.html(ui.leaderboard('Les plus sous-payés', "Ce qu'il manque à leur salaire selon le modèle",
                             negotiated[negotiated['Difference'] > 0].nlargest(5, 'Difference'), 'under', limit))
    right.html(ui.leaderboard('Les plus surpayés', 'Ce que leur salaire a de trop selon le modèle',
                              negotiated[negotiated['Difference'] < 0].nsmallest(5, 'Difference'), 'over', limit))
    third.html(ui.leaderboard('Les rookies les plus rentables', "Ce qu'ils vaudraient en plus sur le marché",
                              rookies[rookies['Difference'] > 0].nlargest(5, 'Difference'), 'rookie', limit))
    st.caption(f'Rond vide : salaire réel. Rond plein : estimation. Joueurs ayant disputé au moins {min_games(df)} matchs, '
               'hors contrats courts. '
               'Un contrat rookie couvre les quatre premières saisons des choix du premier tour de draft.')


def team_tab(df, season):
    teams = team_balance(df)
    verdicts = teams.apply(lambda t: ui.team_verdict(t)[1], axis=1).value_counts()
    st.subheader(f"{verdicts.get('under', 0)} équipes ont bien dépensé, {verdicts.get('over', 0)} ont trop dépensé, "
                 f"{verdicts.get('fair', 0)} sont dans la marge")
    st.write("Pour chaque équipe, l'écart entre ce que valent ses contrats selon le modèle et ce qu'elle les paie. "
             'Les contrats rookie et les contrats courts ne comptent pas dans cet écart.')
    st.plotly_chart(ui.team_chart(teams), **CHART)
    mean = teams['Difference'].mean()
    if abs(mean) >= 5e6:
        # Le modèle voit toute la ligue trop haut ou trop bas : une partie des verdicts vient de là.
        relative = teams['Difference'] - mean
        st.write(f"**À lire avec prudence.** En {season}, le modèle estime les contrats de toute la ligue plus "
                 f"{'haut' if mean > 0 else 'bas'} que les salaires, de {ui.money(abs(mean))} par équipe en moyenne. "
                 f"Par rapport à cette moyenne (ligne pointillée), {(relative > teams['Margin']).sum()} équipes ont bien "
                 f"dépensé et {(relative < -teams['Margin']).sum()} ont trop dépensé.")
    st.caption("Le trait autour de chaque point est la marge d'erreur de l'équipe : s'il touche zéro, on ne peut pas "
               'conclure. Ce classement décrit les contrats, il ne prouve pas qu’une équipe est mieux gérée : '
               'les mêmes contrats répartis au hasard donneraient des écarts aussi grands. '
               'Un joueur longtemps blessé est estimé bas et pèse sur son équipe.')

    names = sorted(teams['Team'], key=ui.team_name)
    if st.session_state.get('equipe') not in names:
        st.session_state['equipe'] = teams.at[0, 'Team']
    code = st.selectbox('Équipe', names, format_func=ui.team_name, key='equipe')
    st.html(ui.team_card(teams[teams['Team'] == code].iloc[0], season))
    st.html(ui.roster_table(df[df['Team'] == code]))
    st.caption('Un joueur transféré est compté dans sa dernière équipe de la saison, avec tout son salaire. '
               "Les joueurs qui n'ont disputé aucun match n'apparaissent pas : le total diffère de la masse salariale officielle.")


def player_select(df, default, key):
    """Liste des joueurs de la saison ; garde le joueur choisi s'il y figure aussi."""
    names = sorted(df['Player'])
    if st.session_state.get(key) not in names:
        st.session_state[key] = default if default in names else df.loc[df['Predicted_Salary'].idxmax(), 'Player']
    return st.selectbox('Joueur', names, key=key)


def player_tab(df, explanations, season):
    name = player_select(df, 'Trey Murphy III', 'joueur')
    player = df[df['Player'] == name].iloc[0]
    st.html(ui.player_card(player, season))
    st.markdown(f"[Ses statistiques et ses salaires sur Basketball Reference]({SOURCE}/players/{player['id'][0]}/{player['id']}.html)")

    st.subheader("D'où vient cette estimation ?")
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


def defense_tab(df, explanations, season):
    regulars = df[(df['G'] >= min_games(df)) & (df['MP'] >= MIN_MINUTES) & ~df['Short_Deal']]
    weight = {name: explanations[[f'{f}_3' for f in stats]].sum(axis=1).abs().mean()
              for name, stats in (('attack', ui.ATTACK), ('defense', ui.DEFENSE))}
    st.subheader(f"Dans les estimations, l'attaque pèse {ui.decimal(weight['attack'] / weight['defense'])} fois plus que la défense")
    st.write(f"En {season}, l'attaque fait varier l'estimation d'un joueur de {ui.money(weight['attack'])} en moyenne, "
             f"et la défense de {ui.money(weight['defense'])}. Le graphique situe chaque joueur : plus il est haut, "
             'mieux il défend ; plus il est à gauche, moins il coûte.')
    st.plotly_chart(ui.defense_chart(regulars), **CHART)

    st.subheader('Les 15 meilleurs défenseurs')
    position = st.selectbox('Poste', [None, *ui.POSITIONS], key='poste_defense',
                            format_func=lambda p: ui.POSITIONS.get(p, 'Tous les postes'))
    best = regulars[regulars['Pos'] == position] if position else regulars
    st.html(ui.defender_table(best.nlargest(15, 'DBPM')))
    st.caption(f'Joueurs ayant disputé au moins {min_games(df)} matchs et {MIN_MINUTES} minutes par match, hors contrats courts. '
               + DEFENSE_NOTE)


def oracle_tab(df, metrics, year):
    """Saison passée : l'estimation face au premier salaire négocié des joueurs qui finissent leur contrat rookie."""
    season, following = season_label(year), season_label(year + 1)
    future = df[df['Salary_Next_Year'] > 0]
    leavers = future[future['Rookie_Year'] == 4]
    model_error = (leavers['Salary_Next_Year'] - leavers['Predicted_Salary']).abs().mean()
    naive_error = (leavers['Salary_Next_Year'] - leavers['Salary']).abs().mean()

    st.subheader('Le modèle a-t-il vu venir les premiers vrais contrats ?')
    st.write(f"En {following}, {len(leavers)} joueurs sortent de leur contrat rookie. Le modèle ne connaît que les "
             f"saisons d'avant {season}. Son estimation s'écarte en moyenne de {ui.money(model_error)} de leur nouveau "
             f"salaire, contre {ui.money(naive_error)} si l'on reprend leur salaire {season}.")
    st.plotly_chart(ui.salary_scatter(leavers, 'Salary_Next_Year', f'Salaire {following}', metrics,
                                      salary_limit(leavers['Salary_Next_Year'], leavers['Predicted_Salary']),
                                      n_labels=2, market=False), **CHART)
    st.caption("L'échantillon est petit : le résultat est une indication, pas une preuve. Les autres joueurs ne sont pas "
               f'dans ce test, car beaucoup avaient déjà signé leur contrat {following}.')

    st.subheader("L'évolution d'un joueur")
    name = player_select(future, 'Franz Wagner', 'oracle')
    p = future[future['Player'] == name].iloc[0]
    st.html(ui.salary_bars([(f'Salaire {season}', p['Salary'], ui.INK),
                            ('Estimation', p['Predicted_Salary'], ui.UNDER),
                            (f'Salaire {following}', p['Salary_Next_Year'], ui.INK)]))
    gap = p['Salary_Next_Year'] - p['Predicted_Salary']
    if abs(gap) <= p['Margin']:
        st.write(f"Le salaire {following} de {name} est proche de l'estimation, à {ui.money(abs(gap))} près.")
    else:
        st.write(f"Le salaire {following} de {name} est {'supérieur' if gap > 0 else 'inférieur'} de "
                 f"{ui.money(abs(gap))} à l'estimation.")


def forecast_tab(df, year):
    """Saison en cours : le résultat n'existe pas encore."""
    following = season_label(year + 1)
    unsigned = df[df['Salary_Next_Year'].isna() & (df['G'] >= min_games(df))]
    st.subheader(f'Que valent les joueurs sans contrat connu pour {following} ?')
    st.write(f"{len(unsigned)} joueurs ayant disputé au moins {min_games(df)} matchs n'ont pas de salaire connu pour {following}. "
             'Voici les 15 mieux estimés, au niveau des salaires de cette saison. '
             "Le vrai montant n'existe pas encore : cette prévision pourra être vérifiée quand ils signeront.")
    st.html(ui.free_agents(unsigned.nlargest(15, 'Predicted_Salary'), season_label(year)))


def method_tab(df, explanations, metrics, history, year, current):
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

    left, right = st.columns(2, gap='large')
    with left:
        st.subheader("Ce qui pèse dans l'estimation")
        st.write(f"De combien chaque chiffre fait monter ou descendre l'estimation d'un joueur, en moyenne, en {season}. "
                 'En ocre, la défense.')
        st.html(ui.feature_weights(explanations))
    with right:
        st.subheader('De combien il se trompe')
        st.write(f"En {season}, l'estimation s'écarte en moyenne de {ui.money(score['mae'])} du vrai salaire. "
                 f"En donnant à tous le salaire moyen des saisons passées, l'écart serait de {ui.money(score['baseline_mae'])}.")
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
               f"dont les [conditions](https://www.sports-reference.com/data_use.html) limitent la réutilisation des données.")


st.set_page_config(page_title='NBA Moneyball', page_icon='🏀', layout='wide')
st.html(ui.CSS)

data, shap_values, scores, history = load_data(tuple(f.stat().st_mtime for f in sorted(DATA.glob('*.*'))))
years = sorted(data['Season'].unique().tolist(), reverse=True)
current = years[0]
year = st.session_state.get('saison') or current
season = season_label(year)
df, metrics = data[data['Season'] == year].reset_index(drop=True), scores[str(year)]

regulars = df[~df['Rookie'] & (df['G'] >= min_games(df)) & ~df['Short_Deal']]
starters = regulars.sort_values('Difference', ascending=False).drop_duplicates('Pos')
st.html(ui.hero(starters, metrics, season))

st.segmented_control('Saison', years, default=current, key='saison', required=True,
                     format_func=lambda y: season_label(y) + (' (en cours)' if y == current else ''))
if year == current:
    st.write(f"**Prévision.** Le modèle a appris sur les saisons passées, et sur d'autres joueurs que celui qu'il estime. L'estimation tient compte des trois dernières saisons. Les statistiques {season} "
             f"s'arrêtent à {df['G'].max()} matchs au plus : les estimations bougeront d'ici la fin de la saison.")
else:
    st.write(f"**Vérification.** Le modèle a appris sur les saisons d'avant {season}, et sur d'autres joueurs "
             "que celui qu'il estime. Ses estimations sont ensuite comparées aux vrais salaires.")

market, team, defense, scout, oracle, method = st.tabs(
    ['Marché', 'Équipes', 'Défense', 'Fiche joueur', f'Oracle {season_label(year + 1)}', 'Méthode et données'])
with market:
    market_tab(df, metrics, season)
with team:
    team_tab(df, season)
with defense:
    defense_tab(df, shap_values.loc[year], season)
with scout:
    player_tab(df, shap_values.loc[year], season)
with oracle:
    if year == current:
        forecast_tab(df, year)
    else:
        oracle_tab(df, metrics, year)
with method:
    method_tab(df, shap_values.loc[year], scores, history, year, current)

st.html(ui.FOOTER)
