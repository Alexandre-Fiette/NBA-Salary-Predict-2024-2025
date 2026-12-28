"""Prépare nba_final.csv : une ligne par joueur, avec ses stats et ses salaires."""
import re
import unicodedata
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
FULL_YEAR_MIN = 1_157_153  # plus petit salaire annuel de la NBA en 2024-25
STATS_COLS = ['Player', 'Age', 'Pos', 'G', 'MP', 'PTS', 'TRB', 'AST', 'STL', 'BLK', 'FG%', '3P%']


def name_key(name):
    """Clé de rapprochement : sans accents, ponctuation ni suffixe (Jr., III...)."""
    text = unicodedata.normalize('NFKD', str(name))
    text = ''.join(c for c in text if not unicodedata.combining(c)).lower()
    text = re.sub(r"[.'’\-]", ' ', text)
    text = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', text)
    return ' '.join(text.split())


def repair_key(key, known_keys):
    """Retrouve un nom abîmé ('luka don?i?') si un seul joueur connu correspond."""
    if '?' not in key:
        return key
    pattern = re.compile(re.escape(key).replace(r'\?', '.'))
    matches = [k for k in known_keys if pattern.fullmatch(k)]
    return matches[0] if len(matches) == 1 else key


def parse_salary(series):
    """'$35,859,950 ' -> 35859950.0"""
    text = series.astype('string').str.replace(r'[$,\s]', '', regex=True)
    return pd.to_numeric(text, errors='coerce')


def one_salary_per_key(df, column):
    """Garde un salaire par joueur ; refuse de choisir entre deux montants différents."""
    df = df.dropna(subset=[column])
    amounts = df.groupby('key')[column].nunique()
    conflicts = amounts[amounts > 1].index.tolist()
    if conflicts:
        raise ValueError(f"Salaires contradictoires ({column}) : {conflicts}")
    return df.drop_duplicates('key')[['key', column]]


def rookie_contracts(base=BASE):
    """Choix du 1er tour 2021-2024 encore sous contrat rookie en 2024-25."""
    rookies = pd.read_csv(base / 'rookie_contracts.csv', encoding='utf-8')
    rookies = rookies[rookies['Active_2024_25'] == 1].copy()
    rookies['key'] = rookies['Player'].map(name_key)
    return rookies[['key', 'Draft_Year', 'Pick']]


def build_dataset(base=BASE):
    stats = pd.read_csv(base / 'stats.csv', encoding='utf-8')
    salaries = pd.read_csv(base / 'salaries.csv', encoding='utf-8')
    # Ce fichier vient d'Excel (cp1252) : certains accents y sont déjà devenus des '?'.
    future = pd.read_csv(base / 'salaries2025.csv', encoding='cp1252')

    # Joueur transféré : la première ligne (2TM, 3TM) est le total de sa saison,
    # et la dernière est l'équipe où il l'a terminée.
    last_team = stats.groupby('Player')['Team'].last()
    stats = stats.drop_duplicates('Player', keep='first')[STATS_COLS].copy()
    stats.insert(1, 'Team', stats['Player'].map(last_team))
    stats['key'] = stats['Player'].map(name_key)

    salaries['key'] = salaries['Player'].map(name_key)
    salaries['Salary'] = parse_salary(salaries['Salary'])

    known = set(stats['key'])
    future['key'] = future['Player'].map(name_key).map(lambda k: repair_key(k, known))
    future['Salary_Next_Year'] = parse_salary(future['2025-26'])

    df = stats.merge(one_salary_per_key(salaries, 'Salary'), on='key', validate='one_to_one')
    df = df.merge(one_salary_per_key(future, 'Salary_Next_Year'), on='key', how='left',
                  validate='one_to_one')
    df = df.merge(rookie_contracts(base), on='key', how='left', validate='one_to_one')
    df['Rookie'] = df['Draft_Year'].notna()
    # Sous le minimum annuel : contrat de 10 jours, two-way ou signé en cours de saison.
    df['Short_Deal'] = ~df['Rookie'] & (df['Salary'] < FULL_YEAR_MIN)
    return df.drop(columns='key').astype({'Draft_Year': 'Int64', 'Pick': 'Int64'})


if __name__ == '__main__':
    final = build_dataset()
    final.to_csv(BASE / 'nba_final.csv', index=False)
    print(f"✅ {len(final)} joueurs, dont {final['Salary_Next_Year'].notna().sum()} "
          "avec un salaire 2025-26.")
