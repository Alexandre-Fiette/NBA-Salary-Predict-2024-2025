"""Bilan de chaque équipe : ce que coûtent ses contrats face à ce que le modèle en estime."""
import numpy as np


def team_balance(df):
    """Une ligne par équipe pour une saison, de la meilleure dépense à la moins bonne.

    Seuls les contrats jugés comptent dans l'écart ; les contrats rookie sont totalisés à part.
    Marge : les erreurs du modèle sur deux joueurs se compensent en partie, on additionne donc
    les carrés de leurs erreurs typiques (Spread). Additionner les marges supposerait que le modèle se trompe partout dans le même sens.
    """
    judged = df[~df['Rookie'] & ~df['Short_Deal']]
    teams = judged.groupby('Team').agg(
        Judged=('id', 'size'), Salary=('Salary', 'sum'), Predicted_Salary=('Predicted_Salary', 'sum'),
        Difference=('Difference', 'sum'), Margin=('Spread', lambda m: np.sqrt((m ** 2).sum())))
    everyone, rookies = df.groupby('Team'), df[df['Rookie']].groupby('Team')
    teams['Players'] = everyone.size()
    teams['Short'] = everyone['Short_Deal'].sum()
    teams['Rookies'] = rookies.size()
    teams['Rookie_Salary'] = rookies['Salary'].sum()
    teams['Rookie_Predicted'] = rookies['Predicted_Salary'].sum()
    return teams.fillna(0).sort_values('Difference', ascending=False).reset_index()
