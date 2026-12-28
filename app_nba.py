"""NBA Moneyball : application Streamlit."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

import ui

BASE = Path(__file__).resolve().parent
CHART = dict(width='stretch', config={'displayModeBar': False})
ROOKIE_AGE = 22  # à cet âge, le salaire dépend surtout du contrat rookie
MIN_GAMES = 20   # pour figurer dans le cinq de départ et les comparaisons par poste


@st.cache_data
def load_data():
    try:
        df = pd.read_csv(BASE / 'nba_predictions.csv')
        explanations = pd.read_csv(BASE / 'nba_explanations.csv').set_index('Player')
        metrics = json.loads((BASE / 'metrics.json').read_text(encoding='utf-8'))
    except FileNotFoundError as e:
        st.error(f"Fichier manquant : {Path(e.filename).name}. "
                 "Lance data_prep_final.py puis ml_logic.py.")
        st.stop()
    return df, explanations, metrics


def market_tab(df, mae):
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

    under, over = (view['Difference'] > mae).sum(), (view['Difference'] < -mae).sum()
    st.subheader(f'{len(view)} joueurs : {under} semblent sous-payés, {over} surpayés' if len(view) > 1
                 else view['Player'].iloc[0])
    st.plotly_chart(ui.salary_scatter(view, 'Salary', 'Salaire 2024-25', mae, 60e6), **CHART)
    st.caption('Sur la diagonale, le salaire correspond aux statistiques. Dans la bande grise, '
               "l'écart est trop faible pour conclure.")

    experienced = view[view['Age'] > ROOKIE_AGE]
    left, right = st.columns(2, gap='large')
    left.html(ui.leaderboard('Les plus sous-payés',
                             experienced[experienced['Difference'] > 0].nlargest(5, 'Difference'), 'under', 60e6))
    right.html(ui.leaderboard('Les plus surpayés',
                              experienced[experienced['Difference'] < 0].nsmallest(5, 'Difference'), 'over', 60e6))
    st.caption(f'Rond vide : salaire réel. Rond plein : estimation. Ces deux listes excluent les joueurs de '
               f'{ROOKIE_AGE} ans et moins, souvent sous contrat rookie.')


def player_tab(df, explanations, mae):
    names = sorted(df['Player'])
    name = st.selectbox('Joueur', names, index=names.index('Trey Murphy III'), key='joueur')
    player = df[df['Player'] == name].iloc[0]
    st.html(ui.player_card(player, mae))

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


def oracle_tab(df, mae):
    future = df[df['Salary_Next_Year'] > 0]
    model_error = (future['Salary_Next_Year'] - future['Predicted_Salary']).abs().mean()
    naive_error = (future['Salary_Next_Year'] - future['Salary']).abs().mean()

    st.subheader("L'estimation annonce-t-elle le salaire de la saison suivante ?")
    st.write(f"Pas vraiment. Sur {len(future)} joueurs, l'estimation s'écarte en moyenne de "
             f"{ui.money(model_error)} du salaire 2025-26. Reprendre simplement le salaire 2024-25 donne "
             f"{ui.money(naive_error)}, car beaucoup de contrats étaient déjà signés.")
    st.plotly_chart(ui.salary_scatter(future, 'Salary_Next_Year', 'Salaire 2025-26', mae, 72e6), **CHART)

    st.subheader("L'évolution d'un joueur")
    names = sorted(future['Player'])
    name = st.selectbox('Joueur', names, index=names.index('Austin Reaves'), key='oracle')
    p = future[future['Player'] == name].iloc[0]
    st.html(ui.salary_bars([('Salaire 2024-25', p['Salary'], ui.INK),
                            ('Estimation', p['Predicted_Salary'], ui.UNDER),
                            ('Salaire 2025-26', p['Salary_Next_Year'], ui.INK)]))
    gap = p['Salary_Next_Year'] - p['Predicted_Salary']
    if abs(gap) <= mae:
        st.write(f"Le salaire 2025-26 de {name} est proche de l'estimation, à {ui.money(abs(gap))} près.")
    else:
        st.write(f"Le salaire 2025-26 de {name} est {'supérieur' if gap > 0 else 'inférieur'} de "
                 f"{ui.money(abs(gap))} à l'estimation.")


st.set_page_config(page_title='NBA Moneyball', page_icon='🏀', layout='wide')
st.html(ui.CSS)

data, shap_values, scores = load_data()
regulars = data[(data['Age'] > ROOKIE_AGE) & (data['G'] >= MIN_GAMES)]
starters = regulars.sort_values('Difference', ascending=False).drop_duplicates('Pos')
st.html(ui.hero(starters, scores))

market, scout, oracle = st.tabs(['Marché', 'Fiche joueur', 'Oracle 2025-26'])
with market:
    market_tab(data, scores['mae'])
with scout:
    player_tab(data, shap_values, scores['mae'])
with oracle:
    oracle_tab(data, scores['mae'])

st.html(ui.FOOTER)
