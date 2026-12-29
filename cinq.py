"""Compose le meilleur cinq de départ pour un budget : un joueur par poste, la plus grande valeur estimée."""

POSTS = ('PG', 'SG', 'SF', 'PF', 'C')


def undominated(teams):
    """Écarte toute option pour laquelle une autre vaut au moins autant sans coûter plus cher."""
    kept, best = [], float('-inf')
    for team in sorted(teams, key=lambda t: (t[0], -t[1])):
        if team[1] > best:
            kept.append(team)
            best = team[1]
    return kept


def best_five(players, budget, chosen=None):
    """Indices du meilleur cinq, dans l'ordre de POSTS, ou None si aucun ne tient dans le budget.

    chosen : {poste: indice} des joueurs imposés. La solution est exacte : à chaque poste ajouté, seules les
    combinaisons dominées (plus chères et moins bonnes qu'une autre) sont oubliées, et elles ne peuvent pas gagner.
    """
    chosen = chosen or {}
    teams = [(0.0, 0.0, ())]
    for post in POSTS:
        options = players.loc[[chosen[post]]] if post in chosen else players[players['Pos'] == post]
        options = undominated(zip(options['Salary'], options['Predicted_Salary'], options.index))
        teams = undominated((cost + salary, value + estimate, five + (i,))
                            for cost, value, five in teams for salary, estimate, i in options
                            if cost + salary <= budget)
        if not teams:
            return None
    return list(teams[-1][2])
