"""Paso 3a: descarga tus actividades de Strava en data/raw/, sin transformar nada.

Uso: python src/descargar.py [--desde AAAA-MM-DD]

La lista de actividades se baja siempre entera. El detalle y las series por segundo
se bajan solo si faltan, de la más reciente a la más antigua, así que se puede
interrumpir y repetir sin perder nada.
"""

import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from config import RAW
from strava_api import ClienteStrava, LimiteDiario

SERIES = [
    "time", "latlng", "distance", "altitude", "velocity_smooth", "heartrate",
    "cadence", "watts", "temp", "moving", "grade_smooth",
]
DIAS_REVISION = 14  # el detalle reciente se vuelve a bajar por si lo has editado


def guardar(ruta: Path, datos) -> None:
    """Escribe primero en un temporal: si se corta, no queda un JSON a medias."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    temporal.replace(ruta)


def descargar_lista(cliente: ClienteStrava) -> list[dict]:
    actividades: list[dict] = []
    pagina = 1
    while lote := cliente.get("/athlete/activities", page=pagina, per_page=200):
        actividades += lote
        pagina += 1
    return sorted(actividades, key=lambda a: a["start_date_local"], reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--desde", type=date.fromisoformat, default=date.min,
                        help="baja el detalle solo desde esta fecha")
    args = parser.parse_args()

    cliente = ClienteStrava()
    nuevos = 0
    try:
        actividades = descargar_lista(cliente)
        guardar(RAW / "actividades.json", actividades)
        print(f"{len(actividades)} actividades en Strava")

        limite_revision = date.today() - timedelta(days=DIAS_REVISION)
        for i, actividad in enumerate(actividades, start=1):
            dia = date.fromisoformat(actividad["start_date_local"][:10])
            if dia < args.desde:
                break
            detalle = RAW / "detalle" / f"{actividad['id']}.json"
            series = RAW / "series" / f"{actividad['id']}.json"
            if detalle.exists() and series.exists() and dia < limite_revision:
                continue

            datos = cliente.get(f"/activities/{actividad['id']}", include_all_efforts="true")
            if datos is None:
                continue
            guardar(detalle, datos)
            if not series.exists():
                # Las actividades manuales no tienen series: se guarda vacío para no repetir.
                muestras = cliente.get(f"/activities/{actividad['id']}/streams",
                                       keys=",".join(SERIES), key_by_type="true")
                guardar(series, muestras or {})
            nuevos += 1
            print(f"  [{i}/{len(actividades)}] {dia}", flush=True)
    except LimiteDiario:
        print("Límite diario de Strava agotado. Vuelve a ejecutarlo mañana y sigue donde lo dejó.")
    print(f"Detalles descargados: {nuevos}")


if __name__ == "__main__":
    main()
