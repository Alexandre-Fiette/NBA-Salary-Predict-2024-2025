"""NBA Moneyball : application Streamlit."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import ui

BASE = Path(__file__).resolve().parent
CHART = dict(width='stretch', config={'displayModeBar': False})
LAST_ROOKIE_CLASS = 2021
MIN_GAMES = 20  # pour figurer dans les classements et les comparaisons par poste


@st.cache_data
def load_data(version):
    """version (date des fichiers) invalide le cache quand les données changent."""
    try:
        df = pd.read_csv(BASE / 'nba_predictions.csv')
        explanations = pd.read_csv(BASE / 'nba_explanations.csv').set_index('Player')
        metrics = json.loads((BASE / 'metrics.json').read_text(encoding='utf-8'))
    except FileNotFoundError as e:
        st.error(f"Fichier manquant : {Path(e.filename).name}. "
                 "Lance data_prep_final.py puis ml_logic.py.")
        st.stop()
    return df, explanations, metrics


def market_tab(df, metrics):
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
    st.plotly_chart(ui.salary_scatter(view, 'Salary', 'Salaire 2024-25', metrics, 60e6), **CHART)
    st.caption('Sur la diagonale, le salaire correspond aux statistiques. Dans la bande grise, '
               "l'écart est trop faible pour conclure ; elle s'élargit avec le salaire, car le modèle se trompe plus "
               'sur les gros contrats. Un contrat rookie est fixé par le rang de draft. Un contrat court est payé '
               'moins que le minimum annuel.')

    regulars = view[(view['G'] >= MIN_GAMES) & ~view['Short_Deal']]
    negotiated, rookies = regulars[~regulars['Rookie']], regulars[regulars['Rookie']]
    left, right, third = st.columns(3, gap='large')
    left.html(ui.leaderboard('Les plus sous-payés', "Ce qu'il manque à leur salaire selon le modèle",
                             negotiated[negotiated['Difference'] > 0].nlargest(5, 'Difference'), 'under', 60e6))
    right.html(ui.leaderboard('Les plus surpayés', 'Ce que leur salaire a de trop selon le modèle',
                              negotiated[negotiated['Difference'] < 0].nsmallest(5, 'Difference'), 'over', 60e6))
    third.html(ui.leaderboard('Les rookies les plus rentables', "Ce qu'ils vaudraient en plus sur le marché",
                              rookies[rookies['Difference'] > 0].nlargest(5, 'Difference'), 'rookie', 60e6))
    st.caption(f'Rond vide : salaire réel. Rond plein : estimation. Joueurs ayant disputé au moins {MIN_GAMES} matchs, '
               'hors contrats courts. '
               'Un contrat rookie couvre les quatre premières saisons des choix du premier tour de draft.')


def player_tab(df, explanations):
    names = sorted(df['Player'])
    name = st.selectbox('Joueur', names, index=names.index('Trey Murphy III'), key='joueur')
    player = df[df['Player'] == name].iloc[0]
    st.html(ui.player_card(player))

    st.subheader("D'où vient cette estimation ?")
    st.plotly_chart(ui.explanation_chart(player, explanations.loc[name]), **CHART)
    st.caption("En bleu, ce qui augmente l'estimation ; en rouge, ce qui la réduit (valeurs SHAP). "
               'Ces contributions décrivent le raisonnement du modèle, pas la cause réelle du salaire.')

    st.subheader(f'Son profil face aux autres joueurs du poste ({ui.POSITIONS[player["Pos"]].lower()})')
    ref = df[(df['Pos'] == player['Pos']) & (df['G'] >= MIN_GAMES)]
    ranks = {f: ui.percentile(ref, player, f) for f in ['PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']}
    left, right = st.columns(2, gap='large', vertical_alignment='center')
    left.plotly_chart(ui.radar_chart(name, dict(list(ranks.items())[:5])), **CHART)
    right.html(ui.stats_table(player, ranks))
    right.caption(f'Un rang de 80 signifie que le joueur égale ou dépasse 80 % des {len(ref)} joueurs du poste '
                  f'ayant disputé au moins {MIN_GAMES} matchs.')


def oracle_tab(df, metrics):
    future = df[df['Salary_Next_Year'] > 0]
    # Draftés en 2021 : leur contrat rookie se termine, 2025-26 est leur premier salaire négocié.
    leavers = future[future['Draft_Year'] == LAST_ROOKIE_CLASS]
    model_error = (leavers['Salary_Next_Year'] - leavers['Predicted_Salary']).abs().mean()
    naive_error = (leavers['Salary_Next_Year'] - leavers['Salary']).abs().mean()

    st.subheader('Le modèle a-t-il vu venir les premiers vrais contrats ?')
    st.write(f"En 2025-26, {len(leavers)} joueurs draftés en {LAST_ROOKIE_CLASS} sortent de leur contrat rookie. Le modèle "
             f"n'a appris ni leur salaire ni celui des autres rookies. Son estimation s'écarte en moyenne de "
             f"{ui.money(model_error)} de leur nouveau salaire, contre {ui.money(naive_error)} si l'on "
             "reprend leur salaire 2024-25.")
    st.plotly_chart(ui.salary_scatter(leavers, 'Salary_Next_Year', 'Salaire 2025-26', metrics, 55e6,
                                      n_labels=2, market=False), **CHART)
    st.caption("L'échantillon est petit : le résultat est encourageant, pas définitif. Les autres joueurs ne sont pas "
               'dans ce test, car beaucoup avaient déjà signé leur contrat 2025-26.')

    st.subheader("L'évolution d'un joueur")
    names = sorted(future['Player'])
    name = st.selectbox('Joueur', names, index=names.index('Franz Wagner'), key='oracle')
    p = future[future['Player'] == name].iloc[0]
    st.html(ui.salary_bars([('Salaire 2024-25', p['Salary'], ui.INK),
                            ('Estimation', p['Predicted_Salary'], ui.UNDER),
                            ('Salaire 2025-26', p['Salary_Next_Year'], ui.INK)]))
    gap = p['Salary_Next_Year'] - p['Predicted_Salary']
    if abs(gap) <= p['Margin']:
        st.write(f"Le salaire 2025-26 de {name} est proche de l'estimation, à {ui.money(abs(gap))} près.")
    else:
        st.write(f"Le salaire 2025-26 de {name} est {'supérieur' if gap > 0 else 'inférieur'} de "
                 f"{ui.money(abs(gap))} à l'estimation.")


st.set_page_config(page_title='NBA Moneyball', page_icon='🏀', layout='wide')
st.html(ui.CSS)

data, shap_values, scores = load_data(tuple(f.stat().st_mtime for f in sorted(BASE.glob('nba_*.csv')) + sorted(BASE.glob('metrics.json'))))
regulars = data[~data['Rookie'] & (data['G'] >= MIN_GAMES) & ~data['Short_Deal']]
starters = regulars.sort_values('Difference', ascending=False).drop_duplicates('Pos')
st.html(ui.hero(starters, scores))

market, scout, oracle = st.tabs(['Marché', 'Fiche joueur', 'Oracle 2025-26'])
with market:
    market_tab(data, scores)
with scout:
    player_tab(data, shap_values)
with oracle:
    oracle_tab(data, scores)

st.html(ui.FOOTER)
