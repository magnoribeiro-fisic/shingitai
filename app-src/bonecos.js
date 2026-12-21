import { PRONTOS } from "./bonecos-prontos.js";
// Bonecos animados dos exercícios (SVG gerado por código, sem custo e sem arquivo de imagem).
// Cada exercício tem duas poses (A = início, B = fim). O boneco é montado por cinemática inversa:
// a pose diz onde ficam quadril, tronco, mãos e pés, e o código calcula cotovelos e joelhos.

const L = { tronco: 50, braco: 30, antebraco: 28, coxa: 40, canela: 38, cabeca: 12, pescoco: 14 };
const CHAO = 206;
const rad = (g) => (g * Math.PI) / 180;
const dirv = (g) => [Math.cos(rad(g)), Math.sin(rad(g))];
const soma = (p, v, k = 1) => [p[0] + v[0] * k, p[1] + v[1] * k];
const lerp = (a, b, t) => a + (b - a) * t;

// junta intermediária de um membro de 2 ossos (bend = 1 ou -1 escolhe o lado do cotovelo/joelho)
function ik(raiz, alvo, l1, l2, bend) {
  const dx = alvo[0] - raiz[0], dy = alvo[1] - raiz[1];
  let d = Math.hypot(dx, dy);
  const dmax = l1 + l2 - 0.5, dmin = Math.abs(l1 - l2) + 1;
  const base = Math.atan2(dy, dx);
  d = Math.min(Math.max(d, dmin), dmax);
  const a = Math.acos(Math.min(1, Math.max(-1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const j = [raiz[0] + l1 * Math.cos(base + bend * a), raiz[1] + l1 * Math.sin(base + bend * a)];
  const fim = [raiz[0] + d * Math.cos(base), raiz[1] + d * Math.sin(base)];
  return [j, fim];
}

// corpo reto apoiado nos pés (prancha, flexão, australiana): devolve quadril e ângulo do tronco
function retoDosPes(pe, ang) { const v = dirv(ang); return { quadril: soma(pe, v, L.coxa + L.canela), tronco: ang }; }

// ---------- poses ----------
// q = quadril, t = ângulo do tronco (−90 = em pé), m = [mão perto, mão longe], p = [pé perto, pé longe]
// bm/bp = lado de cotovelo/joelho, cab = inclinação extra da cabeça, dedo = posição da ponta do pé
const EM_PE = { q: [100, 128], t: -90, m: [[104, 172], [98, 172]], p: [[100, 200], [96, 200]], bm: 1, bp: -1 };
const X = (o) => ({ ...EM_PE, ...o });

const flexA = (() => { const r = retoDosPes([34, 200], -24); return { q: r.quadril, t: r.tronco, m: [[150, 204], [146, 204]], p: [[34, 200], [30, 200]], bm: 1, bp: -1, dedo: [[44, 206], [40, 206]] }; })();
const flexB = (() => { const r = retoDosPes([34, 200], -11); return { ...flexA, q: r.quadril, t: r.tronco }; })();
const austA = (() => { const r = retoDosPes([26, 200], -22); return { q: r.quadril, t: r.tronco, m: [[146, 96], [142, 96]], p: [[26, 200], [22, 200]], bm: 1, bp: -1, dedo: [[30, 186], [26, 186]], cab: 20 }; })();
const austB = (() => { const r = retoDosPes([26, 200], -33); return { ...austA, q: r.quadril, t: r.tronco }; })();
const prA = (() => { const r = retoDosPes([34, 200], -14); return { q: r.quadril, t: r.tronco, m: [[148, 204], [144, 204]], p: [[34, 200], [30, 200]], bm: 1, bp: -1, dedo: [[44, 206], [40, 206]], cotoveloNoChao: true }; })();

export const POSES = {
  barra: {
    eq: "barra", A: { q: [102, 136], t: -88, m: [[112, 30], [107, 30]], p: [[90, 206], [86, 204]], bm: 1, bp: -1 },
    B: { q: [92, 104], t: -98, m: [[112, 30], [107, 30]], p: [[80, 178], [76, 176]], bm: 1, bp: -1, cab: -10 },
  },
  australiana: { eq: "barraBaixa", A: austA, B: austB },
  flexao: { eq: "chao", A: flexA, B: flexB },
  paralela: {
    eq: "paralela", A: { q: [96, 120], t: -92, m: [[100, 122], [96, 122]], p: [[78, 176], [74, 174]], bm: 1, bp: -1 },
    B: { q: [90, 148], t: -76, m: [[100, 122], [96, 122]], p: [[70, 200], [66, 198]], bm: 1, bp: -1, cab: 6 },
  },
  agachamento: {
    eq: "chao", A: X({ m: [[140, 74], [136, 76]], bm: 1 }),
    B: X({ q: [72, 166], t: -58, m: [[138, 106], [134, 108]], p: [[100, 200], [96, 200]], bm: 1 }),
  },
  afundo: {
    eq: "chao", A: X({ q: [96, 124], p: [[126, 200], [62, 196]], m: [[100, 170], [94, 170]], dedo: [[137, 206], [72, 206]] }),
    B: X({ q: [92, 156], p: [[126, 200], [62, 196]], m: [[96, 200], [90, 200]], dedo: [[137, 206], [72, 206]] }),
  },
  bulgaro: {
    eq: "banco", A: X({ q: [104, 126], p: [[134, 200], [52, 150]], m: [[108, 170], [102, 170]], dedo: [[145, 206], [40, 152]] }),
    B: X({ q: [100, 158], t: -84, p: [[134, 200], [52, 150]], m: [[104, 200], [98, 200]], dedo: [[145, 206], [40, 152]] }),
  },
  elevacaoPelvica: {
    eq: "chao", A: { q: [104, 196], t: 180, m: [[96, 202], [92, 202]], p: [[146, 200], [142, 200]], bm: 1, bp: -1, deitado: true },
    B: { q: [108, 160], t: 160, m: [[96, 202], [92, 202]], p: [[146, 200], [142, 200]], bm: 1, bp: -1, deitado: true },
  },
  elevacaoPelvicaUni: {
    eq: "chao", A: { q: [104, 196], t: 180, m: [[96, 202], [92, 202]], p: [[146, 200], [176, 150]], bm: 1, bp: -1, deitado: true, dedo: [null, [182, 142]] },
    B: { q: [108, 160], t: 160, m: [[96, 202], [92, 202]], p: [[146, 200], [186, 118]], bm: 1, bp: -1, deitado: true, dedo: [null, [192, 110]] },
  },
  panturrilha: {
    eq: "chao", A: X({ m: [[104, 172], [98, 172]] }),
    B: X({ q: [100, 116], m: [[104, 160], [98, 160]], p: [[100, 188], [96, 188]], dedo: [[110, 206], [106, 206]] }),
  },
  pontaPes: {
    eq: "parede", A: X({ q: [70, 128], t: -90, m: [[74, 172], [68, 172]], p: [[92, 200], [88, 200]], dedo: [[103, 206], [99, 206]] }),
    B: X({ q: [70, 128], t: -90, m: [[74, 172], [68, 172]], p: [[92, 200], [88, 200]], dedo: [[100, 190], [96, 190]] }),
  },
  abdominal: {
    eq: "chao", A: { q: [100, 198], t: 180, m: [[66, 172], [62, 172]], p: [[150, 200], [146, 200]], bm: 1, bp: -1, deitado: true },
    B: { q: [100, 198], t: -148, m: [[110, 162], [106, 162]], p: [[150, 200], [146, 200]], bm: 1, bp: -1, deitado: true },
  },
  lombar: {
    eq: "chao", A: { q: [110, 198], t: 180, m: [[16, 200], [20, 200]], p: [[190, 200], [186, 200]], bm: 1, bp: 1, deitado: true, cab: 0 },
    B: { q: [110, 196], t: -164, m: [[14, 170], [18, 172]], p: [[188, 176], [184, 178]], bm: 1, bp: 1, deitado: true, cab: -8 },
  },
  canivete: {
    eq: "chao", A: { q: [110, 198], t: 180, m: [[16, 196], [20, 196]], p: [[190, 200], [186, 200]], bm: 1, bp: 1, deitado: true },
    B: { q: [110, 198], t: -128, m: [[146, 126], [142, 128]], p: [[160, 128], [156, 130]], bm: 1, bp: 1, deitado: true },
  },
  remador: {
    eq: "chao", A: { q: [100, 198], t: -164, m: [[40, 150], [44, 152]], p: [[186, 190], [182, 192]], bm: 1, bp: -1, deitado: true },
    B: { q: [100, 198], t: -112, m: [[128, 150], [124, 152]], p: [[136, 176], [132, 178]], bm: 1, bp: -1, deitado: true },
  },
  escalador: {
    eq: "chao", A: { ...flexA, p: [[34, 200], [102, 170]], dedo: [[44, 206], [110, 176]] },
    B: { ...flexA, p: [[102, 170], [34, 200]], dedo: [[110, 176], [44, 206]] },
  },
  prancha: { eq: "chao", A: prA, B: prA },
  pranchaLateral: {
    eq: "chao", A: (() => { const r = retoDosPes([30, 200], -20); return { q: r.quadril, t: r.tronco, m: [[136, 204], [140, 120]], p: [[30, 200], [34, 198]], bm: 1, bp: -1, dedo: [[38, 206], [42, 204]], cotoveloNoChao: true }; })(),
  },
  lsit: {
    eq: "paralelaBaixa", A: { q: [100, 150], t: -90, m: [[104, 168], [100, 168]], p: [[178, 150], [174, 152]], bm: 1, bp: 1, dedo: [[186, 144], [182, 146]] },
  },
  extensaoQuadril: {
    eq: "chao", A: { q: [70, 150], t: 0, m: [[124, 204], [120, 204]], p: [[70, 204], [40, 202]], bm: 1, bp: 1, quatro: true, dedo: [[56, 206], [26, 206]] },
    B: { q: [70, 150], t: 0, m: [[124, 204], [120, 204]], p: [[70, 204], [-6, 120]], bm: 1, bp: 1, quatro: true, dedo: [[56, 206], [-16, 112]] },
  },
  abducaoQuadril: {
    eq: "chao", A: { q: [100, 194], t: 180, m: [[54, 172], [124, 186]], p: [[184, 198], [182, 194]], bm: -1, bp: 1, deitado: true, cotoveloNoChao: true },
    B: { q: [100, 194], t: 180, m: [[54, 172], [124, 186]], p: [[184, 198], [170, 132]], bm: -1, bp: 1, deitado: true, cotoveloNoChao: true },
  },
  flexaoJoelho: {
    eq: "parede", A: X({ q: [100, 128], m: [[60, 96], [58, 100]], bm: -1 }),
    B: X({ q: [100, 128], m: [[60, 96], [58, 100]], bm: -1, p: [[100, 200], [70, 140]], dedo: [null, [62, 132]] }),
  },
};
POSES.pranchaLateral.B = POSES.pranchaLateral.A;
POSES.lsit.B = POSES.lsit.A;
POSES.muscleUp = POSES.barra;


// ---------- bonecos 3D (imagens geradas no Vertex AI, pasta app/bonecos) ----------
// Cada variação tem a pose A (início) e B (fim); o app alterna entre elas no ritmo do exercício.
const SO_A = new Set(["prancha", "lsit", "barra-pronada-fechada", "barra-supinada-fechada"]); // só uma pose (as fechadas: a IA não manteve a pegada no topo)
export function figura(p, nome = "") { const id = figura0(p, nome); return id && PRONTOS.has(id) ? id : null; }
function figura0(p, nome = "") {
  const n = nome.toLowerCase();
  const ab = /aberta/.test(n) ? "aberta" : /fechada/.test(n) ? "fechada" : "militar";
  const peg = /supinada/.test(n) ? "supinada" : "pronada";
  switch (p) {
    case "barra": return /false grip/.test(n) ? "barra-false-grip" : `barra-${peg}-${ab}`;
    case "australiana": return `australiana-${peg}-${ab}`;
    case "flexao": return `flexao-${ab}`;
    case "paralela": return /barra reta/.test(n) ? "paralela-barra-reta" : "paralela";
    case "abdominal": return /lateral/.test(n) ? "abdominal-lateral" : "abdominal-curtinho";
    case "flexaoJoelho": return /rota/.test(n) ? null : "flexao-joelho";
    default: return {
      agachamento: "agachamento", afundo: "afundo", bulgaro: "bulgaro", elevacaoPelvica: "elevacao-pelvica", elevacaoPelvicaUni: "elevacao-pelvica-uni",
      panturrilha: "panturrilha", pontaPes: "pontas-pes", lombar: "lombar", canivete: "canivete", remador: "remador", escalador: "escalador",
      prancha: "prancha", pranchaLateral: "prancha-lateral", lsit: "lsit", muscleUp: "muscle-up", extensaoQuadril: "extensao-quadril", abducaoQuadril: "abducao-quadril",
    }[p] || null;
  }
}
const src = (id, pose) => `bonecos/${id}-${SO_A.has(id) ? "a" : pose}.webp?v=3`;
function img3d(id, modo) { return `<img class="b3d" src="${src(id, modo === "iso" ? "b" : "a")}" alt="" loading="lazy" decoding="async">`; }

// ---------- desenho ----------
function esqueleto(po) {
  const ombro = soma(po.q, dirv(po.t), L.tronco);
  const cab = soma(ombro, dirv(po.t + (po.cab || 0)), L.pescoco + L.cabeca);
  const bracos = po.m.map((m, i) => {
    if (po.cotoveloNoChao && i === 0) { // apoio no antebraço: cotovelo embaixo do ombro
      const cot = [ombro[0], Math.min(CHAO - 2, ombro[1] + L.braco)];
      return [ombro, cot, [cot[0] + L.antebraco, cot[1]]];
    }
    const [j, f] = ik(ombro, m, L.braco, L.antebraco, po.bm); return [ombro, j, f];
  });
  const pernas = po.p.map((p, i) => {
    const [j, f] = ik(po.q, p, L.coxa, L.canela, po.bp);
    const d = po.dedo && po.dedo[i];
    return [po.q, j, f, d || [f[0] + 10, f[1] + 5]];
  });
  return { ombro, cab, bracos, pernas };
}
function interp(A, B, t) {
  const r = { ...A };
  r.q = [lerp(A.q[0], B.q[0], t), lerp(A.q[1], B.q[1], t)];
  r.t = lerp(A.t, B.t, t); r.cab = lerp(A.cab || 0, B.cab || 0, t);
  r.m = A.m.map((m, i) => [lerp(m[0], B.m[i][0], t), lerp(m[1], B.m[i][1], t)]);
  r.p = A.p.map((p, i) => [lerp(p[0], B.p[i][0], t), lerp(p[1], B.p[i][1], t)]);
  if (A.dedo || B.dedo) r.dedo = [0, 1].map((i) => { const a = A.dedo?.[i], b = B.dedo?.[i]; return a && b ? [lerp(a[0], b[0], t), lerp(a[1], b[1], t)] : a || b || null; });
  return r;
}
const linha = (pts, cor, w) => `<polyline points="${pts.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ")}" fill="none" stroke="${cor}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;

const EQUIP = {
  chao: "",
  barra: `<rect x="40" y="25" width="120" height="7" rx="3.5" fill="#9aa1ad"/><rect x="40" y="20" width="6" height="16" rx="2" fill="#c3c8d0"/><rect x="154" y="20" width="6" height="16" rx="2" fill="#c3c8d0"/>`,
  barraBaixa: `<rect x="112" y="92" width="64" height="7" rx="3.5" fill="#9aa1ad"/><rect x="168" y="92" width="6" height="${CHAO - 92}" rx="2" fill="#c3c8d0"/>`,
  paralela: `<rect x="70" y="122" width="70" height="7" rx="3.5" fill="#9aa1ad"/><rect x="74" y="126" width="6" height="${CHAO - 126}" rx="2" fill="#c3c8d0"/><rect x="130" y="126" width="6" height="${CHAO - 126}" rx="2" fill="#c3c8d0"/>`,
  paralelaBaixa: `<rect x="76" y="168" width="56" height="7" rx="3.5" fill="#9aa1ad"/><rect x="80" y="172" width="6" height="${CHAO - 172}" rx="2" fill="#c3c8d0"/><rect x="122" y="172" width="6" height="${CHAO - 172}" rx="2" fill="#c3c8d0"/>`,
  banco: `<rect x="22" y="154" width="50" height="10" rx="4" fill="#9aa1ad"/><rect x="28" y="162" width="6" height="${CHAO - 162}" fill="#c3c8d0"/><rect x="60" y="162" width="6" height="${CHAO - 162}" fill="#c3c8d0"/>`,
  parede: `<rect x="40" y="20" width="8" height="${CHAO - 20}" fill="#e3e6eb"/>`,
};

export function desenhar(chave, t = 0, cores = {}) {
  const ex = POSES[chave] || POSES.agachamento;
  const po = interp(ex.A, ex.B, t);
  const s = esqueleto(po);
  const perto = cores.perto || "#1f2329", longe = cores.longe || "#aeb4bf", destaque = cores.destaque || perto;
  let g = `<rect x="-10" y="${CHAO}" width="220" height="3" rx="1.5" fill="${cores.chao || "#e3e6eb"}"/>` + (EQUIP[ex.eq] || "").replace(/#9aa1ad|#c3c8d0|#e3e6eb/g, (m) => cores.equip || m);
  // membros do lado de lá (claros), depois tronco/cabeça, depois membros do lado de cá (escuros)
  g += linha(s.pernas[1].slice(0, 3), longe, 12) + linha(s.pernas[1].slice(2), longe, 7);
  g += linha(s.bracos[1], longe, 10);
  const borda = cores.borda || "#ffffff";
  g += linha([po.q, s.ombro], perto, 20);
  g += `<circle cx="${s.cab[0].toFixed(1)}" cy="${s.cab[1].toFixed(1)}" r="${L.cabeca}" fill="${perto}"/>`;
  g += linha(s.pernas[0].slice(0, 3), borda, 17) + linha(s.pernas[0].slice(0, 3), perto, 13) + linha(s.pernas[0].slice(2), perto, 7);
  g += linha(s.bracos[0], borda, 14) + linha(s.bracos[0], destaque, 10);
  return g;
}

// animação: "rep" (vai e volta), "neg" (sobe rápido e desce devagar), "iso" (segura no fim)
export function curva(modo, f) {
  const e = (x) => 0.5 - Math.cos(Math.PI * x) / 2;
  if (modo === "iso") return f < 0.2 ? e(f / 0.2) : f < 0.9 ? 1 : 1 - e((f - 0.9) / 0.1);
  if (modo === "neg") return f < 0.15 ? e(f / 0.15) : f < 0.25 ? 1 : f < 0.9 ? 1 - e((f - 0.25) / 0.65) : 0;
  return f < 0.45 ? e(f / 0.45) : f < 0.55 ? 1 : f < 0.95 ? 1 - e((f - 0.55) / 0.4) : 0;
}
export function svgEstatico(chave, modo = "rep", nome = "") {
  const id = figura(chave, nome); if (id) return img3d(id, modo);
  const ex = POSES[chave] || POSES.agachamento, t = modo === "iso" ? 1 : 0.6;
  const s = esqueleto(interp(ex.A, ex.B, t));
  const pts = [s.cab, s.ombro, ...s.bracos.flat(), ...s.pernas.flat()];
  let x0 = Math.min(...pts.map((p) => p[0])) - 16, x1 = Math.max(...pts.map((p) => p[0])) + 16;
  let y0 = Math.min(...pts.map((p) => p[1])) - 16, y1 = Math.max(...pts.map((p) => p[1])) + 12;
  const lado = Math.max(x1 - x0, y1 - y0), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  return `<svg viewBox="${(cx - lado / 2).toFixed(0)} ${(cy - lado / 2).toFixed(0)} ${lado.toFixed(0)} ${lado.toFixed(0)}" xmlns="http://www.w3.org/2000/svg">${desenhar(chave, t, { borda: "#f4f5f7" })}</svg>`;
}
const vivos = new Set();
export function animar(el, chave, modo = "rep", dur, cores, nome = "") {
  const d = dur || (modo === "neg" ? 4200 : modo === "iso" ? 3600 : modo === "lento" ? 4400 : 2400);
  const id = figura(chave, nome);
  if (id) { // boneco 3D: pose A embaixo, pose B por cima com a opacidade seguindo o movimento
    el.innerHTML = `<div class="b3d-palco"><img class="b3d" src="${src(id, "a")}" alt=""><img class="b3d b" src="${src(id, "b")}" alt=""></div>`;
    if (SO_A.has(id)) { el.querySelector(".b").remove(); return () => {}; }
    const b = el.querySelector(".b"), ini = performance.now();
    const passo = (agora) => { const t = curva(modo, ((agora - ini) % d) / d); const x = Math.min(1, Math.max(0, (t - 0.4) / 0.2)); b.style.opacity = (x * x * (3 - 2 * x)).toFixed(3); };
    const item = { el, passo }; vivos.add(item); if (vivos.size === 1) requestAnimationFrame(loop);
    return () => vivos.delete(item);
  }
  el.innerHTML = `<svg viewBox="-10 10 220 205" xmlns="http://www.w3.org/2000/svg"></svg>`;
  const svg = el.firstChild; const ini = performance.now();
  const item = { el, passo: (agora) => { svg.innerHTML = desenhar(chave, curva(modo, ((agora - ini) % d) / d), cores); } };
  vivos.add(item); if (vivos.size === 1) requestAnimationFrame(loop);
  return () => vivos.delete(item);
}
function loop(agora) { for (const v of vivos) { if (!v.el.isConnected) vivos.delete(v); else v.passo(agora); } if (vivos.size) requestAnimationFrame(loop); }
