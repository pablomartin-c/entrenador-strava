"""Mapa muscular: qué trabaja cada ejercicio y su dibujo.

Cada serie suma 1 al músculo principal y 0,5 a los que ayudan. Es una forma habitual de contar el
volumen, no una medida exacta. Para añadir un ejercicio, pon una palabra de su nombre en EJERCICIOS.
"""

import unicodedata

import pandas as pd

from svg import BLANCO, GRIS, NARANJA, anima, barra, caja, cifra, parrafo, t, tarjeta

UN_DIA = pd.Timedelta(days=1)
DIAS_DEL_MAPA = 28

# Vale la primera fila que coincide: lo concreto va antes que lo general.
EJERCICIOS = [
    (("femoral", "nordico"), {"Isquios": 1}),
    (("hip thrust", "gluteo"), {"Glúteo": 1, "Isquios": 0.5}),
    (("peso muerto", "rumano"), {"Isquios": 1, "Glúteo": 1, "Lumbar": 0.5}),
    (("sentadilla", "zancada", "bulgara", "step", "prensa", "pistol"), {"Cuádriceps": 1, "Glúteo": 0.5}),
    (("salto", "pliometr", "comba"), {"Cuádriceps": 1, "Gemelo": 0.5}),
    (("gemelo", "talon"), {"Gemelo": 1}),
    (("elevaciones de piernas", "plancha", "abdom", "crunch", "rueda", "pallof"), {"Abdomen": 1}),
    (("lumbar", "superman", "hiperextension"), {"Lumbar": 1, "Glúteo": 0.5}),
    (("triceps", "press frances", "patada"), {"Tríceps": 1}),
    (("press hombro", "press de hombro", "press militar"), {"Hombro": 1, "Tríceps": 0.5}),
    (("lateral", "pajaro", "elevacion frontal", "elevaciones frontales"), {"Hombro": 1}),
    (("banca", "pecho", "flexion", "fondos"), {"Pecho": 1, "Tríceps": 0.5, "Hombro": 0.5}),
    (("apertura",), {"Pecho": 1}),
    (("dominada", "jalon"), {"Dorsal": 1, "Bíceps": 0.5}),
    (("remo",), {"Dorsal": 1, "Trapecio": 0.5, "Bíceps": 0.5}),
    (("encogimiento",), {"Trapecio": 1}),
    (("curl", "biceps"), {"Bíceps": 1, "Antebrazo": 0.5}),
]

# Para entrenar en casa, sin polea y con poco peso para la pierna.
IDEAS = {
    "Pecho": "Press banca o flexiones", "Hombro": "Press hombro o elevaciones laterales", "Tríceps": "Fondos o extensión sobre la cabeza",
    "Bíceps": "Curl con mancuernas", "Antebrazo": "Curl con agarre neutro", "Abdomen": "Plancha o rueda abdominal",
    "Dorsal": "Dominadas o remo con mancuerna", "Trapecio": "Remo con mancuerna", "Lumbar": "Superman o peso muerto rumano",
    "Glúteo": "Hip thrust a una pierna", "Cuádriceps": "Sentadilla búlgara, bajando lento",
    "Isquios": "Peso muerto rumano a una pierna", "Gemelo": "Elevación de talón a una pierna",
}

# Media silueta: x se mide desde el eje del cuerpo y la otra mitad es su espejo.
SILUETA = [
    "M0 44L9 46C10 56 14 60 26 64C38 67 46 74 47 88L41 100C40 120 36 138 33 154C32 170 37 184 39 202L0 206Z",
    "M38 68C50 70 54 82 54 96C57 112 60 130 62 146C65 164 68 182 70 198C74 206 74 216 70 222C66 224 62 220 61 210C58 190 52 170 49 152C46 134 42 116 40 100Z",
    "M39 198C44 220 43 250 38 280C36 292 37 300 38 312C39 332 34 350 30 370L32 382C34 388 26 390 16 388L15 372C13 350 10 330 11 312C12 300 12 290 10 278C7 250 3 225 2 204Z",
]
HOMBRO = ("Hombro", "M33 67C46 67 53 77 53 93C48 92 42 86 38 78C36 74 34 71 33 67Z")
ANTEBRAZO = ("Antebrazo", "M50 142C54 139 59 141 61 150C64 164 66 178 68 192L62 194C57 180 52 162 50 142Z")
GEMELO = ("Gemelo", "M14 302C20 294 32 296 35 304C36 322 32 342 27 358L18 358C14 340 12 318 14 302Z")
FRENTE = [
    HOMBRO,
    ("Pecho", "M2 69C12 64 24 65 31 69C35 76 37 84 36 92C30 102 14 103 2 97Z"),
    ("Bíceps", "M43 97C50 97 54 100 55 107C58 118 58 128 57 136C52 136 48 130 46 120C44 111 43 104 43 97Z"),
    ANTEBRAZO,
    ("Abdomen", "M2 102C9 106 17 107 21 104C22 126 21 150 18 172C14 186 8 193 2 196Z"),
    ("Abdomen", "M25 102L37 98C37 118 33 137 30 153C28 163 26 170 23 175C26 150 26 126 25 102Z"),
    ("Cuádriceps", "M8 213C16 205 30 202 37 206C41 226 40 250 35 272C30 282 18 282 13 272C8 252 6 230 8 213Z"),
    GEMELO,
]
ESPALDA = [
    ("Trapecio", "M0 47L8 50C12 58 20 63 31 66C24 74 14 84 8 104L0 118Z"),
    HOMBRO,
    ("Dorsal", "M11 104C14 90 24 78 35 76C40 84 41 94 39 104C37 122 33 137 28 148C18 144 8 132 3 120Z"),
    ("Tríceps", "M43 97C50 97 54 100 55 107C58 118 58 128 57 136C52 136 48 130 46 120C44 111 43 104 43 97Z"),
    ANTEBRAZO,
    ("Lumbar", "M1 125C8 138 16 148 27 152C28 159 28 166 29 173L1 179Z"),
    ("Glúteo", "M1 184C12 177 28 175 35 183C41 194 40 206 36 214C26 222 10 222 1 215Z"),
    ("Isquios", "M4 223C14 227 28 227 38 219C40 240 37 258 34 276C28 282 18 282 13 276C7 258 4 240 4 223Z"),
    GEMELO,
]
# Líneas que separan partes de un mismo músculo.
CORTES = {"frente": "M0 122H21M0 142H21M0 160H19M23 208C25 230 24 255 23 276", "espalda": "M21 226C23 245 23 262 23 278M24 299C25 315 25 330 24 344"}
MUSCULOS = ["Pecho", "Hombro", "Tríceps", "Dorsal", "Bíceps", "Trapecio", "Antebrazo", "Abdomen", "Lumbar", "Glúteo", "Cuádriceps", "Isquios", "Gemelo"]
TONOS = [(12, NARANJA), (6, "#C4420F"), (0.1, "#7E3515")]


def reparto(ejercicio: str) -> dict[str, float]:
    """Músculos de un ejercicio. Vacío si no lo reconoce."""
    llano = unicodedata.normalize("NFD", ejercicio.lower()).encode("ascii", "ignore").decode()
    return next((m for palabras, m in EJERCICIOS if any(p in llano for p in palabras)), {})


def por_musculo(series: pd.DataFrame) -> pd.DataFrame:
    """Una fila por serie y músculo, con lo que suma."""
    filas = [
        {"fecha": s.fecha, "actividad_id": s.actividad_id, "ejercicio": s.ejercicio, "musculo": m, "series": parte}
        for s in series.dropna(subset=["ejercicio"]).itertuples()
        for m, parte in reparto(s.ejercicio).items()
    ]
    return pd.DataFrame(filas, columns=["fecha", "actividad_id", "ejercicio", "musculo", "series"])


def cuantas(n) -> str:
    return f"{n:.1f}".replace(".", ",").removesuffix(",0")


def tono(n) -> str:
    return next((color for minimo, color in TONOS if n >= minimo), "#3A3A41")


def cuerpo(x, y, partes, corte, total, elegido=None, escala=1.0) -> str:
    c = f'<g transform="translate({x} {y}) scale({escala})"><ellipse cx="0" cy="25" rx="16" ry="21" fill="#2E2E34"/>'
    for lado in ("", ' transform="scale(-1 1)"'):
        c += f'<g{lado}><path d="{"".join(SILUETA)}" fill="#2E2E34"/>'
        for i, (musculo, forma) in enumerate(partes):
            n = total.get(musculo, 0)
            color = tono(n) if elegido in (None, musculo) else "#3A3A41"
            if musculo == elegido and not n:
                color = "#6E6E76"
            luz = anima("luz", 0.3 + i * 0.12) if color != "#3A3A41" else ""
            c += f'<path d="{forma}" fill="{color}" {luz}/>'
        c += f'<path d="{CORTES[corte]}" fill="none" stroke="#17171A" stroke-width="1.200" stroke-linecap="round"/></g>'
    return c + "</g>"


def mapa_muscular(series, hoy, musculo=None) -> str:
    w, h = 500, 520
    m = por_musculo(series[series["fecha"] > hoy - DIAS_DEL_MAPA * UN_DIA])
    total = m.groupby("musculo")["series"].sum().to_dict()
    if musculo is None:
        n = int(series.loc[series["fecha"] > hoy - DIAS_DEL_MAPA * UN_DIA, "ejercicio"].notna().sum())
        c = cifra(20, 74, n, "serie" if n == 1 else "series", 34)
        for i, (texto, color) in enumerate((("12 o más", NARANJA), ("6 a 12", "#C4420F"), ("Menos de 6", "#7E3515"), ("Sin trabajar", "#3A3A41"))):
            c += f'<circle cx="{26 + i * 118}" cy="{h - 24}" r="5" fill="{color}"/>' + t(38 + i * 118, h - 20, texto, 12, GRIS)
    else:
        c = cifra(20, 74, cuantas(total.get(musculo, 0)), "series en 28 días", 34)
        propias = m[m["musculo"] == musculo].groupby("ejercicio")["series"].sum().sort_values(ascending=False)
        texto = ", ".join(f"{e} {cuantas(n)}" for e, n in propias.items()) if len(propias) else f"Para trabajarlo en casa: {IDEAS[musculo].lower()}."
        c += t(20, h - 40, "Con qué" if len(propias) else "Sin series apuntadas", 12.5, NARANJA, 600) + parrafo(20, h - 21, texto, 12.5, 460, 1, BLANCO)
    c += cuerpo(135, 92, FRENTE, "frente", total, musculo, 0.95) + cuerpo(365, 92, ESPALDA, "espalda", total, musculo, 0.95)
    return tarjeta(w, h, c, musculo or "Mapa muscular", "Últimos 28 días")


def tabla_musculos(series, hoy, ejercicios) -> pd.DataFrame:
    """Un músculo por fila con sus dibujos. `ejercicios` es la función que dibuja la tarjeta de ejercicios."""
    m = por_musculo(series)
    total = m[m["fecha"] > hoy - DIAS_DEL_MAPA * UN_DIA].groupby("musculo")["series"].sum().to_dict()
    ultimo = m.groupby("musculo")["fecha"].max()
    orden = sorted(MUSCULOS, key=lambda x: (-total.get(x, 0), MUSCULOS.index(x)))
    return pd.DataFrame([
        {
            "musculo": x, "orden": i,
            "series": float(total.get(x, 0)), "color": tono(total.get(x, 0)),
            "dias_sin_trabajar": float((hoy - ultimo[x]).days) if x in ultimo else None,
            "mapa": mapa_muscular(series, hoy, x),
            "ejercicios": ejercicios(series[series["ejercicio"].isin(m.loc[m["musculo"] == x, "ejercicio"])], hoy, x),
        }
        for i, x in enumerate(orden, start=1)
    ])
