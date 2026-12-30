"""Pruebas de los consejos con datos inventados."""

import pandas as pd
import pytest

import consejos
import limpiar

HOY = pd.Timestamp("2026-12-23")  # miércoles
PLAN = pd.DataFrame(
    {"fecha": pd.Timestamp("2026-12-21"), "deporte": ["Run", "WeightTraining", "Soccer"], "sesiones_min": [2, 2, 1]}
)


def entrenos(*filas) -> pd.DataFrame:
    """Cada fila: días atrás, deporte, km, minutos y carga."""
    return pd.DataFrame(
        [
            {"fecha": HOY - pd.Timedelta(days=d), "deporte": s, "distancia_m": km * 1000, "duracion_s": m * 60, "carga_pulso": c,
             "carga_esfuerzo": None, "esfuerzo_percibido": None, "actividad_id": str(n)}
            for n, (d, s, km, m, c) in enumerate(filas)
        ]
    )


def zonas(**segundos) -> pd.DataFrame:
    return pd.DataFrame(
        [{"fecha": HOY, "deporte": "Run", "zona_fc": int(z[1]), "duracion_s": s} for z, s in segundos.items()]
    )


DIM = pd.DataFrame({"actividad_id": ["0"], "fc_dudosa": [False]})
SEMANA = entrenos((1, "Run", 8, 40, 130), (2, "Soccer", 0, 60, 170), (2, "WeightTraining", 0, 90, 70), (10, "Run", 7, 35, 120))


def area(tabla: pd.DataFrame, nombre: str) -> pd.Series:
    return tabla.set_index("area").loc[nombre]


def test_lo_que_falta_del_plan_y_los_dias_que_quedan():
    r = consejos.resumen(SEMANA, pd.DataFrame(), PLAN, HOY)
    assert r["faltan"] == {"Running": 1, "Fuerza": 1, "Fútbol": 0}
    assert r["dias_quedan"] == 5
    assert "1 carrera y 1 sesión de fuerza" in area(consejos.tabla_consejos(SEMANA, pd.DataFrame(), PLAN, DIM, hoy=HOY), "Esta semana")["consejo"]


@pytest.mark.parametrize(("antes", "texto"), [(0, "Baja"), (1100, "en tu línea"), (3000, "margen")])
def test_carga_frente_a_la_media(antes, texto):
    df = entrenos((1, "Run", 8, 40, 370), (15, "Run", 8, 40, antes))
    assert texto in area(consejos.tabla_consejos(df, pd.DataFrame(), PLAN, DIM, hoy=HOY), "Carga")["consejo"]


@pytest.mark.parametrize(("fuerte", "texto"), [(60, "por debajo de 154 ppm"), (20, "Buen reparto"), (5, "calidad")])
def test_intensidad(fuerte, texto):
    t = consejos.tabla_consejos(SEMANA, zonas(z2=100 - fuerte, z3=fuerte), PLAN, DIM, hoy=HOY)
    assert texto in area(t, "Intensidad")["consejo"]


def test_tirada_larga_sube_como_mucho_un_10_por_ciento():
    t = consejos.tabla_consejos(SEMANA, pd.DataFrame(), PLAN, DIM, hoy=HOY)
    assert "8,8 km" in area(t, "Tirada larga")["consejo"]


def test_constancia_señala_lo_que_mas_falla():
    # Cuatro semanas con dos carreras y un partido, pero sin fuerza.
    filas = [(d + 7 * n, s, 8, 40, 100) for n in range(1, 5) for d, s in ((0, "Run"), (1, "Run"), (2, "Soccer"))]
    r = consejos.resumen(entrenos(*filas), pd.DataFrame(), PLAN, HOY)
    assert r["cumplidas"] == {"Running": 4, "Fuerza": 0, "Fútbol": 4}
    assert "la fuerza: ponle 2 días fijos" in consejos.constancia(r)[1]


@pytest.mark.parametrize(("dia", "minutos"), [(0, 30), (1, 30), (2, 30), (3, 0)])
def test_la_comida_mira_los_ultimos_dos_dias(dia, minutos):
    r = consejos.resumen(entrenos((dia, "Run", 8, 60, 100)), pd.DataFrame(), PLAN, HOY)
    assert r["minutos_dia"] == minutos


def test_comida_en_gramos_si_hay_peso(monkeypatch):
    assert consejos.por_peso(1.2, 2) == "1,2-2 g por kg de peso"
    monkeypatch.setattr(consejos, "PESO_KG", 70)
    assert consejos.por_peso(1.2, 2) == "84-140 g"


def test_descanso_y_comida_no_se_contradicen():
    df = entrenos((1, "Run", 8, 60, 100), (2, "Soccer", 4, 60, 100))
    t = consejos.tabla_consejos(df, pd.DataFrame(), PLAN, DIM, hoy=HOY)
    assert "dos días cargados" in area(t, "Descanso")["consejo"]
    assert "reponer" in area(t, "Comida de hoy")["motivo"]


def test_carga_por_esfuerzo():
    df = entrenos((1, "Run", 8, 60, 100)).assign(esfuerzo_percibido=5.0, carga_esfuerzo=300.0)
    assert limpiar.origen_carga(df, HOY) == "esfuerzo"
    assert limpiar.origen_carga(SEMANA, HOY) == "pulso"
    assert consejos.resumen(df, pd.DataFrame(), PLAN, HOY, origen="esfuerzo")["carga_7"] == 300


def test_sin_datos_ni_plan_no_falla():
    vacio = entrenos((200, "Run", 5, 30, None))
    t = consejos.tabla_consejos(vacio, pd.DataFrame(), PLAN.iloc[:0], DIM, hoy=HOY)
    assert len(t) == 9 and t.notna().all().all()


def test_los_textos_caben_en_la_pagina():
    for df in (SEMANA, entrenos((200, "Run", 5, 30, None))):
        t = consejos.tabla_consejos(df, zonas(z2=40, z4=60), PLAN, DIM, hoy=HOY)
        assert t["consejo"].str.len().max() <= 130 and t["motivo"].str.len().max() <= 110


def test_gps_y_pulso_de_un_partido_bajo_techo():
    partido = {"id": 1, "sport_type": "Soccer", "start_date_local": "2026-11-30T22:00:00Z",
               "elapsed_time": 600, "moving_time": 0, "average_heartrate": 0.0}
    series = {"time": {"data": list(range(600))}, "heartrate": {"data": [140] * 600}}
    fila = limpiar.fila_actividad(partido, limpiar.tabla_muestras(partido, series))
    assert fila["gps_completo"] is False and fila["fc_media"] == 140
    assert limpiar.gps_completo({**partido, "moving_time": 500}) is True
    assert limpiar.gps_completo({**partido, "sport_type": "Run"}) is None
