"""Pruebas con datos inventados: no hace falta tener la descarga hecha."""

import pandas as pd
import pytest

import limpiar

CARRERA = {"id": 1, "sport_type": "Run", "start_date_local": "2026-01-05T10:00:00Z"}


def series(n: int, **columnas) -> dict:
    datos = {"time": list(range(n)), **{k: [v] * n for k, v in columnas.items()}}
    return {k: {"data": v} for k, v in datos.items()}


def test_polilinea_de_la_documentacion_de_google():
    puntos = limpiar.decodificar_polilinea("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert puntos == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]


def test_trazado_cabe_en_el_cuadro_y_acepta_vacio():
    svg = limpiar.trazado_svg("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    numeros = [float(n) for par in svg[1:].split("L") for n in par.split()]
    assert min(numeros) >= 5 and max(numeros) <= 95
    assert limpiar.trazado_svg("") is None


def test_zonas_con_fc_max_190():
    zonas = limpiar.asignar_zona(pd.Series([90, 123, 124, 153, 154, 170, 185, None]))
    assert zonas[:7].tolist() == [1, 1, 2, 2, 3, 4, 5] and zonas.isna()[7]


def test_la_distancia_llana_sube_en_cuesta_y_no_cambia_en_llano():
    metros = {"time": {"data": [0, 1, 2]}, "distance": {"data": [0, 5, 10]}}
    llano = limpiar.tabla_muestras(CARRERA, {**metros, "grade_smooth": {"data": [0, 0, 0]}})
    cuesta = limpiar.tabla_muestras(CARRERA, {**metros, "grade_smooth": {"data": [8, 8, 8]}})
    assert limpiar.distancia_llana(llano) == pytest.approx(10)
    assert limpiar.distancia_llana(cuesta) > 14


@pytest.fixture
def manual(tmp_path, monkeypatch):
    monkeypatch.setattr(limpiar, "MANUAL", tmp_path)
    return tmp_path / "sensaciones.csv"


def test_sensaciones_se_completa_sin_tocar_lo_escrito(manual):
    hoy = pd.Timestamp("2026-12-23")
    manual.write_text("fecha;actividad;esfuerzo;pulso_dudoso;actividad_id\n22/12/2026;Fútbol;7;sí;2\n", encoding="cp1252")
    actividades = pd.DataFrame({"actividad_id": ["1", "2", "3"], "esfuerzo_percibido": [None, None, None],
                                "fecha": pd.to_datetime(["2026-12-23", "2026-12-22", "2026-01-01"])})
    dim = pd.DataFrame({"actividad_id": ["1", "2", "3"], "nombre": ["Rodaje ñ", "Fútbol", "Vieja"]})
    for _ in range(2):
        limpiar.completar_sensaciones(actividades, dim, hoy)
        df = limpiar.leer_sensaciones()
        assert df.index.tolist() == ["1", "2"]
        assert df.loc["2", "esfuerzo"] == 7 and df.loc["2", "pulso_dudoso"] is True
        assert pd.isna(df.loc["1", "esfuerzo"]) and pd.isna(df.loc["1", "pulso_dudoso"])


def test_esfuerzo_fuera_de_rango_avisa(manual):
    manual.write_text("fecha;actividad;esfuerzo;pulso_dudoso;actividad_id\n2026-12-22;Run;11;;2\n", encoding="utf-8-sig")
    with pytest.raises(SystemExit, match="de 1 a 10"):
        limpiar.leer_sensaciones()


def test_carga_de_edwards():
    # 10 minutos en zona 3 son 30 puntos.
    m = limpiar.tabla_muestras(CARRERA, series(601, heartrate=134))
    assert limpiar.calcular_carga(m) == pytest.approx(30)


def test_minuto_en_tramos_de_15_segundos():
    m = limpiar.tabla_muestras(CARRERA, series(61, heartrate=130))
    assert m.loc[[0, 14, 15, 60], "minuto"].tolist() == [0, 0, 0.25, 1]


def test_una_pausa_no_suma_carga():
    s = series(601, heartrate=134)
    s["time"]["data"] = [t if t <= 300 else t + 3600 for t in range(601)]
    assert limpiar.calcular_carga(limpiar.tabla_muestras(CARRERA, s)) == pytest.approx(30, abs=0.1)


def test_cadencia_se_dobla_solo_a_pie():
    futbol = {**CARRERA, "sport_type": "Soccer"}
    assert limpiar.tabla_muestras(CARRERA, series(5, cadence=80))["cadencia"].eq(160).all()
    assert limpiar.tabla_muestras(futbol, series(5, cadence=80))["cadencia"].eq(80).all()


@pytest.mark.parametrize(("fc", "dudosa"), [(113, True), (165, False)])
def test_pulso_dudoso_corriendo_rapido(fc, dudosa):
    m = limpiar.tabla_muestras(CARRERA, series(600, heartrate=fc, velocity_smooth=4.34, grade_smooth=0))
    assert limpiar.fc_dudosa(m) is dudosa


def test_etiquetas_de_semana_y_periodo():
    cal = limpiar.tabla_calendario(pd.Timestamp("2025-06-01"), hoy=pd.Timestamp("2027-01-01")).set_index("fecha")
    assert cal.loc["2027-01-03", "semana"] == cal.loc["2026-12-28", "semana"] == "Esta semana"
    assert cal.loc["2026-12-27", ["semana", "semana_orden"]].tolist() == ["Semana pasada", 1]
    assert cal.loc["2026-12-20", "semana"] == "14 dic 2026"
    assert cal.loc["2027-01-04", ["semana", "semana_orden"]].tolist() == ["Próximas semanas", -1]
    assert cal.loc[["2027-01-01", "2026-12-31", "2028-01-01"], "periodo"].tolist() == ["Este año", "2026", "Próximo año"]
    # Power BI exige que cada etiqueta tenga un único número de orden.
    for etiqueta in ("semana", "periodo"):
        assert cal.groupby(etiqueta)[f"{etiqueta}_orden"].nunique().eq(1).all()


def test_semana_empieza_en_lunes():
    cal = limpiar.tabla_calendario(pd.Timestamp("2026-06-01")).set_index("fecha")
    assert cal.loc["2026-12-23", "inicio_semana"] == pd.Timestamp("2026-12-21")
    assert cal.loc["2026-12-23", "semana_iso"] == 52


def escribir(carpeta, nombre: str, filas: list[str]) -> None:
    cabecera = ";".join(limpiar.COLUMNAS_MANUALES[nombre])
    (carpeta / f"{nombre}.csv").write_text("\n".join([cabecera, *filas]), encoding="utf-8-sig")


def sesiones(*dias_y_deportes) -> pd.DataFrame:
    return pd.DataFrame(
        [{"actividad_id": str(i), "fecha": pd.Timestamp(d), "deporte": s, "duracion_s": 3600}
         for i, (d, s) in enumerate(dias_y_deportes)]
    )


def test_plan_por_semanas(tmp_path, monkeypatch):
    monkeypatch.setattr(limpiar, "MANUAL", tmp_path)
    # Desde la semana del 7 de diciembre; la del 21, de vacaciones, sin fuerza.
    escribir(tmp_path, "plan_semanal", ["09/12/2026;Fuerza;2;3", "2026-12-21;Fuerza;0;3"])
    hechas = sesiones(("2026-12-07", "WeightTraining"), ("2026-12-14", "WeightTraining"),
                      ("2026-12-15", "WeightTraining"), ("2026-12-20", "WeightTraining"), ("2026-12-16", "Run"))
    plan = limpiar.tabla_plan(hechas, hoy=pd.Timestamp("2026-12-23"))
    assert plan["fecha"].dt.day.tolist() == [7, 14, 21]
    assert plan["sesiones_min"].tolist() == [2, 2, 0]
    assert plan["sesiones_hechas"].tolist() == [1, 3, 0]
    assert plan["sesiones_que_cuentan"].tolist() == [1, 2, 0]
    assert plan["semana_cerrada"].tolist() == [True, True, False]


@pytest.mark.parametrize(
    ("nombre", "extra", "esperado"),
    [("Carrera de tarde", {}, "Rodaje"), ("Series 5x1000", {}, "Series"), ("Fartlek 20’", {}, "Series"),
     ("Mañana", {"workout_type": 1}, "Competición"), ("Monte", {"sport_type": "TrailRun"}, "Trail"),
     ("Popular", {"start_date_local": "2026-11-15T10:00:00Z", "distance": 5089}, "Competición"),
     ("Pesas", {"sport_type": "WeightTraining"}, None)],
)
def test_tipo_de_sesion(nombre, extra, esperado):
    marcas = pd.DataFrame({"fecha": [pd.Timestamp("2026-11-15")], "distancia_m": [5000.0]})
    assert limpiar.tipo_sesion({**CARRERA, "name": nombre, **extra}, marcas) == esperado


def test_archivos_manuales_vacios_se_crean(tmp_path, monkeypatch):
    monkeypatch.setattr(limpiar, "MANUAL", tmp_path)
    actividades = sesiones(("2026-12-21", "WeightTraining"))
    assert limpiar.tabla_plan(actividades).empty and limpiar.tabla_marcas().empty
    assert limpiar.tabla_series_fuerza(actividades).empty
    assert (tmp_path / "plan_semanal.csv").exists()


def test_serie_se_une_a_la_sesion_del_dia_y_marca_en_segundos(tmp_path, monkeypatch):
    monkeypatch.setattr(limpiar, "MANUAL", tmp_path)
    escribir(tmp_path, "series_fuerza", ["2026-12-21;Press banca;1;10;56,5"])
    escribir(tmp_path, "marcas_oficiales", ["2026-11-15;Carrera de ejemplo;5000;0:21:40"])
    actividades = sesiones(("2026-12-21", "WeightTraining"))
    serie = limpiar.tabla_series_fuerza(actividades).iloc[0]
    assert (serie["actividad_id"], serie["peso_kg"]) == ("0", 56.5)
    assert limpiar.tabla_marcas()["tiempo_s"][0] == 1300


def test_futbol_usa_el_tiempo_total():
    a = {"sport_type": "Soccer", "moving_time": 436, "elapsed_time": 3672}
    assert limpiar.fila_actividad(a, pd.DataFrame())["duracion_s"] == 3672
