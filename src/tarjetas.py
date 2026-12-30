"""Tarjetas del dashboard: dibujos en SVG hechos con las tablas ya limpias.

Power BI solo las enseña. Los números salen de las mismas tablas que las medidas DAX.
"""

import re
from html import escape

import pandas as pd

from config import FC_MAX, GRUPOS, ZONAS_FC
from musculos import mapa_muscular, por_musculo, reparto, tabla_musculos
from svg import (
    APAGADO, BLANCO, GRIS, NARANJA, PISTA, ancho, anima, barra, caja, cifra, dato, icono, imagen, linea, lineas, parrafo,
    pastilla, recorrido, recortar, t, tarjeta,
)

MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
DIAS = "lun mar mié jue vie sáb dom".split()
DIAS_LARGOS = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
MESES_LARGOS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
NOMBRE = {"Running": "Carrera", "Fuerza": "Fuerza", "Fútbol": "Fútbol"}
SEMANAS_CON_TARJETA = 53
UN_DIA = pd.Timedelta(days=1)


# --- Formatos ------------------------------------------------------------------------


def num(x, decimales=0) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def tiempo(segundos) -> str:
    minutos = round(segundos / 60)
    return f"{minutos // 60}h {minutos % 60:02d}m" if minutos >= 60 else f"{minutos}m"


def reloj(segundos) -> str:
    s = round(segundos)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def ritmo(segundos, metros) -> str:
    return reloj(segundos / metros * 1000) if metros and pd.notna(metros) and segundos else "–"


def fecha(f, anio=False) -> str:
    return f"{f.day} {MESES[f.month - 1]}" + (f" {f.year}" if anio else "")


def hay(x) -> bool:
    return x is not None and pd.notna(x) and x != 0


# --- Datos comunes -------------------------------------------------------------------


def juntar(tablas: dict, hoy: pd.Timestamp) -> pd.DataFrame:
    dim = tablas["dim_actividad"][["actividad_id", "nombre", "tipo_sesion", "inicio_local", "fc_dudosa", "trazado_svg"]]
    act = tablas["fct_actividad"].merge(dim, on="actividad_id")
    act = act[act["fecha"] <= hoy].sort_values("inicio_local", ascending=False, kind="stable").reset_index(drop=True)
    origen = tablas["fct_consejo"]["origen_carga"].iloc[0]
    return act.assign(grupo=act["deporte"].map(GRUPOS).fillna("Otros"), carga=act[f"carga_{origen}"].fillna(0))


def con_gps(a) -> bool:
    return pd.notna(a.gps_completo) and bool(a.gps_completo)


def entre(act, desde, dias) -> pd.DataFrame:
    return act[(act["fecha"] >= desde) & (act["fecha"] < desde + dias * UN_DIA)]


# --- Frases y piezas nuevas ----------------------------------------------------------


def frase(blanca, naranja, datos, cuando) -> str:
    """La cabecera de cada página: lo más importante, en una línea."""
    w, h = 1232, 88
    px = 30
    while ancho(f"{blanca} {naranja}", px) > w - 10 and px > 18:
        px -= 1
    texto = (f'<text x="0" y="46" font-size="{px}" font-weight="700" fill="{BLANCO}">{escape(blanca)}'
             f'<tspan dx="9" fill="{NARANJA}">{escape(naranja)}</tspan></text>')
    c = t(0, 12, cuando, 12, GRIS) + f'<g {anima("sube")}>{texto}</g>'
    c += f'<g {anima("sube", 0.25)}>{t(0, 74, "   /   ".join(d for d in datos if d), 13.5, GRIS)}</g>'
    return tarjeta(w, h, c, fondo=False)


def carga_reciente(act, hoy) -> tuple[float, float]:
    return entre(act, hoy - 6 * UN_DIA, 7)["carga"].sum(), entre(act, hoy - 27 * UN_DIA, 28)["carga"].sum() / 4


def frase_inicio(act, plan, hoy) -> str:
    lunes = hoy - hoy.day_of_week * UN_DIA
    siete, media = carga_reciente(act, hoy)
    cambio = siete / media - 1 if media else 0
    blanca = "Semana muy cargada." if cambio > 0.3 else "Semana floja." if cambio < -0.3 else "Vas en tu línea."
    vigente = plan[plan["fecha"] == lunes]
    falta = {GRUPOS[p.deporte]: p.sesiones_min - p.sesiones_que_cuentan for p in vigente.itertuples()}
    nombres = {"Running": ("carrera", "carreras"), "Fuerza": ("sesión de fuerza", "sesiones de fuerza"), "Fútbol": ("partido", "partidos")}
    partes = [f"{falta[g]} {nombres[g][falta[g] > 1]}" for g in nombres if falta.get(g, 0) > 0]
    naranja = f"Te falta{'n' if sum(max(n, 0) for n in falta.values()) > 1 else ''} {' y '.join([', '.join(partes[:-1]), partes[-1]] if len(partes) > 1 else partes)}." if partes else "Plan de la semana cumplido." if len(vigente) else ""
    estas = entre(act, lunes, 7)
    return frase(blanca, naranja, [
        f"Carga {num(siete)}, un {abs(cambio):.0%} {'por encima' if cambio >= 0 else 'por debajo'} de tu media" if media else "",
        f"{tiempo(estas['duracion_s'].sum())} de entreno esta semana",
        f"{estas['fecha'].nunique()} {'día' if estas['fecha'].nunique() == 1 else 'días'} de {hoy.day_of_week + 1}",
    ], f"{DIAS_LARGOS[hoy.day_of_week]} {hoy.day} de {MESES_LARGOS[hoy.month - 1]} de {hoy.year}")


def frase_actividades(act, hoy) -> str:
    mes = entre(act, hoy - 27 * UN_DIA, 28)
    por_grupo = mes["grupo"].value_counts()
    racha = 0
    lunes = hoy - hoy.day_of_week * UN_DIA
    if entre(act, lunes, 7).empty:  # la semana acaba de empezar: se cuenta desde la anterior
        lunes -= 7 * UN_DIA
    while len(entre(act, lunes - 7 * racha * UN_DIA, 7)):
        racha += 1
    return frase(
        f"Has entrenado {mes['fecha'].nunique()} de los últimos 28 días.", f"{racha} {'semana seguida' if racha == 1 else 'semanas seguidas'}." if racha else "Hoy es buen día para volver.",
        [f"{n} de {NOMBRE.get(g, g).lower()}" for g, n in por_grupo.items()] + [tiempo(mes["duracion_s"].sum())], "Pulsa un día o un entreno para verlo entero",
    )


def frase_carrera(act, metas, hoy) -> str:
    anio = act[(act["grupo"] == "Running") & (act["fecha"].dt.year == hoy.year)]
    ahora, antes = (entre(act[act["tipo_sesion"] == "Rodaje"], hoy - n * UN_DIA, 28) for n in (27, 55))
    paso = lambda d: d["tiempo_movimiento_s"].sum() / d["distancia_llana_m"].sum() * 1000 if d["distancia_llana_m"].sum() else None
    a, b = paso(ahora), paso(antes)
    cambio = round(b - a) if a and b else 0
    blanca = f"Tus rodajes van {abs(cambio)} s por km más {'rápidos' if cambio > 0 else 'lentos'}." if abs(cambio) >= 3 else "Tus rodajes mantienen el ritmo." if a and b else "Aún no hay rodajes para comparar."
    vivos = metas[metas["fecha"] >= hoy].sort_values("fecha")
    if len(vivos):
        o = vivos.iloc[0]
        naranja = f"{(o['fecha'] - hoy).days} días para {o['carrera']}, a por {reloj(o['tiempo_s'])}."
    else:
        naranja = f"{num(anio['distancia_m'].sum() / 1000)} km en {hoy.year}."
    return frase(blanca, naranja, [
        f"{reloj(a)}/km ajustado al desnivel, antes {reloj(b)}/km" if a and b else "", f"{len(anio)} carreras este año",
        f"{num(anio['desnivel_m'].sum())} m de subida",
    ], "Últimos 28 días frente a los 28 anteriores")


def frase_fuerza(act, series, hoy) -> str:
    mes = series[(series["fecha"] > hoy - 28 * UN_DIA) & series["ejercicio"].notna()]
    total = por_musculo(mes).groupby("musculo")["series"].sum().sort_values(ascending=False)
    sesiones_ = entre(act[act["grupo"] == "Fuerza"], hoy - 27 * UN_DIA, 28)
    if total.empty:
        return frase(f"{len(sesiones_)} sesiones de fuerza en 28 días.", "Sin series apuntadas.", ["Apunta ejercicios y repeticiones en Strava"], "Últimos 28 días")
    pierna = total.reindex(["Cuádriceps", "Isquios", "Glúteo", "Gemelo"]).fillna(0)
    primero = total.index[0]
    naranja = "La pierna está sin trabajar." if pierna.sum() == 0 else "Torso y espalda, sin trabajar." if total.get("Dorsal", 0) == 0 else f"{num(pierna.sum())} series de pierna."
    con_series = mes["actividad_id"].nunique()
    con_peso = mes[mes["peso_kg"] > 0]
    mejor = ""
    if len(con_peso):
        m = con_peso.loc[(con_peso["peso_kg"] * (1 + con_peso["repeticiones"].astype(float) / 30)).idxmax()]
        mejor = f"{m['ejercicio']}: {int(m['repeticiones'])} repeticiones con {num(m['peso_kg'])} kg"
    return frase(f"{'Los' if primero.endswith('s') and primero in ('Isquios', 'Cuádriceps') else 'El'} {primero.lower()} es lo que más trabajas.", naranja, [
        f"{len(mes)} series", f"{con_series} de {len(sesiones_)} sesiones con series apuntadas", mejor,
    ], "Últimos 28 días")


def proxima_fuerza(sesiones_propuestas, hoy) -> str:
    """La siguiente sesión de fuerza del plan, ejercicio a ejercicio."""
    w, h = 400, 234
    futuras = sesiones_propuestas[sesiones_propuestas["sesion"].str.contains("uerza", na=False)]
    if futuras.empty:
        return tarjeta(w, h, parrafo(20, 120, "No hay ninguna sesión de fuerza en los próximos 7 días.", 13.5, 350, 2), "Próxima fuerza")
    f = futuras.iloc[0]
    c = t(20, 62, f.sesion.replace("Fuerza: ", "").capitalize(), 20, BLANCO, 700)
    partes = [p.strip(" .") for p in re.split(r",\s+(?=[^,]*\d+ ?x)|\. ", f.detalle) if p.strip(" .")]
    for i, parte in enumerate(partes[:4]):
        cuanto = re.search(r"\d+ ?x ?\d+", parte)
        y = 98 + i * 34
        c += f'<path d="M20 {y - 20}H{w - 20}" stroke="#2B2B30"/>'
        if cuanto:
            c += t(20, y, recortar(parte[: cuanto.start()].strip().capitalize(), 13.5, 230), 13.5, BLANCO, 600) + t(w - 20, y, cuanto[0].replace("x", "×"), 14, NARANJA, 700, "end")
        else:
            c += t(20, y, recortar(parte, 12.5, w - 40), 12.5, GRIS)
    return tarjeta(w, h, c, "Próxima fuerza", f.dia)


def temporada(act, metas, oficiales, hoy) -> str:
    """12 meses de km, las carreras corridas y las que vienen."""
    w, h = 1232, 190
    corre = act[act["grupo"] == "Running"]
    vivos = metas[metas["fecha"] >= hoy].sort_values("fecha").head(4)
    inicio = (hoy.replace(day=1) - pd.DateOffset(months=11)).normalize()
    fin = max([hoy.replace(day=1) + pd.DateOffset(months=2), *(f.replace(day=1) + pd.DateOffset(months=1) for f in vivos["fecha"])])
    meses = list(pd.date_range(inicio, fin, freq="MS"))[:-1]
    paso = (w - 40) / len(meses)
    km = [corre.loc[(corre["fecha"] >= m) & (corre["fecha"] < m + pd.DateOffset(months=1)), "distancia_m"].sum() / 1000 for m in meses]
    tope, base = max([*km, 1]), 160
    c = f'<path d="M20 {base}H{w - 20}" stroke="#3A3A40"/>'
    for i, (m, n) in enumerate(zip(meses, km)):
        x, actual = 20 + i * paso, m.month == hoy.month and m.year == hoy.year
        if n:
            alto = 62 * n / tope
            c += caja(x + 5, base - alto, paso - 10, alto, 5, NARANJA if actual else "#A8431A")
            c += t(x + paso / 2, base - alto - 6, num(n), 11.5, BLANCO if actual else GRIS, 600, "middle")
        c += t(x + paso / 2, base + 17, MESES[m.month - 1], 11.5, BLANCO if actual else GRIS, 400, "middle")
    lugar = lambda f: 20 + ((f - inicio).days / (fin - inicio).days) * (w - 40)
    pasadas = [(f.fecha, f.carrera, reloj(f.tiempo_s), False) for f in oficiales[oficiales["fecha"] >= inicio].sort_values("fecha").itertuples()]
    for dia, nombre, marca, futura in pasadas + [(f.fecha, f.carrera, f"objetivo {reloj(f.tiempo_s)}", True) for f in vivos.itertuples()]:
        x = lugar(dia)
        c += f'<path d="M{x:.1f} 56V78" stroke="{NARANJA if futura else BLANCO}" stroke-dasharray="2 4" opacity=".7"/>'
        c += f'<circle cx="{x:.1f}" cy="56" r="6" fill="{NARANJA if futura else BLANCO}"/>'
        lado, dx = ("end", -12) if x > w - 260 else ("start", 12)
        c += t(x + dx, 55, recortar(nombre, 13, 220), 13, BLANCO, 600, lado) + t(x + dx, 71, f"{fecha(dia)}, {marca}", 11.5, GRIS, 400, lado)
    pie = "Km por mes" if len(vivos) else "Km por mes. Tus próximas carreras salen aquí si las escribes en objetivos.csv"
    return tarjeta(w, h, c, "Tu temporada", pie)


RECUPERACION = {1: "Muy baja", 2: "Baja", 3: "Regular", 4: "Aceptable", 5: "Buena", 6: "Muy buena"}


def recuperacion(salud, hoy) -> str:
    """Lo que Polar mide mientras duermes, comparado con tus noches anteriores."""
    w, h = 608, 300
    con_datos = salud.dropna(subset=["recuperacion", "sueno_s", "sueno_puntos", "pulso_noche"], how="all")
    if con_datos.empty:
        c = icono("Sueño", 280, 84, 48, APAGADO, 1.4) + t(304, 172, "Aquí saldrán tu sueño y tu recuperación", 15, BLANCO, 600, "middle")
        c += t(304, 196, "Conecta Polar y duerme con el reloj puesto", 12.5, GRIS, 400, "middle")
        return tarjeta(w, h, c, "Recuperación")
    n = con_datos.iloc[-1]
    antes = con_datos.iloc[:-1].tail(28)
    nivel, radio = n["recuperacion"], 52
    vuelta = 2 * 3.1416 * radio
    comun = f'cx="82" cy="116" r="{radio}" fill="none" stroke-width="11"'
    c = f'<circle {comun} stroke="{PISTA}"/>'
    if hay(nivel):
        # pathLength=1 deja usar la misma animación que las líneas; el hueco final es lo que falta para 6.
        c += (f'<circle {comun} stroke="{NARANJA}" stroke-linecap="round" stroke-dasharray="{vuelta * nivel / 6:.0f} 999" '
              f'transform="rotate(-90 82 116)"/>')
        c += f'<g {anima("sube")}>' + t(82, 124, f"{int(nivel)}/6", 26, BLANCO, 700, "middle") + "</g>"
        c += t(82, 194, RECUPERACION[int(nivel)], 14, NARANJA, 700, "middle")
    else:
        c += t(82, 122, "–", 26, GRIS, 700, "middle") + t(82, 194, "Sin recuperación", 12.5, GRIS, 400, "middle")
    filas = (("Sueño", "sueno_s", tiempo, ""), ("Calidad del sueño", "sueno_puntos", num, "de 100"), ("Pulso al dormir", "pulso_noche", num, "ppm"),
             ("Variabilidad del pulso", "variabilidad_ms", num, "ms"))
    for i, (nombre, columna, formato, unidad) in enumerate(filas):
        y, media = 72 + i * 36, antes[columna].mean()
        c += f'<path d="M176 {y + 12}H{w - 20}" stroke="#2B2B30"/>' + t(176, y, nombre, 13.5, BLANCO, 600)
        c += t(410, y, f"{formato(n[columna])} {unidad}".strip() if hay(n[columna]) else "–", 14.5, BLANCO, 700, "end")
        c += t(w - 20, y, f"tu media: {formato(media)}" if hay(media) else "", 12, GRIS, 400, "end")
    noches = con_datos.set_index("fecha")["sueno_s"]
    ultima_noche = n["fecha"]
    for i in range(14):
        dia = ultima_noche - (13 - i) * UN_DIA
        s = noches.get(dia)
        x, alto = 20 + i * 41, 52 * min((s if hay(s) else 0) / 36000, 1)
        c += barra(x, 268 - alto, 35, alto, 5, NARANJA if i == 13 else "#7E3515", i, True) if alto else caja(x, 264, 35, 4, 2)
    c += t(20, 286, fecha(ultima_noche - 13 * UN_DIA), 11, GRIS) + t(w - 20, 286, "Horas de sueño, 14 noches", 11, GRIS, 400, "end")
    dias = (hoy - ultima_noche).days
    return tarjeta(w, h, c, "Recuperación", "Esta noche" if dias == 0 else "Ayer" if dias == 1 else fecha(ultima_noche))


def cuando(dia, hoy) -> str:
    return {0: "Hoy", 1: "Ayer"}.get((hoy - dia).days, fecha(dia))


def tolerancia(salud, hoy) -> str:
    """Lo que has cargado estos 7 días frente a lo que tu cuerpo tolera, según Polar. La línea la pone Power BI encima."""
    w, h = 608, 300
    f = salud.dropna(subset=["esfuerzo_7d", "tolerancia_28d"])
    if f.empty:
        c = icono("Corazón", 280, 84, 48, APAGADO, 1.4) + t(304, 172, "Aquí saldrán tu esfuerzo y tu tolerancia", 15, BLANCO, 600, "middle")
        return tarjeta(w, h, c + t(304, 196, "Conecta Polar para ver si tu carga es productiva", 12.5, GRIS, 400, "middle"), "Esfuerzo y tolerancia")
    n = f.iloc[-1]
    c = dato(20, 62, "Esfuerzo, 7 días", num(n["esfuerzo_7d"], 1), "", 26) + dato(170, 62, "Tolerancia, 28 días", num(n["tolerancia_28d"], 1), "", 26)
    if n["tolerancia_28d"]:
        c += dato(334, 62, "Esfuerzo / tolerancia", num(n["esfuerzo_7d"] / n["tolerancia_28d"], 2), "", 26)
    if isinstance(n["estado_carga"], str):
        c += pastilla(w - 20, 76, n["estado_carga"])
    return tarjeta(w, h, c, "Esfuerzo y tolerancia", cuando(n["fecha"], hoy))


def actividad_dia(salud, hoy) -> str:
    """Tu último día completo. Hoy no cuenta porque está a medias. Las barras las pone Power BI encima."""
    w, h = 608, 300
    f = salud[salud["pasos"].notna() & (salud["fecha"] < hoy)]
    if f.empty:
        c = icono("Carrera", 280, 84, 48, APAGADO, 1.4) + t(304, 172, "Aquí saldrán tus pasos y tu actividad diaria", 15, BLANCO, 600, "middle")
        return tarjeta(w, h, c + t(304, 196, "Conecta Polar y lleva el reloj puesto", 12.5, GRIS, 400, "middle"), "Actividad diaria")
    n, antes = f.iloc[-1], f[(f["fecha"] < f["fecha"].iloc[-1]) & (f["fecha"] >= f["fecha"].iloc[-1] - 28 * UN_DIA)]
    filas = (("Pasos", "pasos", num, ""), ("Tiempo activo", "activo_s", tiempo, ""), ("Calorías", "calorias", num, "kcal"), ("Activas", "calorias_activas", num, "kcal"))
    c = ""
    for i, (nombre, columna, formato, unidad) in enumerate(filas):
        x, media = 20 + i * 148, antes[columna].mean()
        c += dato(x, 62, nombre, formato(n[columna]) if hay(n[columna]) else "–", unidad, 24)
        c += t(x, 112, f"Tu media: {formato(media)}" if hay(media) else "", 11.5, GRIS)
    return tarjeta(w, h, c, "Actividad diaria", cuando(n["fecha"], hoy))


def pulso_dia(salud, pulso, hoy) -> str:
    """Cabecera del pulso de todo el día: la línea la pone Power BI encima."""
    w, h = 608, 300
    if pulso.empty:
        c = icono("Corazón", 280, 84, 48, APAGADO, 1.4) + t(304, 172, "Aquí saldrá tu pulso de todo el día", 15, BLANCO, 600, "middle")
        c += t(304, 196, "Conecta Polar y activa el pulso continuo en el reloj", 12.5, GRIS, 400, "middle")
        return tarjeta(w, h, c, "Pulso del día")
    dia = pulso["fecha"].max()
    suyo = salud[salud["fecha"] == dia].iloc[0]
    minimos = salud.loc[(salud["fecha"] < dia) & (salud["fecha"] >= dia - 28 * UN_DIA), "pulso_minimo"]
    c = dato(20, 62, "Mínimo", num(suyo["pulso_minimo"]), "ppm", 26) + dato(170, 62, "Media", num(suyo["pulso_medio"]), "ppm", 26) + dato(320, 62, "Máximo", num(suyo["pulso_maximo"]), "ppm", 26)
    if minimos.notna().any():
        c += dato(458, 62, "Tu mínimo habitual", num(minimos.mean()), "ppm", 26)
    return tarjeta(w, h, c, "Pulso del día", cuando(dia, hoy))


def calendario(act, sesiones_propuestas, hoy) -> pd.DataFrame:
    """Texto y colores de cada casilla: las 5 últimas semanas y las que toque el plan. El resto de días, vacío."""
    propuestas = {f.dia: f for f in sesiones_propuestas.itertuples()}
    lunes = hoy - hoy.day_of_week * UN_DIA
    hechas = act.sort_values("inicio_local").groupby("fecha")["grupo"].unique()
    filas = []
    for d in pd.date_range(lunes - 28 * UN_DIA, lunes + 13 * UN_DIA):
        plan = propuestas.get(f"{DIAS[d.day_of_week]} {d.day}") if hoy <= d < hoy + 7 * UN_DIA else None
        previsto = grupo_propuesto(plan) if plan is not None else "Descanso"
        if d in hechas.index:
            deportes = hechas[d]
            texto, fondo, tinta = NOMBRE.get(deportes[0], deportes[0]) if len(deportes) == 1 else "Doble", NARANJA, "#FFFFFF"
        elif previsto != "Descanso":
            texto, fondo, tinta = NOMBRE.get(previsto, previsto), "#3A1C0E", "#FF9A6B"
        else:
            texto, fondo, tinta = "", "#3A3A41" if d == hoy else "#222226", BLANCO if d == hoy else GRIS
        filas.append((d, f"{d.day}\n{texto}".strip(), fondo, tinta))
    return pd.DataFrame(filas, columns=["fecha", "casilla", "casilla_fondo", "casilla_tinta"]).set_index("fecha").astype("string")


def forma(act, dias: pd.Series, hoy) -> pd.DataFrame:
    """Forma y fatiga: medias móviles de la carga diaria de 42 y 7 días, por 7 para leerlas como carga semanal."""
    diaria = act.groupby("fecha")["carga"].sum().reindex(pd.date_range(dias.min(), hoy), fill_value=0.0)
    medias = pd.DataFrame({"forma": diaria.ewm(alpha=1 / 42, adjust=False).mean() * 7, "fatiga": diaria.ewm(alpha=1 / 7, adjust=False).mean() * 7})
    return medias.reindex(dias).reset_index(drop=True).astype("float64")


# --- Inicio ----------------------------------------------------------------------------


def semana(act, plan, lunes, hoy) -> str:
    w, h = 500, 316
    estas = entre(act, lunes, 7)
    corre = estas[estas["grupo"] == "Running"]
    actual = lunes + 7 * UN_DIA > hoy
    c = dato(20, 62, "Carrera", num(corre["distancia_m"].sum() / 1000, 1), "km", 30)
    c += dato(180, 62, "Tiempo", tiempo(estas["duracion_s"].sum()), "", 30)
    c += dato(355, 62, "Desnivel", num(corre["desnivel_m"].sum()), "m", 30)
    for i in range(7):
        dia = lunes + i * UN_DIA
        x, hechas = 48 + i * 67.5, estas[estas["fecha"] == dia]
        c += t(x, 134, DIAS[i], 12, BLANCO if dia == hoy else GRIS, 600 if dia == hoy else 400, "middle")
        if len(hechas):
            c += f'<g {anima("sube", i * 0.07)}><circle cx="{x}" cy="162" r="19" fill="{NARANJA}"/>'
            c += icono(hechas.sort_values("duracion_s")["grupo"].iloc[-1], x - 11, 151, 22) + "</g>"
            c += t(x, 198, tiempo(hechas["duracion_s"].sum()), 11, GRIS, 400, "middle")
            if len(hechas) > 1:
                c += f'<circle cx="{x + 15}" cy="147" r="8.500" fill="{BLANCO}"/>' + t(x + 15, 151, len(hechas), 11, "#141416", 700, "middle")
        else:
            borde = f'stroke="{NARANJA}" stroke-width="2"' if dia == hoy else ""
            c += f'<circle cx="{x}" cy="162" r="18" fill="{PISTA}" {borde}/>'
    objetivos = plan[plan["fecha"] == lunes].assign(grupo=lambda d: d["deporte"].map(GRUPOS)).set_index("grupo")
    for i, g in enumerate(NOMBRE):
        y, n = 220 + i * 29, int((estas["grupo"] == g).sum())
        minimo = int(objetivos.loc[g, "sesiones_min"]) if g in objetivos.index else 0
        c += icono(g, 20, y, 20, NARANJA if n else GRIS) + t(50, y + 15, NOMBRE[g], 13.5)
        partes = max(minimo, n, 1)
        ancho_parte = (300 - 6 * (partes - 1)) / partes
        for k in range(partes):
            c += (barra if k < n else caja)(120 + k * (ancho_parte + 6), y + 6, ancho_parte, 8, 4, NARANJA if k < n else PISTA, *([k + i] if k < n else []))
        c += t(480, y + 15, f"{n} de {minimo}" if minimo else n, 13.5, BLANCO, 600, "end")
    return tarjeta(w, h, c, "Esta semana" if actual else "Semana", f"{fecha(lunes)} – {fecha(lunes + 6 * UN_DIA)}")


def carga(act, lunes, hoy) -> str:
    """Cabecera de la carga: las barras las pone Power BI encima, para poder pasar el cursor."""
    fin = min(lunes + 6 * UN_DIA, hoy)
    siete = entre(act, fin - 6 * UN_DIA, 7)["carga"].sum()
    media = entre(act, fin - 27 * UN_DIA, 28)["carga"].sum() / 4
    cambio = siete / media - 1 if media else 0
    estado = "Alta" if cambio > 0.3 else "Baja" if cambio < -0.3 else "En tu línea"
    c = cifra(20, 84, num(siete), "en 7 días", 38)
    c += pastilla(336, 52, estado, "#FFFFFF" if cambio > 0.3 else NARANJA, NARANJA if cambio > 0.3 else "#3A1C0E")
    # Escala de 0 a 2 veces la media, con tu zona habitual marcada.
    x, y, largo = 20, 106, 316
    c += caja(x, y, largo, 8, 4) + caja(x + largo * 0.35, y, largo * 0.3, 8, 0, "#7A3214")
    c += f'<circle cx="{x + largo * min(max((1 + cambio) / 2, 0.02), 0.98):.1f}" cy="{y + 4}" r="8" fill="{BLANCO}" stroke="{NARANJA}" stroke-width="3"/>'
    c += t(x + largo / 2, 134, f"Habitual: {num(media)} por semana", 12, GRIS, 400, "middle")
    return tarjeta(356, 316, c, "Carga de entreno", "12 semanas")


def comparar(serie_nueva, serie_vieja, menos_es_mejor=False) -> tuple[float | None, bool]:
    if not (hay(serie_nueva) and hay(serie_vieja)):
        return None, False
    cambio = serie_nueva - serie_vieja
    return cambio, (cambio < 0) == menos_es_mejor


def indicadores(act, series, hoy) -> list[tuple]:
    """Cada señal de progreso: nombre, valor, unidad, cambio, si mejora y evolución por bloques de 28 días."""
    validas = act[(act["tipo_sesion"] == "Rodaje")]
    con_pulso = validas[validas["fc_media"].notna() & ~validas["fc_dudosa"].astype(bool)]
    bloques = [hoy - (28 * n + 27) * UN_DIA for n in range(5, -1, -1)]

    def por_bloque(df, calcula):
        return [calcula(b) if len(b := entre(df, inicio, 28)) else None for inicio in bloques]

    ritmos = por_bloque(validas, lambda b: b["tiempo_movimiento_s"].sum() / b["distancia_llana_m"].sum() * 1000)
    latidos = por_bloque(con_pulso, lambda b: b["distancia_llana_m"].sum() / (b["fc_media"] * b["tiempo_movimiento_s"] / 60).sum())
    km = por_bloque(act[act["grupo"] == "Running"], lambda b: b["distancia_m"].sum() / 4000)
    fuerza = por_bloque(act[act["grupo"] == "Fuerza"], lambda b: len(b) / 4)
    salida = []
    cambio, mejor = comparar(ritmos[-1], ritmos[-2], True)
    salida.append(("Ritmo en rodajes", reloj(ritmos[-1]) if ritmos[-1] else "–", "/km",
                   None if cambio is None else f"{abs(cambio):.0f} s", cambio, mejor, [-r if r else None for r in ritmos]))
    for nombre, valores, unidad, decimales in (
        ("Metros por latido", latidos, "m", 2), ("Km por semana", km, "km", 1), ("Fuerza por semana", fuerza, "ses.", 1),
    ):
        cambio, mejor = comparar(valores[-1], valores[-2])
        salida.append((nombre, num(valores[-1], decimales) if valores[-1] else "0", unidad,
                       None if cambio is None else num(abs(cambio), decimales), cambio, mejor, valores))
    return salida


def progreso(act, series, hoy) -> str:
    w, h = 344, 316
    filas = indicadores(act, series, hoy)
    c = ""
    mejoran = sum(f[5] for f in filas)
    for i, (nombre, valor, unidad, diferencia, cambio, mejor, evolucion) in enumerate(filas):
        y = 54 + i * 63
        if i:
            c += f'<path d="M20 {y - 4}H{w - 20}" stroke="#2B2B30"/>'
        c += t(20, y + 16, nombre, 12.5, GRIS) + cifra(20, y + 43, valor, unidad, 23)
        c += linea(evolucion, 158, y + 14, 88, 26, NARANJA if mejor else APAGADO, 2.2)
        if diferencia is not None and round(cambio, 2):
            c += t(w - 20, y + 25, f"{'▲' if mejor else '▼'} {diferencia}", 14, NARANJA if mejor else GRIS, 700, "end")
            c += t(w - 20, y + 42, "mejor" if mejor else "peor", 11.5, GRIS, 400, "end")
        else:
            c += t(w - 20, y + 32, "igual" if diferencia is not None else "", 12.5, GRIS, 400, "end")
    return tarjeta(w, h, c, "¿Estoy mejorando?", f"{mejoran} de {len(filas)} mejoran")


def acumulado(act, hoy) -> str:
    """Cabecera de los km acumulados: las dos líneas las pone Power BI encima."""
    corre = act[act["grupo"] == "Running"]
    mes = hoy.replace(day=1)
    antes = (mes - UN_DIA).replace(day=1)
    este = corre.loc[corre["fecha"] >= mes, "distancia_m"].sum() / 1000
    igual = corre.loc[(corre["fecha"] >= antes) & (corre["fecha"] < antes + hoy.day * UN_DIA) & (corre["fecha"] < mes), "distancia_m"].sum() / 1000
    anio = corre.loc[corre["fecha"].dt.year == hoy.year, "distancia_m"].sum() / 1000
    previo = corre.loc[(corre["fecha"].dt.year == hoy.year - 1) & (corre["fecha"].dt.dayofyear <= hoy.dayofyear), "distancia_m"].sum() / 1000
    c = t(20, 62, "Este mes", 12.5, GRIS) + cifra(20, 94, num(este, 1), "km", 30)
    c += t(20, 114, f"{num(igual, 1)} km el mes pasado a día {hoy.day}", 12, GRIS)
    c += t(250, 62, f"En {hoy.year}", 12.5, GRIS) + cifra(250, 94, num(anio), "km", 30)
    c += t(250, 114, f"{num(previo)} km en {hoy.year - 1} a esta fecha", 12, GRIS)
    c += f'<circle cx="440" cy="28" r="4" fill="{NARANJA}"/>' + t(450, 32, "Este mes", 12, GRIS)
    c += f'<circle cx="516" cy="28" r="4" fill="{APAGADO}"/>' + t(526, 32, "Mes pasado", 12, GRIS)
    return tarjeta(608, 270, c, "Km de carrera acumulados")


def sesiones(act, plan, grupo, hoy, w=296) -> str:
    """Sesiones por semana: un bloque por sesión y la línea del mínimo del plan."""
    h, n_sem = 270, 8
    paso = (w - 40 + 6) / n_sem
    df = act[act["grupo"] == grupo]
    lunes = hoy - hoy.day_of_week * UN_DIA
    vigente = plan[(plan["fecha"] == lunes) & (plan["deporte"].map(GRUPOS) == grupo)]
    minimo = int(vigente["sesiones_min"].iloc[0]) if len(vigente) else 0
    mes = df[df["fecha"] >= hoy.replace(day=1)]
    esta = int((df["fecha"] >= lunes).sum())
    c = dato(20, 62, "Esta semana", esta, f"de {minimo}" if minimo else "", 30)
    c += dato(170, 62, "Este mes", len(mes), "", 30) + (t(170, 114, tiempo(mes["duracion_s"].sum()), 12, GRIS) if len(mes) else "")
    base = 236
    for i in range(n_sem):
        inicio = lunes - (n_sem - 1 - i) * 7 * UN_DIA
        cuantas = int(len(entre(df, inicio, 7)))
        x = 20 + i * paso
        for k in range(max(cuantas, 1)):
            if k < 4:
                y = base - 22 - k * 26
                c += barra(x, y, paso - 6, 22, 5, NARANJA if i == n_sem - 1 else "#A8431A", i + k, True) if cuantas else caja(x, y, paso - 6, 22, 5)
        if i in (0, n_sem - 1):
            c += t(20 if not i else w - 20, base + 18, "Esta" if i else fecha(inicio), 11, GRIS, 400, "end" if i else "start")
    if minimo:
        y = base - 26 * minimo + 2
        c += f'<path d="M20 {y}H{w - 20}" stroke="{BLANCO}" stroke-dasharray="3 5" opacity=".5"/>'
    ultima = (hoy - df["fecha"].max()).days if len(df) else None
    pie = "" if ultima is None else "Hoy" if ultima == 0 else "Ayer" if ultima == 1 else f"Hace {ultima} días"
    return tarjeta(w, h, c, NOMBRE[grupo], pie)


def tres_datos(a) -> list[tuple]:
    """Los datos que importan según el deporte."""
    if a.grupo == "Running":
        return [("Distancia", num(a.distancia_m / 1000, 2), "km"), ("Ritmo", ritmo(a.tiempo_movimiento_s, a.distancia_m), "/km"),
                ("Tiempo", tiempo(a.duracion_s), "")]
    primero = ("Distancia", num(a.distancia_m / 1000, 1), "km") if hay(a.distancia_m) and (a.grupo == "Otros" or con_gps(a)) else None
    pulso = ("Pulso medio", num(a.fc_media), "ppm") if hay(a.fc_media) else None
    return [d for d in (primero, ("Tiempo", tiempo(a.duracion_s), ""), pulso, ("Carga", num(a.carga), "") if a.carga else None) if d][:3]


def mapa(a, x, y, w, h, series, radio=12) -> str:
    """El recorrido; sin él, las series de fuerza o el icono del deporte."""
    c = caja(x, y, w, h, radio, "url(#mapa)")
    if isinstance(a.trazado_svg, str):
        aire = 20 if h > 90 else 10
        return c + recorrido(a.trazado_svg, x + aire, y + aire, w - 2 * aire, h - 2 * aire, 2.8 if h > 90 else 2, (a.distancia_m or 0) / 1000 if h > 90 else 0)
    mejores = resumen_series(series[series["actividad_id"] == a.actividad_id])
    if len(mejores) and h > 90:
        for i, (ejercicio, n, texto) in enumerate(mejores[:4]):
            yy = y + 32 + i * (h - 20) / 4
            c += t(x + 18, yy, recortar(ejercicio, 14, w - 150), 14, BLANCO, 600) + t(x + w - 18, yy, f"{n} x {texto}", 13.5, NARANJA, 600, "end")
        return c
    lado = min(w, h) * 0.42
    return c + icono(a.grupo, x + (w - lado) / 2, y + (h - lado) / 2, lado, NARANJA, 1.4)


def resumen_series(series) -> list[tuple]:
    salida = []
    for ejercicio, s in series.dropna(subset=["ejercicio"]).groupby("ejercicio", sort=False):
        reps = f"{int(s['repeticiones'].min())}-{int(s['repeticiones'].max())}" if s["repeticiones"].nunique() > 1 else int(s["repeticiones"].iloc[0])
        # La serie de calentamiento no cuenta: se mira el peso de las que llegan al 90 % del máximo.
        pesos = s.loc[s["peso_kg"] >= 0.9 * s["peso_kg"].max(), "peso_kg"].dropna()
        peso = f" · {'-'.join(dict.fromkeys(num(p) for p in (pesos.min(), pesos.max())))} kg" if len(pesos) else ""
        salida.append((ejercicio, len(s), f"{reps}{peso}"))
    return salida


def ultima(act, series, analisis) -> str:
    w, h = 356, 300
    a = next(act.head(1).itertuples())
    c = mapa(a, 16, 16, w - 32, 132, series)
    c += icono(a.grupo, 20, 164, 22, NARANJA) + t(50, 181, recortar(a.nombre, 16, w - 70), 16, BLANCO, 700)
    c += t(20, 204, f"{DIAS[a.fecha.day_of_week]} {fecha(a.fecha)}, {a.inicio_local:%H:%M}", 12.5, GRIS)
    veredicto = analisis.loc[analisis["actividad_id"] == a.actividad_id, "veredicto"]
    y = 228
    for i, d in enumerate(tres_datos(a)):
        c += dato(20 + i * 112, y, *d, 19)
    if len(veredicto):
        c += t(20, 286, recortar(veredicto.iloc[0], 13, w - 40), 13, NARANJA, 600)
    return tarjeta(w, h, c)


def grupo_propuesto(sesion) -> str:
    if sesion.intensidad == "Descanso":
        return "Descanso"
    palabras = (("Estirar", ("ovilidad", "stira")), ("Running", ("arrera", "odaje", "eries")), ("Fuerza", ("uerza",)), ("Fútbol", ("útbol", "artido")))
    return next((g for g, trozos in palabras if any(x in sesion.sesion for x in trozos)), "Otros")


def proximos(sesiones_propuestas, consejos, hoy) -> str:
    w, h = 860, 300
    s = {f.dia: f for f in sesiones_propuestas.itertuples()}
    altura = {"Descanso": 0.12, "Suave": 0.4, "Media": 0.7, "Alta": 1}
    c, hueco = "", (w - 40 - 6 * 10) / 7
    for i in range(7):
        dia = hoy + i * UN_DIA
        x, f = 20 + i * (hueco + 10), s.get(f"{DIAS[dia.day_of_week]} {dia.day}")
        c += caja(x, 52, hueco, 172, 12, "#2B1A13" if i == 0 else "#222226", NARANJA if i == 0 else None)
        c += t(x + hueco / 2, 74, "Hoy" if i == 0 else f"{DIAS[dia.day_of_week]} {dia.day}", 12.5, BLANCO if i == 0 else GRIS, 600, "middle")
        if f is None:
            c += t(x + hueco / 2, 140, "–", 16, APAGADO, 400, "middle")
            continue
        g = grupo_propuesto(f)
        c += icono(g, x + hueco / 2 - 15, 88, 30, GRIS if g == "Descanso" else NARANJA)
        for k, l in enumerate(lineas(f.sesion.replace("Fuerza: ", "").capitalize(), 12.5, hueco - 12, 3)):
            c += t(x + hueco / 2, 142 + k * 16, l, 12.5, BLANCO, 600, "middle")
        c += caja(x + 12, 206, hueco - 24, 6, 3, "#3A3A40")
        c += barra(x + 12, 206, (hueco - 24) * altura[f.intensidad], 6, 3, NARANJA if g != "Descanso" else APAGADO, i)
    cuerpo = consejos.set_index("area")["consejo"]
    hoy_toca = s.get(f"{DIAS[hoy.day_of_week]} {hoy.day}")
    c += caja(20, 238, w - 40, 46, 12, "#222226")
    detalle = hoy_toca.detalle if hoy_toca else cuerpo.get("Esta semana", "")
    c += t(36, 266, "Hoy" if hoy_toca else "Esta semana", 13, NARANJA, 700)
    c += t(76 if hoy_toca else 124, 266, recortar(detalle, 13, w - 180), 13)
    return tarjeta(w, h, c, "Próximos 7 días", "La barra marca la intensidad")


def cuidarte(consejos) -> str:
    w, h = 1232, 92
    c, filas = "", consejos[consejos["area"].isin(["Descanso", "Comida de hoy", "Estiramientos"])]
    for i, (f, dibujo) in enumerate(zip(filas.itertuples(), ("Descanso", "Comida", "Estirar"))):
        x = 24 + i * 404
        c += f'<circle cx="{x + 22}" cy="46" r="22" fill="#3A1C0E"/>' + icono(dibujo, x + 11, 35, 22, NARANJA)
        c += t(x + 58, 30, f.area, 13.5, BLANCO, 700) + parrafo(x + 58, 49, f.consejo, 12, 320, 2, GRIS, 1.35)
    return tarjeta(w, h, c)


# --- Actividades -----------------------------------------------------------------------


def detalle(a, series) -> str:
    w, h = 800, 250
    c = mapa(a, 16, 16, 290, 218, series)
    c += icono(a.grupo, 326, 24, 24, NARANJA) + t(358, 42, recortar(a.nombre, 19, 420), 19, BLANCO, 700)
    extra = f" · {a.tipo_sesion}" if isinstance(a.tipo_sesion, str) else ""
    c += t(326, 68, f"{DIAS[a.fecha.day_of_week]} {fecha(a.fecha, True)}, {a.inicio_local:%H:%M}{extra}", 13, GRIS)
    datos = [*tres_datos(a)]
    nombres = {d[0] for d in datos}
    for etiqueta, valor, unidad in (
        ("Ajustado al desnivel", ritmo(a.tiempo_movimiento_s, a.distancia_llana_m) if a.grupo == "Running" else None, "/km"),
        ("Pulso medio", num(a.fc_media) if hay(a.fc_media) else None, "ppm"), ("Pulso máximo", num(a.fc_max) if hay(a.fc_max) else None, "ppm"),
        ("Desnivel", num(a.desnivel_m) if hay(a.desnivel_m) and a.grupo != "Fútbol" else None, "m"), ("Carga", num(a.carga) if a.carga else None, ""),
        ("Carga cardio de Polar", num(a.carga_cardio_polar) if hay(a.carga_cardio_polar) else None, ""), ("Esfuerzo percibido", num(a.esfuerzo_percibido) if hay(a.esfuerzo_percibido) else None, "de 10"),
        ("Cadencia", num(a.cadencia_media) if a.grupo == "Running" and hay(a.cadencia_media) else None, "pasos/min"),
        ("Calorías", num(a.calorias) if hay(a.calorias) else None, "kcal"),
    ):
        if valor and etiqueta not in nombres:
            datos.append((etiqueta, valor, unidad))
    salto = 52 if len(datos) <= 9 else 39
    for i, d in enumerate(datos[:12]):
        c += dato(326 + i % 3 * 158, 98 + i // 3 * salto, *d, 21 if i < 3 and salto == 52 else 18 if salto == 52 else 16)
    if a.fc_dudosa:
        c += pastilla(w - 20, 56, "Pulso dudoso")
    return tarjeta(w, h, c)


def bloques(a, vueltas, series) -> str:
    """Vueltas en carrera y series en fuerza; en el resto, los datos del cuerpo."""
    w, h = 392, 300
    propias = series[series["actividad_id"] == a.actividad_id]
    if a.grupo == "Fuerza" and len(propias):
        c, filas = "", resumen_series(propias)[:7]
        for i, (ejercicio, n, texto) in enumerate(filas):
            y = 62 + i * 33
            c += t(20, y + 6, recortar(ejercicio, 13.5, 170), 13.5, BLANCO, 600)
            c += "".join(barra(200 + k * 13, y - 4, 9, 9, 3, NARANJA, i + k) for k in range(min(n, 6)))
            c += t(w - 20, y + 6, texto, 13.5, GRIS, 400, "end")
        return tarjeta(w, h, c, "Series", f"{len(propias)} en total")
    v = vueltas[(vueltas["actividad_id"] == a.actividad_id) & (vueltas["distancia_m"] > 50)]
    if a.grupo == "Running" and len(v):
        ritmos = v["tiempo_movimiento_s"] / v["distancia_m"] * 1000
        rapido, lento = ritmos.min(), ritmos.max()
        muestra = v.assign(ritmo=ritmos).head(14)
        alto = min(24, 224 / len(muestra))
        c = t(20, 58, "Vuelta", 11, GRIS) + t(64, 58, "Ritmo", 11, GRIS) + t(w - 66, 58, "Subida", 11, GRIS, 400, "end") + t(w - 20, 58, "Pulso", 11, GRIS, 400, "end")
        for i, f in enumerate(muestra.itertuples()):
            y = 66 + i * alto
            px, largo = min(12.5, alto * 0.62), 170 * (0.45 + 0.55 * (lento - f.ritmo) / ((lento - rapido) or 1))
            base = y + alto * 0.68
            c += t(20, base, f.vuelta, px, GRIS)
            c += t(64, base, reloj(f.ritmo), px, BLANCO, 600)
            c += barra(106, y + alto * 0.18, largo, alto * 0.62, 3, NARANJA if f.ritmo == rapido else "#A8431A", i)
            c += t(w - 66, base, f"{num(f.desnivel_m)} m" if hay(f.desnivel_m) else "–", px, GRIS, 400, "end")
            c += t(w - 20, base, num(f.fc_media) if hay(f.fc_media) and not a.fc_dudosa else "–", px, GRIS, 400, "end")
        return tarjeta(w, h, c, "Vueltas", f"{len(v)} en total")
    c = ""
    lista = [("Pulso medio", a.fc_media, "ppm"), ("Pulso máximo", a.fc_max, "ppm")]
    for i, (nombre, valor, unidad) in enumerate(lista):
        y = 76 + i * 78
        parte = valor / FC_MAX if hay(valor) else 0
        c += t(20, y, nombre, 12.5, GRIS) + cifra(20, y + 28, num(valor) if hay(valor) else "–", unidad, 24)
        c += caja(150, y + 12, 222, 10, 5) + barra(150, y + 12, 222 * min(parte, 1), 10, 5, NARANJA, i)
        c += t(372, y, f"{parte:.0%} de tu máximo", 12, GRIS, 400, "end")
    if a.grupo == "Fuerza":
        c += parrafo(20, 248, "Apunta ejercicios, repeticiones y peso en Strava para ver aquí tus series.", 12.5, 350, 2)
    return tarjeta(w, h, c, "Esfuerzo del corazón")


def zonas_actividad(a, segundos: dict) -> str:
    w, h = 392, 300
    total = sum(segundos.get(z, 0) for z in ZONAS_FC)
    if not total:
        return tarjeta(w, h, t(20, 150, "Sin pulso fiable en este entreno.", 13.5, GRIS), "Zonas de pulso")
    limites = [round(x * FC_MAX) for x in ZONAS_FC.values()]
    tonos = ["#5C2A17", "#8A3816", "#B84312", NARANJA, "#FF8A50"]
    c = ""
    for i, z in enumerate(ZONAS_FC):
        y, s = 60 + i * 46, segundos.get(z, 0)
        rango = f"hasta {limites[1]}" if i == 0 else f"desde {limites[i]}" if i == 4 else f"{limites[i]}-{limites[i + 1]}"
        c += t(20, y + 12, f"Z{z}", 15, BLANCO, 700) + t(20, y + 29, f"{rango} ppm", 11, GRIS)
        c += caja(118, y + 4, 170, 18, 5) + barra(118, y + 4, 170 * s / total, 18, 5, tonos[i], i)
        c += t(w - 20, y + 12, f"{s / total:.0%}", 15, BLANCO, 700, "end") + t(w - 20, y + 29, reloj(s), 11, GRIS, 400, "end")
    return tarjeta(w, h, c, "Zonas de pulso", reloj(total))


def opinion(fila) -> str:
    """El análisis de Claude, en corto."""
    w, h = 800, 128
    if fila is None:
        return tarjeta(w, h, t(20, 74, "Este entreno no tiene análisis. Se escribe el de los últimos 14 días.", 13.5, GRIS), "Análisis")
    c = caja(0.5, 0.5, 6, h - 1, 3, NARANJA)
    c += t(24, 34, recortar(fila.veredicto, 17, 740), 17, BLANCO, 700)
    for i, (nombre, texto) in enumerate((("A mejorar", fila.mejora), ("La próxima vez", fila.siguiente))):
        c += t(24 + i * 390, 62, nombre, 12.5, NARANJA, 600) + parrafo(24 + i * 390, 82, texto, 12.5, 355, 3, BLANCO, 1.4)
    return tarjeta(w, h, c)


# --- Carrera, fuerza y fútbol ------------------------------------------------------------


def marcas(esfuerzos, oficiales, hoy) -> str:
    w, h = 1232, 150
    c = ""
    pruebas = [(1000, "1 km"), (5000, "5 km"), (10000, "10 km"), (21097, "Media maratón"), (42195, "Maratón")]
    for i, (metros, nombre) in enumerate(pruebas):
        x = 20 + i * 241
        todas = esfuerzos[(esfuerzos["distancia_m"] - metros).abs() < 60].sort_values("tiempo_s")
        c += caja(x, 48, 228, 86, 12, "#222226")
        c += t(x + 16, 72, nombre, 13, GRIS, 600)
        if todas.empty:
            c += cifra(x + 16, 104, "–", "", 26)
            continue
        m = todas.iloc[0]
        c += cifra(x + 16, 104, reloj(m["tiempo_s"]), "", 26) + t(x + 16, 123, fecha(m["fecha"], True), 11.5, GRIS)
        anio = todas[todas["fecha"] > hoy - 365 * UN_DIA]
        oficial = oficiales[(oficiales["distancia_m"] - metros).abs() < 60]
        if len(oficial):
            c += t(x + 214, 104, reloj(oficial["tiempo_s"].min()), 14, NARANJA, 700, "end") + t(x + 214, 123, "oficial", 11.5, GRIS, 400, "end")
        elif len(anio):
            c += t(x + 214, 104, reloj(anio["tiempo_s"].iloc[0]), 14, GRIS, 700, "end") + t(x + 214, 123, "último año", 11.5, GRIS, 400, "end")
    return tarjeta(w, h, c, "Mejores marcas por GPS")


def zapatillas(zapas, act) -> str:
    w, h = 400, 228
    corre = act[act["grupo"] == "Running"]
    uso = corre.groupby("zapatilla_id")["fecha"].max()
    z = zapas[zapas["zapatilla_id"].isin(uso.index)].assign(ultima=lambda d: d["zapatilla_id"].map(uso)).sort_values("ultima", ascending=False).head(4)
    c = ""
    for i, f in enumerate(z.itertuples()):
        y, km = 62 + i * 43, f.distancia_total_m / 1000
        c += t(20, y, recortar(f.nombre, 13.5, 270), 13.5, BLANCO, 600) + t(w - 20, y, f"{num(km)} km", 13.5, BLANCO, 700, "end")
        c += caja(20, y + 9, w - 40, 6, 3) + barra(20, y + 9, (w - 40) * min(km / 800, 1), 6, 3, NARANJA if km > 600 else "#A8431A", i)
    return tarjeta(w, h, c, "Zapatillas", "Barra llena: 800 km")


def ejercicios(series, hoy, musculo=None) -> str:
    """El mejor 1RM estimado (Epley) o, sin peso, la mejor serie de cada ejercicio."""
    w, h = 608, 300
    c = t(330, 34, "Mejor serie", 11.5, GRIS) + t(w - 20, 34, "Repeticiones en total", 11.5, GRIS, 400, "end")
    por = series.dropna(subset=["ejercicio"]).assign(rm=lambda d: d["peso_kg"] * (1 + d["repeticiones"].astype(float) / 30))
    filas = []
    for nombre, s in por.groupby("ejercicio"):
        mejor = s.sort_values(["rm", "repeticiones"], na_position="first").iloc[-1]
        filas.append((s["fecha"].max(), nombre, mejor, int(s["repeticiones"].sum())))
    filas = sorted(filas, key=lambda f: (f[0], f[3]), reverse=True)[:6]
    tope = max((f[3] for f in filas), default=1)
    for i, (dia, nombre, mejor, reps) in enumerate(filas):
        y = 68 + i * 39
        c += t(20, y, recortar(nombre, 14, 280), 14, BLANCO, 600) + t(20, y + 16, fecha(dia), 11.5, GRIS)
        peso = f" con {num(mejor['peso_kg'])} kg" if pd.notna(mejor["peso_kg"]) else ""
        c += t(330, y + 6, f"{int(mejor['repeticiones'])} rep.{peso}", 13.5, NARANJA if peso else BLANCO, 600)
        c += caja(478, y - 3, 70, 8, 4) + barra(478, y - 3, 70 * reps / tope, 8, 4, NARANJA, i) + t(w - 20, y + 6, reps, 13.5, BLANCO, 700, "end")
    if not filas:
        c = t(20, 150, "Todavía no has apuntado ningún ejercicio de este músculo.", 13.5, GRIS)
    return tarjeta(w, h, c, f"Ejercicios de {musculo.lower()}" if musculo else "Tus ejercicios")


def partidos(act, hoy) -> str:
    w, h = 608, 300
    f = act[act["grupo"] == "Fútbol"]
    anio = f[f["fecha"].dt.year == hoy.year]
    completos = anio[anio["gps_completo"].fillna(False).astype(bool)]
    c = dato(20, 62, f"Partidos en {hoy.year}", len(anio), "", 26) + dato(170, 62, "Tiempo", tiempo(anio["duracion_s"].sum()), "", 26)
    c += dato(320, 62, "Km por partido", num(completos["distancia_m"].mean() / 1000, 1) if len(completos) else "–", "km", 26)
    c += dato(470, 62, "Pulso medio", num(anio["fc_media"].mean()) if anio["fc_media"].notna().any() else "–", "ppm", 26)
    for i, a in enumerate(f.head(5).itertuples()):
        y = 130 + i * 32
        c += icono("Fútbol", 20, y - 2, 20, NARANJA) + t(50, y + 13, recortar(a.nombre, 13.5, 210), 13.5, BLANCO, 600)
        c += t(330, y + 13, fecha(a.fecha), 12.5, GRIS, 400, "end") + t(410, y + 13, tiempo(a.duracion_s), 13, BLANCO, 400, "end")
        c += t(500, y + 13, f"{num(a.distancia_m / 1000, 1)} km" if con_gps(a) else "sin GPS", 13, BLANCO if con_gps(a) else APAGADO, 400, "end")
        c += t(w - 20, y + 13, f"{num(a.fc_media)} ppm" if hay(a.fc_media) else "–", 13, BLANCO, 400, "end")
    return tarjeta(w, h, c, "Fútbol")


# --- Tablas ----------------------------------------------------------------------------


def tabla_tarjetas(tb: dict, hoy: pd.Timestamp | None = None) -> pd.DataFrame:
    """Una fila por tarjeta. Las de semana y carga tienen una versión por cada semana del último año."""
    hoy = hoy or pd.Timestamp.today().normalize()
    act = juntar(tb, hoy)
    series, plan, consejos = tb["fct_serie_fuerza"], tb["fct_plan"], tb["fct_consejo"]
    esfuerzos = tb["fct_mejor_esfuerzo"]
    lunes = hoy - hoy.day_of_week * UN_DIA
    filas = []
    for n in range(SEMANAS_CON_TARJETA):
        inicio = lunes - 7 * n * UN_DIA
        filas += [("semana", inicio, semana(act, plan, inicio, hoy)), ("carga", inicio, carga(act, inicio, hoy))]
    unicas = {
        "progreso": progreso(act, series, hoy), "acumulado": acumulado(act, hoy),
        "fuerza": sesiones(act, plan, "Fuerza", hoy), "futbol": sesiones(act, plan, "Fútbol", hoy),
        "ultima": ultima(act, series, tb["fct_analisis"]), "proximos": proximos(tb["fct_sesion_propuesta"], consejos, hoy),
        "cuidarte": cuidarte(consejos), "marcas": marcas(esfuerzos, tb["fct_marca_oficial"], hoy),
        "zapatillas": zapatillas(tb["dim_zapatilla"], act),
        "ejercicios": ejercicios(series, hoy), "partidos": partidos(act, hoy),
        "frase_inicio": frase_inicio(act, plan, hoy), "frase_actividades": frase_actividades(act, hoy),
        "frase_carrera": frase_carrera(act, tb["fct_objetivo"], hoy), "frase_fuerza": frase_fuerza(act, series, hoy),
        "fuerza_ancha": sesiones(act, plan, "Fuerza", hoy, 400), "musculos": mapa_muscular(series, hoy), "proxima_fuerza": proxima_fuerza(tb["fct_sesion_propuesta"], hoy),
        "recuperacion": recuperacion(tb["fct_salud"], hoy), "pulso_dia": pulso_dia(tb["fct_salud"], tb["fct_pulso_dia"], hoy),
        "tolerancia": tolerancia(tb["fct_salud"], hoy), "actividad_dia": actividad_dia(tb["fct_salud"], hoy),
        "temporada": temporada(act, tb["fct_objetivo"], tb["fct_marca_oficial"], hoy), "sin_opinion": opinion(None),
    }
    filas += [(nombre, lunes, dibujo) for nombre, dibujo in unicas.items()]
    df = pd.DataFrame(filas, columns=["tarjeta", "inicio_semana", "imagen"])
    return df.assign(imagen=df["imagen"].map(imagen)).astype({"tarjeta": "string", "imagen": "string"})


def tabla_fichas(tb: dict, hoy: pd.Timestamp | None = None) -> pd.DataFrame:
    """Los dibujos de cada actividad, para añadirlos a dim_actividad."""
    hoy = hoy or pd.Timestamp.today().normalize()
    act = juntar(tb, hoy)
    m = tb.get("fct_muestra", pd.DataFrame())
    zonas = {}
    if len(m) and "zona_fc" in m:
        for (i, z), s in m.dropna(subset=["zona_fc"]).groupby(["actividad_id", "zona_fc"])["duracion_s"].sum().items():
            zonas.setdefault(i, {})[int(z)] = s
    vueltas = tb["fct_vuelta"]
    vueltas = dict(list(vueltas.groupby("actividad_id")))
    vacia = tb["fct_vuelta"].iloc[:0]
    series = tb["fct_serie_fuerza"]
    return pd.DataFrame(
        [
            {
                "actividad_id": a.actividad_id,
                "orden_reciente": n,
                "detalle": imagen(detalle(a, series)),
                "bloques": imagen(bloques(a, vueltas.get(a.actividad_id, vacia), series)),
                "zonas": imagen(zonas_actividad(a, zonas.get(a.actividad_id, {}))),
            }
            for n, a in enumerate(act.itertuples(), start=1)
        ]
    )


def anadir(tablas: dict[str, pd.DataFrame], hoy: pd.Timestamp | None = None) -> None:
    """Pone en las tablas del modelo todos los dibujos."""
    dim = tablas["dim_actividad"]
    fichas = tabla_fichas(tablas, hoy)
    nuevas = [c for c in fichas if c != "actividad_id"]
    tablas["dim_actividad"] = dim.drop(columns=nuevas, errors="ignore").merge(fichas, on="actividad_id", how="left")
    textos = tablas["fct_analisis"]
    tablas["fct_analisis"] = textos.assign(
        tarjeta=pd.Series([imagen(opinion(f)) for f in textos.itertuples()], index=textos.index, dtype="string")
    )
    tablas["fct_tarjeta"] = tabla_tarjetas(tablas, hoy)

    dia = hoy or pd.Timestamp.today().normalize()
    act = juntar(tablas, dia)
    musculos = tabla_musculos(tablas["fct_serie_fuerza"], dia, ejercicios)
    dibujos = {c: musculos[c].map(imagen) for c in ("mapa", "ejercicios")}
    tablas["dim_musculo"] = musculos.assign(**dibujos).astype({"musculo": "string", "color": "string", **dict.fromkeys(dibujos, "string")})
    cal = tablas["dim_calendario"]
    medias = forma(act, cal["fecha"], dia)
    tablas["dim_calendario"] = cal.assign(
        **{c: cal["fecha"].map(v).astype("string") for c, v in calendario(act, tablas["fct_sesion_propuesta"], dia).items()},
        forma=medias["forma"], fatiga=medias["fatiga"],
    )
    if raros := sorted({e for e in tablas["fct_serie_fuerza"]["ejercicio"].dropna() if not reparto(e)}):
        print(f"Ejercicios sin músculo asignado: {', '.join(raros)}. Añádelos en src/musculos.py.")
