export default function ({data, parentElement, setTriggerValue}) {
  const box = parentElement.querySelector('.cards');
  box.onclick = e => { const c = e.target.closest('button'); if (c) setTriggerValue('open', c.dataset.name); };
  // Avec une souris, la carte s'incline vers le pointeur.
  box.onpointermove = e => {
    const c = e.pointerType === 'mouse' && e.target.closest('.card');
    if (!c) return;
    const r = c.getBoundingClientRect();
    c.style.setProperty('--rx', ((e.clientY - r.top) / r.height - .5) * -14 + 'deg');
    c.style.setProperty('--ry', ((e.clientX - r.left) / r.width - .5) * 18 + 'deg');
  };
  box.onpointerout = e => { const c = e.target.closest('.card'); if (c && !c.contains(e.relatedTarget)) { c.style.removeProperty('--rx'); c.style.removeProperty('--ry'); } };
  const sign = JSON.stringify(data);
  if (box.sign === sign) return;
  box.sign = sign;
  box.innerHTML = data.map(c => `<button type="button" class="card" data-name="${c.name}" style="--team:${c.color}">
    ${jersey(c)}<strong>${roll(c.number)}</strong><b>${c.title}</b><span>${c.note}</span></button>`).join('');
  box.scrollLeft = 0;
}
