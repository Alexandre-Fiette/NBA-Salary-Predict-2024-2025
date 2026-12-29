const roll = t => '<span class="roll">' + [...t].map((c, i) => /\d/.test(c) ? `<i style="--d:${c};--i:${i}">${c}</i>` : c).join('') + '</span>';
const SHIRT = 'data:image/svg+xml,' + encodeURIComponent(`JERSEY`);
const jersey = p => `<div class="jersey" aria-hidden="true" style="background-image:url(&quot;${SHIRT.replace('COLOR', encodeURIComponent(p.accent))}&quot;)">${p.team}</div>`;
// La 3D est chargée une seule fois, après le texte. Le serveur ne la déclare pas comme un module, d'où le passage par un Blob.
const scene3d = version => window.moneyball3d ??= fetch(new URL('app/static/scene.js?v=' + version, document.baseURI))
  .then(r => r.ok ? r.blob() : Promise.reject(new Error('scene.js ' + r.status)))
  .then(b => import(URL.createObjectURL(new Blob([b], {type: 'text/javascript'}))));
