"""Chiffres marquants d'une saison, tirés des salaires et des estimations déjà calculés."""
import ui

MIN_MINUTES = 15  # par match : un prix du point n'a pas de sens pour un joueur qui ne joue presque pas
TOP = 20


def headlines(df, regulars, before):
    """Cartes de l'accueil. df : saison affichée ; regulars : joueurs classés ; before : saison précédente."""
    year = df['Season'].iloc[0]
    games = ui.games_in(year)
    cards = []

    def add(p, number, title, note):
        color, accent = ui.TEAM_COLORS.get(p['Team'], (ui.INK, '#ffffff'))
        cards.append(dict(name=p['Player'], team=p['Team'], color=color, accent=color if accent == '#ffffff' else accent,
                          number=number, title=title.format(p['Player']), note=note))

    rich = df.loc[df['Salary'].idxmax()]
    add(rich, ui.dollars(rich['Salary'] / games), 'pour un seul match de {}',
        f'Le plus gros salaire de la ligue : {ui.money(rich["Salary"])}, divisés par {games} matchs.')
    scorers = regulars[(regulars['MP'] >= MIN_MINUTES) & (regulars['PTS'] > 0)]
    price = scorers['Salary'] / games / scorers['PTS']
    dear, cheap = scorers.loc[price.idxmax()], scorers.loc[price.idxmin()]
    add(dear, ui.dollars(price.max()), 'le point marqué par {}',
        f'Le plus cher de la ligue : {ui.money(dear["Salary"])} pour {ui.decimal(dear["PTS"])} points par match.')
    add(cheap, ui.dollars(price.min()), 'le point marqué par {}',
        f'Le moins cher : {ui.decimal(cheap["PTS"])} points par match pour {ui.money(cheap["Salary"])}. '
        f'Avec le prix d’un point de {ui.short_name(dear["Player"])}, on en achète {price.max() / price.min():.0f}.')
    gain = df['Salary'] - df['id'].map(before.drop_duplicates('id').set_index('id')['Salary'])
    if gain.notna().any():
        p = df.loc[gain.idxmax()]
        add(p, ui.money(gain.max(), signed=True), 'de salaire en un an pour {}',
            f'De {ui.money(p["Salary"] - gain.max())} à {ui.money(p["Salary"])} : la plus forte hausse de la saison.')
    judged = regulars[~regulars['Rookie'] & ~regulars['Short_Deal']]
    p = judged.loc[judged['Difference'].idxmin()]
    add(p, ui.money(-p['Difference']), 'de trop pour {}, selon le modèle',
        f'Payé {ui.money(p["Salary"])}, estimé {ui.money(p["Predicted_Salary"])}, à ± {ui.money(p["Margin"])} près.')
    rookies = regulars[regulars['Rookie']]
    if len(rookies):
        p = rookies.loc[rookies['Difference'].idxmax()]
        add(p, ui.money(p['Difference']), 'd’économie grâce au contrat rookie de {}',
            f'Payé {ui.money(p["Salary"])}. Le modèle estime son niveau à {ui.money(p["Predicted_Salary"])}.')
    return cards


def balance(df):
    """Les TOP plus gros salaires et tous les plus petits qui, additionnés, ne les dépassent pas."""
    order = df.sort_values('Salary', ascending=False)
    rich = order.head(TOP)
    poor = order.iloc[TOP:][::-1]
    return rich, poor[poor['Salary'].cumsum() <= rich['Salary'].sum()]


def game_players(df, regulars, n=140):
    """Joueurs du jeu « Plus ou moins » : les mieux payés ou les mieux estimés, donc les plus connus."""
    pool = regulars[~regulars['Short_Deal']]
    pool = pool.loc[pool[['Salary', 'Predicted_Salary']].max(axis=1).nlargest(n).index]
    players = []
    for _, p in pool.iterrows():
        label, css, _ = ui.verdict(p)
        said = {'rookie': 'Contrat rookie : son rang de draft a fixé son salaire.',
                'fair': 'Le modèle juge ce salaire normal, à sa marge d’erreur près.'}.get(
                    css, f'Selon le modèle : {label.lower()} de {ui.money(abs(p["Difference"]))}.')
        color, accent = ui.TEAM_COLORS.get(p['Team'], (ui.INK, '#ffffff'))
        players.append(dict(
            name=p['Player'], team=p['Team'], color=color, accent=color if accent == '#ffffff' else accent,
            pay=int(p['Salary']), paid=ui.money(p['Salary']),
            line=f'{ui.POSITIONS[p["Pos"]]}, {int(p["Age"])} ans',
            stats=[[ui.decimal(p['PTS']), 'points'], [ui.decimal(p['TRB']), 'rebonds'], [ui.decimal(p['AST']), 'passes']],
            verdict=said))
    return players
