// Las sesiones de cada semana (de lunes a domingo). "corto" es el nombre en el tamaño pequeño.
const SESIONES = [
  { id: "empuje", tipo: "Fuerza", name: "Empuje", corto: "Empuje" },
  { id: "carrera1", tipo: "Carrera", name: "Carrera 1", corto: "Carrera 1" },
  { id: "tiron", tipo: "Fuerza", name: "Tirón", corto: "Tirón" },
  { id: "futbol", tipo: "Fútbol", name: "Fútbol", corto: "Fútbol" },
  { id: "pierna", tipo: "Fuerza", name: "Pierna y pliometría", corto: "Pierna" },
  { id: "carrera2", tipo: "Carrera", name: "Carrera 2", corto: "Carrera 2" },
];
const N = SESIONES.length, ES = "es-ES";

const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const system = ({ ground = { light: "#FFFFFF", dark: "#1F1F1F" }, well = { light: "#F4F4F4", dark: "#2C2C2C" }, ink = { light: "#1A1A1A", dark: "#EFEFEF" }, gray = { light: "#1A1A1AB3", dark: "#EFEFEFB3" }, accent = ink, muted = { light: "#1A1A1A9E", dark: "#EFEFEF8C" } } = {}) => {
  const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: ink, lineLimit: 1, ...o }), pill = (label, color, { icon, font = 15, ...o }) => HStack({ spacing: 6, clip: "capsule", ...o }, icon ? Icon(icon, { font: 17, weight: "semibold", color }) : null, t(label, font, "semibold", { color, padding: { trailing: icon ? 4 : 0 } }));
  return { ground, well, ink, gray, accent, muted, t, second: (s, font = 15, o = {}) => t(s, font, "regular", { color: gray, ...o }),
    main: (label, action, args, o) => Button({ action, args, hidden: o?.hidden }, pill(label, ground, { height: 40, padding: { horizontal: 16 }, background: ink, ...o, hidden: undefined })),
    quiet: (label, action, args, o) => Button({ action, args, hidden: o?.hidden }, pill(label, ink, { height: 32, padding: { horizontal: 12 }, border: { color: { color: ink, opacity: 0.2 }, width: 1 }, ...o, hidden: undefined })),
    hero: (label, value, font = 34, o = {}) => VStack({ align: "leading", spacing: 2 }, t(label, 15, "regular", { color: gray }), t(value, font, "bold", { contentTransition: "numericText", accentable: true, ...o })),
    root: { containerBackground: { linear: [ground, ground] }, tint: accent, color: ink, lineGap: 3, padding: 4, ...FULL } }; };
const S = system({ ground: { light: "#FFFFFF", dark: "#161618" }, well: { light: "#F2F2F4", dark: "#29292D" }, ink: { light: "#1A1A1A", dark: "#F5F5F5" }, gray: { light: "#63636D", dark: "#F5F5F5B3" }, accent: "#FC4C02", muted: { light: "#6D6D78", dark: "#F5F5F599" } });
const BOTON = "#D63F00", BLANCO = "#FFFFFF";   // el naranja del botón es más profundo para que el texto blanco se lea
const { t, second, hero, quiet } = S, faint = opacity => ({ color: S.ink, opacity }), LEFT = { maxWidth: "infinity", frameAlign: "leading" };

const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const daysFrom = (first, n) => Array.from({ length: n }, (_, i) => first + i);
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });
const weekOf = (day, firstWeekday = 0) => daysFrom(day - (partsOf(day).weekday - firstWeekday + 7) % 7, 7);
const DIAS = ["L", "M", "X", "J", "V", "S", "D"], CORTOS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"];

// done: [[id, día]] en el orden de los toques. Al cambiar de semana, lo guardado ya no cuenta.
const semana = ctx => {
  const today = dayOf(ctx.now, ctx.timeZone), days = weekOf(today, 1), done = ctx.state.week === days[0] ? ctx.state.done : [];
  return { today, days, done, left: N - done.length, dias: days[6] - today + 1 };
};
const guardar = (ctx, done) => { ctx.state.week = semana(ctx).days[0]; ctx.state.done = done; };
const enDias = n => (n === 1 ? "hoy" : "en " + n + " días");
const faltan = n => (n === 0 ? "Semana hecha" : (n === 1 ? "Falta " : "Faltan ") + n);

// Los 7 días de la semana. Cada sesión hace crecer la barra de su día; un día sin sesión es un punto.
const barras = (w, { days, today, done }, W, h, letras = true) => {
  const paso = W / 7, a = Math.min(20, paso * 0.62);
  return HStack({ spacing: 0, align: "bottom", width: W, label: w }, days.map((d, i) => { const k = done.filter(x => x[1] === d).length, hoy = d === today;
    return VStack({ spacing: 4, width: paso }, ZStack({ align: "bottom", frameAlign: "bottom", width: a, height: h },
      RoundedRectangle({ radius: a / 3, width: a, height: k ? a + (h - a) * Math.min(k, 3) / 3 : a, fill: k ? S.accent : faint(hoy ? 0.45 : 0.14) })),
      letras ? t(DIAS[i], 13, hoy ? "bold" : "regular", { label: CORTOS[i] + ", " + k + (k === 1 ? " hecho" : " hechos"), color: hoy ? S.ink : S.gray }) : null); }));
};
// Hechos por tipo: carrera, fuerza y fútbol
const tipos = done => HStack({ spacing: 0, maxWidth: "infinity" }, ["Carrera", "Fuerza", "Fútbol"].map(k => { const de = SESIONES.filter(s => s.tipo === k);
  return VStack({ align: "leading", spacing: 2, ...LEFT }, t(k, 13, "regular", { color: S.gray }), t(de.filter(s => done.some(d => d[0] === s.id)).length + " de " + de.length, 15, "bold")); }));
const main = (label, action, args, icon) => Button({ action, args }, HStack({ spacing: 8, height: 40, padding: { horizontal: 12 }, background: BOTON, clip: "capsule", maxWidth: "infinity", margin: { horizontal: -4, bottom: -4 } },
  icon ? Icon(icon, { font: 20, color: BLANCO, label: "Por hacer" }) : null, t(label, 15, "semibold", { color: BLANCO, ...(icon ? LEFT : {}) })));
const tick = on => Icon(on ? "check-circle" : "circle", { style: on ? "fill" : "regular", label: on ? "Hecho" : "Por hacer", font: 20, color: S.accent });

widget = {
  layout: 2,
  initialState: { week: 0, done: [], bak: null },
  refreshMinutes: 720,
  leftOut: { medium: ["undo"], large: ["undo"], extraLarge: ["undo"] },   // ahí un segundo toque en la fila la desmarca
  timeline(ctx) { return midnights(ctx.now); },
  actions: {
    toggle(ctx, a) {
      const w = semana(ctx), on = w.done.some(d => d[0] === a.id);
      guardar(ctx, on ? w.done.filter(d => d[0] !== a.id) : [...w.done, [a.id, w.today]]); ctx.state.bak = null;
    },
    undo(ctx) { const w = semana(ctx), b = ctx.state.bak; guardar(ctx, b && b.week === w.days[0] ? b.done : w.done.slice(0, -1)); ctx.state.bak = null; },
    reset(ctx) { const w = semana(ctx); ctx.state.bak = { week: w.days[0], done: w.done }; guardar(ctx, []); },
  },
  render(ctx) {
    const f = ctx.family, w = semana(ctx), { done, left } = w, n = done.length, W = ctx.width - 40, H = ctx.height - 40;
    const root = { ...S.root, align: "leading", spacing: 0 };
    const dia = id => { const d = done.find(x => x[0] === id); return d ? CORTOS[d[1] - w.days[0]] : null; };
    const fila = (h, font, conDia) => s => { const d = dia(s.id);
      return Button({ action: "toggle", args: { id: s.id } }, HStack({ spacing: font > 13 ? 12 : 6, height: h, maxWidth: "infinity" }, tick(!!d),
        t(s.name, font, d ? "regular" : "semibold", { color: d ? S.gray : S.ink, ...LEFT }), conDia ? second(d || "", 15, { fixedSize: true }) : null)); };

    if (f === "small") {
      const next = SESIONES.find(s => !dia(s.id)), puede = n > 0 || (ctx.state.bak && ctx.state.bak.week === w.days[0]);
      return VStack(root,
        HStack({ align: "top", spacing: 0, height: 44 }, hero("Entrenos", left ? faltan(left) : "¡Hechos!", 20), Spacer({ minLength: 0 }),
          Button({ action: "undo", hidden: !puede, margin: { top: -4, trailing: -4 } }, Icon("arrow-bend-up-left", { label: "Deshacer", font: 17, color: S.gray, width: 32, height: 32 }))),
        Spacer({ minLength: 0 }), barras(n + " de " + N + " hechos", w, W, 30, false), Spacer({ minLength: 0 }),
        next ? main(next.corto, "toggle", { id: next.id }, "circle") : main("Reiniciar", "reset"));
    }
    if (f === "medium") {
      return HStack({ ...root, align: "top", spacing: 12 },
        VStack({ align: "leading", spacing: 0, width: 118, maxHeight: "infinity" }, hero("Entrenos", left ? faltan(left) : "6 de 6", 28), Spacer({ minLength: 0 }), barras(n + " de " + N + " hechos", w, 118, 38)),
        left ? VStack({ ...FULL, margin: { vertical: -4 } }, List({ id: "sesiones", spacing: 0 }, Header({ height: 32 }, t("Plan", 15, "semibold", LEFT)), SESIONES.map(fila((H - 24) / 3, 13, false))))
          : VStack(FULL, Spacer({ minLength: 0 }), main("Reiniciar", "reset")));
    }
    const cabeza = hero("Entrenos por hacer", left ? left + " " + enDias(w.dias) : "Semana hecha", 28);
    const filas = h => VStack({ spacing: 0, maxWidth: "infinity" }, SESIONES.map(fila(h, 15, true)));
    if (f === "large") return VStack(root,
      HStack({ align: "center", spacing: 0, height: 60 }, cabeza, Spacer({ minLength: 0 }),
        left ? barras(n + " de " + N + " hechos", w, 126, 40) : quiet("Reiniciar", "reset")),
      Spacer({ minLength: 0 }), filas(Math.floor((H - 72) / N)));

    const arriba = HStack({ align: "top", spacing: 0, height: 56 }, cabeza, Spacer({ minLength: 0 }), left ? null : quiet("Reiniciar", "reset"));
    if (f === "extraWide") { const c = (W - 32) / 2;
      return HStack({ ...root, spacing: 32 }, VStack({ align: "leading", spacing: 0, width: c, maxHeight: "infinity" }, arriba, Spacer({ minLength: 0 }), barras(n + " de " + N + " hechos", w, c, 120), Spacer({ minLength: 0 }), tipos(done)),
        VStack({ width: c, spacing: 0 }, filas(Math.floor(H / N)))); }
    return VStack(root, arriba, Spacer({ minLength: 0 }), barras(n + " de " + N + " hechos", w, W, 84), Spacer({ minLength: 0 }), tipos(done), Spacer({ minLength: 0 }), filas(40));
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const { done } = semana(ctx); return Gauge({ value: done.length, max: N, valueLabel: done.length + "/" + N, label: "Entrenos", style: "circularCapacity" }); },
    rectangular: ctx => { const { done, left, dias } = semana(ctx); return VStack({ align: "leading", spacing: 3, maxWidth: "infinity", frameAlign: "leading" },
      HStack({ spacing: 4 }, Icon("barbell", { font: 14, style: "fill" }), Text("Entrenos", { font: 15, weight: "semibold" })),
      Text(left ? faltan(left) + " " + enDias(dias) : "Semana hecha", { font: 15, lineLimit: 1, minScale: 0.6 }),
      Progress({ value: done.length, total: N })); },
    inline: ctx => { const { left } = semana(ctx); return Text(left ? faltan(left) + (left === 1 ? " entreno" : " entrenos") : "Semana hecha"); },
  },
};
