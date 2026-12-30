{
// ---------- utilidades ----------
const $ = (s, d = document) => d.querySelector(s), $$ = (s, d = document) => [...d.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const hay = v => v !== undefined && v !== null && !Number.isNaN(v);
const num = (v, d = 0) => hay(v) ? Number(v).toLocaleString('es-ES', {minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always'}) : '–';
const horas = s => { if (!hay(s)) return '–'; const m = Math.floor(s / 60); return m < 60 ? `${m}m` : `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, '0')}m`; };
const reloj = s => { s = Math.round(s); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = String(s % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`; };
const suma = (l, f = x => x) => l.reduce((a, x) => a + (f(x) || 0), 0);
const media = l => { l = l.filter(hay); return l.length ? suma(l) / l.length : undefined; };
const clave = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const dia = k => { const [a, m, d] = k.split('-').map(Number); return new Date(a, m - 1, d); };
const mas = (k, n) => { const d = dia(k); d.setDate(d.getDate() + n); return clave(d); };
const rango = (fin, n) => Array.from({length: n}, (_, i) => mas(fin, i - n + 1));
const lunes = k => mas(k, -((dia(k).getDay() + 6) % 7));
const semanaDe = l => Array.from({length: 7}, (_, i) => mas(l, i));
const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
const SEM = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb'], INICIAL = ['L', 'M', 'X', 'J', 'V', 'S', 'D'];
const corta = k => { const d = dia(k); return `${d.getDate()} ${MES[d.getMonth()]}`; };
const cuando = k => k === HOY ? 'Hoy' : k === mas(HOY, -1) ? 'Ayer' : `${SEM[dia(k).getDay()].replace(/^./, c => c.toUpperCase())} ${corta(k)}${k.slice(0, 4) === HOY.slice(0, 4) ? '' : ` ${k.slice(0, 4)}`}`;
const tramoSemana = l => { const f = mas(l, 6), a = dia(l), b = dia(f); return `${a.getMonth() === b.getMonth() ? a.getDate() : corta(l)} a ${corta(f)}${f.slice(0, 4) === HOY.slice(0, 4) ? '' : ` ${f.slice(0, 4)}`}`; };
const cifra = (nombre, valor, unidad = '', nota = '') => `<div><span>${nombre}</span><b>${valor}${unidad && valor !== '–' ? `<i>${unidad}</i>` : ''}</b>${nota ? `<small>${nota}</small>` : ''}</div>`;
const cifras = (l, clase = '') => `<div class="cifras ${clase}">${l.filter(Boolean).join('')}</div>`;
const cab = (a, b = '') => `<div class="cab"><h2>${a}</h2>${b ? `<small>${b}</small>` : ''}</div>`;
const trazo = d => `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const IZQ = trazo('<path d="M15 5l-7 7 7 7"/>'), DER = trazo('<path d="M9 5l7 7-7 7"/>');
const LUNA = trazo('<path d="M20 14.500A8.500 8.500 0 1 1 9.500 4a7 7 0 0 0 10.500 10.500z"/>'), PASO = trazo('<path d="M4 17l5-5 4 3 7-8M15 7h5v5"/>'), LATIDO = trazo('<path d="M2 12h5l2.500-6 4 12 2.500-6h6"/>'), FUEGO = trazo('<path d="M12 21c-4 0-6.500-2.700-6.500-6.200C5.500 10 11 8 11 3c4 2.500 7.500 6.500 7.500 11.300C18.500 18.300 16 21 12 21z"/>');
const ICONO = {
  Running: '<circle cx="15" cy="4" r="2.400"/><path d="M4 11l4-4 5 1-3 6 4 3-1 5M13 8l3 3 4 0M10 14l-2 4-5 0"/>',
  Fuerza: '<path d="M7 12h10M7 6v12M17 6v12M3.500 9v6M20.500 9v6"/>',
  'Fútbol': '<circle cx="12" cy="12" r="9"/><path d="M12 8l3.800 2.800-1.500 4.400h-4.600l-1.500-4.400zM12 3v5M20.500 9.500l-4.700 1.300M17.300 19.200l-3-4M6.700 19.200l3-4M3.500 9.500l4.700 1.300"/>',
  Otros: '<path d="M13 2L5 14h6l-1 8 9-12h-6z"/>',
  Monte: '<path d="M2 19l7-12 4 7 2.500-4L22 19z"/>',
};
const MONTE = ['Hike', 'Walk', 'AlpineSki', 'NordicSki', 'BackcountrySki', 'MountainBikeRide', 'Ride'];
const icono = e => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${ICONO[MONTE.includes(e.d) ? 'Monte' : e.g] || ICONO.Otros}</svg>`;
const GRUPO = {Run: 'Running', TrailRun: 'Running', VirtualRun: 'Running', WeightTraining: 'Fuerza', Soccer: 'Fútbol'};
const NOMBRE = {Running: 'Carrera', Fuerza: 'Fuerza', 'Fútbol': 'Fútbol', Otros: 'Otros'};
const EJERCICIO = {'Bench Press': 'Press banca', 'Pull Up': 'Dominadas', 'Shoulder Press': 'Press hombro', Dip: 'Fondos', 'Push Up': 'Flexiones', Squat: 'Sentadilla', Deadlift: 'Peso muerto', Lunge: 'Zancadas', 'Bicep Curl': 'Curl de bíceps', 'Calf Raise': 'Elevación de gemelos', Plank: 'Plancha', 'Box Jump': 'Salto al cajón', 'Dumbbell Bulgarian Split Squats': 'Sentadilla búlgara', 'Ab Wheel Rollout': 'Rueda abdominal', 'Lateral Raise': 'Elevaciones laterales', 'Romanian Deadlift': 'Peso muerto rumano', 'Hip Thrust': 'Hip thrust', 'Dumbbell Row': 'Remo con mancuerna', 'Lat Pulldown': 'Jalón al pecho', 'Triceps Extension': 'Extensión de tríceps'};
const COLOR = {entreno: '#fc4c02', sueno: '#7a7dff', pasos: '#14a08a', pulso: '#ffffff', gris: '#8b8b95'};
const ZONA = ['#8b8b95', '#3f8cff', '#23b26d', '#f2b01e', '#f0432f'], ZONAN = ['Muy suave', 'Suave', 'Media', 'Alta', 'Máxima'];
const FC_MAX = 190, PUNTOS = 90;

// ---------- datos ----------
let HOY = clave(new Date()), dias = [], pulso = [], entrenos = [], R = {}, ruta = [], porDia = new Map(), entrenosDe = new Map(), vivo = false, mcp = null;
const P = k => porDia.get(k) || {}, E = k => entrenosDe.get(k) || [], carga = k => suma(E(k), e => e.c);
const indexar = () => {
  porDia = new Map(dias.map(d => [d.f, d])); entrenosDe = new Map();
  for (const e of entrenos) { const k = e.i.slice(0, 10); entrenosDe.set(k, [...(entrenosDe.get(k) || []), e]); }
};
// Último día con ese dato, hasta el día que se está mirando.
const ultimo = (c, k = HOY) => dias.findLast(d => d.f <= k && hay(d[c]));
const ritmo = e => reloj(e.s / (e.m / 1000));
const tres = e => {
  if (e.g === 'Running' && e.m) return [cifra('Distancia', num(e.m / 1000, 2), 'km'), cifra('Ritmo', ritmo(e), '/km'), cifra('Tiempo', horas(e.s))];
  if (e.m) return [cifra('Distancia', num(e.m / 1000, 1), 'km'), e.el > 0 ? cifra('Desnivel', num(e.el), 'm') : hay(e.fc) ? cifra('Pulso', num(e.fc), 'ppm') : '', cifra('Tiempo', horas(e.s))];
  return [cifra('Tiempo', horas(e.s)), hay(e.fc) ? cifra('Pulso', num(e.fc), 'ppm') : '', hay(e.kc) ? cifra('Calorías', num(e.kc), 'kcal') : ''];
};

// ---------- gráficas ----------
const vivas = [];
// Un panel con eje a la derecha. Se toca o se arrastra para elegir; los rótulos nunca se pisan.
function grafica(sel, {n, alto = 140, series, x, elegido, alElegir, desde0 = true, eje = v => num(v), banda = []}) {
  const svg = $(sel); if (!svg) return;
  const v = series.map(z => Array.from({length: n}, (_, i) => z.v(i))), todos = v.flat().filter(hay);
  if (!todos.length) return svg.remove();
  const mx = Math.max(...todos), mn = desde0 ? 0 : Math.min(...todos), bruto = (mx - mn || 1) / 3, p10 = 10 ** Math.floor(Math.log10(bruto));
  const salto = [1, 2, 2.5, 4, 5, 10].map(q => q * p10).find(q => q >= bruto) || bruto, lo = desde0 ? 0 : Math.floor(mn / salto) * salto;
  const marcas = []; for (let q = lo; q < mx + salto * .999; q += salto) marcas.push(q);
  const hi = marcas.at(-1) || 1, dcha = Math.max(...marcas.map(q => eje(q).length)) * 7 + 10;
  const dibujar = () => {
    const w = svg.clientWidth; if (!w) return;
    const util = w - dcha, paso = util / n, base = alto - 24, cima = 10, X = i => (i + .5) * paso, Y = q => base - (q - lo) / (hi - lo) * (base - cima), s0 = elegido?.();
    let s = banda.map(([a, b]) => `<rect x="${a * util}" y="${cima}" width="${Math.max(4, (b - a) * util)}" height="${base - cima}" rx="4" fill="${COLOR.entreno}" opacity=".28"/>`).join('');
    s += marcas.map(q => `<path d="M0 ${Y(q)}H${util}" stroke="#303036"/><text x="${w}" y="${Y(q) + 4}" text-anchor="end">${eje(q)}</text>`).join('');
    if (hay(s0) && series[0].tipo !== 'barra') s += `<path d="M${X(s0)} ${cima - 6}V${base}" stroke="#8b8b95" stroke-width="1.500"/>`;
    series.forEach((z, j) => {
      if (z.tipo === 'barra') {
        const a = Math.max(2, Math.min(paso * .7, 24));
        v[j].forEach((q, i) => { if (q > 0) { const h = Math.max(3, base - Y(q)); s += `<rect x="${X(i) - a / 2}" y="${base - h}" width="${a}" height="${h}" rx="${Math.min(4, a / 2)}" fill="${z.color}" opacity="${!hay(s0) || s0 === i ? 1 : .5}"/>`; } });
        return;
      }
      let d = '', ini = null, fin = null; const partes = [];
      v[j].forEach((q, i) => { if (!hay(q)) return; if (fin !== null && i - fin <= (z.salta || 1)) d += `L${X(i).toFixed(1)} ${Y(q).toFixed(1)}`; else { if (d) partes.push([d, ini, fin]); d = `M${X(i).toFixed(1)} ${Y(q).toFixed(1)}`; ini = i; } fin = i; });
      if (d) partes.push([d, ini, fin]);
      if (z.area) s += partes.map(([d, a, b]) => `<path d="${d}L${X(b)} ${base}L${X(a)} ${base}Z" fill="${z.color}" opacity=".22"/>`).join('');
      s += `<path d="${partes.map(q => q[0]).join('')}" fill="none" stroke="${z.color}" stroke-width="${z.ancho || 2.4}" stroke-linejoin="round" stroke-linecap="round"/>`;
      if (z.puntos) v[j].forEach((q, i) => { if (hay(q)) s += `<circle cx="${X(i)}" cy="${Y(q)}" r="${i === s0 ? 6.5 : 4}" fill="${i === s0 ? z.color : '#17171a'}" stroke="${i === s0 ? '#fff' : z.color}" stroke-width="2"/>`; });
      else if (hay(s0) && hay(v[j][s0])) s += `<circle cx="${X(s0)}" cy="${Y(v[j][s0])}" r="5" fill="${z.color}" stroke="#17171a" stroke-width="2"/>`;
    });
    let libre = util + 4;
    for (let i = n - 1; i >= 0; i--) {
      const t = x(i); if (!t) continue;
      const a = t.length * 6.4 + 6, c = Math.max(a / 2, Math.min(X(i), util - a / 2));
      if (c + a / 2 <= libre) { s += `<text x="${c}" y="${alto - 5}" text-anchor="middle">${t}</text>`; libre = c - a / 2 - 8; }
    }
    svg.setAttribute('viewBox', `0 0 ${w} ${alto}`); svg.innerHTML = s;
  };
  const tocar = ev => {
    if (!alElegir) return;
    const r = svg.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.floor((ev.clientX - r.left) / (r.width - dcha) * n)));
    if (i !== elegido() && v.some(l => hay(l[i]))) { alElegir(i); dibujar(); }
  };
  svg.onpointerdown = tocar; svg.onpointermove = ev => { if (ev.buttons || ev.pointerType === 'mouse') tocar(ev); };
  svg.setAttribute('height', alto); dibujar();
  const o = new ResizeObserver(dibujar); o.observe(svg); vivas.push([svg, o]);
}
const silueta = (tr, grosor = 3.2) => {
  if (!tr || !/^[MLZ\d.\s-]+$/i.test(tr)) return '';
  const q = tr.match(/-?\d+(\.\d+)?/g).map(Number), xs = q.filter((_, i) => i % 2 === 0), ys = q.filter((_, i) => i % 2);
  const x = Math.min(...xs), y = Math.min(...ys), a = Math.max(...xs) - x, h = Math.max(...ys) - y, W = 340, H = 190, m = 22, f = Math.min((W - 2 * m) / (a || 1), (H - 2 * m) / (h || 1));
  const px = i => ((W - a * f) / 2 + (xs[i] - x) * f).toFixed(1), py = i => ((H - h * f) / 2 + (ys[i] - y) * f).toFixed(1), n = xs.length - 1;
  return `<div class="lienzo"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Forma del recorrido"><path d="M${xs.map((_, i) => `${px(i)} ${py(i)}`).join('L')}" fill="none" stroke="${COLOR.entreno}" stroke-width="${grosor}" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${px(n)}" cy="${py(n)}" r="5" fill="#17171a" stroke="#fff" stroke-width="2.500"/><circle cx="${px(0)}" cy="${py(0)}" r="5" fill="#23b26d" stroke="#fff" stroke-width="2.500"/></svg></div>`;
};
const pulsito = cu => {
  const v = (cu || []).filter(hay); if (v.length < 5) return '';
  const lo = Math.min(...v) - 12, hi = Math.max(...v) + 4, d = v.map((q, i) => `${(i / (v.length - 1) * 340).toFixed(1)} ${(92 - (q - lo) / (hi - lo) * 84).toFixed(1)}`).join('L');
  return `<div class="pulsito"><svg viewBox="0 0 340 96" preserveAspectRatio="none" role="img" aria-label="Pulso durante el entreno"><path d="M${d}L340 96L0 96Z" fill="${COLOR.entreno}" opacity=".25"/><path d="M${d}" fill="none" stroke="${COLOR.entreno}" stroke-width="2.400" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg></div>`;
};
const mejorSerie = l => { const [r, kg] = l.reduce((a, b) => (b[1] || 0) > (a[1] || 0) || (b[1] || 0) === (a[1] || 0) && parseFloat(b[0]) > parseFloat(a[0]) ? b : a); return `${l.length} × ${r}${hay(kg) ? `, ${num(kg, kg % 1 ? 1 : 0)} kg` : ''}`; };
const tarjeta = e => {
  const dibujo = silueta(e.tr) || (e.se ? '' : pulsito(e.cu)), k = e.i.slice(0, 10);
  return `<button class="entreno" data-e="${esc(e.id)}"><div class="arriba"><span class="redondo">${icono(e)}</span><div><b>${esc(e.n)}</b><small>${cuando(k)}, ${e.i.slice(11)}</small></div></div>${cifras(tres(e))}${e.se ? `<div class="ejercicios">${e.se.slice(0, e.se.length > 5 ? 4 : 5).map(([n, l]) => l.length ? `<p>${esc(n)}<span>${esc(mejorSerie(l))}</span></p>` : '').join('')}${e.se.length > 5 ? `<p><span>${e.se.length - 4} ejercicios más</span></p>` : ''}</div>` : ''}${dibujo}</button>`;
};
const fila = e => `<button class="fila" data-e="${esc(e.id)}"><span class="redondo">${icono(e)}</span><span><b>${esc(e.n)}</b><small>${cuando(e.i.slice(0, 10))}</small></span><span>${e.m ? `${num(e.m / 1000, 1)} km` : horas(e.s)}</span></button>`;

// Polar no da pulso mientras entrenas: ese hueco se rellena con el de Strava.
function conEntrenos(p, es) {
  const h = [...p.h];
  for (const e of es) if (e.cu) {
    const [a, b] = e.i.slice(11).split(':').map(Number), ini = a * 60 + b, dur = (e.tt || e.s) / 60;
    for (let i = Math.floor(ini / 5); i < Math.min(288, (ini + dur) / 5); i++) if (!hay(h[i])) h[i] = e.cu[Math.max(0, Math.min(e.cu.length - 1, Math.floor((i * 5 + 2.5 - ini) / dur * e.cu.length)))];
  }
  const m = media(h);
  return {...p, h, me: hay(m) ? Math.round(m) : p.me, ma: Math.max(p.ma, ...es.map(e => e.fm || 0))};
}

// ---------- pantallas ----------
let sel, filtro = 'Todos', busca = '', cuantos = 15, deporte = 'Todos', largo = 12, semana, mes, noche, diaPulso, diaPasos, minuto;
// Arco de 0 al doble de lo habitual; el tramo claro es la zona normal.
const arco = (r, valor) => {
  const pt = t => { const a = Math.PI * (1 - t); return `${(150 + 120 * Math.cos(a)).toFixed(1)} ${(140 - 120 * Math.sin(a)).toFixed(1)}`; }, tramo = (a, b, c, w) => `<path d="M${pt(a)}A120 120 0 0 1 ${pt(b)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
  const t = Math.max(.004, Math.min(1, r / 2));
  return `<svg viewBox="0 0 300 172" role="img" aria-label="Carga ${num(valor)}">${tramo(0, 1, '#303036', 18)}${tramo(0, t, COLOR.entreno, 18)}<g stroke="#17171a" stroke-width="4">${[.35, .65].map(q => { const a = Math.PI * (1 - q); return `<path d="M${150 + 108 * Math.cos(a)} ${140 - 108 * Math.sin(a)}L${150 + 132 * Math.cos(a)} ${140 - 132 * Math.sin(a)}"/>`; }).join('')}</g><text x="150" y="122" text-anchor="middle" fill="#fff" font-size="54" font-weight="700" letter-spacing="-1.500">${num(valor)}</text><text x="150" y="146" text-anchor="middle" fill="#a9a9b2" font-size="14">carga en 7 días</text><g fill="#a9a9b2" font-size="13" text-anchor="middle"><text x="30" y="168">Baja</text><text x="270" y="168">Alta</text></g></svg>`;
};
const mini = (k, c, color) => { const l = rango(k, 7).map(x => P(x)[c]), m = Math.max(...l.filter(hay), 1); return `<div class="mini" style="--c:${color}" aria-hidden="true">${l.map(v => hay(v) ? `<u style="height:${Math.max(8, v / m * 100)}%"></u>` : '<u class="no"></u>').join('')}</div>`; };
const RECUP = ['', 'Muy mala', 'Mala', 'Regular', 'Normal', 'Buena', 'Muy buena'];

const vistas = {
  hoy() {
    sel = sel || HOY;
    const l = lunes(sel), sem = semanaDe(l), es = E(sel), siete = suma(rango(sel, 7), carga), normal = suma(rango(sel, 28), carga) / 4, r = normal ? siete / normal : 0;
    const falta = rango(sel, 7).flatMap(E).filter(e => !hay(e.c)).length;
    const estado = !normal ? 'Sin entrenos en 4 semanas' : r > 1.3 ? 'Más carga de lo normal' : r < .7 ? 'Menos carga de lo normal' : 'En tu línea';
    const hechos = sem.flatMap(E), semRuta = ruta.filter(x => lunes(x.f) === l), plan = semRuta.length ? ['Running', 'Fuerza', 'Fútbol'].map(g => [g, semRuta.filter(x => x.g.includes(g)).length]).filter(q => q[1]) : l === lunes(HOY) ? Object.entries(R.plan || {}) : [];
    // Hoy enseña el último día con datos de Polar; los demás días, solo los suyos.
    const f = sel === HOY ? ultimo('p')?.f : hay(P(sel).p) ? sel : undefined, p = f ? P(f) : {}, n = sel === HOY ? ultimo('sn') : hay(P(sel).sn) ? P(sel) : undefined;
    const norma = c => media(rango(mas(f, -1), 28).map(k => P(k)[c]));
    const ficha = (ico, c, t, v, u, nota, b) => `<a href="#cuerpo" style="--c:${c}"><h3>${ico}${t}</h3><b>${v}${u ? `<i>${u}</i>` : ''}</b><small>${nota}</small>${b}</a>`;
    const fichas = [
      n ? ficha(LUNA, COLOR.sueno, 'Sueño', horas(n.sn), '', `${n.f === f ? '' : `${cuando(n.f)}. `}${hay(n.r) ? `Recuperación ${num(n.r)}/6` : ''}`, mini(n.f, 'sn', COLOR.sueno)) : '',
      hay(p.p) ? ficha(PASO, COLOR.pasos, 'Pasos', num(p.p), '', `Tu media, ${num(norma('p'))}`, mini(f, 'p', COLOR.pasos)) : '',
      hay(p.mi) ? ficha(LATIDO, COLOR.pulso, 'Pulso mínimo', num(p.mi), 'ppm', `Tu media, ${num(norma('mi'))}`, mini(f, 'mi', COLOR.pulso)) : '',
      hay(p.k) ? ficha(FUEGO, COLOR.pasos, 'Calorías', num(p.k), 'kcal', `Tu media, ${num(norma('k'))}`, mini(f, 'k', COLOR.pasos)) : '',
    ].join('');
    const enRuta = ruta.some(x => x.f >= HOY), prox = (enRuta ? ruta : R.proximas || []).filter(x => sel === HOY && (x.f > HOY || x.f === HOY && !es.length)).slice(0, 3);
    return [`<h1>${cuando(sel)}</h1>
      <section class="tira"><div class="cab"><button class="flecha" id="antes" aria-label="Semana anterior">${IZQ}</button><h2>${l === lunes(HOY) ? 'Esta semana' : tramoSemana(l)}</h2><button class="flecha" id="despues" aria-label="Semana siguiente" ${l === lunes(HOY) ? 'disabled' : ''}>${DER}</button></div>
        <div class="siete">${sem.map((k, i) => { const x = E(k); return `<button data-k="${k}" class="${x.length ? 'hecho' : ''}" aria-pressed="${k === sel}" aria-label="${cuando(k)}${x.length ? ', con entreno' : ''}" ${k > HOY ? 'disabled' : ''}><span>${INICIAL[i]}</span><i>${x.length ? icono(x[0]) : dia(k).getDate()}</i><em>${x.length > 1 ? `×${x.length}` : '&nbsp;'}</em></button>`; }).join('')}</div></section>
      ${es.map(tarjeta).join('')}
      <section class="reloj">${arco(r, siete)}<h2>${estado}</h2>${normal ? `<p class="suave">Sueles hacer ${num(normal)} por semana.${falta ? ` ${falta === 1 ? 'Falta 1 entreno sin pulso' : `Faltan ${falta} entrenos sin pulso`}.` : ''}</p>` : ''}</section>
      ${fichas ? `<div class="rotulo"><h2>Tu cuerpo</h2>${f && f !== sel ? `<small>Último dato de Polar, ${cuando(f).toLowerCase()}</small>` : ''}</div><div class="par">${fichas}</div>` : `<section><p class="suave">Polar no tiene datos de este día.</p></section>`}
      ${plan.length ? `<section>${cab('Tu plan de la semana', `${horas(suma(hechos, e => e.s))} entrenadas`)}<div class="plan">${plan.map(([g, m]) => { const h = hechos.filter(e => e.g === g).length; return `<div><span class="redondo">${icono({g})}</span><div><p>${NOMBRE[g]}<span>${h} de ${m}</span></p><div class="barra">${Array.from({length: m}, (_, i) => `<i class="${i < h ? 'si' : ''}"></i>`).join('')}</div></div></div>`; }).join('')}</div></section>` : ''}
      ${prox.length ? `<section>${cab('Lo próximo')}${prox.map(x => `<div class="proximo"><time>${x.f === HOY ? 'Hoy' : SEM[dia(x.f).getDay()]}<b>${dia(x.f).getDate()}</b></time><div><h3>${esc(x.s)}</h3><small>${esc(x.t)}</small></div></div>`).join('')}</section>` : ''}
      ${ruta.length ? '<a class="boton enlace" href="#plan">Ver hoja de ruta</a>' : ''}
      <p class="suave" style="text-align:center;padding:4px">Strava ${vivo ? 'al día' : `hasta ${corta(entrenos[0]?.i.slice(0, 10) || HOY)}`}. Polar hasta ${corta(ultimo('p')?.f || HOY)}.</p>`,
      () => {
        for (const b of $$('[data-k]')) b.onclick = () => { sel = b.dataset.k; pintar(); };
        $('#antes').onclick = () => { sel = mas(l, -1); pintar(); };
        $('#despues').onclick = () => { const k = mas(l, 13); sel = k > HOY ? HOY : k; pintar(); };
      }];
  },

  plan() {
    const hecho = x => x.g.length > 0 && x.g.every(g => E(x.f).some(e => e.g === g));
    const fin = ruta.at(-1), faltan = fin ? Math.round((dia(fin.f) - dia(HOY)) / 864e5) : 0;
    const semanas = [...new Set(ruta.map(x => x.w))].map(w => { const l = ruta.filter(x => x.w === w);
      return `<section>${cab(`Semana ${w}`, `${corta(l[0].f)} a ${corta(l.at(-1).f)}`)}${l.map(x => `<div class="proximo ${x.f === HOY ? 'hoy' : ''}"><time>${SEM[dia(x.f).getDay()]}<b>${dia(x.f).getDate()}</b></time><div><h3>${esc(x.s)}${hecho(x) ? '<span class="pildora ok">Hecho</span>' : ''}</h3><small>${esc(x.t)}</small></div></div>`).join('')}</section>`; }).join('');
    return [`<h1>Hoja de ruta</h1><section><h2>Próxima carrera</h2><p class="suave">${faltan > 0 ? ` Quedan ${faltan} días.` : ''} Días suaves hasta 154 ppm.</p></section>${semanas || '<p class="aviso">No hay ningún plan cargado.</p>'}`, () => {}];
  },

  entrenos() {
    const t = busca.trim().toLowerCase(), l = entrenos.filter(e => (filtro === 'Todos' || e.g === filtro) && (!t || e.n.toLowerCase().includes(t)));
    let m = '', s = '';
    for (const e of l.slice(0, cuantos)) {
      if (e.i.slice(0, 7) !== m) { m = e.i.slice(0, 7); const x = l.filter(q => q.i.startsWith(m)); s += `<div class="mes"><h2>${MESES[+m.slice(5) - 1]}${m.slice(0, 4) === HOY.slice(0, 4) ? '' : ` ${m.slice(0, 4)}`}</h2><small>${x.length} ${x.length === 1 ? 'entreno' : 'entrenos'}, ${filtro === 'Running' ? `${num(suma(x, q => q.m) / 1000)} km` : horas(suma(x, q => q.s))}</small></div>`; }
      s += tarjeta(e);
    }
    return [`<h1>Entrenos</h1><input type="search" id="busca" placeholder="Buscar" aria-label="Buscar entreno" value="${esc(busca)}" autocomplete="off"><div class="chips">${['Todos', 'Running', 'Fuerza', 'Fútbol', 'Otros'].map(g => `<button data-f="${g}" aria-pressed="${g === filtro}">${NOMBRE[g] || g}</button>`).join('')}</div>
      ${s || '<p class="aviso">No hay entrenos con ese filtro.</p>'}${l.length > cuantos ? '<button class="boton" id="mas">Ver más</button>' : ''}`,
      () => {
        for (const b of $$('[data-f]')) b.onclick = () => { filtro = b.dataset.f; cuantos = 15; pintar(); };
        if ($('#mas')) $('#mas').onclick = () => { cuantos += 20; pintar(); };
        $('#busca').oninput = ev => { busca = ev.target.value; cuantos = 15; const c = ev.target.selectionStart; pintar(); const b = $('#busca'); b.focus(); b.setSelectionRange(c, c); };
      }];
  },

  progreso() {
    const reciente = (a, b) => a.i < b.i ? 1 : -1, ls = Array.from({length: largo}, (_, i) => mas(lunes(HOY), (i - largo + 1) * 7)), corre = deporte === 'Running', de = l => semanaDe(l).flatMap(E).filter(e => deporte === 'Todos' || e.g === deporte).sort(reciente);
    if (!ls.includes(semana)) semana = ls.at(-1);
    const datos = ls.map(l => suma(de(l), e => corre ? e.m / 1000 : e.s / 3600));
    const detalle = () => {
      const x = de(semana), km = suma(x, e => e.m) / 1000, s = suma(x, e => e.s);
      return `${cab(semana === lunes(HOY) ? 'Esta semana' : tramoSemana(semana))}${cifras(corre ? [cifra('Distancia', num(km, 1), 'km'), cifra('Tiempo', x.length ? horas(s) : '0m'), cifra('Desnivel', num(suma(x, e => e.el)), 'm')] : [cifra('Tiempo', x.length ? horas(s) : '0m'), cifra(deporte === 'Fútbol' ? 'Partidos' : 'Entrenos', num(x.length)), cifra('Carga', num(suma(x, e => e.c)))])}`;
    };
    mes = mes || HOY.slice(0, 7);
    const [a, m] = mes.split('-').map(Number), tot = new Date(a, m, 0).getDate(), hueco = (new Date(a, m - 1, 1).getDay() + 6) % 7, delMes = Array.from({length: tot}, (_, i) => `${mes}-${String(i + 1).padStart(2, '0')}`), xm = delMes.flatMap(E).filter(e => deporte === 'Todos' || e.g === deporte), otro = n => clave(new Date(a, m - 1 + n, 1)).slice(0, 7);
    const c = ultimo('t'), fin = c?.f, dc = fin ? rango(fin, 84) : [];
    const anio = +HOY.slice(0, 4), mc = (R.marcas || []).map(q => { const b = q.a.reduce((x, y) => y[1] < x[1] ? y : x); return {n: q.n, e: q.a.find(y => y[0] === anio), b}; }).filter(q => q.e);
    const fp = ultimo('p')?.f, ks = fp ? rango(fp, 56).filter(k => hay(P(k).p)) : [], con = ks.filter(k => E(k).length), sin = ks.filter(k => !E(k).length);
    const noches = dias.filter(d => hay(d.v)), tras = noches.filter(d => E(mas(d.f, -1)).length), libre = noches.filter(d => !E(mas(d.f, -1)).length);
    const versus = (t, x, y, f, color) => hay(x) && hay(y) ? `<div><h3>${t}</h3><p><span>Entrenas</span><u style="width:${x / Math.max(x, y) * 100}%;--c:${color}"></u><span>${f(x)}</span></p><p><span>Descansas</span><u style="width:${y / Math.max(x, y) * 100}%;--c:#8b8b95"></u><span>${f(y)}</span></p></div>` : '', md = (l, q) => media(l.map(k => P(k)[q]));
    const cruces = versus('Pasos al día', md(con, 'p'), md(sin, 'p'), num, COLOR.pasos) + versus('Calorías al día', md(con, 'k'), md(sin, 'k'), num, COLOR.pasos) + versus('Variabilidad de esa noche', media(tras.map(d => d.v)), media(libre.map(d => d.v)), v => `${num(v)} ms`, COLOR.sueno);
    return [`<h1>Progreso</h1><div class="chips">${['Todos', 'Running', 'Fuerza', 'Fútbol'].map(g => `<button data-g="${g}" aria-pressed="${g === deporte}">${NOMBRE[g] || g}</button>`).join('')}</div>
      <section><div id="det">${detalle()}</div><svg class="g pie" id="gs" role="img" aria-label="${corre ? 'Kilómetros' : 'Horas'} por semana"></svg><div class="tramo">${[[12, '12 semanas'], [26, '6 meses'], [52, '1 año']].map(([n, t]) => `<button data-n="${n}" aria-pressed="${n === largo}">${t}</button>`).join('')}</div><div class="filas" id="lis">${de(semana).map(fila).join('')}</div></section>
      <section class="tira"><div class="cab"><button class="flecha" id="mantes" aria-label="Mes anterior">${IZQ}</button><h2>${MESES[m - 1]} ${a}</h2><button class="flecha" id="mdespues" aria-label="Mes siguiente" ${mes >= HOY.slice(0, 7) ? 'disabled' : ''}>${DER}</button></div>
        <div class="siete">${INICIAL.map(x => `<span>${x}</span>`).join('')}${'<span></span>'.repeat(hueco)}${delMes.map(k => { const x = E(k).filter(e => deporte === 'Todos' || e.g === deporte); return `<button data-d="${k}" class="${x.length ? 'hecho' : ''}" aria-label="${corta(k)}${x.length ? ', con entreno' : ''}" ${k > HOY ? 'disabled' : ''}><i ${k === HOY ? 'style="box-shadow:0 0 0 2px #fff"' : ''}>${x.length ? icono(x[0]) : +k.slice(8)}</i></button>`; }).join('')}</div>
        <p class="suave" style="text-align:center;margin-top:8px">${xm.length} ${xm.length === 1 ? 'entreno' : 'entrenos'}, ${xm.length ? horas(suma(xm, e => e.s)) : '0m'}</p></section>
      ${c ? `<section>${cab('Esfuerzo y tolerancia', c.f < HOY ? `Hasta ${corta(c.f)}` : '')}<div id="lt"></div><svg class="g pie" id="gt" role="img" aria-label="Esfuerzo de 7 días y tolerancia de 28 días"></svg><div class="leyenda"><span style="--c:${COLOR.entreno}">Esfuerzo, 7 días</span><span style="--c:${COLOR.gris}">Tolerancia, 28 días</span></div></section>` : ''}
      ${mc.length && (corre || deporte === 'Todos') ? `<section>${cab('Mejores marcas')}<div class="marcas"><p><span>Distancia</span><span>${anio}</span><span>Récord</span></p>${mc.map(q => `<button data-e="${esc(q.e[3])}" class="${q.e[1] <= q.b[1] ? 'top' : ''}"><span>${esc(q.n)}</span><span>${reloj(q.e[1])}<small>${corta(q.e[2])}</small></span><span>${reloj(q.b[1])}<small>${q.b[0]}</small></span></button>`).join('')}</div></section>` : ''}
      ${cruces && deporte === 'Todos' ? `<section>${cab('Días de entreno y de descanso', 'Últimas 8 semanas')}<div class="versus">${cruces}</div>${tras.length ? `<p class="suave pie">Variabilidad de ${noches.length} noches con el reloj. Más alta es mejor.</p>` : ''}</section>` : ''}`,
      () => {
        for (const b of $$('[data-g]')) b.onclick = () => { deporte = b.dataset.g; pintar(); };
        for (const b of $$('[data-n]')) b.onclick = () => { largo = +b.dataset.n; pintar(); };
        for (const b of $$('[data-d]')) b.onclick = () => { sel = b.dataset.d; location.hash = '#hoy'; };
        $('#mantes').onclick = () => { mes = otro(-1); pintar(); }; $('#mdespues').onclick = () => { mes = otro(1); pintar(); };
        const u = corre ? 'km' : 'h';
        grafica('#gs', {n: largo, alto: 170, eje: v => `${num(v, v % 1 ? 1 : 0)} ${u}`, x: i => i === largo - 1 || i % (largo > 26 ? 9 : largo > 12 ? 5 : 3) === (largo - 1) % (largo > 26 ? 9 : largo > 12 ? 5 : 3) ? corta(ls[i]) : '', elegido: () => ls.indexOf(semana), alElegir: i => { semana = ls[i]; $('#det').innerHTML = detalle(); $('#lis').innerHTML = de(semana).map(fila).join(''); }, series: [largo > 12 ? {v: i => datos[i], color: COLOR.entreno, tipo: 'barra'} : {v: i => datos[i], color: COLOR.entreno, area: 1, puntos: 1}]});
        if (c) {
          let s = dc.length - 1;
          const leer = () => { const d = P(dc[s]), mal = /obrecarga/.test(d.s || ''), cal = /Recup|Bajo/.test(d.s || ''); $('#lt').innerHTML = cifras([cifra('Esfuerzo', num(d.e, 1)), cifra('Tolerancia', num(d.t, 1)), `<div><span>${corta(dc[s])}</span>${d.s ? `<em class="pildora ${mal ? 'mal' : cal ? 'calma' : ''}" style="font-style:normal;margin-top:3px">${esc(d.s)}</em>` : ''}</div>`]); };
          leer();
          grafica('#gt', {n: dc.length, alto: 170, x: i => (dc.length - 1 - i) % 21 === 0 ? corta(dc[i]) : '', elegido: () => s, alElegir: i => { s = i; leer(); }, series: [{v: i => P(dc[i]).t, color: COLOR.gris}, {v: i => P(dc[i]).e, color: COLOR.entreno}]});
        }
      }];
  },

  cuerpo() {
    const ns = dias.filter(d => hay(d.sn)).slice(-14), fp = ultimo('p')?.f, ks = fp ? rango(fp, 28) : [];
    noche = ns.some(d => d.f === noche) ? noche : ns.at(-1)?.f; diaPulso = pulso.some(d => d.f === diaPulso) ? diaPulso : pulso.at(-1)?.f; diaPasos = ks.includes(diaPasos) ? diaPasos : fp;
    const j = pulso.findIndex(d => d.f === diaPulso), es = j < 0 ? [] : E(diaPulso), x = j < 0 ? undefined : conEntrenos(pulso[j], es);
    const hora = i => `${String(Math.floor(i / 12)).padStart(2, '0')}:${String(i % 12 * 5).padStart(2, '0')}`;
    const banda = es.map(e => { const [h, m] = e.i.slice(11).split(':').map(Number), a = (h * 60 + m) / 1440; return [a, Math.min(1, a + (e.tt || e.s) / 86400)]; });
    const nocheHtml = () => {
      const d = P(noche), i = Math.round(d.r || 0), c = 2 * Math.PI * 44, otros = q => media(ns.filter(y => y.f !== noche).map(y => y[q]));
      return `${cab('Sueño', cuando(noche))}<div style="display:grid;grid-template-columns:112px minmax(0,1fr);gap:16px;align-items:center">${i ? `<svg width="112" height="112" viewBox="0 0 112 112" role="img" aria-label="Recuperación ${i} de 6"><circle cx="56" cy="56" r="44" fill="none" stroke="#303036" stroke-width="11"/><circle cx="56" cy="56" r="44" fill="none" stroke="${COLOR.sueno}" stroke-width="11" stroke-linecap="round" stroke-dasharray="${c * i / 6} 999" transform="rotate(-90 56 56)"/><text x="56" y="66" text-anchor="middle" fill="#fff" font-size="29" font-weight="700">${i}<tspan font-size="16" font-weight="500" fill="#a9a9b2">/6</tspan></text></svg>` : '<span></span>'}<div class="cifras" style="grid-template-columns:minmax(0,1fr)">${cifra('Has dormido', horas(d.sn), '', hay(otros('sn')) ? `Tu media, ${horas(otros('sn'))}` : '')}${i ? `<div><span>Recuperación</span><b>${RECUP[i]}</b></div>` : ''}</div></div><div class="pie">${cifras([hay(d.sp) ? cifra('Calidad', num(d.sp), '/100') : '', hay(d.v) ? cifra('Variabilidad', num(d.v), 'ms') : '', hay(d.pn) ? cifra('Pulso', num(d.pn), 'ppm') : ''])}</div>`;
    };
    const pulsoHtml = () => hay(minuto) && x && hay(x.h[minuto]) ? cifras([cifra('Hora', hora(minuto)), cifra('Pulso', num(x.h[minuto]), 'ppm')], 'dos') : cifras([cifra('Mínimo', num(x.mi), 'ppm'), cifra('Media', num(x.me), 'ppm'), cifra('Máximo', num(x.ma), 'ppm')]);
    const pasosHtml = () => { const d = P(diaPasos); return `${cab('Actividad', cuando(diaPasos))}${cifras([cifra('Pasos', num(d.p)), cifra('Activo', horas(d.a)), cifra('Calorías', num(d.k))])}`; };
    return [`<h1>Cuerpo</h1>
      ${ns.length ? `<section><div id="nh">${nocheHtml()}</div><svg class="g pie" id="gn" role="img" aria-label="Horas de sueño por noche"></svg><p class="suave pie">Las noches que duermes con el reloj.</p></section>` : ''}
      ${x ? `<section class="tira"><div class="cab"><button class="flecha" id="pa" aria-label="Día anterior" ${j < 1 ? 'disabled' : ''}>${IZQ}</button><h2>Pulso<small style="display:block;font-weight:400">${cuando(diaPulso)}</small></h2><button class="flecha" id="pd" aria-label="Día siguiente" ${j >= pulso.length - 1 ? 'disabled' : ''}>${DER}</button></div><div style="padding:0 8px"><div id="ph">${pulsoHtml()}</div><svg class="g pie" id="gh" role="img" aria-label="Pulso de 24 horas"></svg>${es.length ? `<div class="leyenda">${es.map(e => `<span style="--c:${COLOR.entreno}">${esc(e.n)}, ${e.i.slice(11)}</span>`).join('')}</div>` : ''}</div></section>` : ''}
      ${fp ? `<section><div id="ah">${pasosHtml()}</div><svg class="g pie" id="gp" role="img" aria-label="Pasos por día"></svg></section>` : ''}
      ${!ns.length && !x && !fp ? '<p class="aviso">Aún no hay datos de Polar.</p>' : ''}`,
      () => {
        if (ns.length) grafica('#gn', {n: ns.length, alto: 150, eje: v => `${num(v, v % 1 ? 1 : 0)} h`, x: i => corta(ns[i].f), elegido: () => ns.findIndex(d => d.f === noche), alElegir: i => { noche = ns[i].f; $('#nh').innerHTML = nocheHtml(); }, series: [{v: i => ns[i].sn / 3600, color: COLOR.sueno, tipo: 'barra'}]});
        if (x) {
          $('#pa').onclick = () => { diaPulso = pulso[j - 1].f; minuto = undefined; pintar(); }; $('#pd').onclick = () => { diaPulso = pulso[j + 1].f; minuto = undefined; pintar(); };
          grafica('#gh', {n: 288, alto: 190, desde0: false, x: i => i % 72 === 0 ? `${i / 12} h` : i === 287 ? '24 h' : '', banda, elegido: () => minuto, alElegir: i => { minuto = i; $('#ph').innerHTML = pulsoHtml(); }, series: [{v: i => x.h[i], color: COLOR.pulso, salta: 4, ancho: 1.8}]});
        }
        if (fp) grafica('#gp', {n: 28, alto: 160, eje: v => v >= 1000 ? `${num(v / 1000, v % 1000 ? 1 : 0)} mil` : num(v), x: i => (27 - i) % 7 === 0 ? corta(ks[i]) : '', elegido: () => ks.indexOf(diaPasos), alElegir: i => { diaPasos = ks[i]; $('#ah').innerHTML = pasosHtml(); }, series: [{v: i => P(ks[i]).p, color: COLOR.pasos, tipo: 'barra'}]});
      }];
  },
};

// ---------- detalle de un entreno ----------
let abierta;
function abrir(id) {
  const e = entrenos.find(x => x.id === id); if (!e) return;
  const f = $('#ficha'), nueva = abierta !== id; abierta = id;
  const k = e.i.slice(0, 10), p = P(k), desp = P(mas(k, 1)), zo = e.zo || [], total = suma(zo), an = e.an, lim = R.zonas || [];
  const s = tres(e).filter(Boolean), pon = (t, ...r) => { if (!s.some(q => q.includes(`<span>${t}</span>`))) s.push(cifra(t, ...r)); };
  if (hay(e.fc)) { pon('Pulso', num(e.fc), 'ppm'); pon('Pulso máximo', num(e.fm), 'ppm'); }
  if (e.el > 0 && e.m) pon('Desnivel', num(e.el), 'm');
  if (hay(e.kc)) pon('Calorías', num(e.kc), 'kcal');
  if (hay(e.c)) pon('Carga', num(e.c));
  if (e.g === 'Running' && hay(e.cd)) pon('Cadencia', num(e.cd), 'p/min');
  if (hay(e.pe)) pon('Esfuerzo', num(e.pe), 'de 10');
  const q = [hay(p.p) ? cifra('Pasos', num(p.p)) : '', hay(p.k) ? cifra('Calorías', num(p.k), 'kcal', hay(e.kc) ? `${num(e.kc / p.k * 100)} % en el entreno` : '') : '', hay(p.e) ? cifra('Esfuerzo', num(p.e, 1), '', `Tolerancia ${num(p.t, 1)}`) : '', hay(desp.sn) ? cifra('Sueño después', horas(desp.sn)) : '', hay(desp.r) ? cifra('Recuperación', num(desp.r), 'de 6') : '', hay(desp.v) ? cifra('Variabilidad', num(desp.v), 'ms') : ''].filter(Boolean);
  const vu = (e.vu || []).filter(v => v[0] > 200), rit = vu.map(v => v[1] / v[0] * 1000), mejor = Math.min(...rit), peor = Math.max(...rit);
  const dur = e.tt || e.s;
  f.innerHTML = `<div class="hoja" tabindex="-1" autofocus><div class="volver"><button id="volver">${IZQ}Volver</button></div>
    <div class="nombre"><span class="redondo">${icono(e)}</span><div><h1>${esc(e.n)}</h1><small>${cuando(k)}, ${e.i.slice(11)}</small></div></div>${silueta(e.tr, 3)}
    <section>${cifras(s, 'dos')}${e.du ? '<p class="suave pie">El pulso de este entreno es dudoso.</p>' : ''}</section>
    ${an ? `<section class="texto"><h2>${esc(an.veredicto)}</h2><p>${esc(an.analisis)}</p>${an.mejora ? `<p><b>A mejorar.</b> ${esc(an.mejora)}</p>` : ''}${an.siguiente ? `<p><b>La próxima vez.</b> ${esc(an.siguiente)}</p>` : ''}</section>` : ''}
    ${e.se ? `<section>${cab('Series')}${e.se.filter(x => x[1].length).map(([n, l]) => `<div class="serie"><h3>${esc(n)}</h3><div>${l.map(([r, kg]) => `<span>${esc(r)}${hay(kg) ? ` × ${num(kg, kg % 1 ? 1 : 0)} kg` : /s$/.test(r) ? '' : ' rep.'}</span>`).join('')}</div></div>`).join('')}</section>` : ''}
    ${vu.length > 1 ? `<section>${cab('Kilómetros')}<div class="kms"><p class="t"><span>Km</span><span>Ritmo</span><span>ppm</span></p>${vu.map((v, i) => `<p class="${rit[i] === mejor ? 'mejor' : ''}"><span>${v[0] < 950 ? num(v[0] / 1000, 2) : i + 1}</span><u style="width:${peor > mejor ? 100 - (rit[i] - mejor) / (peor - mejor) * 45 : 100}%">${reloj(rit[i])}</u><span>${hay(v[2]) ? v[2] : ''}</span></p>`).join('')}</div></section>` : ''}
    ${e.cu?.some(hay) ? `<section>${cab('Pulso', '<span id="pl"></span>')}<svg class="g" id="gf" role="img" aria-label="Pulso durante el entreno"></svg></section>` : ''}
    ${total ? `<section>${cab('Zonas de pulso')}<div class="zonas">${zo.map((z, i) => `<p><span>${ZONAN[i]}<small>${i === 0 ? `hasta ${lim[0]}` : i === 4 ? `desde ${lim[3] + 1}` : `${lim[i - 1] + 1} a ${lim[i]}`}</small></span>${z ? `<u style="width:${z / Math.max(...zo) * 100}%;--c:${ZONA[i]}"></u>` : '<span></span>'}<span>${reloj(z)}<small>${num(z / total * 100)} %</small></span></p>`).join('')}</div></section>` : ''}
    ${q.length ? `<section>${cab('Tu cuerpo ese día')}${cifras(q, 'dos')}</section>` : ''}</div>`;
  if (!f.open) f.showModal(); if (nueva) f.scrollTop = 0;
  $('#volver').onclick = () => f.close();
  if (e.cu) { let i; grafica('#gf', {n: e.cu.length, alto: 170, desde0: false, x: j => j === 0 ? '0m' : j === Math.floor(e.cu.length / 2) ? horas(dur / 2) : j === e.cu.length - 1 ? horas(dur) : '', elegido: () => i, alElegir: j => { i = j; $('#pl').textContent = hay(e.cu[i]) ? `${e.cu[i]} ppm a los ${horas(i / e.cu.length * dur)}` : ''; }, series: [{v: j => e.cu[j], color: COLOR.entreno, area: 1, salta: 4}]}); }
  if (!e.cu && !e.visto) completar(e).then(ok => { if (ok && abierta === id && f.open) abrir(id); });
}
$('#ficha').addEventListener('close', () => { abierta = undefined; });
document.addEventListener('click', ev => { const b = ev.target.closest('[data-e]'); if (b) abrir(b.dataset.e); });

// ---------- navegación ----------
let antes;
function pintar() {
  const v = vistas[location.hash.slice(1)] ? location.hash.slice(1) : 'hoy';
  for (let i = vivas.length; i--;) if (!$('#ficha').contains(vivas[i][0]) || !$('#ficha').open) vivas.splice(i, 1)[0][1].disconnect();
  const [html, despues] = vistas[v](), x = antes === v ? $('.chips')?.scrollLeft : 0; antes = v;
  $('#vista').innerHTML = html; despues(); if (x) $('.chips').scrollLeft = x;
  for (const a of $$('nav a')) a.hash === `#${v}` ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
}
addEventListener('hashchange', () => { if ($('#ficha').open) $('#ficha').close(); pintar(); scrollTo(0, 0); });
document.addEventListener('visibilitychange', () => { const h = clave(new Date()); if (!document.hidden && h !== HOY && entrenos.length) { HOY = h; sel = semana = mes = undefined; pintar(); } });

// ---------- Strava en directo ----------
const numero = v => typeof v === 'number' && isFinite(v) ? v : undefined;
// La primera respuesta de una herramienta del conector, o undefined si falla.
const pedir = (herramienta, datos) => new Promise(ok => {
  let fin; const listo = v => { ok(v); if (typeof fin === 'function') fin(); fin = true; };
  setTimeout(() => ok(), 30000);
  try { const q = mcp.watchTool('Strava', herramienta, datos, ev => { if (ev.type === 'data') listo(ev.result?.payload); else if (ev.type === 'error') listo(); }); if (fin === true) q?.(); else fin = q; } catch { ok(); }
});
// La polilínea se queda en su forma, en un cuadro de 0 a 100: ni se guarda ni se dibuja dónde fue.
function forma(txt) {
  if (typeof txt !== 'string' || txt.length < 8) return;
  let i = 0, a = 0, b = 0; const l = [], leer = () => { let r = 0, d = 0, c; do { c = txt.charCodeAt(i++) - 63; r |= (c & 31) << d; d += 5; } while (c >= 32 && i < txt.length); return r & 1 ? ~(r >> 1) : r >> 1; };
  while (i < txt.length) { a += leer(); b += leer(); l.push([b, -a]); }
  const c = Math.cos(l[0][1] / 1e5 * Math.PI / 180), xs = l.map(q => q[0] * c), ys = l.map(q => q[1]), x = Math.min(...xs), y = Math.min(...ys), f = 100 / Math.max(Math.max(...xs) - x, Math.max(...ys) - y, 1);
  return 'M' + l.map((_, j) => `${((xs[j] - x) * f).toFixed(1)} ${((ys[j] - y) * f).toFixed(1)}`).join('L');
}
function mezclar(payload) {
  const lista = payload?.activities; if (!Array.isArray(lista)) return false;
  const ya = new Map(entrenos.map(e => [e.id, e]));
  for (const a of lista) {
    if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(a.start_local)) continue;
    const e = ya.get(String(a.id)); if (e) { if (a.name) e.n = String(a.name); continue; }
    const q = a.summary || {}, g = GRUPO[a.sport_type] || 'Otros', bola = g === 'Fútbol';
    entrenos.push({id: String(a.id), n: String(a.name || 'Entreno'), d: String(a.sport_type), g, i: a.start_local.slice(0, 16), m: bola ? undefined : numero(q.distance) || undefined, s: numero(bola ? q.elapsed_time : q.moving_time), tt: numero(q.elapsed_time), el: numero(q.elevation_gain), kc: numero(q.total_calories), cd: numero(q.avg_cadence), tr: bola ? undefined : forma(a.reduced_polyline), nuevo: 1});
  }
  entrenos.sort((a, b) => a.i < b.i ? 1 : -1); indexar(); return true;
}
// Pulso, zonas, carga, vueltas y series de un entreno que aún no los tiene.
async function completar(e) {
  if (!mcp) return false;
  e.visto = 1;
  const [r, s, w] = await Promise.all([pedir('get_activity_performance', {activity_id: e.id}), pedir('get_activity_streams', {activity_id: e.id, streams: ['time', 'heart_rate'], resolution: 1000}), e.se || !['Fuerza', 'Otros'].includes(e.g) || MONTE.includes(e.d) ? undefined : pedir('get_strength_workout_details', {activity_ids: [e.id]})]);
  if (r) {
    e.fc ??= numero(r.average_heartrate); e.fm ??= numero(r.max_heartrate);
    if (e.g === 'Running' && Array.isArray(r.laps)) e.vu = r.laps.map(v => [Math.round(numero(v.distance) || 0), numero(v.moving_time) || 0, hay(numero(v.avg_hr)) ? Math.round(v.avg_hr) : null]);
    if (e.g === 'Running' && Array.isArray(r.best_efforts)) for (const b of r.best_efforts) {
      const m = (R.marcas || []).find(x => x.n === ({'400m': '400 m', '1K': '1 km', '5K': '5 km', '10K': '10 km', 'Half-Marathon': 'Media maratón', Marathon: 'Maratón'}[b.display_text])), t = numero(b.value), a = +e.i.slice(0, 4);
      if (!m || !t) continue;
      const y = m.a.find(x => x[0] === a); if (!y) m.a.push([a, t, e.i.slice(0, 10), e.id]); else if (t < y[1]) y.splice(1, 3, t, e.i.slice(0, 10), e.id);
    }
  }
  const t = s?.time, h = s?.heart_rate;
  if (Array.isArray(t) && Array.isArray(h) && t.length === h.length && t.length > 10) {
    const fin = t.at(-1) + 1, cubos = Array.from({length: PUNTOS}, () => []), zo = [0, 0, 0, 0, 0], lim = R.zonas || [], pasos = t.slice(1).map((x, i) => x - t[i]).sort((a, b) => a - b), tope = Math.max(3, pasos[pasos.length >> 1] * 3);
    let c = 0;
    h.forEach((x, i) => {
      if (!numero(x)) return;
      cubos[Math.min(PUNTOS - 1, Math.floor(t[i] / fin * PUNTOS))].push(x);
      const d = Math.min(tope, i ? t[i] - t[i - 1] : 1), z = [.5, .6, .7, .8, .9].filter(q => x >= q * FC_MAX).length, j = lim.findIndex(q => q === null || x <= q);
      c += d * z / 60; zo[j < 0 ? 4 : j] += d;
    });
    e.cu = cubos.map(l => l.length ? Math.round(media(l)) : null); e.zo = zo.map(Math.round); e.c ??= Math.round(c * 10) / 10; e.fc ??= media(h.filter(numero)); e.fm ??= Math.max(...h.filter(numero));
  }
  const ej = Array.isArray(w) ? w.find(x => String(x.activity_id) === e.id)?.exercise_sets : undefined;
  if (Array.isArray(ej) && ej.length) {
    const por = new Map();
    for (const x of ej) { const n = EJERCICIO[x.exercise_name] || String(x.exercise_name), r = x.reps?.value || x.duration?.value; if (r) por.set(n, [...(por.get(n) || []), [String(r), numero(parseFloat(x.weight?.value))]]); }
    if (por.size) e.se = [...por];
  }
  return !!(r || s || w);
}
async function directo() {
  mcp = await window.claude?.use?.('mcp'); if (!mcp) return;
  const desde = `${mas(entrenos[0]?.i.slice(0, 10) || HOY, -7)}T00:00:00`, repintar = () => { if (document.activeElement?.id !== 'busca') pintar(); };
  mcp.watchTool('Strava', 'list_activities', {range_start: desde, first: 50, include_polyline: true}, async ev => {
    if (ev.type === 'error') { vivo = false; return repintar(); }
    if (ev.type !== 'data' || !mezclar(ev.result?.payload)) return;
    vivo = true; repintar();
    for (const e of entrenos.filter(x => x.nuevo && !x.visto).slice(0, 15)) if (await completar(e)) { repintar(); if (abierta === e.id) abrir(e.id); }
  });
}

(async () => {
  try {
    const leer = async n => { const r = await fetch(`datos/${n}.json`); if (!r.ok) throw Error(n); return r.json(); };
    let r; [dias, pulso, entrenos, r] = await Promise.all(['dias', 'pulso', 'entrenos', 'resumen'].map(leer));
    R = r[0] || {}; indexar(); ruta = await leer('plan').catch(() => []); pintar();
  } catch { $('#vista').innerHTML = '<p class="aviso">No se han podido cargar tus datos. Cierra la app y vuelve a abrirla.</p>'; return; }
  directo().catch(() => {});
})();
}
