"""Télécharge les saisons depuis Basketball Reference et écrit donnees/saisons.csv.

Les pages sont gardées dans donnees/pages/ (non versionné) : une page déjà là n'est pas redemandée.
Pour actualiser la saison en cours, supprimer ses pages (stats, contrats) puis relancer.
Une saison est désignée par son année de fin (2025 pour 2024-25).
"""
import re
import time
import urllib.request
from html import unescape
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / 'donnees'
PAGES = DATA / 'pages'
SITE = 'https://www.basketball-reference.com'
DELAY = 3  # secondes entre deux pages, demandé par le robots.txt du site
FIRST, CURRENT = 2018, 2027
WEIGHTS = (5, 4, 3)  # poids de la saison, de la précédente et de celle d'avant dans le niveau récent
TEAMS = ('ATL BOS BRK CHI CHO CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK '
         'OKC ORL PHI PHO POR SAC SAS TOR UTA WAS').split()
STATS = {'age': 'Age', 'games': 'G', 'games_started': 'GS', 'mp_per_g': 'MP', 'pts_per_g': 'PTS', 'trb_per_g': 'TRB',
         'orb_per_g': 'ORB', 'drb_per_g': 'DRB', 'ast_per_g': 'AST', 'stl_per_g': 'STL', 'blk_per_g': 'BLK',
         'fg_pct': 'FG%', 'fg3_pct': '3P%'}
ADVANCED = {'mp': 'MIN', 'ts_pct': 'TS%', 'dbpm': 'DBPM'}  # minutes totales, adresse réelle, impact défensif
# Moyennes pondérées par les minutes, et totaux ramenés à une saison de 82 matchs.
RATES = ['MP', 'PTS', 'ORB', 'DRB', 'AST', 'TS%', 'STL', 'BLK', 'DBPM', 'DRTG']
VOLUMES = ['MIN', 'GS']
MINIMUM_SHARE = 0.0082  # le salaire annuel minimum d'un débutant vaut 0,823 % du plafond chaque saison


def page(name, path):
    """Contenu d'une page, téléchargée au besoin. Le site met certains tableaux en commentaire."""
    file = PAGES / name
    if not file.exists():
        PAGES.mkdir(parents=True, exist_ok=True)
        time.sleep(DELAY)
        with urllib.request.urlopen(f'{SITE}/{path}', timeout=60) as answer:
            file.write_bytes(answer.read())
    return file.read_text(encoding='utf-8').replace('<!--', '').replace('-->', '')


def read_table(html, table_id):
    """Lignes d'un tableau : {data-stat: texte}, avec l'identifiant du joueur dans 'id'."""
    table = re.search(rf'<table[^>]*id="{table_id}".*?</table>', html, re.S)
    if table is None:
        raise ValueError(f'Tableau introuvable : {table_id}')
    rows = []
    for line in re.findall(r'<tr.*?</tr>', table.group(0), re.S):
        cells = re.findall(r'<t[dh][^>]*data-stat="([^"]+)"[^>]*>(.*?)</t[dh]>', line, re.S)
        row = {stat: unescape(re.sub(r'<[^>]+>', '', text)).strip() for stat, text in cells}
        player = re.search(r'/players/\w/(\w+)\.html', line)
        if player:
            rows.append({**row, 'id': player.group(1)})
    return pd.DataFrame(rows)


def dollars(series):
    return pd.to_numeric(series.str.replace(r'[$,]', '', regex=True), errors='coerce')


def season_stats(year):
    """Statistiques d'une saison, défense comprise : trois tableaux du site, une ligne par joueur."""
    def table(name, path, table_id):
        return read_table(page(f'{name}_{year}.html', f'leagues/NBA_{year}_{path}.html'), table_id)

    raw = table('stats', 'per_game', 'per_game_stats')
    # Joueur transféré : la première ligne est son total, la dernière l'équipe où il a fini.
    last_team = raw.groupby('id')['team_name_abbr'].last()
    raw = raw.drop_duplicates('id')
    df = raw[['id']].assign(Season=year, Player=raw['name_display'], Team=raw['id'].map(last_team),
                            Pos=raw['pos'].str.split('-').str[0])
    for stat, column in STATS.items():
        df[column] = pd.to_numeric(raw[stat], errors='coerce')

    advanced = table('advanced', 'advanced', 'advanced').drop_duplicates('id').set_index('id')
    for stat, column in ADVANCED.items():
        df[column] = pd.to_numeric(df['id'].map(advanced[stat]), errors='coerce')
    # Points encaissés pour 100 possessions, face à la moyenne de la ligue : le jeu s'accélère d'année en année.
    possessions = table('poss', 'per_poss', 'per_poss').drop_duplicates('id').set_index('id')
    rating = pd.to_numeric(df['id'].map(possessions['def_rtg']), errors='coerce')
    known = rating.notna()
    df['DRTG'] = (rating - np.average(rating[known], weights=df.loc[known, 'MIN'])).round(1)
    return df


def recent_level(stats):
    """Ajoute le niveau du joueur sur trois saisons (colonnes _3), la plus récente pesant le plus.

    Un salaire se négocie sur plusieurs saisons : une blessure ou un début de saison ne suffisent pas à le fixer.
    Une moyenne compte chaque saison selon ses minutes. Un total (minutes, titularisations) compte zéro pour une
    saison manquée, sauf avant les débuts du joueur. Aucune saison future n'est utilisée.
    """
    keys = ['id', 'Season']
    length = stats.groupby('Season')['G'].transform('max')  # matchs joués par les équipes à ce stade
    debut = stats.groupby('id')['Season'].transform('min')
    table = stats[keys + RATES + VOLUMES].assign(Length=length).set_index(keys)
    top = {c: 0.0 for c in RATES + VOLUMES}
    bottom = dict(top)
    for back, weight in enumerate(WEIGHTS):
        old = table.reindex(pd.MultiIndex.from_arrays([stats['id'], stats['Season'] - back]))
        old.index = stats.index
        for c in RATES:
            w = (weight * old['MIN']).where(old[c].notna(), 0)
            top[c], bottom[c] = top[c] + (w * old[c]).fillna(0), bottom[c] + w
        # Une saison en cours pèse selon son avancement.
        w = weight * (length / 82 if back == 0 else (stats['Season'] - back >= debut).astype(float))
        for c in VOLUMES:
            top[c], bottom[c] = top[c] + w * (old[c] / old['Length'] * 82).fillna(0), bottom[c] + w
    return stats.assign(**{f'{c}_3': (top[c] / bottom[c]).round(3) for c in top})


def season_salaries(year):
    """Salaires de toutes les équipes. Un joueur peut y figurer dans plusieurs équipes."""
    parts = []
    for team in TEAMS:
        rows = read_table(page(f'team_{year}_{team}.html', f'teams/{team}/{year}.html'), 'salaries2')
        parts.append(rows.assign(Season=year, Team=team, Salary=dollars(rows['salary'])))
    return pd.concat(parts)[['id', 'Season', 'Team', 'Salary']]


def current_contracts():
    """Contrats en cours : salaire de la saison, et de la suivante si elle est déjà signée.

    Un joueur coupé puis signé ailleurs a une ligne par équipe, mais chacune donne déjà son total.
    """
    rows = read_table(page('players.html', 'contracts/players.html'), 'player-contracts').drop_duplicates('id')
    return rows.assign(Season=CURRENT, Team=rows['team_id'], Salary=dollars(rows['y1']),
                       Next=dollars(rows['y2']))[['id', 'Season', 'Team', 'Salary', 'Next']]


def first_round(first, last):
    parts = []
    for year in range(first, last + 1):
        rows = read_table(page(f'draft_{year}.html', f'draft/NBA_{year}.html'), 'stats')
        rows['Pick'] = pd.to_numeric(rows['pick_overall'], errors='coerce')
        parts.append(rows[rows['Pick'] <= 30].assign(Draft_Year=year))
    return pd.concat(parts)[['id', 'Draft_Year', 'Pick']]


def salary_caps():
    rows = re.findall(r'(\d{4})-\d{2}</a></t[hd]>.*?\$([\d,]+)',
                      page('salary-cap-history.html', 'contracts/salary-cap-history.html'), re.S)
    return {int(y) + 1: int(v.replace(',', '')) for y, v in rows}


def unique_names(df):
    """Deux homonymes la même saison : l'équipe les départage."""
    twins = df.duplicated(['Season', 'Player'], keep=False)
    df.loc[twins, 'Player'] += ' (' + df.loc[twins, 'Team'] + ')'
    return df


def rookie_contracts(salaries, picks):
    """Repère les contrats rookie : choix du 1er tour, quatre premières saisons payées.

    Le barème monte chaque saison : un salaire en baisse signale un contrat rompu ou
    une option refusée, donc un nouveau contrat.
    """
    df = salaries.merge(picks, on='id').sort_values(['id', 'Season'])
    # Première saison payée ; avant FIRST on ne la voit pas, on part alors de la draft.
    start = df.groupby('id')['Season'].transform('min')
    start = start.where(start > FIRST, df['Draft_Year'] + 1)
    in_window = (df['Season'] - start).between(0, 3)
    fell = df.groupby('id')['Salary'].diff() < 0
    broken = fell.astype(int).groupby(df['id']).cumsum() > 0
    df['Rookie_Year'] = df['Season'] - start + 1
    return df.loc[in_window & ~broken, ['id', 'Season', 'Draft_Year', 'Pick', 'Rookie_Year']]


def build():
    caps = salary_caps()
    seasons = range(FIRST, CURRENT + 1)
    contracts = current_contracts()
    paid = pd.concat([*(season_salaries(y) for y in seasons if y < CURRENT), contracts])
    paid = paid[paid['Salary'] > 0]
    # Plusieurs contrats dans la saison : on additionne ce que le joueur a touché.
    paid = paid.groupby(['id', 'Season'], as_index=False)['Salary'].sum()

    # Deux saisons de plus que la première estimable, pour connaître le passé de chaque joueur.
    df = recent_level(pd.concat([season_stats(y) for y in range(FIRST - 2, CURRENT + 1)], ignore_index=True))
    df = df[df['Season'] >= FIRST].reset_index(drop=True)
    df = unique_names(df).merge(paid[['id', 'Season', 'Salary']], on=['id', 'Season'], validate='one_to_one')
    rookies = rookie_contracts(paid, first_round(FIRST - 6, CURRENT - 1))
    df = df.merge(rookies, on=['id', 'Season'], how='left', validate='one_to_one')
    df['Rookie'] = df['Draft_Year'].notna()

    following = paid[['id', 'Season', 'Salary']].rename(columns={'Salary': 'Salary_Next_Year'})
    following['Season'] -= 1
    signed = contracts[['id', 'Season', 'Next']].rename(columns={'Next': 'Salary_Next_Year'})
    df = df.merge(pd.concat([following, signed]), on=['id', 'Season'], how='left', validate='one_to_one')

    df['Cap'] = df['Season'].map(caps)
    df['Short_Deal'] = ~df['Rookie'] & (df['Salary'] < MINIMUM_SHARE * df['Cap'])
    # Saisons raccourcies (2019-20, 2020-21) ou en cours : matchs ramenés à une saison de 82.
    df['G_82'] = (df['G'] / df.groupby('Season')['G'].transform('max') * 82).round(1)
    return df.astype({'Draft_Year': 'Int64', 'Pick': 'Int64', 'Rookie_Year': 'Int64'})


if __name__ == '__main__':
    final = build()
    DATA.mkdir(exist_ok=True)
    final.to_csv(DATA / 'saisons.csv', index=False)
    print(final.groupby('Season').agg(joueurs=('id', 'size'), rookies=('Rookie', 'sum'),
                                      courts=('Short_Deal', 'sum'), suivants=('Salary_Next_Year', 'count')))
