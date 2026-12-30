"""Lo que escribe Claude: dónde se guarda, cómo se comprueba y cómo pasa a tablas del modelo.

Los números salen siempre de limpiar.py. De Claude solo se guardan los textos, las sesiones
propuestas y las series de fuerza que copia de Strava.
"""

import json
import re

import pandas as pd

from config import RAIZ

ARCHIVO = RAIZ / "data" / "claude" / "analisis.json"
VACIO = {"entrenos": {}, "semana": {}, "series": {}}

# Nombres con los que ya tienes los ejercicios en series_fuerza.csv. Lo que falte sale como en Strava.
EJERCICIOS = {
    "Bench Press": "Press banca",
    "Pull Up": "Dominadas",
    "Shoulder Press": "Press hombro",
    "Dip": "Fondos",
    "Push Up": "Flexiones",
    "Squat": "Sentadilla",
    "Deadlift": "Peso muerto",
    "Lunge": "Zancadas",
    "Bicep Curl": "Curl de bíceps",
    "Calf Raise": "Elevación de gemelos",
    "Plank": "Plancha",
}

DIAS = "lun mar mié jue vie sáb dom".split()
TEXTOS = ["veredicto", "analisis", "mejora", "siguiente"]


def leer() -> dict:
    if not ARCHIVO.exists():
        return json.loads(json.dumps(VACIO))
    return VACIO | json.loads(ARCHIVO.read_text(encoding="utf-8"))


def guardar(datos: dict) -> None:
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    temporal = ARCHIVO.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    temporal.replace(ARCHIVO)


# --- Comprobaciones ----------------------------------------------------------------


def cifras(texto: str) -> set[str]:
    """Ritmos (5:08) y pulsos (140 ppm) que aparecen en un texto."""
    ritmos = re.findall(r"\b\d{1,2}:\d{2}(?::\d{2})?\b", texto)
    pulsos = re.findall(r"\b(\d{2,3})(?:,\d)? ppm", texto)
    # Por debajo de 60 ppm no es un pulso, es una diferencia: "10 ppm menos".
    return set(ritmos) | {p for p in pulsos if int(p) >= 60}


def cifras_inventadas(texto: str, contexto: dict) -> set[str]:
    """Cifras del texto que no están en los datos que se le dieron a Claude."""
    datos = json.dumps(contexto, ensure_ascii=False)
    return {c for c in cifras(texto) if not re.search(rf"(?<![\d:]){c}(?![\d:])", datos)}


def series_validas(series: list[dict]) -> bool:
    return all(
        s["ejercicio"].strip()
        and 1 <= s["repeticiones"] <= 300
        and (s["peso_kg"] is None or 0 < s["peso_kg"] <= 400)
        for s in series
    )


# --- Tablas ------------------------------------------------------------------------


def tabla_series(actividades: pd.DataFrame) -> pd.DataFrame:
    """Las series que Claude ha copiado de Strava, con las columnas de series_fuerza.csv."""
    fechas = actividades.set_index("actividad_id")["fecha"]
    filas = []
    for actividad_id, series in leer()["series"].items():
        if actividad_id not in fechas.index:
            continue
        numero: dict[str, int] = {}
        for s in series:
            ejercicio = EJERCICIOS.get(s["ejercicio"], s["ejercicio"])
            numero[ejercicio] = numero.get(ejercicio, 0) + 1
            filas.append({"actividad_id": actividad_id, "fecha": fechas[actividad_id], **s,
                          "ejercicio": ejercicio, "serie": numero[ejercicio]})
    df = pd.DataFrame(filas, columns=["actividad_id", "fecha", "ejercicio", "serie", "repeticiones", "peso_kg"])
    return df.astype({"fecha": "datetime64[ns]", "peso_kg": "float64"})


def tablas(actividades: pd.DataFrame, hoy: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    hoy = hoy or pd.Timestamp.today().normalize()
    datos = leer()
    semana = datos["semana"]
    existen = set(actividades["actividad_id"])

    entrenos = pd.DataFrame(
        [{"actividad_id": i, **{t: a[t] for t in TEXTOS}} for i, a in datos["entrenos"].items() if i in existen],
        columns=["actividad_id", *TEXTOS],
    ).astype("string")

    resumen = pd.DataFrame(
        [{"fecha": pd.Timestamp(semana["fecha"]), **{c: semana[c] for c in ("resumen", "consejo", "comprobado")}}]
        if semana else [],
        columns=["fecha", "resumen", "consejo", "comprobado"],
    ).astype({"fecha": "datetime64[ns]", "resumen": "string", "consejo": "string", "comprobado": "string"})

    # Los días que ya han pasado no se enseñan: lo hecho sale de Strava.
    dias = [d for d in semana.get("dias", []) if pd.Timestamp(d["fecha"]) >= hoy]
    sesiones = pd.DataFrame(
        [
            {
                "orden": n,
                "dia": f"{DIAS[(f := pd.Timestamp(d['fecha'])).day_of_week]} {f.day}",
                **{c: d[c] for c in ("sesion", "detalle", "intensidad")},
            }
            for n, d in enumerate(dias, start=1)
        ],
        columns=["orden", "dia", "sesion", "detalle", "intensidad"],
    ).astype({"orden": "int64", "dia": "string", "sesion": "string", "detalle": "string", "intensidad": "string"})
    return {"fct_analisis": entrenos, "fct_resumen_claude": resumen, "fct_sesion_propuesta": sesiones}
