"""Composants animés de l'accueil : cartes de chiffres marquants et jeu « Plus ou moins ».

Tout se joue dans le navigateur, sans relancer l'application ; seul le clic sur un joueur revient à Python.
"""
from html import escape

import streamlit as st

import ui

COMMON_JS = """
const roll = t => '<span class="roll">' + [...t].map((c, i) => /\\d/.test(c) ? `<i style="--d:${c};--i:${i}">${c}</i>` : c).join('') + '</span>';
const jersey = (p) => `<div class="jersey" aria-hidden="true" style="background-image:url(&quot;${SHIRT.replace('COLOR', encodeURIComponent(p.accent))}&quot;)">${p.team}</div>`;
const SHIRT = 'data:image/svg+xml,' + encodeURIComponent(`JERSEY`);
""".replace('JERSEY', ui.JERSEY)

CARDS_JS = COMMON_JS + """
export default function({data, parentElement, setTriggerValue}) {
  const box = parentElement.querySelector('.cards');
  box.onclick = e => { const c = e.target.closest('button'); if (c) setTriggerValue('open', c.dataset.name); };
  const sign = JSON.stringify(data);
  if (box.sign === sign) return;
  box.sign = sign;
  box.innerHTML = data.map((c, i) => `<button type="button" class="card" data-name="${c.name}" style="--team:${c.color};--n:${i}">
    ${jersey(c)}<strong>${roll(c.number)}</strong><b>${c.title}</b><span>${c.note}</span></button>`).join('');
  box.scrollLeft = 0;
}
"""

GAME_JS = COMMON_JS + """
export default function({data, parentElement, setTriggerValue}) {
  const box = parentElement.querySelector('.game');
  box.send = name => setTriggerValue('open', name);
  if (box.season === data.season) return;
  box.season = data.season;
  const key = 'moneyball-record';
  let best = 0;
  try { best = +localStorage.getItem(key) || 0; } catch {}
  let deck = [], left, right, streak = 0, asked = true;
  const draw = other => {
    // Deux salaires trop proches rendraient la question injouable.
    for (let turn = 0; turn < 2; turn++) {
      const i = deck.findIndex(p => !other || (p.name !== other.name && Math.abs(p.pay / other.pay - 1) > .08));
      if (i >= 0) return deck.splice(i, 1)[0];
      deck = data.players.map(p => [Math.random(), p]).sort((a, b) => a[0] - b[0]).map(p => p[1]);
    }
  };
  const side = (p, amount, css) => `<div class="side ${css}" style="--team:${p.color}">${jersey(p)}
    <h3>${p.name}</h3><p>${p.line}</p><dl>${p.stats.map(s => `<div><dd>${s[0]}</dd><dt>${s[1]}</dt></div>`).join('')}</dl>
    <strong>${amount}</strong></div>`;
  const show = (state, focus) => {
    const won = state === 'won', lost = state === 'lost';
    box.innerHTML = `<div class="score"><span>Série <b class="${won ? 'bump' : ''}">${streak}</b></span><span>Record <b>${best}</b></span></div>
      <div class="ring ${state}">${side(left, left.paid, state === 'next' ? 'slide' : '')}${side(right, asked ? '? M$' : roll(right.paid), state === 'next' ? 'enter' : state)}
      <em aria-hidden="true">${won ? '✓' : lost ? '✗' : 'VS'}</em></div>
      <div class="ask" aria-live="polite">${asked
        ? `<p><b>${right.name}</b> gagne plus ou moins que <b>${left.name}</b>\\u00a0?</p>`
        : `<p><b>${won ? 'Exact.' : `Raté. Ta série s’arrête à ${lost.final ?? streak}.`}</b> ${right.verdict}</p>`}</div>
      <div class="keys">${asked ? '<button type="button" data-do="more">Plus</button><button type="button" data-do="less">Moins</button>'
        : `<button type="button" data-do="next">${won ? 'Joueur suivant' : 'Rejouer'}</button><button type="button" class="quiet" data-do="open">Voir sa fiche</button>`}</div>`;
    if (focus) box.querySelector('.keys button').focus({preventScroll: true});
  };
  const start = () => { streak = 0; left = draw(); right = draw(left); asked = true; show('next'); };
  box.onclick = e => {
    const act = e.target.closest('button')?.dataset.do;
    if (!act) return;
    if (act === 'open') return box.send(right.name);
    if (act === 'next') {
      if (box.over) { box.over = false; start(); }
      else { left = right; right = draw(left); asked = true; show('next'); }
      return box.querySelector('.keys button').focus({preventScroll: true});
    }
    if (!asked) return;
    asked = false;
    const good = (right.pay > left.pay) === (act === 'more');
    if (good) {
      streak++;
      if (streak > best) { best = streak; try { localStorage.setItem(key, best); } catch {} }
    } else box.over = true;
    show(good ? 'won' : 'lost', true);
  };
  start();
}
""".replace('lost.final ?? streak', 'streak')

_mounts = {}


def _mount(name, css_class, js):
    """Déclare le composant au premier affichage : à l'import, Streamlit n'est pas toujours démarré."""
    if name not in _mounts:
        _mounts[name] = st.components.v2.component(name, html=f'<div class="{css_class}"></div>', js=js, isolate_styles=False)
    return _mounts[name]


def _safe(value):
    """Les textes sont insérés dans du HTML par le navigateur."""
    if isinstance(value, dict):
        return {k: _safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_safe(v) for v in value]
    return escape(value) if isinstance(value, str) else value


def cards(items, on_open):
    _mount('chiffres_marquants', 'cards', CARDS_JS)(key='chiffres', data=_safe(items), on_open_change=on_open)


def game(players, season, on_open):
    _mount('plus_ou_moins', 'game', GAME_JS)(key='jeu', data=dict(season=season, players=_safe(players)), on_open_change=on_open)


def scales(rich, poor, total):
    """Deux tas de ballons de même surface totale : l'aire de chaque ballon est proportionnelle au salaire."""
    def pile(players, css=''):
        return f'<div class="pile {css}" aria-hidden="true">' + ''.join(
            f'<i style="--s:{(p.Salary / 1e6) ** .5:.2f};--i:{i % 40}" title="{escape(p.Player)}, {ui.money(p.Salary)}"></i>'
            for i, p in enumerate(players.itertuples())) + '</div>'
    sums = [players['Salary'].sum() for players in (rich, poor)]
    weight = f'{ui.decimal(sums[0] / 1e9, 2)} milliard de dollars' if sums[0] >= 1e9 else ui.money(sums[0])
    first, last = rich.iloc[0], rich.iloc[-1]
    return (
        f'<section class="scales"><h2>{len(rich)} joueurs gagnent autant que {len(poor)} autres réunis</h2>'
        f'<p>Chaque ballon est un joueur, et sa surface est son salaire. Les deux tas pèsent {weight} '
        f'chacun, à {ui.money(sums[0] - sums[1])} près.</p><div class="piles">'
        f'<div>{pile(rich, 'big-pile')}<p><b>Les {len(rich)} plus gros salaires</b>De {escape(ui.short_name(first["Player"]))} ({ui.money(first["Salary"])}) '
        f'à {escape(ui.short_name(last["Player"]))} ({ui.money(last["Salary"])}).</p></div>'
        f'<div>{pile(poor)}<p><b>Les {len(poor)} plus petits</b>Soit {len(poor) / total * 100:.0f} % des {total} joueurs étudiés. '
        f'Aucun ne dépasse {ui.money(poor["Salary"].max())}.</p></div></div></section>')
