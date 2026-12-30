"""Las tarjetas tienen que ser SVG válidos aunque falten datos."""

import base64
import xml.etree.ElementTree as ET

import pandas as pd

import svg
import tarjetas


def leer(imagen: str) -> str:
    cabecera, datos = imagen.split(",", 1)
    assert cabecera == "data:image/svg+xml;base64"
    texto = base64.b64decode(datos).decode("utf-8")
    ET.fromstring(texto)
    return texto


def test_los_textos_con_simbolos_no_rompen_el_svg():
    texto = leer(svg.imagen(svg.tarjeta(200, 100, svg.t(10, 20, 'Series <5 x 1 km> & "cuestas"', 12, svg.BLANCO))))
    assert "&lt;5 x 1 km&gt; &amp;" in texto


def test_sin_analisis_se_dice_y_no_falla():
    assert leer(svg.imagen(tarjetas.opinion(None)))


def test_el_recorrido_llena_el_hueco_sin_salirse():
    assert 'd="M10.0 37.8L210.0 82.2"' in svg.recorrido("M5 40L95 60", 10, 10, 200, 100)


HOY = pd.Timestamp("2026-12-24")
SIN_METAS = pd.DataFrame({"fecha": pd.Series(dtype="datetime64[ms]"), "carrera": [], "distancia_m": [], "tiempo_s": []})
CARRERA = pd.DataFrame({"fecha": [pd.Timestamp("2026-12-22")], "grupo": ["Running"], "distancia_m": [8000.0]})


def test_la_temporada_ensena_las_carreras_que_vienen():
    metas = pd.DataFrame({"fecha": [pd.Timestamp("2027-04-04")], "carrera": ["Media de abril"], "distancia_m": [21097.0], "tiempo_s": [5400.0]})
    assert "Media de abril" in tarjetas.temporada(CARRERA, metas, SIN_METAS, HOY)
    assert "objetivos.csv" in tarjetas.temporada(CARRERA, SIN_METAS, SIN_METAS, HOY)


def test_nada_queda_oculto_si_la_animacion_se_para_al_empezar():
    assert svg.barra(0, 0, 10, 20).count("<rect") == 2 and svg.linea([1, 2], 0, 0, 10, 10, punto=False).count("<path") == 2
    assert svg.cifra(0, 0, "406", "", 30).count("<text") == 1
    assert "opacity:0" not in "".join(svg.ANIMACIONES.values()).replace("opacity:0.", "")
    assert 'class="' not in tarjetas.temporada(CARRERA, SIN_METAS, SIN_METAS, HOY)


def test_sin_polar_se_dice_como_conectarlo():
    salud = pd.DataFrame(columns=["fecha", "recuperacion", "sueno_s", "sueno_puntos", "pulso_noche", "pasos", "esfuerzo_7d", "tolerancia_28d"])
    assert "Conecta Polar" in tarjetas.tolerancia(salud, HOY) and "Conecta Polar" in tarjetas.actividad_dia(salud, HOY)
    assert "Conecta Polar" in tarjetas.recuperacion(salud, HOY)
    assert "Conecta Polar" in tarjetas.pulso_dia(salud, pd.DataFrame(columns=["fecha", "momento", "fc"]), HOY)


def test_el_calendario_distingue_lo_hecho_lo_previsto_y_lo_demas():
    act = CARRERA.assign(inicio_local=CARRERA["fecha"])
    plan = pd.DataFrame({"dia": ["vie 25", "sáb 26"], "sesion": ["Descanso", "Fuerza, tirón"], "intensidad": ["Descanso", "Media"]})
    c = tarjetas.calendario(act, plan, HOY)
    assert len(c) == 42 and list(c.loc["2026-12-22"]) == ["22\nCarrera", svg.NARANJA, "#FFFFFF"]
    assert c.loc["2026-12-26", "casilla"] == "26\nFuerza" and c.loc["2026-12-26", "casilla_fondo"] != svg.NARANJA
    assert c.loc["2026-12-25", "casilla"] == "25"
