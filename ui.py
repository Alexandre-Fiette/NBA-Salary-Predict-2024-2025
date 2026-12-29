"""Mise en forme de l'application : styles, blocs HTML et graphiques."""
import unicodedata
from html import escape
from urllib.parse import quote

import numpy as np
import pandas as pd
import plotly.graph_objects as go

INK, MUTED, GRID = '#17181c', '#5f6068', '#e6e2dc'
UNDER, OVER, NEUTRAL, ROOKIE = '#1d4ed8', '#d4431c', '#a3a099', '#b7791f'
RIVAL = '#0f766e'  # second joueur d'une comparaison
FONT = 'Barlow, sans-serif'
TITLE_FONT = 'Barlow Condensed, Barlow, sans-serif'

TEAMS = {
    'ATL': 'Atlanta Hawks', 'BOS': 'Boston Celtics', 'BRK': 'Brooklyn Nets', 'CHI': 'Chicago Bulls',
    'CHO': 'Charlotte Hornets', 'CLE': 'Cleveland Cavaliers', 'DAL': 'Dallas Mavericks',
    'DEN': 'Denver Nuggets', 'DET': 'Detroit Pistons', 'GSW': 'Golden State Warriors',
    'HOU': 'Houston Rockets', 'IND': 'Indiana Pacers', 'LAC': 'LA Clippers', 'LAL': 'Los Angeles Lakers',
    'MEM': 'Memphis Grizzlies', 'MIA': 'Miami Heat', 'MIL': 'Milwaukee Bucks',
    'MIN': 'Minnesota Timberwolves', 'NOP': 'New Orleans Pelicans', 'NYK': 'New York Knicks',
    'OKC': 'Oklahoma City Thunder', 'ORL': 'Orlando Magic', 'PHI': 'Philadelphia 76ers',
    'PHO': 'Phoenix Suns', 'POR': 'Portland Trail Blazers', 'SAC': 'Sacramento Kings',
    'SAS': 'San Antonio Spurs', 'TOR': 'Toronto Raptors', 'UTA': 'Utah Jazz', 'WAS': 'Washington Wizards',
}
# Couleur principale (fond des fiches, texte blanc dessus) et couleur d'accent de chaque équipe.
TEAM_COLORS = {
    'ATL': ('#b3132b', '#fdb927'), 'BOS': ('#00693a', '#d9c08a'), 'BRK': ('#17181c', '#ffffff'),
    'CHI': ('#b80f35', '#17181c'), 'CHO': ('#1d1160', '#00a3b4'), 'CLE': ('#6f0f35', '#fdbb30'),
    'DAL': ('#00508c', '#b8c4ca'), 'DEN': ('#0e2240', '#fec524'), 'DET': ('#1d3f9c', '#e0364f'),
    'GSW': ('#1d428a', '#ffc72c'), 'HOU': ('#b80f35', '#c4ced4'), 'IND': ('#002d62', '#fdbb30'),
    'LAC': ('#12305c', '#e0364f'), 'LAL': ('#552583', '#fdb927'), 'MEM': ('#12173f', '#7d9fd3'),
    'MIA': ('#98002e', '#f9a01b'), 'MIL': ('#00471b', '#eee1c6'), 'MIN': ('#0c2340', '#78be20'),
    'NOP': ('#0c2340', '#c8a45c'), 'NYK': ('#005a9c', '#f58426'), 'OKC': ('#00679f', '#f47b4c'),
    'ORL': ('#0063a3', '#c4ced4'), 'PHI': ('#00559a', '#f0566f'), 'PHO': ('#1d1160', '#f08a3c'),
    'POR': ('#17181c', '#e8484c'), 'SAC': ('#4f2683', '#c4ced4'), 'SAS': ('#17181c', '#c4ced4'),
    'TOR': ('#a80f35', '#c4ced4'), 'UTA': ('#002b5c', '#f9a01b'), 'WAS': ('#002b5c', '#f0566f'),
}
POSITIONS = {'PG': 'Meneur', 'SG': 'Arrière', 'SF': 'Ailier', 'PF': 'Ailier fort', 'C': 'Pivot'}
FEATURES = {
    'Age': 'Âge', 'MIN': 'Minutes sur 82 matchs', 'GS': 'Titularisations sur 82', 'MP': 'Minutes par match',
    'PTS': 'Points', 'ORB': 'Rebonds offensifs', 'AST': 'Passes', 'TS%': 'Réussite au tir',
    'DRB': 'Rebonds défensifs', 'STL': 'Interceptions', 'BLK': 'Contres', 'DBPM': 'Impact défensif',
    'DRTG': 'Points encaissés',
}
ATTACK, DEFENSE = ['PTS', 'AST', 'ORB', 'TS%'], ['DRB', 'STL', 'BLK', 'DBPM', 'DRTG']
SIGNED = ('DBPM', 'DRTG')  # écarts à la moyenne de la ligue

# Demi-terrain : 1 pied = 10 unités. st.html retire les balises <svg>, d'où le fond CSS.
COURT_LINES = quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 470">'
    '<rect x="170" width="160" height="190" fill="#1b3a8f"/>'
    '<g fill="none" stroke="#fff" stroke-width="4">'
    '<path d="M2 0V470M498 0V470"/><rect x="170" y="-4" width="160" height="194"/>'
    '<path d="M190 190A60 60 0 0 0 310 190"/><path d="M190 190A60 60 0 0 1 310 190" stroke-dasharray="12 11"/>'
    '<path d="M30 0V142A237.5 237.5 0 0 0 470 142V0"/><path d="M190 470A60 60 0 0 1 310 470"/>'
    '<path d="M220 40H280"/><path d="M210 52A40 40 0 0 0 290 52"/></g>'
    '<circle cx="250" cy="52" r="9" fill="none" stroke="#d4431c" stroke-width="4"/></svg>')

# Maillot vu de face ; la couleur de l'équipe habille le col et les emmanchures.
JERSEY = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 130">'
          '<path d="M34 4C36 34 30 48 10 54L14 126H106L110 54C90 48 84 34 86 4L72 4C70 26 50 26 48 4Z" fill="#fff"/>'
          '<path d="M48 4C50 26 70 26 72 4M34 4C36 34 30 48 10 54M86 4C84 34 90 48 110 54M14 118H106" '
          'fill="none" stroke="COLOR" stroke-width="6"/></svg>')

CSS = """<style>
.stMainBlockContainer{max-width:1240px;padding-top:0;padding-bottom:3rem}
.stAppHeader{background:transparent}
.stTabs [data-baseweb=tab-list],.stTabs [role=tablist]{gap:1.75rem}
.stTabs [role=tab] p{font-size:1.1rem;font-weight:600}
.hero{position:relative;background:#dfae74;color:#17181c;box-shadow:0 0 0 100vmax #dfae74;clip-path:inset(0 -100vmax);
 display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);gap:2.5rem;align-items:end;margin-bottom:1rem}
/* Les lattes débordent par border-image : contrairement à un bloc plus large que l'écran, cela ne crée pas de défilement horizontal. */
.hero:before{content:"";position:absolute;inset:0;border:0 solid;border-image:
 repeating-linear-gradient(90deg,rgba(110,60,15,.16) 0 1px,rgba(255,240,210,.09) 1px 34px,rgba(110,60,15,.16) 34px 35px,transparent 35px 68px,rgba(110,60,15,.16) 68px 69px,transparent 69px 102px)
 0 fill/0/0 100vmax}
.hero>*{position:relative}
.hero-text{padding:4.5rem 0 2.5rem}
.hero h1{font:700 clamp(3rem,7vw,5.25rem)/.92 'Barlow Condensed',Barlow,sans-serif;margin:0 0 1.25rem;padding:0;letter-spacing:-.01em;color:inherit}
.hero p{font-size:1.2rem;line-height:1.45;max-width:30rem;margin:0 0 1.75rem}
.facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1.25rem;margin:0;padding:0;max-width:32rem}
.facts div{display:flex;flex-direction:column-reverse;justify-content:flex-end}
.hero .facts,.hero .facts div,.hero .facts dd,.hero .facts dt{margin-left:0!important;padding:0!important}
.facts dd{font:700 2.1rem/1 'Barlow Condensed',Barlow,sans-serif;margin:0}
.facts dt{font-size:.95rem;font-weight:500;margin-top:.2rem}
.court{list-style:none;margin:0;padding:0;position:relative;width:100%;aspect-ratio:500/470;background:url("data:image/svg+xml,COURT_LINES") center/100% 100% no-repeat}
.court li{position:absolute;margin:0;padding:0;transform:translate(-50%,-22px);display:flex;flex-direction:column;align-items:center;gap:5px}
.court i{font-style:normal;font-weight:600;font-size:1.05rem;width:44px;height:44px;border-radius:50%;background:#17181c;color:#fff;display:grid;place-items:center}
.court span{background:#fff;border-radius:5px;padding:.25rem .65rem;text-align:center;font-weight:600;line-height:1.25;white-space:nowrap}
.court b{display:block;color:#1d4ed8;font-weight:600}
.board h3{font:700 1.7rem/1.1 'Barlow Condensed',Barlow,sans-serif;margin:0 0 .35rem;padding:0}
.board p{color:#5f6068;font-size:.95rem;margin:0 0 .6rem}
.board ol{list-style:none;margin:0;padding:0}
.board li{margin:0;padding:.8rem 0;border-top:1px solid #e6e2dc}
.row-top{display:flex;justify-content:space-between;align-items:baseline;gap:1rem}
.row-top b{font-size:1.08rem;font-weight:600}
.row-top span{color:#5f6068;font-size:.92rem}
.row-top strong{font:700 1.4rem/1 'Barlow Condensed',Barlow,sans-serif;white-space:nowrap}
.track{position:relative;height:14px;margin:.45rem 7px .15rem}
.track:before{content:"";position:absolute;left:-7px;right:-7px;top:6px;height:2px;background:#e6e2dc}
.track i{position:absolute;display:block}
.track .link{top:5px;height:4px}
.track .dot{width:14px;height:14px;top:0;margin-left:-7px;border-radius:50%;border:3px solid #17181c;background:#fff}
.track .est{border:0}
.row-bottom{color:#5f6068;font-size:.92rem}
.under{color:#1d4ed8}.over{color:#c23a15}.fair{color:#5f6068}.ink{color:#17181c}.rookie{color:#8a5a12}
[data-testid=stCaptionContainer]{color:#5f6068!important;opacity:1!important}
[data-testid=stCaptionContainer] p{color:inherit;font-size:.95rem;line-height:1.5}
.banner{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:1.5rem 2.5rem;align-items:center;margin:.5rem 0;padding:1.75rem;
 border-radius:14px;color:#fff;background:radial-gradient(circle at 18% 130%,transparent 0 14rem,rgba(255,255,255,.13) 14rem calc(14rem + 3px),transparent calc(14rem + 3px)),
 radial-gradient(circle at 18% 130%,transparent 0 25rem,rgba(255,255,255,.09) 25rem calc(25rem + 3px),transparent calc(25rem + 3px)),var(--team)}
.who{display:flex;align-items:center;gap:1.5rem}
.jersey{flex:none;width:112px;aspect-ratio:120/130;background:center/contain no-repeat;display:grid;place-items:center;padding-top:28px;box-sizing:border-box;
 font:700 2.35rem/1 'Barlow Condensed',Barlow,sans-serif;color:var(--team)}
.banner h2{font:700 clamp(2.2rem,4.4vw,3.5rem)/.95 'Barlow Condensed',Barlow,sans-serif;margin:0 0 .6rem;padding:0;color:inherit;overflow-wrap:break-word}
.banner p{margin:0;font-size:1.05rem;line-height:1.45}
.paper{background:#fff;color:#17181c;border-radius:9px;padding:1.25rem 1.4rem}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;margin:.25rem 0 1rem;padding:0!important;border-top:1px solid #e6e2dc;border-bottom:1px solid #e6e2dc}
.kpis div{padding:1rem 1.25rem 1rem 0!important}
.kpis div,.kpis dd,.kpis dt{margin-left:0!important}
.kpis div:first-child{padding-left:0!important}
.kpis div+div{border-left:1px solid #e6e2dc;padding-left:1.25rem!important}
.kpis dd{font:700 2.5rem/1 'Barlow Condensed',Barlow,sans-serif;margin:0 0 .3rem;padding:0!important}
.kpis dt{padding:0!important;color:#5f6068;font-size:.98rem;line-height:1.35;font-weight:400}
.range{position:relative;height:16px;margin:.5rem 8px .2rem}
.range:before{content:"";position:absolute;left:-8px;right:-8px;top:7px;height:2px;background:#e6e2dc}
.range i{position:absolute;display:block}
.range .span{top:3px;height:10px;border-radius:5px;background:#c3d0f5}
.range .dot{width:16px;height:16px;top:0;margin-left:-8px;border-radius:50%;box-sizing:border-box;border:3px solid #17181c;background:#fff}
.range .est{border:0;background:#1d4ed8}
.duel{width:100%;border-collapse:collapse;table-layout:fixed}
.duel td,.duel th{padding:.55rem 0;border:0;border-bottom:1px solid #e6e2dc;font-size:1rem;font-weight:400;text-align:center}
.duel thead th{font:700 1.45rem/1.1 'Barlow Condensed',Barlow,sans-serif;vertical-align:bottom}
.versus{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
.versus .banner{grid-template-columns:minmax(0,1fr);align-content:space-between;padding:1.25rem;margin:.5rem 0}
.versus h2{font-size:clamp(1.9rem,3vw,2.6rem)}
.versus .jersey{width:84px;font-size:1.8rem;padding-top:22px}
.duel .n{width:27%}
.duel .v{width:15%;white-space:nowrap}
.duel .v.win{font-weight:600}
.duel .n{padding-left:.3rem;padding-right:.3rem}
.duel .b i{display:block;height:10px}
.duel .l i{margin-left:auto;background:#1d4ed8;border-radius:5px 0 0 5px}
.duel .r i{background:#0f766e;border-radius:0 5px 5px 0}
.duel .a{color:#1d4ed8}.duel .z{color:#0f766e}
[data-testid=stLayoutWrapper]:has(>.st-key-resultat){position:sticky;top:0;z-index:6}
.st-key-resultat{background:#fff;border-bottom:1px solid #e6e2dc;padding:.75rem 0}
.floor{background:#dfae74 repeating-linear-gradient(90deg,rgba(110,60,15,.16) 0 1px,rgba(255,240,210,.09) 1px 34px,rgba(110,60,15,.16) 34px 35px,transparent 35px 68px);
 border-radius:14px;overflow:hidden;padding:0 1rem}
.floor .court{max-width:520px;margin:0 auto}
.big{font:700 clamp(2.8rem,6vw,4.2rem)/1 'Barlow Condensed',Barlow,sans-serif}
.big small{font:500 1.05rem/1.3 Barlow,sans-serif;display:block;margin-top:.35rem}
[class*=st-key-ligne_]{border-top:1px solid #e6e2dc;padding-top:.35rem}
[class*=st-key-ligne_] button{min-height:44px;padding:0;text-align:left;justify-content:flex-start}
[class*=st-key-ligne_] button p{font-size:1.08rem}
[class*=st-key-ligne_] strong.amount{font:700 1.45rem/44px 'Barlow Condensed',Barlow,sans-serif;white-space:nowrap}
.verdict{font:700 1.9rem/1.1 'Barlow Condensed',Barlow,sans-serif;margin-bottom:.9rem}
.bars{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.55rem 1rem;align-items:center}
.bars span{font-size:1rem}
.bars div{display:flex;align-items:center;gap:.6rem;white-space:nowrap;font-weight:600}
.bars i{display:block;height:22px;border-radius:0 4px 4px 0}
.note{color:#5f6068;font-size:.95rem;margin-top:.8rem}
.stats{width:100%;border-collapse:collapse}
.stats th,.stats td{padding:.6rem 0;border:0;border-bottom:1px solid #e6e2dc;text-align:left;font-size:1rem}
.stats th{font-weight:500;color:#5f6068;font-size:.92rem}
.stats .n{text-align:right;font-weight:600;padding-right:1.25rem;white-space:nowrap}
.stats th.n{white-space:normal}
.stats .n small{display:block;color:#5f6068;font-size:.9rem;font-weight:400}
.stats .p{width:42%}
.stats .p div{display:flex;align-items:center;gap:.6rem}
.stats .p i{display:block;height:8px;background:#1d4ed8;border-radius:0 4px 4px 0;flex:none}
.roster .n:last-child{padding-right:0}
.stats .group{font:700 1.3rem/1.1 'Barlow Condensed',Barlow,sans-serif;color:#17181c;padding-top:1.1rem}
.steps{margin:0;padding:0 0 0 1.4rem;max-width:46rem}
.steps li{margin:0 0 .8rem;padding-left:.35rem;line-height:1.5}
.steps li::marker{font-weight:600;color:#1d4ed8}
.stats .now td{font-weight:600}
.season{white-space:nowrap}
.foot{border-top:1px solid #e6e2dc;padding-top:1.25rem;color:#5f6068;font-size:.95rem}
@media(max-width:760px){
 [data-testid=stHorizontalBlock]{gap:1rem}
 [class*=st-key-duo] [data-testid=stHorizontalBlock]{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem 1rem}
 [class*=st-key-duo] [data-testid=stColumn]{width:auto;min-width:0}
 .hero,.banner{grid-template-columns:minmax(0,1fr);gap:0}
 .hero-text{padding:3.5rem 0 1rem}.banner{gap:1.25rem}
 .hero p{font-size:1.08rem;margin-bottom:1.1rem}
 .hero .facts{gap:.9rem}.hero .facts dd{font-size:1.7rem}.hero .facts dt{font-size:.9rem;line-height:1.25}
 .versus{grid-template-columns:minmax(0,1fr);gap:0}.banner,.versus .banner{padding:1.1rem}.jersey{width:84px;font-size:1.8rem;padding-top:22px}.who{gap:1rem}.paper{padding:1rem}
 .kpis div{padding-right:.6rem!important}.kpis div+div{padding-left:.6rem!important}.kpis dd{font-size:1.75rem}.kpis dt{font-size:.9rem;line-height:1.25}
 .duel td{font-size:.92rem}.duel thead th{font-size:1.15rem;overflow-wrap:anywhere}.duel .v{width:18%}.duel .n{width:27%}
 .floor{padding:0;margin:0 -.25rem}
 .stTabs [role=tablist]{gap:0 1.1rem;flex-wrap:wrap}
 .stats .n{padding-right:.6rem}.stats .n small{white-space:normal}.stats .n:last-child{padding-right:0}
 .roster td{font-size:.95rem}
 .court i{width:36px;height:36px;font-size:.95rem}.court li{transform:translate(-50%,-18px);gap:3px}.court span{font-size:.92rem;padding:.15rem .5rem}
}
</style>""".replace('COURT_LINES', COURT_LINES)


def money(value, signed=False):
    """27668130 -> '27,7 M$' (espace insécable)"""
    text = f"{value / 1e6:+.1f}" if signed else f"{value / 1e6:.1f}"
    return text.replace('.', ',').replace('-', '−') + '\xa0M$'


def md_money(value, signed=False):
    """money pour un texte Markdown, où deux « $ » encadreraient une formule mathématique."""
    return money(value, signed).replace('$', '\\$')


def decimal(value, digits=1, signed=False):
    text = f"{value:{'+' if signed else ''}.{digits}f}"
    return text.replace('.', ',').replace('-', '−')


def plain(name):
    """'Nikola Jokić' -> 'Nikola Jokic', pour chercher un joueur sans taper les accents"""
    return ''.join(c for c in unicodedata.normalize('NFKD', name) if not unicodedata.combining(c))


def base_stat(feature):
    """'PTS_3' (niveau sur trois saisons) -> 'PTS'"""
    return feature.removesuffix('_3')


def season_label(year):
    """2025 -> '2024-25' (une saison est désignée par son année de fin)"""
    return f'{year - 1}-{year % 100:02d}'


def team_name(code):
    return TEAMS.get(code, code)


def team_nickname(code):
    """'LAL' -> 'Lakers', pour les graphiques étroits"""
    return 'Trail Blazers' if code == 'POR' else team_name(code).split()[-1]


def verdict(p):
    """Un écart n'est qualifié que s'il dépasse la marge d'erreur du modèle à ce niveau.

    Deux contrats ne sont pas jugés : le rookie, fixé par le rang de draft, et le contrat court,
    dont le salaire ne couvre pas une saison.
    """
    if p['Rookie']:
        return 'Contrat rookie', 'rookie', ROOKIE
    if p['Short_Deal']:
        return 'Contrat court, non jugé', 'fair', NEUTRAL
    if p['Difference'] > p['Margin']:
        return 'Sous-payé', 'under', UNDER
    if p['Difference'] < -p['Margin']:
        return 'Surpayé', 'over', OVER
    return 'Dans la marge d’erreur', 'fair', NEUTRAL


def team_verdict(t):
    """Même règle que pour un joueur, avec la marge d'erreur de l'équipe."""
    if t['Difference'] > t['Margin']:
        return 'Bien dépensé', 'under', UNDER
    if t['Difference'] < -t['Margin']:
        return 'Trop dépensé', 'over', OVER
    return 'Dans la marge d’erreur', 'fair', NEUTRAL


def format_stat(player, feature):
    value = player[feature]
    if pd.isna(value):
        return 'aucun tir'
    if '%' in feature:
        return decimal(value * 100) + ' %'
    stat = base_stat(feature)
    return decimal(value, 0 if stat in ('Age', 'MIN', 'GS') else 1, signed=stat in SIGNED)


def short_name(name):
    parts = [p for p in name.split()[1:] if p not in ('Jr.', 'Sr.', 'II', 'III', 'IV')]
    return ' '.join(parts) or name


# --- Bandeau ---------------------------------------------------------------

# Position de chaque poste sur le demi-terrain, en % (largeur, hauteur).
SPOTS = {'PG': (50, 74), 'SG': (18, 54), 'SF': (82, 54), 'PF': (80, 16), 'C': (42, 31)}


def court(five, label='Le joueur le plus sous-payé à chaque poste', caption=lambda p: f'manque {money(p["Difference"])}'):
    """Demi-terrain vu de dessus avec un joueur par poste (tracé dans COURT_LINES)."""
    players = ''
    for _, p in five.iterrows():
        x, y = SPOTS[p['Pos']]
        players += (
            f'<li style="left:{x}%;top:{y}%"><i>{p["Pos"]}</i><span>{escape(short_name(p["Player"]))}'
            f'<b>{caption(p)}</b></span></li>')
    return f'<ul class="court" aria-label="{label}">{players}</ul>'


def hero(five, metrics, season):
    ratio = metrics['baseline_mae'] / metrics['mae']
    return (
        '<section class="hero"><div class="hero-text"><h1>NBA Moneyball</h1>'
        f'<p>Voici le joueur le plus sous-payé à chaque poste. Ensemble, ils gagnent {money(five["Salary"].sum())}, '
        f'alors que leur niveau sur trois saisons, jusqu’en {season}, en vaut {money(five["Predicted_Salary"].sum())} selon le modèle.</p>'
        '<dl class="facts">'
        f'<div><dt>contrats jugés, sur {metrics["n_players"]}\xa0joueurs</dt><dd>{metrics["n_judged"]}</dd></div>'
        f'<div><dt>d’écart moyen avec le vrai salaire</dt><dd>{money(metrics["mae"])}</dd></div>'
        f'<div><dt>plus précis que le salaire moyen</dt><dd>{decimal(ratio)} fois</dd></div>'
        f'</dl></div>{court(five)}</section>')


# --- Blocs HTML -------------------------------------------------------------

def pay_track(paid, estimate, scale, color, words=('Payé', 'estimé')):
    """Salaire réel (rond vide) relié à l'estimation (rond plein), à l'échelle de tous les salaires."""
    a, b = paid / scale * 100, estimate / scale * 100
    return (f'<div class="track"><i class="link" style="left:{min(a, b):.1f}%;width:{abs(a - b):.1f}%;background:{color}"></i>'
            f'<i class="dot" style="left:{a:.1f}%"></i><i class="dot est" style="left:{b:.1f}%;background:{color}"></i></div>'
            f'<div class="row-bottom">{words[0]} {money(paid)}, {words[1]} {money(estimate)}</div>')


def board_title(title, note):
    return f'<div class="board"><h3>{title}</h3><p>{note}</p></div>'


def forecast_track(p, scale):
    """Prévision d'un contrat : salaire actuel (rond vide), estimation (rond plein) et marge (bande claire)."""
    def at(value):
        return min(max(value / scale * 100, 0), 100)
    low, high = max(p['Forecast'] - p['Error'], 0), p['Forecast'] + p['Error']
    return (f'<div class="range"><i class="span" style="left:{at(low):.1f}%;width:{at(high) - at(low):.1f}%"></i>'
            f'<i class="dot" style="left:{at(p["Salary"]):.1f}%"></i><i class="dot est" style="left:{at(p["Forecast"]):.1f}%"></i></div>'
            f'<div class="row-bottom">Payé {money(p["Salary"])} aujourd’hui, prévu entre {decimal(low / 1e6)} et {money(high)}</div>')


def kpis(items):
    """items : liste de (valeur, explication)."""
    return '<dl class="kpis">' + ''.join(f'<div><dd>{value}</dd><dt>{text}</dt></div>' for value, text in items) + '</dl>'


def salary_bars(items):
    """items : liste de (libellé, montant, couleur)."""
    top = max(value for _, value, _ in items)
    return '<div class="bars">' + ''.join(
        f'<span>{label}</span><div><i style="width:calc((100% - 5.5rem) * {value / top:.3f});background:{color}"></i>'
        f'{money(value)}</div>' for label, value, color in items) + '</div>'


def player_card(p, season):
    label, css, color = verdict(p)
    if css == 'rookie':
        note = (f"Choix n° {int(p['Pick'])} de la draft {int(p['Draft_Year'])} : son salaire est fixé par le barème rookie. "
                'L’estimation indique ce que ses statistiques vaudraient sur un contrat négocié.')
    elif p['Short_Deal']:
        note = 'Son salaire est inférieur au minimum annuel : il ne couvre qu’une partie de la saison, ou un contrat two-way.'
    elif css == 'fair':
        note = (f"L’écart ({money(abs(p['Difference']))}) est plus petit que la marge d’erreur à ce niveau "
                f"({money(p['Margin'])}) : on ne peut pas conclure.")
    else:
        note = f"L’écart dépasse la marge d’erreur du modèle à ce niveau de salaire ({money(p['Margin'])})."
    gap = '' if css in ('fair', 'rookie') else f' de {money(abs(p["Difference"]))}'
    return banner(p['Team'], p['Player'], f'{escape(team_name(p["Team"]))}<br>{POSITIONS[p["Pos"]]}, {int(p["Age"])} ans, '
                  f'{count(p["G"], "match", "matchs")}',
                  f'<div class="verdict {css}">{label}{gap}</div>'
                  + salary_bars([(f'Salaire {season}', p['Salary'], INK), ('Estimation', p['Predicted_Salary'], color)])
                  + f'<div class="note">{note}</div>')


def banner(team, title, subtitle, paper):
    """Bandeau aux couleurs de l'équipe : maillot et nom à gauche, chiffres sur fond blanc à droite."""
    color, accent = TEAM_COLORS.get(team, (INK, '#ffffff'))
    trim = color if accent == '#ffffff' else accent
    jersey = quote(JERSEY.replace('COLOR', trim))
    return (f'<section class="banner" style="--team:{color}"><div class="who">'
            f'<div class="jersey" aria-hidden="true" style="background-image:url(&quot;data:image/svg+xml,{jersey}&quot;)">{escape(team)}</div>'
            f'<div><h2>{escape(title)}</h2><p>{subtitle}</p></div></div><div class="paper">{paper}</div></section>')


def versus(cards):
    return f'<div class="versus">{"".join(cards)}</div>'


def count(n, singular, plural):
    return f'{int(n)} {singular if n < 2 else plural}'


def team_card(t, season):
    label, css, color = team_verdict(t)
    gap, margin = money(abs(t['Difference'])), money(t['Margin'])
    if css == 'fair':
        note = f'L’écart ({gap}) est plus petit que la marge d’erreur de l’équipe ({margin}) : on ne peut pas conclure.'
    else:
        note = f'L’écart dépasse la marge d’erreur de l’équipe ({margin}).'
        label += f' : {gap} de valeur en plus' if css == 'under' else f' de {gap}'
    if t['Rookies']:
        note += (f'<br>À part, {count(t["Rookies"], "contrat rookie coûte", "contrats rookie coûtent")} '
                 f'{money(t["Rookie_Salary"])}, pour une valeur estimée à {money(t["Rookie_Predicted"])}.')
    apart = [count(t['Judged'], 'contrat jugé', 'contrats jugés')]
    if t['Rookies']:
        apart.append(count(t['Rookies'], 'contrat rookie', 'contrats rookie'))
    if t['Short']:
        apart.append(count(t['Short'], 'contrat court', 'contrats courts'))
    return banner(t['Team'], team_name(t['Team']),
                  f'{count(t["Players"], "joueur", "joueurs")} en {season}<br>{", ".join(apart)}',
                  f'<div class="verdict {css}">{label}</div>'
                  + salary_bars([('Salaires jugés', t['Salary'], INK), ('Estimation', t['Predicted_Salary'], color)])
                  + f'<div class="note">{note}</div>')


def roster_table(players):
    """Effectif d'une équipe : les contrats jugés d'abord, du plus sous-payé au plus surpayé."""
    order = players.assign(Apart=players['Rookie'] + 2 * players['Short_Deal']).sort_values(
        ['Apart', 'Difference'], ascending=[True, False])
    rows = ''
    for _, p in order.iterrows():
        label, css, _ = verdict(p)
        gap = '' if p['Short_Deal'] else money(p['Difference'], signed=True)
        rows += (
            f'<tr><td><b>{escape(p["Player"])}</b><br>{POSITIONS[p["Pos"]]}, {count(p["G"], "match", "matchs")}</td>'
            f'<td class="n">{money(p["Salary"])}</td><td class="n">{money(p["Predicted_Salary"])}</td>'
            f'<td class="n"><span class="{css}">{gap}</span><small>{label}</small></td></tr>')
    return ('<table class="stats roster"><thead><tr><th>Joueur</th><th class="n">Salaire</th><th class="n">Estimation</th>'
            f'<th class="n">Écart</th></tr></thead><tbody>{rows}</tbody></table>')


def percentile(ref, p, feature):
    """Part des joueurs du même poste (en %) que ce joueur égale ou dépasse."""
    values = ref[feature].dropna()
    if pd.isna(p[feature]) or values.empty:
        return None
    # Points encaissés : moins il y en a, mieux c'est.
    return (values >= p[feature] if feature == 'DRTG' else values <= p[feature]).mean() * 100


def stats_table(p, percentiles):
    rows = ''
    for f, pct in percentiles.items():
        if f in (ATTACK[0], DEFENSE[0]):
            rows += f'<tr><td class="group" colspan="3">{"Attaque" if f == ATTACK[0] else "Défense"}</td></tr>'
        bar = '' if pct is None else f'<div><i style="width:{pct * 0.7:.0f}%"></i>{pct:.0f}</div>'
        rows += f'<tr><td>{FEATURES[f]}</td><td class="n">{format_stat(p, f)}</td><td class="p">{bar}</td></tr>'
    return ('<table class="stats"><thead><tr><th>Statistique</th><th class="n">Valeur</th>'
            f'<th class="p">Rang sur 100</th></tr></thead><tbody>{rows}</tbody></table>')


def defender_table(players):
    """Meilleurs défenseurs d'une saison, avec ce qu'ils coûtent."""
    rows = ''
    for _, p in players.iterrows():
        label, css, _ = verdict(p)
        rows += (
            f'<tr><td><b>{escape(p["Player"])}</b><br>{escape(p["Team"])}, {POSITIONS[p["Pos"]].lower()}<br>'
            f'{decimal(p["DRB"])} reb. déf., {decimal(p["STL"])} int., {decimal(p["BLK"])} ctr.</td>'
            f'<td class="n">{format_stat(p, "DBPM")}</td><td class="n">{format_stat(p, "DRTG")}</td>'
            f'<td class="n">{money(p["Salary"])}<small class="{css}">{label}</small></td></tr>')
    return ('<table class="stats roster"><thead><tr><th>Joueur</th><th class="n">Impact défensif</th>'
            f'<th class="n">Points encaissés</th><th class="n">Salaire</th></tr></thead><tbody>{rows}</tbody></table>')


FOOTER = ('<div class="foot">Conçu et développé par <b>Alexandre Fiette</b>. © 2025, tous droits réservés. '
          'Données issues de <a href="https://www.basketball-reference.com/">Basketball Reference</a>.</div>')


def feature_weights(explanations):
    """Effet moyen de chaque variable sur les estimations d'une saison, la plus forte d'abord."""
    weights = explanations.drop(columns='Base').abs().mean().sort_values(ascending=False)
    return salary_bars([(FEATURES[base_stat(f)], value, UNDER if base_stat(f) not in DEFENSE else ROOKIE)
                        for f, value in weights.items()])


def error_table(metrics, year):
    """Écart moyen du modèle pour chaque saison ; la saison affichée est en gras."""
    rows = ''.join(
        f'<tr{" class=now" if int(y) == year else ""}><td class="season">{season_label(int(y))}</td><td class="n">{m["n_judged"]}</td>'
        f'<td class="n">{money(m["mae"])}</td><td class="n">{money(m["baseline_mae"])}</td></tr>'
        for y, m in sorted(metrics.items(), reverse=True))
    return ('<table class="stats"><thead><tr><th>Saison</th><th class="n">Contrats jugés</th><th class="n">Écart du modèle</th>'
            f'<th class="n">Écart avec le salaire moyen</th></tr></thead><tbody>{rows}</tbody></table>')


def duel_table(a, b, ranks_a, ranks_b):
    """Deux joueurs face à face : la barre donne le rang dans la ligue, le gras le meilleur des deux."""
    rows = ''
    for f in ranks_a:
        left, right = ranks_a[f] or 0, ranks_b[f] or 0
        rows += (f'<tr><td class="v{" win" if left > right else ""}">{format_stat(a, f)}</td>'
                 f'<td class="b l"><i style="width:{left:.0f}%"></i></td><td class="n">{FEATURES[f]}</td>'
                 f'<td class="b r"><i style="width:{right:.0f}%"></i></td>'
                 f'<td class="v{" win" if right > left else ""}">{format_stat(b, f)}</td></tr>')
    return ('<table class="duel"><thead><tr>'
            f'<th class="a" colspan="2">{escape(a["Player"])}</th><th class="n"></th><th class="z" colspan="2">{escape(b["Player"])}</th>'
            f'</tr></thead><tbody>{rows}</tbody></table>')


# --- Graphiques -------------------------------------------------------------

def _style(fig, height, **layout):
    fig.update_layout(
        height=height, font=dict(family=FONT, size=14, color=INK), paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)', dragmode=False, margin=dict(l=0, r=10, t=10, b=0), separators=', ',
        hoverlabel=dict(bgcolor='#fff', bordercolor=INK, font=dict(family=FONT, size=14, color=INK)),
        legend=dict(orientation='h', y=1.02, yanchor='bottom', x=0, title=None, font=dict(size=14)), **layout)
    fig.update_xaxes(automargin=True, tickfont_color=MUTED, title_font=dict(color=MUTED, size=14), title_standoff=12)
    fig.update_yaxes(automargin=True, tickfont_color=MUTED, title_font=dict(color=MUTED, size=14), title_standoff=12)
    return fig


def rookie_ring(symbol):
    return symbol.endswith('-open')


def salary_scatter(df, x, x_title, metrics, limit, n_labels=3, market=True):
    """Salaire en abscisse, estimation en ordonnée, avec la marge d'erreur autour de l'égalité.

    market=False : graphique de l'Oracle, où tous les joueurs sont comparés.
    """
    top = limit / 1e6
    grid = np.array([0, *metrics['margin_x'], limit])
    levels = (grid / 1e6).tolist()
    margins = (np.interp(grid, metrics['margin_x'], metrics['margin_y']) / 1e6).tolist()
    gap = df['Predicted_Salary'] - df[x]
    fig = go.Figure()
    band_x = [e - m for e, m in zip(levels, margins)] + [e + m for e, m in zip(levels[::-1], margins[::-1])]
    fig.add_scatter(x=band_x, y=levels + levels[::-1], fill='toself', mode='none',
                    fillcolor='rgba(163,160,153,.18)', name='Marge d’erreur', hoverinfo='skip')
    fig.add_scatter(x=[0, top], y=[0, top], mode='lines', line=dict(color=MUTED, width=1, dash='dash'),
                    hoverinfo='skip', showlegend=False)
    none = pd.Series(False, index=df.index)
    rookie, short = (df['Rookie'], df['Short_Deal']) if market else (none, none)
    judged, mae = ~rookie & ~short, df['Margin']
    above, below = ('Sous-payé', 'Surpayé') if market else ('Estimé trop haut', 'Estimé trop bas')
    groups = [('Contrat rookie', rookie, ROOKIE, 'circle-open'),
              ('Contrat court', short, NEUTRAL, 'circle-open'),
              ('Dans la marge', judged & (gap.abs() <= mae), NEUTRAL, 'circle'),
              (above, judged & (gap > mae), UNDER, 'circle'),
              (below, judged & (gap < -mae), OVER, 'circle')]
    for name, mask, color, symbol in groups:
        part = df[mask]
        if part.empty:
            continue
        fig.add_scatter(
            x=part[x] / 1e6, y=part['Predicted_Salary'] / 1e6, mode='markers', name=name,
            marker=dict(size=10, color=color, symbol=symbol, opacity=.8,
                        line=dict(color=color if rookie_ring(symbol) else '#fff', width=2 if rookie_ring(symbol) else 1)),
            customdata=[[p, team_name(t), money(s), money(e)] for p, t, s, e in
                        zip(part['Player'], part['Team'], part[x], part['Predicted_Salary'])],
            hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]}<br>Salaire : %{customdata[2]}'
                          '<br>Estimation : %{customdata[3]}<extra></extra>')
    gap = gap[judged]
    for idx, dy in ((gap.nlargest(n_labels).index, 13), (gap.nsmallest(n_labels).index, -13)):
        for i in idx:
            if abs(gap[i]) > mae[i]:
                place = df.at[i, x] / 1e6 / top  # près d'un bord, le nom s'étend vers l'intérieur
                fig.add_annotation(x=df.at[i, x] / 1e6, y=df.at[i, 'Predicted_Salary'] / 1e6, yshift=dy,
                                   xanchor='right' if place > .9 else 'left' if place < .1 else 'center',
                                   xshift=8 if place > .9 else -6 if place < .1 else 0,
                                   text=escape(short_name(df.at[i, 'Player'])), showarrow=False,
                                   font=dict(size=13, color=INK))
    axis = dict(gridcolor=GRID, zeroline=False, ticksuffix=' M$', nticks=7, fixedrange=True)
    fig.update_xaxes(title=x_title, range=[-1, top], **axis)
    fig.update_yaxes(title='Estimation du modèle', range=[-1, max(top * .85, df['Predicted_Salary'].max() / 1e6 + 4)], **axis)
    return _style(fig, 540)


def team_chart(teams):
    """Un point par équipe : valeur estimée moins salaires, avec sa marge d'erreur."""
    names = teams['Team'].map(team_nickname)
    fig = go.Figure()
    fig.add_vline(x=0, line=dict(color=INK, width=1))
    fig.add_vline(x=teams['Difference'].mean() / 1e6, line=dict(color=MUTED, width=1, dash='dash'))
    labels = teams.apply(lambda t: team_verdict(t)[0], axis=1)
    for name, color in (('Bien dépensé', UNDER), ('Dans la marge d’erreur', NEUTRAL), ('Trop dépensé', OVER)):
        part = teams[labels == name]
        if part.empty:
            continue
        fig.add_scatter(
            x=part['Difference'] / 1e6, y=names[part.index], mode='markers', name=name,
            marker=dict(size=12, color=color),
            error_x=dict(array=part['Margin'] / 1e6, color=color, thickness=2, width=0),
            customdata=[(team_name(t['Team']), money(t['Salary']), money(t['Predicted_Salary']),
                         money(t['Difference'], signed=True), money(t['Margin'])) for _, t in part.iterrows()],
            hovertemplate='<b>%{customdata[0]}</b><br>Salaires jugés : %{customdata[1]}<br>Estimation : %{customdata[2]}'
                          '<br>Écart : %{customdata[3]}, à ± %{customdata[4]} près<extra></extra>')
    fig.add_scatter(x=[None], y=[None], mode='lines', name='Moyenne des équipes',
                    line=dict(color=MUTED, width=1, dash='dash'))
    for name, gap in zip(names, teams['Difference']):
        fig.add_annotation(x=1, xref='paper', xanchor='left', xshift=8, y=name, text=money(gap, signed=True),
                           showarrow=False, font=dict(size=13, color=INK))
    fig.update_yaxes(categoryorder='array', categoryarray=names.tolist(), range=[len(teams) - .4, -.6],
                     tickmode='linear', showgrid=False, tickfont_size=14, fixedrange=True)
    fig.update_xaxes(title='Valeur estimée moins salaires', gridcolor=GRID, zeroline=False, ticksuffix=' M$', nticks=6,
                     fixedrange=True)
    _style(fig, 860)
    fig.update_yaxes(tickfont_color=INK)
    fig.update_layout(margin_r=80)
    return fig


def defense_chart(df):
    """Salaire en abscisse, impact défensif en ordonnée, même code couleur que le marché."""
    fig = go.Figure()
    fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash='dash'))
    kinds = df.apply(lambda p: verdict(p)[1:], axis=1)
    for name, css, color in (('Contrat rookie', 'rookie', ROOKIE), ('Dans la marge', 'fair', NEUTRAL),
                             ('Sous-payé', 'under', UNDER), ('Surpayé', 'over', OVER)):
        part = df[[k[0] == css for k in kinds]]
        if part.empty:
            continue
        hollow = css == 'rookie'
        fig.add_scatter(
            x=part['Salary'] / 1e6, y=part['DBPM'], mode='markers', name=name,
            marker=dict(size=10, color=color, symbol='circle-open' if hollow else 'circle', opacity=.8,
                        line=dict(color=color if hollow else '#fff', width=2 if hollow else 1)),
            customdata=[(p['Player'], team_name(p['Team']), money(p['Salary']), format_stat(p, 'DBPM'),
                         format_stat(p, 'DRTG')) for _, p in part.iterrows()],
            hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]}<br>Salaire : %{customdata[2]}'
                          '<br>Impact défensif : %{customdata[3]}<br>Points encaissés : %{customdata[4]}<extra></extra>')
    for _, p in df.nlargest(4, 'DBPM').iterrows():
        fig.add_annotation(x=p['Salary'] / 1e6, y=p['DBPM'], yshift=14, text=escape(short_name(p['Player'])),
                           showarrow=False, font=dict(size=13, color=INK))
    axis = dict(gridcolor=GRID, zeroline=False, fixedrange=True)
    fig.update_xaxes(title='Salaire', ticksuffix=' M$', nticks=7, **axis)
    fig.update_yaxes(title='Impact défensif', **axis)
    return _style(fig, 460)


def explanation_chart(player, explanation):
    """Cascade : de l'estimation moyenne des saisons passées à l'estimation, statistique par statistique."""
    contrib = explanation.drop('Base')
    contrib = contrib.reindex(contrib.abs().sort_values(ascending=False).index)
    base, total = explanation['Base'], explanation.sum()
    fig = go.Figure(go.Waterfall(
        orientation='h',
        y=['Point de départ'] + [f'{FEATURES[base_stat(f)]} ({format_stat(player, f)})' for f in contrib.index]
          + ['Estimation'],
        x=[v / 1e6 for v in (base, *contrib, total)],
        measure=['absolute'] + ['relative'] * len(contrib) + ['total'],
        text=[money(base)] + ['≈ 0' if abs(c) < 5e4 else money(c, signed=True) for c in contrib] + [money(total)],
        textposition='outside', cliponaxis=False,
        increasing_marker_color=UNDER, decreasing_marker_color=OVER, totals_marker_color=INK,
        connector_line=dict(color=NEUTRAL, width=1), hovertemplate='%{y} : %{text}<extra></extra>'))
    fig.update_yaxes(autorange='reversed', showgrid=False, fixedrange=True)
    fig.update_xaxes(showgrid=False, showticklabels=False, zeroline=False, fixedrange=True)
    _style(fig, 560, showlegend=False)
    fig.update_yaxes(tickfont_color=INK)
    fig.update_layout(margin_r=60)
    return fig


def career_chart(rows, forecast=None):
    """Salaire et estimation d'un joueur, saison par saison ; forecast : prévision du prochain contrat."""
    seasons = [season_label(y)[2:] for y in rows['Season']]  # '26-27', pour tenir sur un téléphone
    salary, value, margin = rows['Salary'] / 1e6, rows['Predicted_Salary'] / 1e6, rows['Margin'] / 1e6
    fig = go.Figure()
    fig.add_scatter(x=seasons + seasons[::-1], y=[*(value + margin), *(value - margin).clip(lower=0)[::-1]], fill='toself',
                    mode='none', fillcolor='rgba(29,78,216,.12)', name='Marge d’erreur', hoverinfo='skip')
    fig.add_scatter(x=seasons, y=value, mode='lines+markers', name='Estimation', line=dict(color=UNDER, width=3),
                    marker=dict(size=9), text=[money(v * 1e6) for v in value], hovertemplate='Estimation : %{text}<extra></extra>')
    fig.add_scatter(x=seasons, y=salary, mode='lines+markers', name='Salaire', line=dict(color=INK, width=3, shape='hvh'),
                    marker=dict(size=9), text=[money(v * 1e6) for v in salary], hovertemplate='Salaire : %{text}<extra></extra>')
    if forecast is not None:
        seasons = [*seasons, season_label(int(forecast['Season']) + 1)[2:]]
        fig.add_scatter(x=seasons[-1:], y=[forecast['Forecast'] / 1e6], mode='markers', name='Contrat prévu',
                        marker=dict(size=13, color=ROOKIE, symbol='diamond'),
                        error_y=dict(array=[forecast['Error'] / 1e6], color=ROOKIE, thickness=2, width=6),
                        text=[money(forecast['Forecast'])], hovertemplate='Contrat prévu : %{text}<extra></extra>')
    fig.update_xaxes(type='category', categoryorder='array', categoryarray=seasons, showgrid=False, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, ticksuffix=' M$', nticks=6, rangemode='tozero', fixedrange=True)
    return _style(fig, 360, hovermode='x unified')


def what_if_chart(x, y, now, label):
    """Estimation quand une seule statistique change ; now : (valeur, estimation) du réglage actuel."""
    fig = go.Figure()
    fig.add_scatter(x=x, y=[v / 1e6 for v in y], mode='lines', line=dict(color=UNDER, width=3),
                    fill='tozeroy', fillcolor='rgba(29,78,216,.08)', text=[money(v) for v in y],
                    hovertemplate='%{x:.1f} : %{text}<extra></extra>', showlegend=False)
    fig.add_scatter(x=[now[0]], y=[now[1] / 1e6], mode='markers+text', marker=dict(size=14, color=INK),
                    text=[money(now[1])], textposition='top center', cliponaxis=False, hoverinfo='skip', showlegend=False)
    axis = dict(zeroline=False, fixedrange=True, nticks=7)
    fig.update_xaxes(title=label, showgrid=False, **axis)
    fig.update_yaxes(gridcolor=GRID, ticksuffix=' M$', range=[0, max(*y, now[1]) / 1e6 * 1.15 + 1], **axis)
    return _style(fig, 340)


def radar_chart(name, percentiles, rival=None):
    """Rang sur 100 dans chaque statistique ; rival : (nom, rangs) d'un second joueur."""
    labels = [FEATURES[f].replace(' ', '<br>', 1) for f in percentiles]  # deux lignes, pour les écrans étroits
    values = [v or 0 for v in percentiles.values()]
    fig = go.Figure()
    fig.add_scatterpolar(r=[50] * (len(labels) + 1), theta=labels + labels[:1], mode='lines',
                         line=dict(color=MUTED, width=1.5, dash='dash'), name='Joueur médian', hoverinfo='skip')
    fig.add_scatterpolar(r=values + values[:1], theta=labels + labels[:1], fill='toself', name=name,
                         line=dict(color=UNDER, width=2), fillcolor='rgba(29,78,216,.18)',
                         hovertemplate='%{theta} : %{r:.0f} sur 100<extra></extra>')
    fig.update_polars(bgcolor='rgba(0,0,0,0)',
                      radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75, 100], showticklabels=False,
                                      gridcolor=GRID, showline=False, ticks=''),
                      angularaxis=dict(gridcolor=GRID, linecolor=GRID, rotation=90, direction='clockwise'))
    if rival:
        values = [v or 0 for v in rival[1].values()]
        fig.add_scatterpolar(r=values + values[:1], theta=labels + labels[:1], fill='toself', name=rival[0],
                             line=dict(color=RIVAL, width=2, dash='dot'), fillcolor='rgba(15,118,110,.14)',
                             hovertemplate='%{theta} : %{r:.0f} sur 100<extra></extra>')
    _style(fig, 400)
    fig.update_layout(margin=dict(l=70, r=70, t=30, b=30), legend=dict(y=-.12, yanchor='top', x=.5, xanchor='center'))
    return fig
