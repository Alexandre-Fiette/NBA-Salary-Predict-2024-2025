// Bandeau d'accueil : texte, puis terrain en 3D. Sans WebGL ou sans animations, le terrain dessiné prend le relais.
export default function ({data, parentElement, setTriggerValue}) {
  const box = parentElement.querySelector('.hero-box');
  box.onclick = e => {
    const name = e.target.closest('[data-name]')?.dataset.name;
    if (name) setTriggerValue('open', name);
    if (e.target.closest('.play')) {
      const game = document.querySelector('.game');
      if (!game?.begin) return setTriggerValue('play', true);  // autre onglet : Python ouvre l'accueil, puis lance le jeu
      game.scrollIntoView({block: 'start', behavior: 'smooth'});
      game.begin();
    }
  };
  const sign = JSON.stringify(data);
  if (box.sign === sign) return;
  box.sign = sign;
  box.scene?.dispose();
  box.innerHTML = data.html;
  const room = box.querySelector('.stage'), flat = room.querySelector('.court');
  const fallback = () => { room.className = 'stage flat'; flat.classList.add('live'); };
  if (matchMedia('(prefers-reduced-motion:reduce)').matches) return fallback();
  room.classList.add('wait');
  // Le terrain dessiné s'affiche si la 3D tarde trop ; il cède la place dès qu'elle est prête.
  const late = setTimeout(fallback, 5000);
  scene3d(data.version).then(async lib => {
    if (!room.isConnected) return;
    const tags = data.players.map(p => Object.assign(document.createElement('button'), {
      type: 'button', className: 'tag', innerHTML: `<b>${p.name}</b><span>${p.gap}</span>`}));
    tags.forEach((t, i) => { t.dataset.name = data.players[i].full; t.setAttribute('aria-label', `${data.players[i].name}, ${data.players[i].said}`); });
    room.append(...tags);
    box.scene = await lib.court(room, data.players.map((p, i) => ({...p, tag: tags[i]})));
    clearTimeout(late);
    room.className = 'stage ready';
  }).catch(() => { clearTimeout(late); room.querySelectorAll('.tag,.gl').forEach(e => e.remove()); fallback(); });
}
