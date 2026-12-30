"""Prepara los datos de la app del iPhone: lo de Strava y lo de Polar, en cuatro archivos JSON.

Uso: python src/app_movil.py [carpeta de salida]
No lleva coordenadas: el recorrido es solo su silueta.
"""

import json
import sys
from pathlib import Path

import pandas as pd

from config import GRUPOS, PROCESSED, RAIZ
from salud import con_entrenos, pulso_por_tramos

CON_DETALLE = 80  # entrenos recientes con pulso, zonas, vueltas y silueta
PUNTOS = 90
DIAS = {
    "p": "pasos", "a": "activo_s", "k": "calorias", "ka": "calorias_activas", "cc": "carga_cardio", "e": "esfuerzo_7d", "t": "tolerancia_28d",
    "s": "estado_carga", "sn": "sueno_s", "sp": "sueno_puntos", "r": "recuperacion", "v": "variabilidad_ms", "pn": "pulso_noche",
    "mi": "pulso_minimo", "me": "pulso_medio", "ma": "pulso_maximo",
}
ENTRENO = {
    "m": "distancia_m", "s": "duracion_s", "tt": "tiempo_total_s", "el": "desnivel_m", "fc": "fc_media", "fm": "fc_max", "cd": "cadencia_media",
    "kc": "calorias", "c": "carga_pulso", "pe": "esfuerzo_percibido",
}


def limpio(fila: dict) -> dict:
    """Sin huecos y con un decimal como mucho."""
    return {k: (round(float(v), 1) if isinstance(v, (int, float)) and not isinstance(v, bool) else v)
            for k, v in fila.items() if not (v is None or v is pd.NA or v != v or v == "")}


def leer(nombre: str) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / f"{nombre}.parquet")


def dias() -> list[dict]:
    salud = leer("fct_salud").sort_values("fecha")
    return [limpio({"f": f"{r['fecha']:%Y-%m-%d}", **{k: r[c] for k, c in DIAS.items()}}) for r in salud.to_dict("records")]


def pulso() -> list[dict]:
    """Un día por fila, con 288 huecos de 5 minutos. Los entrenos van con el pulso de Strava."""
    act = leer("dim_actividad").set_index("actividad_id")["inicio_local"]
    todo = pulso_por_tramos(con_entrenos(leer("fct_pulso_dia"), leer("fct_muestra")[["actividad_id", "segundo", "fc"]], act))
    maximos = leer("fct_actividad").groupby("fecha")["fc_max"].max()
    salud = leer("fct_salud").set_index("fecha")
    salida = []
    for fecha, d in todo.groupby("fecha"):
        tramos = [None] * 288
        for m, fc in zip(d["momento"], d["fc"]):
            tramos[m.hour * 12 + m.minute // 5] = round(fc)
        maximo = max(salud.loc[fecha, "pulso_maximo"], maximos.get(fecha, 0) or 0)
        if maximo != maximo:
            maximo = salud.loc[fecha, "pulso_maximo"]
        salida.append({"f": f"{fecha:%Y-%m-%d}", "mi": round(salud.loc[fecha, "pulso_minimo"]), "me": round(d["fc"].mean()), "ma": round(maximo), "h": tramos})
    return salida


def entrenos() -> list[dict]:
    act = leer("fct_actividad").merge(leer("dim_actividad")[["actividad_id", "nombre", "inicio_local", "fc_dudosa", "trazado_svg"]], on="actividad_id")
    act = act.sort_values("inicio_local", ascending=False).reset_index(drop=True)
    recientes = set(act["actividad_id"].head(CON_DETALLE))
    muestras = leer("fct_muestra")
    muestras = {k: d for k, d in muestras[muestras["actividad_id"].isin(recientes)].groupby("actividad_id")}
    vueltas = dict(list(leer("fct_vuelta").sort_values("vuelta").groupby("actividad_id")))
    series = dict(list(leer("fct_serie_fuerza").groupby("actividad_id")))
    analisis = leer("fct_analisis").set_index("actividad_id").to_dict("index")
    salida = []
    for r in act.to_dict("records"):
        i = r["actividad_id"]
        grupo = GRUPOS.get(r["deporte"], "Otros")
        fila = limpio({"id": i, "n": r["nombre"], "d": r["deporte"], "g": grupo, "i": f"{r['inicio_local']:%Y-%m-%dT%H:%M}", **{k: r[c] for k, c in ENTRENO.items()}})
        if grupo == "Fútbol" and r["gps_completo"] is not True:
            fila.pop("m", None)  # bajo techo el GPS no mide bien
        if r["fc_dudosa"]:
            fila["du"] = 1
        if i in recientes:
            if (m := muestras.get(i)) is not None and m["fc"].notna().any():
                tramo = (m["segundo"] / (m["segundo"].max() + 1) * PUNTOS).astype(int)
                fila["cu"] = [None if v != v else round(v) for v in m.groupby(tramo)["fc"].mean().reindex(range(PUNTOS))]
                fila["zo"] = [round(m.loc[m["zona_fc"] == z, "duracion_s"].sum()) for z in range(1, 6)]
            if isinstance(r["trazado_svg"], str) and r["trazado_svg"] and "m" in fila:
                fila["tr"] = r["trazado_svg"]
            if grupo == "Running" and i in vueltas:
                fila["vu"] = [[round(v.distancia_m), v.tiempo_movimiento_s, None if v.fc_media != v.fc_media else round(v.fc_media)] for v in vueltas[i].itertuples()]
        if i in series:
            fila["se"] = [[e, [[int(s.repeticiones), None if s.peso_kg != s.peso_kg else s.peso_kg] for s in d.sort_values("serie").itertuples() if s.repeticiones is not pd.NA]]
                          for e, d in series[i].groupby("ejercicio", sort=False)]
        if i in analisis:
            fila["an"] = limpio({k: analisis[i][k] for k in ("veredicto", "analisis", "mejora", "siguiente")})
        salida.append(fila)
    return salida


def resumen() -> dict:
    plan, propuestas = leer("fct_plan"), leer("fct_sesion_propuesta").sort_values("orden")
    vigente = plan[plan["fecha"] == plan["fecha"].max()]
    claude = leer("fct_resumen_claude")
    desde = claude["fecha"].iloc[-1] if len(claude) else pd.Timestamp.today().normalize()
    proximas = []
    for p in propuestas.itertuples():  # "sáb 26" pasa a ser una fecha
        numero = int(p.dia.split()[-1])
        fecha = next((d for d in pd.date_range(desde, periods=20) if d.day == numero), None)
        if fecha is not None:
            proximas.append({"f": f"{fecha:%Y-%m-%d}", "s": p.sesion, "t": p.detalle, "x": p.intensidad})
    zonas = leer("dim_zona_fc")
    return {
        "generado": f"{pd.Timestamp.now(tz='Europe/Madrid'):%Y-%m-%dT%H:%M}",
        "plan": {GRUPOS[p.deporte]: int(p.sesiones_min) for p in vigente.itertuples()},
        "proximas": proximas,
        "zonas": [None if v != v else round(v) for v in zonas["fc_hasta"]],
    }


def main(salida: Path) -> None:
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, filas in {"dias": dias(), "pulso": pulso(), "entrenos": entrenos(), "resumen": [resumen()]}.items():
        texto = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":"), allow_nan=False) for f in filas)
        (salida / f"{nombre}.json").write_text(f"[\n{texto}\n]\n", encoding="utf-8")
        print(f"{nombre:10} {len(filas):>5} filas  {len(texto) / 1024:,.0f} KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "app")
