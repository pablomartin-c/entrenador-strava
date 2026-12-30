"""Paso 3b: convierte data/raw/ en las tablas del modelo, en data/processed/.

Uso: python src/limpiar.py
"""

import json
import re
from datetime import date
from math import cos, radians

import pandas as pd

import analisis
from config import (
    DEPORTE_DEL_PLAN, DEPORTES_A_PIE, ESFUERZO_MINIMO, FC_DUDOSA, FC_MAX, GPS_MINIMO, GRUPOS,
    GRUPOS_TIEMPO_TOTAL, HUECO_MAXIMO_S, MANUAL, PATRON_SERIES, PROCESSED, RAW, ZONAS_CARGA, ZONAS_FC,
)
from consejos import tabla_consejos
from salud import con_entrenos, emparejar, muestras_pulso, pulso_por_tramos, tabla_entrenos, tabla_salud
from tarjetas import anadir

COLUMNAS_MUESTRA = {
    "time": "segundo", "distance": "distancia_m", "altitude": "altitud_m",
    "velocity_smooth": "velocidad_ms", "heartrate": "fc", "cadence": "cadencia",
    "watts": "potencia_w", "temp": "temperatura_c", "grade_smooth": "pendiente_pct",
    "moving": "en_movimiento",
}


# Sin estas tablas no se pueden dibujar las tarjetas ni abrir el informe.
NECESARIAS = {"fct_muestra", "fct_vuelta", "fct_mejor_esfuerzo", "fct_segmento"}

COLUMNAS_MANUALES = {
    "plan_semanal": ["desde", "tipo", "sesiones_min", "sesiones_max"],
    "series_fuerza": ["fecha", "ejercicio", "serie", "repeticiones", "peso_kg"],
    "marcas_oficiales": ["fecha", "carrera", "distancia_m", "tiempo"],
    "objetivos": ["fecha", "carrera", "distancia_m", "tiempo"],
    "sensaciones": ["fecha", "actividad", "esfuerzo", "pulso_dudoso", "actividad_id"],
}


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


# --- Recorrido -----------------------------------------------------------------


def decodificar_polilinea(texto: str) -> list[tuple[float, float]]:
    """Convierte la polilínea codificada de Strava en puntos (latitud, longitud)."""
    puntos, indice, lat, lon = [], 0, 0, 0
    while indice < len(texto):
        deltas = []
        for _ in range(2):
            valor = desplazamiento = 0
            while True:
                byte = ord(texto[indice]) - 63
                indice += 1
                valor |= (byte & 0x1F) << desplazamiento
                desplazamiento += 5
                if byte < 0x20:
                    break
            deltas.append(~(valor >> 1) if valor & 1 else valor >> 1)
        lat, lon = lat + deltas[0], lon + deltas[1]
        puntos.append((lat / 1e5, lon / 1e5))
    return puntos


def trazado_svg(polilinea: str | None) -> str | None:
    """Dibuja el recorrido en un cuadro de 100 x 100, con el norte arriba.

    Solo guarda la forma: del resultado no se pueden recuperar las coordenadas.
    """
    if not polilinea:
        return None
    puntos = pd.DataFrame(decodificar_polilinea(polilinea), columns=["lat", "lon"])
    # Un grado de longitud mide menos que uno de latitud lejos del ecuador.
    escala_lon = cos(radians(puntos["lat"].mean()))
    x = (puntos["lon"] - puntos["lon"].min()) * escala_lon
    y = puntos["lat"].max() - puntos["lat"]
    lado = max(x.max(), y.max())
    if len(puntos) < 2 or lado == 0:
        return None
    x = 5 + (x + (lado - x.max()) / 2) * 90 / lado
    y = 5 + (y + (lado - y.max()) / 2) * 90 / lado
    return "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in zip(x, y))


# --- Pulso y carga ---------------------------------------------------------------


def asignar_zona(fc: pd.Series, zonas: dict = ZONAS_FC) -> pd.Series:
    """Zona de 1 a 5; 0 por debajo de la zona 1 y vacío si no hay pulso."""
    zona = pd.Series(0, index=fc.index, dtype="Int8")
    for numero, fraccion in zonas.items():
        zona = zona.mask(fc >= fraccion * FC_MAX, numero)
    return zona.mask(fc.isna())


def calcular_carga(muestras: pd.DataFrame) -> float | None:
    """Carga de Edwards: minutos en cada zona por el número de la zona."""
    if "fc" not in muestras or muestras["fc"].isna().all():
        return None
    return float((muestras["duracion_s"] * asignar_zona(muestras["fc"], ZONAS_CARGA).astype("Float64")).sum() / 60)


def distancia_llana(muestras: pd.DataFrame) -> float | None:
    """Metros en llano que cuestan lo mismo que el recorrido, según el gasto por pendiente de Minetti (2002)."""
    if not {"distancia_m", "pendiente_pct"} <= set(muestras.columns):
        return None
    i = (muestras["pendiente_pct"].fillna(0) / 100).clip(-0.3, 0.3)
    gasto = 155.4 * i**5 - 30.4 * i**4 - 43.3 * i**3 + 46.3 * i**2 + 19.5 * i + 3.6
    metros = muestras["distancia_m"].diff().shift(-1).fillna(0)
    return float((metros * gasto / 3.6).sum())


def fc_dudosa(muestras: pd.DataFrame) -> bool:
    """True si hay tramos rápidos y llanos con un pulso demasiado bajo para ser real."""
    if not {"fc", "velocidad_ms", "pendiente_pct"} <= set(muestras.columns):
        return False
    r = FC_DUDOSA
    media = muestras[["fc", "velocidad_ms", "pendiente_pct"]].rolling(r["ventana_s"]).mean()
    sospechosa = (
        (media["velocidad_ms"] >= r["ritmo_min_ms"])
        & (media["fc"] < r["fraccion_fc_max"] * FC_MAX)
        & (media["pendiente_pct"].abs() <= r["pendiente_max"])
        & (muestras["segundo"] > r["ignorar_inicio_s"])
    )
    return bool(muestras.loc[sospechosa, "duracion_s"].sum() >= r["segundos_minimos"])


# --- Archivos manuales -------------------------------------------------------------


def leer_manual(nombre: str) -> pd.DataFrame:
    """Lee un CSV de data/manual/ con el formato de Excel en español. Si no existe, lo crea vacío."""
    ruta = MANUAL / f"{nombre}.csv"
    columnas = COLUMNAS_MANUALES[nombre]
    if not ruta.exists():
        MANUAL.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(columns=columnas).to_csv(ruta, sep=";", index=False, encoding="utf-8-sig")
    fecha = columnas[0]
    opciones = {"sep": ";", "decimal": ",", "dtype": {fecha: "string", "actividad_id": "string"}}
    try:
        df = pd.read_csv(ruta, encoding="utf-8-sig", **opciones)
    except UnicodeDecodeError:  # Excel a veces guarda el CSV con la codificación de Windows
        df = pd.read_csv(ruta, encoding="cp1252", **opciones)
    if faltan := set(columnas) - set(df.columns):
        raise SystemExit(f"En {ruta.name} faltan estas columnas: {', '.join(sorted(faltan))}")
    df = df[columnas].dropna(subset=[fecha]).reset_index(drop=True)
    df[fecha] = df[fecha].map(leer_fecha).astype("datetime64[ns]")
    return df


def leer_sensaciones() -> pd.DataFrame:
    df = leer_manual("sensaciones").dropna(subset=["actividad_id"]).drop_duplicates("actividad_id")
    esfuerzo = pd.to_numeric(df["esfuerzo"], errors="coerce")
    malos = df["esfuerzo"].notna() & ~esfuerzo.between(1, 10)
    if malos.any():
        raise SystemExit(f"En sensaciones.csv el esfuerzo va de 1 a 10. Revisa: {df.loc[malos, 'esfuerzo'].tolist()}")
    df["esfuerzo"] = esfuerzo.astype("float64")
    # "sí" y "no" mandan sobre la detección automática; vacío la respeta.
    respuesta = df["pulso_dudoso"].astype("string").str.strip().str.lower()
    df["pulso_dudoso"] = respuesta.map({"si": True, "sí": True, "s": True, "x": True, "no": False, "n": False})
    return df.set_index("actividad_id")


def completar_sensaciones(actividades: pd.DataFrame, dim: pd.DataFrame, hoy: pd.Timestamp | None = None) -> None:
    """Añade a sensaciones.csv los entrenos de los últimos 28 días que falten. No toca lo que ya hay."""
    hoy = hoy or pd.Timestamp.today().normalize()
    ruta = MANUAL / "sensaciones.csv"
    actual = leer_manual("sensaciones")
    nuevas = actividades[
        (actividades["fecha"] > hoy - pd.Timedelta(days=28))
        & ~actividades["actividad_id"].isin(actual["actividad_id"])
        & actividades["esfuerzo_percibido"].isna()
    ].merge(dim[["actividad_id", "nombre"]], on="actividad_id")
    if nuevas.empty:
        return
    filas = nuevas.rename(columns={"nombre": "actividad"}).reindex(columns=actual.columns).astype(object)
    todo = pd.concat([filas, actual.astype(object)]).sort_values("fecha", ascending=False, kind="stable")
    temporal = ruta.with_suffix(".tmp")
    try:
        todo.to_csv(temporal, sep=";", decimal=",", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
        temporal.replace(ruta)
    except PermissionError:
        temporal.unlink(missing_ok=True)
        print("sensaciones.csv está abierto en Excel: ciérralo y repite para añadir los entrenos nuevos.")


def origen_carga(actividades: pd.DataFrame, hoy: pd.Timestamp) -> str:
    """Con qué se mide la carga: "esfuerzo" si has apuntado casi todo el último mes; si no, "pulso"."""
    mes = actividades[(actividades["fecha"] > hoy - pd.Timedelta(days=28)) & (actividades["fecha"] <= hoy)]
    apuntado = mes["esfuerzo_percibido"].notna().mean() if len(mes) else 0
    return "esfuerzo" if apuntado >= ESFUERZO_MINIMO else "pulso"


def leer_fecha(texto: str) -> pd.Timestamp:
    """Acepta 2026-12-23 y también 23/12/2026, que es como lo guarda Excel."""
    return pd.Timestamp(texto) if texto[:4].isdigit() else pd.to_datetime(texto, format="%d/%m/%Y")


def tabla_plan(actividades: pd.DataFrame, hoy: pd.Timestamp | None = None) -> pd.DataFrame:
    """Una fila por semana y tipo: sesiones previstas y hechas, hasta la semana en curso.

    Cada fila del CSV vale desde la semana de su fecha hasta que otra la sustituya.
    """
    objetivos = leer_manual("plan_semanal")
    if desconocidos := set(objetivos["tipo"].dropna()) - set(DEPORTE_DEL_PLAN):
        raise SystemExit(f"Tipos no válidos en plan_semanal.csv: {desconocidos}. Usa {list(DEPORTE_DEL_PLAN)}")
    esta_semana = lunes(pd.Series([hoy or pd.Timestamp.today().normalize()]))[0]

    grupos = actividades["deporte"].map(GRUPOS)
    hechas = actividades.groupby([lunes(actividades["fecha"]), grupos]).size()
    objetivos["desde"] = lunes(objetivos["desde"])
    filas = []
    for tipo, propios in objetivos.sort_values("desde", kind="stable").groupby("tipo"):
        for semana in pd.date_range(propios["desde"].min(), esta_semana, freq="7D"):
            vigente = propios[propios["desde"] <= semana].iloc[-1]
            n = int(hechas.get((semana, tipo), 0))
            filas.append(
                {
                    "fecha": semana,
                    "deporte": DEPORTE_DEL_PLAN[tipo],
                    "sesiones_min": int(vigente["sesiones_min"]),
                    "sesiones_max": int(vigente["sesiones_max"]),
                    "sesiones_hechas": n,
                    # Hacer de más un tipo no compensa lo que falta de otro.
                    "sesiones_que_cuentan": min(n, int(vigente["sesiones_min"])),
                    "semana_cerrada": semana < esta_semana,
                }
            )
    enteros = ["sesiones_min", "sesiones_max", "sesiones_hechas", "sesiones_que_cuentan"]
    columnas = {"fecha": "datetime64[ns]", "deporte": "string", **dict.fromkeys(enteros, "int64"),
                "semana_cerrada": "bool"}
    return pd.DataFrame(filas, columns=list(columnas)).astype(columnas)


def lunes(fechas: pd.Series) -> pd.Series:
    return fechas - pd.to_timedelta(fechas.dt.day_of_week, unit="D")


def tabla_series_fuerza(actividades: pd.DataFrame) -> pd.DataFrame:
    """Une cada serie con la sesión de fuerza de ese día (la más larga, si hubo varias).

    Añade las que Claude ha copiado de Strava, salvo los días que ya tienes en el CSV.
    """
    df = leer_manual("series_fuerza")
    fuerza = actividades[actividades["deporte"].map(GRUPOS) == "Fuerza"]
    sesiones = fuerza.sort_values("duracion_s").drop_duplicates("fecha", keep="last")
    df = df.merge(sesiones[["fecha", "actividad_id"]], on="fecha", how="left")
    copiadas = analisis.tabla_series(actividades)
    copiadas = copiadas[~copiadas["fecha"].isin(df["fecha"])]
    if len(copiadas):
        df = pd.concat([df, copiadas], ignore_index=True)
    df["deporte"] = "WeightTraining"
    return df.astype(
        {"ejercicio": "string", "serie": "Int64", "repeticiones": "Int64", "peso_kg": "float64"}
    )


def tipo_sesion(a: dict, marcas: pd.DataFrame) -> str | None:
    """Separa rodajes, series, competiciones y trail. Solo para running."""
    if GRUPOS.get(a["sport_type"]) != "Running":
        return None
    dia = pd.Timestamp(a["start_date_local"][:10])
    oficiales = marcas.loc[marcas["fecha"] == dia, "distancia_m"]
    distancia = a.get("distance") or 0
    if a.get("workout_type") == 1 or ((oficiales - distancia).abs() <= 0.1 * oficiales).any():
        return "Competición"
    if a.get("workout_type") == 3 or re.search(PATRON_SERIES, a.get("name") or "", re.IGNORECASE):
        return "Series"
    return "Trail" if a["sport_type"] == "TrailRun" else "Rodaje"


def tabla_marcas(nombre: str = "marcas_oficiales") -> pd.DataFrame:
    df = leer_manual(nombre)
    df["tiempo_s"] = pd.to_timedelta(df.pop("tiempo").astype("string")).dt.total_seconds()
    df["deporte"] = "Run"
    return df.astype({"carrera": "string", "distancia_m": "float64"})


# --- Tablas ------------------------------------------------------------------------


def tabla_muestras(actividad: dict, series: dict) -> pd.DataFrame:
    """Una fila por muestra del reloj."""
    datos = {
        nombre: series[clave]["data"] for clave, nombre in COLUMNAS_MUESTRA.items() if clave in series
    }
    if "segundo" not in datos:
        return pd.DataFrame()
    df = pd.DataFrame(datos)
    if "latlng" in series:
        df[["latitud", "longitud"]] = pd.DataFrame(series["latlng"]["data"], index=df.index)
    if "cadencia" in df and actividad["sport_type"] in DEPORTES_A_PIE:
        df["cadencia"] *= 2
    if "fc" in df:
        df["zona_fc"] = asignar_zona(df["fc"])
    # Tramos de 15 segundos, en minutos: el eje de los gráficos de cada actividad.
    df["minuto"] = df["segundo"] // 15 / 4
    hueco = df["segundo"].diff().shift(-1).fillna(0)
    df["duracion_s"] = hueco.where(hueco <= HUECO_MAXIMO_S, 0)
    return claves(df, actividad)


def claves(df: pd.DataFrame, actividad: dict) -> pd.DataFrame:
    """Añade las tres claves que unen cada hecho con las dimensiones."""
    df.insert(0, "actividad_id", str(actividad["id"]))
    df.insert(1, "fecha", pd.Timestamp(actividad["start_date_local"][:10]))
    df.insert(2, "deporte", actividad["sport_type"])
    return df


def doble(cadencia, deporte: str):
    return cadencia * 2 if cadencia is not None and deporte in DEPORTES_A_PIE else cadencia


def media_fc(muestras: pd.DataFrame) -> float | None:
    if "fc" not in muestras or muestras["fc"].isna().all():
        return None
    return float(muestras["fc"].mean())


def gps_completo(a: dict) -> bool | None:
    """Solo para fútbol: False si el GPS se perdió, como pasa bajo techo, y faltan kilómetros."""
    if GRUPOS.get(a["sport_type"]) != "Fútbol":
        return None
    return (a.get("moving_time") or 0) >= GPS_MINIMO * a["elapsed_time"]


def fila_actividad(a: dict, muestras: pd.DataFrame) -> dict:
    potencia_real = a.get("device_watts", False)
    usa_total = GRUPOS.get(a["sport_type"]) in GRUPOS_TIEMPO_TOTAL
    return {
        "distancia_m": a.get("distance"),
        "duracion_s": a.get("elapsed_time") if usa_total else a.get("moving_time"),
        "tiempo_movimiento_s": a.get("moving_time"),
        "tiempo_total_s": a.get("elapsed_time"),
        "desnivel_m": a.get("total_elevation_gain"),
        # Sin GPS, Strava da a veces un pulso medio de 0: se calcula con las muestras.
        "fc_media": a.get("average_heartrate") or media_fc(muestras),
        "fc_max": a.get("max_heartrate"),
        "cadencia_media": doble(a.get("average_cadence"), a["sport_type"]),
        "potencia_media_w": a.get("average_watts") if potencia_real else None,
        "temperatura_media_c": a.get("average_temp"),
        "calorias": a.get("calories"),
        "esfuerzo_relativo": a.get("suffer_score"),
        "esfuerzo_percibido": a.get("perceived_exertion") or None,  # un 0 es que no lo pusiste
        "carga_pulso": calcular_carga(muestras),
        "distancia_llana_m": (distancia_llana(muestras) or a.get("distance"))
        if GRUPOS.get(a["sport_type"]) == "Running" else None,
        "zapatilla_id": a.get("gear_id"),
        "gps_completo": gps_completo(a),
    }


def filas_vueltas(a: dict) -> list[dict]:
    # Algunas actividades antiguas numeran las vueltas desde 0.
    return [
        {
            "vuelta": numero,
            "distancia_m": v.get("distance"),
            "tiempo_movimiento_s": v.get("moving_time"),
            "tiempo_total_s": v.get("elapsed_time"),
            "desnivel_m": v.get("total_elevation_gain"),
            "fc_media": v.get("average_heartrate"),
            "fc_max": v.get("max_heartrate"),
            "cadencia_media": doble(v.get("average_cadence"), a["sport_type"]),
            "potencia_media_w": v.get("average_watts") if a.get("device_watts") else None,
        }
        for numero, v in enumerate(a.get("laps") or [], start=1)
    ]


# Strava da estos nombres en inglés.
PRUEBAS = {
    "400m": "400 m",
    "1/2 mile": "Media milla",
    "1K": "1 km",
    "1 mile": "1 milla",
    "2 mile": "2 millas",
    "5K": "5 km",
    "10K": "10 km",
    "15K": "15 km",
    "10 mile": "10 millas",
    "20K": "20 km",
    "Half-Marathon": "Media maratón",
    "30K": "30 km",
    "Marathon": "Maratón",
    "50K": "50 km",
}


def filas_mejores_esfuerzos(a: dict) -> list[dict]:
    return [
        {"prueba": PRUEBAS.get(e["name"], e["name"]), "distancia_m": e.get("distance"), "tiempo_s": e.get("elapsed_time")}
        for e in a.get("best_efforts") or []
    ]


def filas_segmentos(a: dict) -> list[dict]:
    return [
        {
            "segmento_id": str(e["segment"]["id"]),
            "segmento": e["name"],
            "distancia_m": e.get("distance"),
            "tiempo_s": e.get("elapsed_time"),
            "fc_media": e.get("average_heartrate"),
            "potencia_media_w": e.get("average_watts") if a.get("device_watts") else None,
        }
        for e in a.get("segment_efforts") or []
    ]


def tabla_calendario(primera: pd.Timestamp, hoy: pd.Timestamp | None = None) -> pd.DataFrame:
    """Un día por fila, por años completos y hasta el final del año que viene.

    "semana" y "periodo" son para los filtros del informe: "Esta semana" y "Este año"
    siguen señalando a lo actual después de cada actualización.
    """
    hoy = hoy or pd.Timestamp.today().normalize()
    dias = pd.date_range(f"{primera.year}-01-01", f"{hoy.year + 1}-12-31", name="fecha")
    iso = dias.isocalendar().reset_index(drop=True)
    meses = "ene feb mar abr may jun jul ago sep oct nov dic".split()
    nombres_dia = "lun mar mié jue vie sáb dom".split()
    inicio_semana = dias - pd.to_timedelta(dias.day_of_week, unit="D")
    # 0 es la semana o el año en curso, 1 el anterior... y -1 todo lo futuro.
    esta_semana = lunes(pd.Series([hoy]))[0]
    semanas_atras = [max(n // 7, -1) for n in (esta_semana - inicio_semana).days]
    anios_atras = [max(hoy.year - a, -1) for a in dias.year]
    semanas = {-1: "Próximas semanas", 0: "Esta semana", 1: "Semana pasada"}
    periodos = {-1: "Próximo año", 0: "Este año"}
    return pd.DataFrame(
        {
            "fecha": dias,
            "anio": dias.year,
            "mes": dias.month,
            "nombre_mes": [meses[m - 1] for m in dias.month],
            "anio_mes": dias.strftime("%Y-%m"),
            "anio_iso": iso["year"].astype(int),
            "semana_iso": iso["week"].astype(int),
            "anio_semana": [f"{a}-S{s:02d}" for a, s in zip(iso["year"], iso["week"])],
            "dia_semana": dias.day_of_week + 1,
            "dia_mes": dias.day,
            "nombre_dia": [nombres_dia[d] for d in dias.day_of_week],
            "inicio_semana": inicio_semana,
            "semana": [semanas.get(n, f"{d.day} {meses[d.month - 1]} {d.year}")
                       for n, d in zip(semanas_atras, inicio_semana)],
            "semana_orden": semanas_atras,
            "periodo": [periodos.get(n, str(a)) for n, a in zip(anios_atras, dias.year)],
            "periodo_orden": anios_atras,
        }
    )


def tabla_zonas() -> pd.DataFrame:
    limites = list(ZONAS_FC.values())
    return pd.DataFrame(
        {
            "zona_fc": list(ZONAS_FC),
            "nombre": [f"Z{n}" for n in ZONAS_FC],
            "fc_desde": [round(x * FC_MAX, 1) for x in limites],
            "fc_hasta": [round(x * FC_MAX, 1) for x in limites[1:]] + [None],
        }
    )


def comprobacion(actividades: pd.DataFrame) -> pd.DataFrame:
    """Totales por mes y grupo, para compararlos con los de Strava."""
    df = actividades.assign(
        mes=actividades["fecha"].dt.strftime("%Y-%m"),
        grupo=actividades["deporte"].map(GRUPOS).fillna("Otros"),
    )
    tabla = df.groupby(["mes", "grupo"], as_index=False).agg(
        actividades=("actividad_id", "count"),
        km=("distancia_m", lambda s: round(s.sum() / 1000, 2)),
        horas=("duracion_s", lambda s: round(s.sum() / 3600, 2)),
    )
    return tabla.sort_values(["mes", "grupo"], ascending=[False, True])


def main() -> None:
    lista = leer_json(RAW / "actividades.json")
    if not lista:
        raise SystemExit("No hay datos en data/raw/. Ejecuta antes src/descargar.py")

    actividades, dim, vueltas, esfuerzos, segmentos, muestras, equipo = [], [], [], [], [], [], {}
    marcas = tabla_marcas()
    sensaciones = leer_sensaciones()
    sin_detalle = 0
    for resumen in lista:
        detalle = leer_json(RAW / "detalle" / f"{resumen['id']}.json")
        sin_detalle += detalle is None
        a = {**resumen, **(detalle or {})}
        m = tabla_muestras(a, leer_json(RAW / "series" / f"{a['id']}.json") or {})

        fila = fila_actividad(a, m)
        dudosa = GRUPOS.get(a["sport_type"]) == "Running" and not m.empty and fc_dudosa(m)
        if str(a["id"]) in sensaciones.index:
            tuyas = sensaciones.loc[str(a["id"])]
            fila["esfuerzo_percibido"] = tuyas["esfuerzo"] if pd.notna(tuyas["esfuerzo"]) else fila["esfuerzo_percibido"]
            dudosa = bool(tuyas["pulso_dudoso"]) if pd.notna(tuyas["pulso_dudoso"]) else dudosa
        if dudosa and "zona_fc" in m:
            m["zona_fc"] = pd.Series(pd.NA, index=m.index, dtype="Int8")  # fuera del reparto por zonas
        actividades.append(claves(pd.DataFrame([fila]), a))
        for destino, filas in (
            (vueltas, filas_vueltas(a)),
            (esfuerzos, filas_mejores_esfuerzos(a)),
            (segmentos, filas_segmentos(a)),
        ):
            if filas:
                destino.append(claves(pd.DataFrame(filas), a))
        if not m.empty:
            muestras.append(m)
        if a.get("gear"):
            equipo.setdefault(a["gear"]["id"], a["gear"])  # la lista va de lo reciente a lo antiguo

        grupo = GRUPOS.get(a["sport_type"], "Otros")
        # En fútbol el GPS no describe un recorrido, y en futsal no es fiable.
        polilinea = (a.get("map") or {}).get("summary_polyline") if grupo != "Fútbol" else None
        dim.append(
            {
                "actividad_id": str(a["id"]),
                "nombre": a.get("name"),
                "tipo_sesion": tipo_sesion(a, marcas),
                "descripcion": a.get("description"),
                "inicio_local": pd.Timestamp(a["start_date_local"].removesuffix("Z")),
                "fc_dudosa": dudosa,
                "trazado_svg": trazado_svg(polilinea),
                "tiene_detalle": detalle is not None,
            }
        )

    fct_actividad = pd.concat(actividades, ignore_index=True)
    fct_actividad["gps_completo"] = fct_actividad["gps_completo"].astype("boolean")
    fct_actividad["esfuerzo_percibido"] = fct_actividad["esfuerzo_percibido"].astype("float64")
    dim = pd.DataFrame(dim)
    # El esfuerzo de Polar solo rellena lo que no pusiste ni en sensaciones.csv ni en Strava.
    de_polar = emparejar(dim, tabla_entrenos())
    ids = fct_actividad["actividad_id"]
    fct_actividad["esfuerzo_percibido"] = fct_actividad["esfuerzo_percibido"].fillna(ids.map(de_polar["esfuerzo"]))
    fct_actividad["carga_cardio_polar"] = ids.map(de_polar["carga_cardio"]).astype("float64")
    fct_actividad["carga_esfuerzo"] = fct_actividad["esfuerzo_percibido"] * fct_actividad["duracion_s"] / 60
    completar_sensaciones(fct_actividad, dim)
    origen = origen_carga(fct_actividad, pd.Timestamp.today().normalize())
    if esfuerzos:
        esfuerzos = pd.concat(esfuerzos, ignore_index=True)
        distancias = esfuerzos.groupby("prueba")["distancia_m"].median()
        esfuerzos["orden_prueba"] = esfuerzos["prueba"].map(distancias.rank(method="first").astype(int))
    deportes = sorted(set(fct_actividad["deporte"]) | set(DEPORTE_DEL_PLAN.values()))
    series_fuerza = tabla_series_fuerza(fct_actividad)
    muestras = pd.concat(muestras, ignore_index=True) if muestras else pd.DataFrame()
    plan = tabla_plan(fct_actividad)
    pulso = con_entrenos(muestras_pulso(), muestras, dim.set_index("actividad_id")["inicio_local"])
    pasado = pulso["fecha"] < pd.Timestamp.today().normalize()  # hoy está a medias
    tablas = {
        "fct_actividad": fct_actividad,
        "fct_vuelta": vueltas,
        "fct_mejor_esfuerzo": esfuerzos,
        "fct_segmento": segmentos,
        "fct_muestra": muestras,
        "dim_actividad": dim,
        "dim_calendario": tabla_calendario(fct_actividad["fecha"].min()),
        "dim_tipo_entreno": pd.DataFrame(
            {"deporte": deportes, "grupo": [GRUPOS.get(d, "Otros") for d in deportes]}
        ),
        "dim_zapatilla": pd.DataFrame(
            [
                {"zapatilla_id": g["id"], "nombre": g.get("name"), "distancia_total_m": g.get("distance")}
                for g in equipo.values()
            ],
            columns=["zapatilla_id", "nombre", "distancia_total_m"],
        ),
        "dim_zona_fc": tabla_zonas(),
        "fct_plan": plan,
        "fct_consejo": tabla_consejos(fct_actividad, muestras, plan, dim, origen),
        "fct_serie_fuerza": series_fuerza,
        "dim_ejercicio": series_fuerza[["ejercicio"]].dropna().drop_duplicates(),
        "fct_salud": tabla_salud(pulso),
        "fct_pulso_dia": pulso_por_tramos(pulso[pasado]),
        "fct_marca_oficial": marcas,
        "fct_objetivo": tabla_marcas("objetivos"),
        **analisis.tablas(fct_actividad),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    tablas = {n: pd.concat(t, ignore_index=True) if isinstance(t, list) and t else t for n, t in tablas.items()}
    if vacias := [n for n, t in tablas.items() if len(t) == 0 and n in NECESARIAS]:
        raise SystemExit(f"Faltan datos para {', '.join(vacias)}. Ejecuta src/descargar.py hasta el final.")
    anadir(tablas)
    for nombre, tabla in tablas.items():
        # Power Query no lee bien las fechas en nanosegundos, que es lo que usa pandas.
        tabla.to_parquet(PROCESSED / f"{nombre}.parquet", index=False, coerce_timestamps="ms")
        print(f"{nombre:20} {len(tabla):>9,} filas")

    totales = comprobacion(fct_actividad)
    totales.to_csv(PROCESSED / "comprobacion.csv", index=False, encoding="utf-8-sig")
    print(f"\nActividades sin detalle descargado: {sin_detalle}")
    otros = fct_actividad.loc[~fct_actividad["deporte"].isin(GRUPOS), "deporte"].value_counts()
    print("En el grupo Otros:", ", ".join(f"{d} ({n})" for d, n in otros.items()) or "nada")
    print("Actividades con pulso dudoso:")
    for d in dim[dim["fc_dudosa"]].itertuples():
        print(f"  {d.inicio_local:%Y-%m-%d}  {d.nombre}")
    print(f"La carga se mide por {origen}")
    print(f"\nÚltimos meses, para comparar con Strava:\n{totales.head(12).to_string(index=False)}")


if __name__ == "__main__":
    main()
