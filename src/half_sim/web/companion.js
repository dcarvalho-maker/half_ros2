export const N = 12;   // points par côté d’écran : 98 × 98 mm

// ─────────────────────────── primitives des yeux, coordonnées normalisées [0,1]², y vers le bas
const dSeg = (px, py, x1, y1, x2, y2) => { const dx = x2 - x1, dy = y2 - y1, t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(px - x1 - t * dx, py - y1 - t * dy); };
const boxD = (p, q, x0, y0, x1, y1, r = 0) => { const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, hx = (x1 - x0) / 2 - r, hy = (y1 - y0) / 2 - r; const dx = Math.max(Math.abs(p - cx) - hx, 0), dy = Math.max(Math.abs(q - cy) - hy, 0); return Math.hypot(dx, dy) - r; };
const PRIM = {
  seg: (p, q, [x1, y1, x2, y2, w]) => dSeg(p, q, x1, y1, x2, y2) - w / 2,
  arc: (p, q, [cx, cy, r, a0, a1, w]) => {   // degrés, sens trigonométrique, de a0 à a1
    let a = Math.atan2(-(q - cy), p - cx) * 180 / Math.PI; if (a < 0) a += 360;
    const inA = a0 <= a1 ? (a >= a0 && a <= a1) : (a >= a0 || a <= a1);
    if (inA) return Math.abs(Math.hypot(p - cx, q - cy) - r) - w / 2;
    return Math.min(...[a0, a1].map(d => Math.hypot(p - cx - r * Math.cos(d * Math.PI / 180), q - cy + r * Math.sin(d * Math.PI / 180)))) - w / 2;
  },
  box: (p, q, [x0, y0, x1, y1, r = 0]) => boxD(p, q, x0, y0, x1, y1, r),
  cadre: (p, q, [x0, y0, x1, y1, r, w]) => Math.abs(boxD(p, q, x0, y0, x1, y1, r)) - w / 2,
  dot: (p, q, [cx, cy, r]) => Math.hypot(p - cx, q - cy) - r,
  poly: (p, q, pts) => { let ins = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > q) !== (yj > q) && p < (xj - xi) * (q - yi) / (yj - yi) + xi) ins = !ins; } return ins ? -1 : 1; },
  vague: (p, q, [x0, x1, y, amp, per, w, ph = 0]) => {   // ligne ondulée, échantillonnée
    let d = 9; const n = 16;
    for (let k = 0; k < n; k++) { const xa = x0 + (x1 - x0) * k / n, xb = x0 + (x1 - x0) * (k + 1) / n; const f = x => y + amp * Math.sin((x - x0) / per * 2 * Math.PI + ph); d = Math.min(d, dSeg(p, q, xa, f(xa), xb, f(xb))); }
    return d - w / 2;
  },
};
export function raster(shapes, n = N, dx = 0, dy = 0) {
  const g = [];
  for (let j = 0; j < n; j++) { const row = []; for (let i = 0; i < n; i++) { const p = (i + 0.5) / n - dx / n, q = (j + 0.5) / n - dy / n; row.push(shapes.some(([k, a]) => PRIM[k](p, q, a) <= 0.02)); } g.push(row); }
  return g;
}
const mir = shapes => shapes.map(([k, a]) => {
  switch (k) {
    case 'seg': return [k, [1 - a[0], a[1], 1 - a[2], a[3], a[4]]];
    case 'arc': return [k, [1 - a[0], a[1], a[2], (540 - a[4]) % 360, (540 - a[3]) % 360, a[5]]];
    case 'box': return [k, [1 - a[2], a[1], 1 - a[0], a[3], a[4]]];
    case 'cadre': return [k, [1 - a[2], a[1], 1 - a[0], a[3], a[4], a[5]]];
    case 'dot': return [k, [1 - a[0], a[1], a[2]]];
    case 'poly': return [k, a.map(([x, y]) => [1 - x, y])];
    case 'vague': return [k, [1 - a[1], 1 - a[0], a[2], a[3], a[4], a[5], (a[6] || 0) + Math.PI]];
  }
});
const sym = G => [G, mir(G)];
const bloc = (x0, y0, x1, y1) => ['poly', [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]];

// ─────────────────────────── le registre des yeux
// G : écran de gauche vu de face ; D : écran de droite. anim : mouvement qui distingue l’expression.
// couleur : blanc par défaut ; ambre pour l’énergie, rouge pour l’arrêt et le défaut, comme une signalisation.
export const YEUX = {
  attentif:    { nom: 'Attentif',        dit: 'je t’écoute, je te suis',              anim: 'cligne',  yeux: sym([['box', [0.42, 0.18, 0.58, 0.82, 0.04]]]) },
  pret:        { nom: 'Prêt',            dit: 'contrôles faits, j’attends l’ordre',   anim: 'cligne',  yeux: sym([['box', [0.26, 0.26, 0.74, 0.74, 0.05]]]) },
  compris:     { nom: 'Compris',         dit: 'j’ai compris ce que tu demandes',      anim: 'ouvre',   yeux: sym([['dot', [0.5, 0.5, 0.25]]]) },
  oui:         { nom: 'Je peux',         dit: 'je m’en charge',                       anim: 'hoche',   yeux: sym([['box', [0.26, 0.3, 0.74, 0.78, 0.05]]]) },
  non:         { nom: 'Je ne peux pas',  dit: 'pas possible, je te dis pourquoi',     anim: 'secoue',  yeux: sym([['seg', [0.16, 0.34, 0.84, 0.14, 0.1]], ['poly', [[0.24, 0.6], [0.78, 0.44], [0.78, 0.8], [0.24, 0.8]]]]) },
  incompris:   { nom: 'Pas compris',     dit: 'je n’ai pas compris, reformule',       anim: 'penche',  yeux: [[['seg', [0.06, 0.5, 0.9, 0.38, 0.1]], ['box', [0.4, 0.6, 0.84, 0.8, 0.03]]], [['arc', [0.5, 0.3, 0.2, 300, 180, 0.11]], ['seg', [0.6, 0.47, 0.5, 0.62, 0.11]], ['dot', [0.5, 0.84, 0.07]]]] },
  doute:       { nom: 'Doute',           dit: 'je ne suis pas sûr, confirme',         anim: 'penche',  yeux: [[['seg', [0.06, 0.5, 0.9, 0.38, 0.1]], ['box', [0.4, 0.6, 0.84, 0.8, 0.03]]], [['seg', [0.1, 0.32, 0.92, 0.1, 0.1]], ['box', [0.28, 0.42, 0.74, 0.86, 0.06]]]] },
  surprise:    { nom: 'Surprise',        dit: 'imprévu, je m’arrête',                 anim: 'sursaut', yeux: sym([['arc', [0.5, 0.42, 0.32, 35, 145, 0.09]], ['box', [0.42, 0.38, 0.58, 0.9, 0.05]]]) },
  vise_g:      { nom: 'Je vais à gauche', dit: 'mon prochain mouvement',             anim: 'glisse',  yeux: null },
  vise_d:      { nom: 'Je vais à droite', dit: 'mon prochain mouvement',             anim: 'glisse',  yeux: null },
  complice:    { nom: 'Complice',        dit: 'salut, on fait équipe',               anim: 'cligne_g', yeux: [[['seg', [0.08, 0.3, 0.92, 0.56, 0.11]], ['poly', [[0.42, 0.48], [0.9, 0.62], [0.9, 0.72], [0.42, 0.72]]]], [['box', [0.24, 0.26, 0.76, 0.76, 0.12]]]] },
  synchro:     { nom: 'Relié',           dit: 'je suis relié à toi',                  anim: 'pulse',   yeux: [[['dot', [0.36, 0.5, 0.16]], ['seg', [0.4, 0.5, 1.2, 0.5, 0.08]]], [['dot', [0.64, 0.5, 0.16]], ['seg', [-0.2, 0.5, 0.6, 0.5, 0.08]]]] },
  apprend:     { nom: 'J’apprends',      dit: 'je regarde et je retiens',             anim: 'remplit', yeux: sym([['cadre', [0.2, 0.2, 0.8, 0.8, 0.08, 0.08]]]) },
  joie:        { nom: 'Joie',            dit: 'c’est fait, ça s’est bien passé',      anim: 'rebond',  yeux: sym([['arc', [0.5, 0.62, 0.32, 15, 165, 0.12]]]) },
  effort:      { nom: 'Effort',          dit: 'c’est lourd, je force',                anim: 'tremble', yeux: [[['seg', [0.22, 0.24, 0.76, 0.5, 0.12]], ['seg', [0.76, 0.5, 0.22, 0.76, 0.12]]], [['seg', [0.78, 0.24, 0.24, 0.5, 0.12]], ['seg', [0.24, 0.5, 0.78, 0.76, 0.12]]]] },
  galere:      { nom: 'Je galère',       dit: 'je patine, je cherche une solution',   anim: 'ondule',  yeux: sym([['vague', [0.08, 0.92, 0.5, 0.09, 0.56, 0.1]]]) },
  agace:       { nom: 'Bloqué',          dit: 'le passage est fermé, j’attends',      anim: 'tape',    yeux: sym([['seg', [0.1, 0.18, 0.9, 0.4, 0.1]], bloc(0.22, 0.56, 0.8, 0.8)]) },
  energie_basse: { nom: 'Fatigué',       dit: 'mon énergie baisse',                   anim: 'pese',    couleur: 'ambre', yeux: sym([['seg', [0.12, 0.52, 0.88, 0.52, 0.1]], bloc(0.3, 0.6, 0.72, 0.76)]) },
  recharge:    { nom: 'Recharge',        dit: 'je me recharge, ça fait du bien',      anim: 'respire', yeux: [[['arc', [0.62, 0.18, 0.5, 200, 270, 0.12]], ['seg', [0.62, 0.68, 0.92, 0.68, 0.12]]], [['arc', [0.38, 0.18, 0.5, 270, 340, 0.12]], ['seg', [0.08, 0.68, 0.38, 0.68, 0.12]]]] },
  veille:      { nom: 'Pause',           dit: 'je me repose',                         anim: 'respire', yeux: sym([['arc', [0.5, 0.5, 0.24, 195, 345, 0.1]]]) },
  bug:         { nom: 'Bug',             dit: 'un module a planté, je relance',       anim: 'glitch',  couleur: 'rouge', yeux: sym([['seg', [0.2, 0.2, 0.8, 0.8, 0.13]], ['seg', [0.8, 0.2, 0.2, 0.8, 0.13]]]) },
  arret:       { nom: 'Arrêt d’urgence', dit: 'arrêté, plus rien ne bouge',           anim: 'clignote', couleur: 'rouge', yeux: sym([bloc(0.18, 0.42, 0.82, 0.58)]) },
  hors_service:{ nom: 'Hors service',    dit: 'en panne, il faut intervenir',         anim: 'aucune',  lum: 0.25, yeux: sym([['seg', [0.28, 0.74, 0.72, 0.74, 0.08]]]) },
};
// vise : un cadre et une pupille poussée du côté où HALF va aller ; les deux yeux regardent du même côté.
// Comme un visage en face de soi : quand HALF va à sa gauche, ses pupilles passent à droite pour qui le regarde.
YEUX.vise_d.yeux = [[['cadre', [0.1, 0.18, 0.9, 0.82, 0.1, 0.07]], ['box', [0.16, 0.34, 0.46, 0.66, 0.03]]], [['cadre', [0.1, 0.18, 0.9, 0.82, 0.1, 0.07]], ['box', [0.16, 0.34, 0.46, 0.66, 0.03]]]];
YEUX.vise_g.yeux = YEUX.vise_d.yeux.map(mir);
for (const [id, e] of Object.entries(YEUX)) { e.id = id; e.couleur ||= 'blanc'; e.lum ??= 1; }

export const TEINTES = { blanc: '#eef6ff', ambre: '#ffb347', rouge: '#ff3b2f', queue: '#ff2a1a', orange: '#ff9a1f' };

// Une image animée : renvoie les deux grilles, la luminosité et la teinte au temps t (s).
// Les animations restent lentes et peu nombreuses : le mouvement porte le sens, pas la décoration.
const vide = () => Array.from({ length: N }, () => Array(N).fill(false));
export function frameYeux(id, t = 0) {
  const e = YEUX[id] || YEUX.pret; let [G, D] = e.yeux, dx = 0, dy = 0, lum = e.lum, ferme = 0, fill = 1;
  const ph = t % 4;
  switch (e.anim) {
    case 'cligne': ferme = ph > 3.82 ? 1 : 0; break;                          // un clignement toutes les quatre secondes
    case 'cligne_g': break;
    case 'ouvre': { const k = Math.min(1, (t % 2.4) / 0.35); ferme = 1 - k; break; }
    case 'hoche': dy = (t % 1.6) < 0.8 ? Math.round(Math.max(0, Math.sin((t % 0.4) / 0.4 * Math.PI)) * 1.6) : 0; break;   // deux hochements
    case 'secoue': dx = (t % 1.6) < 0.8 ? Math.round(Math.sin((t % 0.4) / 0.4 * 2 * Math.PI) * 1.4) : 0; break;           // deux refus de la tête
    case 'penche': dy = 0; dx = (t % 3) < 1.5 ? 1 : 0; break;
    case 'sursaut': dy = (t % 2) < 0.15 ? -1 : 0; break;
    case 'glisse': dx = Math.round(Math.sin(t * 2) * 0.6); break;
    case 'pulse': lum = 0.75 + 0.25 * Math.sin(t * 4); break;
    case 'remplit': fill = (t % 3) / 3; break;
    case 'rebond': dy = -Math.round(Math.abs(Math.sin(t * 5)) * ((t % 2) < 0.7 ? 1 : 0)); break;
    case 'tremble': dx = Math.round(Math.sin(t * 37)); break;
    case 'ondule': G = [['vague', [0.08, 0.92, 0.5, 0.09, 0.56, 0.1, t * 4]]]; D = mir(G); dx = Math.round(Math.sin(t * 23) * 0.6); break;
    case 'tape': dy = Math.round(Math.max(0, Math.sin(t * 6)) * ((t % 2.5) < 1 ? 1 : 0)); break;
    case 'pese': dy = Math.round((t % 5) / 5 * 1.2); lum *= 0.85; break;
    case 'respire': lum *= 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(t * 2 * Math.PI / 4)); break;   // quatre secondes, le rythme d’une respiration calme
    case 'clignote': lum = Math.sin(t * 2 * Math.PI * 2) > 0 ? 1 : 0.12; break;
  }
  let gG = raster(G, N, dx, dy), gD = raster(D, N, dx, dy);
  if (e.anim === 'cligne_g' && (t % 3) > 2.6) gD = raster([bloc(0.24, 0.48, 0.76, 0.56)]);
  if (ferme > 0) for (const g of [gG, gD]) {   // paupières : on ne garde que les rangées proches du milieu de l’œil
    const lit = g.map((r, k) => r.some(Boolean) ? k : -1).filter(k => k >= 0); if (!lit.length) continue;
    const mid = Math.round((lit[0] + lit[lit.length - 1]) / 2), half = (1 - ferme) * (lit[lit.length - 1] - lit[0]) / 2;
    const cols = g.reduce((c, r) => c.map((v, i) => v || r[i]), Array(N).fill(false));
    for (let k = 0; k < N; k++) if (Math.abs(k - mid) > half) g[k] = Array(N).fill(false);
    if (ferme >= 1) g[mid] = cols;
  }
  if (e.anim === 'remplit') { const lvl = Math.round(fill * 6); for (const g of [gG, gD]) for (let k = 0; k < lvl; k++) for (let i = 4; i < 8; i++) g[8 - k][i] = true; }
  if (e.anim === 'glitch') { let s = Math.floor(t * 9) * 7919; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647); for (const g of [gG, gD]) for (let k = 0; k < 9; k++) { const j = Math.floor(rnd() * N), i = Math.floor(rnd() * N); g[j][i] = !g[j][i]; } if (rnd() < 0.3) { const j = Math.floor(rnd() * N); gG[j] = gG[j].map((v, i) => gG[j][(i + 2) % N]); } }
  return { G: gG, D: gD, lum, teinte: TEINTES[e.couleur] };
}
const grille = f => Array.from({ length: N }, (_, j) => Array.from({ length: N }, (_, i) => f(i, j)));
const BANDE = grille((i, j) => j >= 5 && j <= 6 && i >= 1 && i <= N - 2);
const TROIS = grille((i, j) => j >= 1 && j <= N - 2 && [1, 2, 5, 6, 9, 10].includes(i));
const BORD = { G: grille((i, j) => j >= 1 && j <= N - 2 && i <= 1), D: grille((i, j) => j >= 1 && j <= N - 2 && i >= N - 2) };
const VIDE = grille(() => false);
const LB = 4, BARRES = [[3, 4], [7, 8]];   // deux barres de quatre points sur deux rangées
export function barresDefilantes(cote, t) {
  const p = (t * 1.5) % 1; if (p >= 0.75) return null;
  const k = Math.min(N - LB, Math.floor(p / 0.75 * (N - LB + 1)));   // 0 : contre le bord intérieur ; N − LB : contre le bord extérieur
  const i0 = cote === 'G' ? N - LB - k : k;
  return grille((i, j) => BARRES.some(r => r.includes(j)) && i >= i0 && i < i0 + LB);
}
export function frameFeux(etat = {}, cote = 'G', t = 0) {
  const cl = etat.cligno === 'deux' || (etat.cligno === 'g' && cote === 'G') || (etat.cligno === 'd' && cote === 'D');
  if (cl) { const g = barresDefilantes(cote, t); if (g) return { grid: g, teinte: TEINTES.orange, lum: 1 }; if (!etat.frein) return { grid: VIDE, teinte: TEINTES.orange, lum: 1 }; }
  if (etat.frein) return { grid: TROIS, teinte: TEINTES.queue, lum: 1 };
  if (etat.roule === false) return { grid: BORD[cote] || BORD.G, teinte: TEINTES.queue, lum: 0.7 };
  return { grid: BANDE, teinte: TEINTES.queue, lum: 0.9 };
}
export const SONS = {
  tic:      { ono: 'Tic',         sens: 'je prends note',                   n: [{ t: 0, d: 0.05, f: [1800, 1500], w: 'sine', v: 0.22 }] },
  bip_bip:  { ono: 'Bip-bip !',   sens: 'oui, compris',                     n: [{ t: 0, d: 0.08, f: [880, 1100], w: 'sine', v: 0.3 }, { t: 0.13, d: 0.1, f: [1100, 1400], w: 'sine', v: 0.3 }] },
  bou_bou:  { ono: 'Bou-bou',     sens: 'non, pas possible',                n: [{ t: 0, d: 0.14, f: [330, 300], w: 'triangle', v: 0.38 }, { t: 0.2, d: 0.2, f: [262, 210], w: 'triangle', v: 0.38 }] },
  hmm:      { ono: 'Hmm ?',       sens: 'je n’ai pas compris',              n: [{ t: 0, d: 0.42, f: [290, 540], w: 'triangle', v: 0.34, vib: [7, 12] }] },
  ouh:      { ono: 'Ouh !',       sens: 'surprise',                         n: [{ t: 0, d: 0.12, f: [500, 1400], w: 'sine', v: 0.34 }, { t: 0.12, d: 0.1, f: [1400, 1150], w: 'sine', v: 0.28 }] },
  tadaa:    { ono: 'Ta-daa !',    sens: 'c’est fait',                       n: [{ t: 0, d: 0.1, f: [523, 523], w: 'triangle', v: 0.3 }, { t: 0.11, d: 0.1, f: [659, 659], w: 'triangle', v: 0.3 }, { t: 0.22, d: 0.32, f: [784, 790], w: 'triangle', v: 0.32, vib: [6, 6] }] },
  pouic:    { ono: 'Pouic',       sens: 'salut, complicité',                n: [{ t: 0, d: 0.07, f: [900, 2200], w: 'sine', v: 0.28 }, { t: 0.07, d: 0.07, f: [2200, 1500], w: 'sine', v: 0.24 }] },
  rrr:      { ono: 'Rrrr…',       sens: 'je force',                         n: [{ t: 0, d: 0.65, f: [92, 80], w: 'sawtooth', v: 0.16, vib: [26, 14] }] },
  hnn:      { ono: 'Hnn… hnn',    sens: 'je patine',                        n: [{ t: 0, d: 0.18, f: [180, 230], w: 'square', v: 0.1, vib: [18, 10] }, { t: 0.3, d: 0.22, f: [190, 150], w: 'square', v: 0.1, vib: [18, 10] }] },
  ouf:      { ono: 'Ouf…',        sens: 'soulagé, posé',                    n: [{ t: 0, d: 0.38, f: [420, 220], w: 'sine', v: 0.26 }, { t: 0, d: 0.32, f: [900, 400], w: 'bruit', v: 0.1, bp: 3 }] },
  mmmh:     { ono: 'Mmmh…',       sens: 'content de se recharger',          n: [{ t: 0, d: 0.5, f: [220, 330], w: 'sine', v: 0.3, vib: [4, 5] }, { t: 0.5, d: 0.35, f: [330, 320], w: 'sine', v: 0.22, vib: [4, 5] }] },
  bzzt:     { ono: 'Bzzt !',      sens: 'bug',                              n: [{ t: 0, d: 0.2, f: [120, 110], w: 'square', v: 0.14, vib: [60, 40] }, { t: 0.02, d: 0.16, f: [3000, 2000], w: 'bruit', v: 0.12, bp: 2 }] },
  tuuu:     { ono: 'Tuuu…',       sens: 'je m’éteins',                      n: [{ t: 0, d: 1.2, f: [620, 90], w: 'sine', v: 0.3 }] },
  bilibip:  { ono: 'Bilibip',     sens: 'j’enregistre',                     n: [1200, 1600, 1400, 1900, 1500, 2100].map((f, i) => ({ t: i * 0.055, d: 0.045, f: [f, f], w: 'sine', v: 0.2 })) },
  ding:     { ono: 'Ding-ding',   sens: 'relié',                            n: [{ t: 0, d: 0.3, f: [1568, 1568], w: 'sine', v: 0.26 }, { t: 0.16, d: 0.45, f: [2093, 2093], w: 'sine', v: 0.24 }] },
  pff:      { ono: 'Pfff',        sens: 'agacé, bloqué',                    n: [{ t: 0, d: 0.42, f: [2600, 1200], w: 'bruit', v: 0.16, bp: 1.5 }] },
  hoaa:     { ono: 'Hoaaa…',      sens: 'fatigué, énergie basse',           n: [{ t: 0, d: 0.35, f: [240, 430], w: 'triangle', v: 0.28 }, { t: 0.35, d: 0.6, f: [430, 190], w: 'triangle', v: 0.26, vib: [5, 8] }] },
  toc_toc:  { ono: 'Toc-toc',     sens: 'j’ai besoin de toi',               n: [0, 0.16, 0.6, 0.76].map(t => ({ t, d: 0.05, f: [720, 520], w: 'sine', v: 0.36 })) },
};
for (const [id, s] of Object.entries(SONS)) { s.id = id; s.duree = Math.max(...s.n.map(x => x.t + x.d)); }

let bruitBuf = null;
export function jouerSon(ctx, id, dest = ctx.destination, volume = 1) {
  const s = SONS[id]; if (!s) return 0;
  const t0 = ctx.currentTime + 0.02;
  for (const n of s.n) {
    const g = ctx.createGain(), a = t0 + n.t, b = a + n.d, v = n.v * volume;
    g.gain.setValueAtTime(0, a); g.gain.linearRampToValueAtTime(v, a + Math.min(0.012, n.d / 4)); g.gain.setValueAtTime(v, Math.max(a + 0.012, b - Math.min(0.06, n.d / 2))); g.gain.linearRampToValueAtTime(0, b);
    let src;
    if (n.w === 'bruit') {
      if (!bruitBuf) { bruitBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); const d = bruitBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
      src = ctx.createBufferSource(); src.buffer = bruitBuf;
      const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.Q.value = n.bp || 2; f.frequency.setValueAtTime(n.f[0], a); f.frequency.exponentialRampToValueAtTime(n.f[1], b);
      src.connect(f); f.connect(g);
    } else {
      src = ctx.createOscillator(); src.type = n.w; src.frequency.setValueAtTime(n.f[0], a); src.frequency.exponentialRampToValueAtTime(n.f[1], b);
      if (n.vib) { const l = ctx.createOscillator(), lg = ctx.createGain(); l.frequency.value = n.vib[0]; lg.gain.value = n.vib[1]; l.connect(lg); lg.connect(src.frequency); l.start(a); l.stop(b); }
      src.connect(g);
    }
    g.connect(dest); src.start(a); src.stop(b + 0.02);
  }
  return s.duree;
}

// A shared four-note signature. Home rises, rest descends.
for (const [id, notes] of Object.entries({home:[330,392,494,659], rest:[494,392,330,247]})) {
  const step = id === 'home' ? .16 : .28
  SONS[id] = {duree:step*3+.46, n:notes.map((f,i)=>({
    t:i*step,d:i===3?.46:.26,f:[f,f],w:'sine',v:.21-i*.016
  }))}
}
