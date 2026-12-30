"""Lo descargado de Polar, en tablas: un día por fila, el pulso cada 5 minutos y el esfuerzo de cada entreno."""

import json
import re
from pathlib import Path

import pandas as pd

from config import RAW

MARGEN = pd.Timedelta(minutes=15)  # diferencia máxima de inicio para que dos entrenos sean el mismo
DIAS_COLUMNAS = {
    "sueno_s": "sleep", "sueno_puntos": "sleep_score", "recuperacion": "nightly_recharge_status",
    "carga_sna": "ans_charge", "pulso_noche": "heart_rate_avg", "variabilidad_ms": "heart_rate_variability_avg",
    "respiracion": "breathing_rate_avg",
}
ACTIVIDAD = {"pasos": "steps", "calorias": "calories", "calorias_activas": "active_calories"}
CARGA = {"carga_cardio": "cardio_load", "esfuerzo_7d": "strain", "tolerancia_28d": "tolerance", "ratio_carga": "cardio_load_ratio"}
# La API no documenta la lista de estados. Estos son los que ha dado hasta ahora; si llega otro, se deja vacío.
ESTADOS = {
    "OVERREACHING": "Sobrecarga", "PRODUCTIVE_ALMOST_OVERREACHING": "Casi sobrecarga", "PRODUCTIVE": "Productiva",
    "PRODUCTIVE_DROPPED_FROM_OVERREACHING": "Productiva", "MAINTAINING": "Mantenimiento", "DETRAINING": "Bajo entrenamiento",
    "RECOVERY_AFTER_OVERREACHING": "Recuperación",
}
PULSO = {"fecha": "datetime64[ns]", "momento": "datetime64[ns]", "fc": "float64"}


def leer(tipo: str) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(Path(RAW / "polar" / tipo).glob("*.json"))]


def muestras_pulso() -> pd.DataFrame:
    """Todas las muestras: una cada 5 minutos y, a ratos, una por segundo. Durante los entrenos Polar no da ninguna."""
    filas = [
        {"fecha": pd.Timestamp(d["date"]), "momento": pd.Timestamp(f"{d['date']} {m['sample_time']}"), "fc": m["heart_rate"]}
        for d in leer("pulso") for m in d.get("heart_rate_samples", []) if m.get("heart_rate")
    ]
    return pd.DataFrame(filas, columns=list(PULSO)).astype(PULSO)


def con_entrenos(pulso: pd.DataFrame, series: pd.DataFrame, inicios: pd.Series) -> pd.DataFrame:
    """Rellena el hueco de cada entreno con el pulso de Strava, solo en los días que hay pulso de Polar."""
    if pulso.empty or series.empty:
        return pulso
    de_strava = series.dropna(subset=["fc"])
    momento = de_strava["actividad_id"].map(inicios).astype("datetime64[ns]") + pd.to_timedelta(de_strava["segundo"], unit="s")
    de_strava = pd.DataFrame({"fecha": momento.dt.normalize(), "momento": momento, "fc": de_strava["fc"]}).astype(PULSO)
    de_strava = de_strava[(de_strava["fc"] > 0) & de_strava["fecha"].isin(pulso["fecha"])]
    ocupados = set(pulso["momento"].dt.floor("5min"))
    return pd.concat([pulso, de_strava[~de_strava["momento"].dt.floor("5min").isin(ocupados)]], ignore_index=True).sort_values("momento", ignore_index=True)


def pulso_por_tramos(muestras: pd.DataFrame) -> pd.DataFrame:
    """La media de cada 5 minutos, para que los ratos con una muestra por segundo no pesen más que el resto."""
    momento = muestras["momento"].dt.floor("5min")
    return muestras.groupby(["fecha", momento], as_index=False)["fc"].mean()[list(PULSO)].astype(PULSO) if len(muestras) else muestras


def tabla_salud(muestras: pd.DataFrame) -> pd.DataFrame:
    """Un día por fila: la noche en que te levantas, el resumen del pulso, la actividad y la carga de Polar."""
    dias: dict[str, dict] = {}
    for n in leer("sueno"):
        fases = [n.get(c) or 0 for c in ("light_sleep", "deep_sleep", "rem_sleep", "unrecognized_sleep_stage")]
        dias.setdefault(n["date"], {}).update(sleep=sum(fases) or None, sleep_score=n.get("sleep_score"))
    for r in leer("recuperacion"):
        dias.setdefault(r["date"], {}).update({c: r.get(c) for c in list(DIAS_COLUMNAS.values())[2:]})
    for a in leer("actividad"):
        dias.setdefault(a["date"], {}).update({c: a.get(c) for c in ACTIVIDAD.values()}, activo=segundos(a.get("active_duration")) or None)
    for c in leer("carga"):
        # Un valor negativo o un día sin calcular no es una carga de cero.
        valores = {k: v if (v := c.get(k)) is not None and v >= 0 else None for k in CARGA.values()}
        if "NOT_AVAILABLE" in str(c.get("cardio_load_status")):
            valores |= {"strain": None, "tolerance": None, "cardio_load_ratio": None}
        dias.setdefault(c["date"], {}).update(valores, estado=ESTADOS.get(c.get("cardio_load_status")))
    columnas = {**DIAS_COLUMNAS, **ACTIVIDAD, "activo_s": "activo", **CARGA, "estado_carga": "estado"}
    df = pd.DataFrame([{"fecha": pd.Timestamp(d), **{n: v.get(c) for n, c in columnas.items()}} for d, v in dias.items()],
                      columns=["fecha", *columnas])
    resumen = muestras.groupby("fecha")["fc"].agg(pulso_minimo="min", pulso_maximo="max").reset_index()
    resumen = resumen.merge(pulso_por_tramos(muestras).groupby("fecha")["fc"].mean().rename("pulso_medio").reset_index(), on="fecha")
    df = df.astype({"fecha": "datetime64[ns]"}).merge(resumen, on="fecha", how="outer").sort_values("fecha").reset_index(drop=True)
    return df.astype({c: "string" if c == "estado_carga" else "float64" for c in df if c != "fecha"})


def segundos(duracion: str) -> float:
    """PT1H2M3.5S -> 3723.5"""
    partes = re.fullmatch(r"PT(?:([\d.]+)H)?(?:([\d.]+)M)?(?:([\d.]+)S)?", duracion or "")
    return sum(float(x or 0) * k for x, k in zip(partes.groups(), (3600, 60, 1))) if partes else 0.0


def esfuerzo(entreno: dict) -> float | None:
    """El 1 a 10 que pusiste en Polar Flow. Polar da esfuerzo x minutos, así que se divide."""
    carga = (entreno.get("training_load_pro") or {}).get("perceived-load")
    minutos = segundos(entreno.get("duration")) / 60
    if not carga or not minutos:
        return None
    valor = round(carga / minutos)
    return float(valor) if 1 <= valor <= 10 else None


def tabla_entrenos() -> pd.DataFrame:
    filas = [{"inicio": pd.Timestamp(e["start_time"]).tz_localize(None), "esfuerzo": esfuerzo(e),
              "carga_cardio": (e.get("training_load_pro") or {}).get("cardio-load")}
             for e in leer("entrenos") if e.get("start_time")]
    return pd.DataFrame(filas, columns=["inicio", "esfuerzo", "carga_cardio"]).astype(
        {"inicio": "datetime64[ns]", "esfuerzo": "float64", "carga_cardio": "float64"})


def emparejar(actividades: pd.DataFrame, entrenos: pd.DataFrame) -> pd.DataFrame:
    """Para cada actividad de Strava (columna inicio_local), el entreno de Polar que empezó a la vez."""
    izquierda = actividades[["actividad_id", "inicio_local"]].astype({"inicio_local": "datetime64[ns]"}).sort_values("inicio_local")
    juntos = pd.merge_asof(izquierda, entrenos.sort_values("inicio"), left_on="inicio_local", right_on="inicio",
                           direction="nearest", tolerance=MARGEN)
    return juntos.set_index("actividad_id")[["esfuerzo", "carga_cardio"]]
