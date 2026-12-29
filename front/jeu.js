// Money Time : 60 secondes de questions sur les salaires, ou dix questions identiques pour tous chaque jour.
const TIME = 60, PENALTY = 3, DAILY = 10;
const RANKS = [[0, 'Bout du banc'], [600, 'Remplaçant'], [1500, 'Titulaire'], [3000, 'All-Star'], [5000, 'MVP'], [8000, 'Légende']];
const nb = n => String(n).replace(/\B(?=(\d{3})+$)/g, '\u00a0');
const money = v => (v / 1e6).toFixed(1).replace('.', ',') + '\u00a0M$';
const times = streak => streak >= 10 ? 4 : streak >= 6 ? 3 : streak >= 3 ? 2 : 1;
const rankOf = score => RANKS.findLastIndex(r => score >= r[0]);
const store = {
  get(k, or) { try { return JSON.parse(localStorage.getItem('moneytime-' + k)) ?? or; } catch { return or; } },
  set(k, v) { try { localStorage.setItem('moneytime-' + k, JSON.stringify(v)); } catch {} },
};
const today = (shift = 0) => { const d = new Date(); d.setDate(d.getDate() + shift); return [d.getFullYear(), d.getMonth() + 1, d.getDate()].join('-'); };

// Hasard reproductible : la même graine donne les mêmes questions.
function seeded(text) {
  let a = [...text].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619), 2166136261);
  return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 2 ** 32; };
}

function questions(players, random) {
  const used = [], pick = ok => {
    const pool = players.filter(p => !used.includes(p.name) && ok(p));
    const p = pool[Math.floor(random() * pool.length)];
    if (p) { used.push(p.name); if (used.length > 60) used.shift(); }
    return p;
  };
  // Deux joueurs dont les valeurs diffèrent assez pour que la question soit juste ; l'écart se resserre au fil des questions.
  const pair = (key, n, floor) => {
    const need = Math.max(floor, .9 - n * .06), a = pick(p => p[key]);
    const ratio = p => Math.max(p[key], a[key]) / Math.min(p[key], a[key]) - 1;
    const b = pick(p => p[key] && p !== a && ratio(p) >= need && ratio(p) < need + 1.6) ?? pick(p => p[key] && p !== a && ratio(p) >= floor);
    return [a, b];
  };
  const kinds = {
    pay(n) {
      const two = pair('pay', n, .1);
      return {ask: 'Qui gagne le plus\u00a0?', two, clue: 'stats', shown: p => p.paid, good: two[0].pay > two[1].pay ? 0 : 1};
    },
    point(n) {
      const two = pair('point', n, .25);
      return {ask: 'Quel point marqué coûte le plus cher\u00a0?', two, clue: 'points', shown: p => p.pointText, good: two[0].point > two[1].point ? 0 : 1};
    },
    verdict() {
      const p = pick(p => p.css === 'under' || p.css === 'over');
      return p && {ask: `Payé ${p.paid}. Et selon le modèle\u00a0?`, one: p, answers: ['Surpayé', 'Sous-payé'], good: p.css === 'over' ? 0 : 1, said: p.verdict};
    },
    price() {
      const p = pick(p => p.pay > 4e6), low = .4 + random() * .25, high = 1.5 + random() * .6;
      const amounts = [p.pay, p.pay * (random() < .5 ? low : high), p.pay * (random() < .5 ? low * .55 : high * 1.5)].sort((a, b) => a - b);
      return {ask: `Combien gagne ${p.name}\u00a0?`, one: p, answers: amounts.map(money), good: amounts.indexOf(p.pay), said: `${p.name} gagne ${p.paid}.`};
    },
  };
  const order = ['pay', 'pay', 'verdict', 'price', 'pay', 'point', 'pay', 'price', 'verdict', 'point'];
  return n => kinds[order[n % order.length]](n) ?? kinds.pay(n);
}

export default function ({data, parentElement, setTriggerValue}) {
  const box = parentElement.querySelector('.game');
  box.send = name => setTriggerValue('open', name);
  if (box.season === data.season) return;
  box.season = data.season;
  box.quit?.();
  box.innerHTML = `<div class="arena"><div class="hud"></div><div class="hoop"></div><p class="shout" aria-hidden="true"></p></div><div class="play-area"></div>`;
  const [hud, room, shout, area] = ['.hud', '.hoop', '.shout', '.play-area'].map(s => box.querySelector(s));
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
  let gl = null, audio = null, g = null, raf = 0, wait = 0, dead = false;
  box.classList.toggle('nogl', calm);
  if (!calm) scene3d(data.version).then(lib => { if (!dead && room.isConnected) gl = lib.shooter(room); }).catch(() => box.classList.add('nogl'));

  const beep = (...notes) => {
    if (!store.get('son', false)) return;
    try {
      audio ??= new AudioContext(); audio.resume();
      notes.forEach(([f, at, len]) => {
        const o = audio.createOscillator(), v = audio.createGain(), t = audio.currentTime + at;
        o.type = 'triangle'; o.frequency.value = f; v.gain.setValueAtTime(.16, t); v.gain.exponentialRampToValueAtTime(.001, t + len);
        o.connect(v).connect(audio.destination); o.start(t); o.stop(t + len);
      });
    } catch {}
  };
  const say = (text, css) => {
    shout.className = 'shout'; shout.textContent = text; void shout.offsetWidth; shout.className = 'shout go ' + css;
  };
  const best = () => store.get('record', 0);
  const ladder = score => {
    const r = rankOf(score), next = RANKS[r + 1], from = RANKS[r][0];
    return `<div class="ladder"><b>${RANKS[r][1]}</b><span>${next ? `encore ${nb(next[0] - score)} points pour ${next[1]}` : 'le rang le plus haut'}</span>
      <i style="--p:${next ? (score - from) / (next[0] - from) : 1}"></i></div>`;
  };
  const soundKey = () => `<button type="button" class="link" data-do="sound" aria-pressed="${store.get('son', false)}">Son ${store.get('son', false) ? 'activé' : 'coupé'}</button>`;

  function home() {
    cancelAnimationFrame(raf); clearTimeout(wait); g = null; gl?.fire(false);
    const daily = data.daily && store.get('defi'), done = daily?.day === today(), record = best();
    hud.innerHTML = '';
    area.innerHTML = `<h2>Money Time</h2>
      <p>${TIME} secondes pour deviner les salaires de la NBA. Chaque bonne réponse marque un panier, trois de suite enflamment le ballon.</p>
      ${record ? `<p class="record">Ton record\u00a0: <b>${nb(record)}</b></p>${ladder(record)}` : ''}
      <div class="keys"><button type="button" class="hot" data-do="start">${record ? 'Battre mon record' : 'Jouer'}</button>
      ${data.daily ? done ? `<button type="button" class="quiet" data-do="result">Défi du jour\u00a0: ${daily.marks.filter(Boolean).length} sur ${DAILY}</button>`
        : '<button type="button" class="quiet" data-do="daily">Défi du jour</button>' : ''}</div>
      ${data.daily ? `<p class="small">Le défi du jour\u00a0: ${DAILY} questions, les mêmes pour tout le monde, une seule tentative.</p>` : ''}${soundKey()}`;
  }

  function begin(daily) {
    const random = daily ? seeded('defi ' + today()) : Math.random;
    g = {daily, ask: questions(data.players, random), n: 0, score: 0, streak: 0, top: 0, left: TIME, marks: [], missed: [], old: best()};
    if (daily) store.set('defi', {day: today(), marks: [], score: 0, days: store.get('defi')?.day === today(-1) ? store.get('defi').days : 0});
    // Trois secondes pour se préparer.
    hud.innerHTML = ''; area.innerHTML = '<div class="count"><b>3</b></div>';
    let c = 3; beep([440, 0, .15]);
    const step = () => { if (--c) { area.querySelector('.count').innerHTML = `<b>${c}</b>`; beep([440, 0, .15]); wait = setTimeout(step, 550); } else { beep([880, 0, .3]); next(); } };
    wait = setTimeout(step, 550);
  }

  const score = () => {
    hud.innerHTML = `<div><span>Points</span><b class="pts">${nb(g.score)}</b></div>
      <div class="clock">${g.daily ? `<b>${Math.min(g.n, DAILY)}/${DAILY}</b>` : `<b></b><i></i>`}</div>
      <div class="combo ${g.streak >= 3 ? 'fire' : ''}"><span>${g.streak ? `${g.streak} de suite` : 'Combo'}</span><b>×${times(g.streak)}</b></div>`;
    clock();
  };
  const clock = () => {
    if (g.daily) return;
    const c = hud.querySelector('.clock');
    c.firstChild.textContent = Math.ceil(g.left); c.lastChild.style.setProperty('--p', g.left / TIME); c.classList.toggle('low', g.left <= 10);
  };
  const run = now => {
    if (dead || !g?.q || !box.isConnected) return;
    if (g.last && !document.hidden) {
      const before = Math.ceil(g.left);
      g.left = Math.max(g.left - Math.min(now - g.last, 250) / 1000, 0);
      if (Math.ceil(g.left) < before && g.left < 5) beep([620, 0, .08]);
      clock();
    }
    g.last = now;
    if (g.left <= 0) return end();
    raf = requestAnimationFrame(run);
  };

  const stats = p => `<dl>${p.stats.map(s => `<div><dd>${s[0]}</dd><dt>${s[1]}</dt></div>`).join('')}</dl>`;
  function next() {
    if (g.daily && g.n >= DAILY) return end();
    const q = g.q = g.ask(g.n++);
    g.at = performance.now(); g.last = 0;
    score();
    area.innerHTML = `<h3 class="ask">${q.ask}</h3>` + (q.two
      ? `<div class="pair">${q.two.map((p, i) => `<button type="button" class="side" data-pick="${i}" style="--team:${p.color}">${jersey(p)}<b>${p.name}</b><span>${p.line}</span>
          ${q.clue === 'stats' ? stats(p) : `<dl><div><dd>${p.stats[0][0]}</dd><dt>points par match</dt></div></dl>`}<strong></strong></button>`).join('')}<em aria-hidden="true">VS</em></div>`
      : `<div class="solo" style="--team:${q.one.color}">${jersey(q.one)}<div><b>${q.one.name}</b><span>${q.one.line}</span>${stats(q.one)}</div></div>
         <div class="keys n${q.answers.length}">${q.answers.map((a, i) => `<button type="button" data-pick="${i}">${a}</button>`).join('')}</div>`) + '<p class="said" aria-live="polite"></p>';
    if (!g.daily) raf = requestAnimationFrame(run);
  }

  function answer(i) {
    const q = g.q;
    if (!q) return;
    g.q = null; cancelAnimationFrame(raf);
    const good = i === q.good, quick = (performance.now() - g.at) / 1000;
    g.marks.push(good);
    if (g.daily) store.set('defi', {...store.get('defi'), marks: g.marks, score: g.score});
    let gain = 0;
    if (good) {
      const x = times(++g.streak);
      gain = x * 100 + Math.max(0, Math.round((4 - quick) * 5) * 5);
      g.score += gain; g.top = Math.max(g.top, g.streak);
      beep([520, 0, .12], [780, .09, .2], ...(times(g.streak) > times(g.streak - 1) ? [[1040, .2, .3]] : []));
    } else {
      g.streak = 0; g.left = Math.max(g.left - PENALTY, 0);
      if (q.two) g.missed.push(`${q.two[q.good].name}\u00a0: ${q.shown(q.two[q.good])}, contre ${q.shown(q.two[1 - q.good])} pour ${q.two[1 - q.good].name}.`); else g.missed.push(q.said);
      beep([180, 0, .3]);
    }
    gl?.shoot(good); gl?.fire(g.streak >= 3);
    const hot = good && times(g.streak) > times(g.streak - 1);
    setTimeout(() => say(good ? hot ? {2: 'En feu ! ×2', 3: 'Intenable ! ×3', 4: 'Légendaire ! ×4'}[times(g?.streak ?? 0)] ?? 'Panier !' : '+' + gain : g?.daily ? 'Raté' : `Raté, −${PENALTY} s`, good ? 'good' : 'bad'), calm || !gl ? 0 : 520);
    score();
    area.querySelectorAll('[data-pick]').forEach((b, k) => { b.disabled = true; b.classList.add(k === q.good ? 'yes' : k === i ? 'no' : 'dim'); });
    if (q.two) area.querySelectorAll('.side strong').forEach((s, k) => { s.innerHTML = roll(q.shown(q.two[k])); });
    else area.querySelector('.said').textContent = q.said;
    wait = setTimeout(() => g && (g.left <= 0 ? end() : next()), good ? 1350 : 2300);
  }

  function end() {
    cancelAnimationFrame(raf); gl?.fire(false);
    const {score: pts, daily, marks, old, top, missed} = g, right = marks.filter(Boolean).length;
    if (daily) store.set('defi', {day: today(), marks, score: pts, days: (store.get('defi')?.days ?? 0) + 1});
    else if (pts > old) store.set('record', pts);
    g = null;
    beep([392, 0, .15], [523, .14, .15], [659, .28, .4]);
    result({pts, daily, marks, old, top, missed, right});
  }
  function result({pts, daily, marks, old = 0, top, missed = [], right}) {
    const fresh = !daily && pts > old, r = rankOf(pts);
    if (fresh || right === DAILY) gl?.shoot(true);
    hud.innerHTML = '';
    box.share = daily ? `Money Time, défi du jour : ${right}/${DAILY}\n${marks.map(m => m ? '🏀' : '❌').join('')}\nTu fais mieux ?`
      : `Money Time : ${nb(pts)} points, rang ${RANKS[r][1]}. Tu fais mieux ?`;
    area.innerHTML = `<h2>${daily ? `${right} sur ${DAILY}` : fresh ? 'Nouveau record !' : 'Fin du match'}</h2>
      ${daily ? `<p class="marks" role="img" aria-label="${right} bonnes réponses sur ${DAILY}">${marks.map(m => `<i class="${m ? 'in' : ''}"></i>`).join('')}</p>
        <p>${store.get('defi')?.days > 1 ? `${store.get('defi').days} jours d’affilée. ` : ''}Dix nouvelles questions demain.</p>`
      : `<p class="total">${roll(nb(pts))}<small>points</small></p>${ladder(pts)}
        <p>${right} bonne${right > 1 ? 's' : ''} réponse${right > 1 ? 's' : ''} sur ${marks.length}, ${top ? `meilleure série\u00a0: ${top}` : 'aucune série'}.${!fresh && old ? ` Il te manquait ${nb(old - pts + 1)} points pour battre ton record.` : ''}</p>`}
      ${missed.length ? `<div class="missed"><b>Ce qui t’a échappé</b><ul>${missed.slice(-3).map(m => `<li>${m}</li>`).join('')}</ul></div>` : ''}
      <div class="keys"><button type="button" class="hot" data-do="start">${daily ? `Jouer ${TIME} secondes` : 'Rejouer'}</button>
      <button type="button" class="quiet" data-do="share">Défier un ami</button></div><button type="button" class="link" data-do="home">Retour</button>`;
    if (box.getBoundingClientRect().top < 0) box.scrollIntoView({block: 'start'});
  }

  async function share(b) {
    const text = box.share + '\n' + data.url;
    // Sur ordinateur ou en cas de refus, le texte est copié.
    try { if (navigator.share && matchMedia('(pointer:coarse)').matches) return await navigator.share({text}); } catch (e) { if (e.name === 'AbortError') return; }
    try { await navigator.clipboard.writeText(text); b.textContent = 'Texte copié'; } catch { b.textContent = 'Partage impossible ici'; }
  }

  box.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.pick) return answer(+b.dataset.pick);
    const defi = store.get('defi');
    ({start: () => begin(false), daily: () => begin(true), home, share: () => share(b),
      result: () => result({daily: true, marks: defi.marks, pts: defi.score, right: defi.marks.filter(Boolean).length}),
      sound: () => { store.set('son', !store.get('son', false)); b.outerHTML = soundKey(); beep([660, 0, .15]); }})[b.dataset.do]?.();
  };
  box.quit = () => { dead = true; cancelAnimationFrame(raf); clearTimeout(wait); gl?.dispose(); };
  box.begin = () => { if (!g) begin(false); };
  home();
}
