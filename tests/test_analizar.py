"""Pruebas del análisis con Claude, con datos inventados y sin llamar a Claude."""

import json
import subprocess

import pandas as pd
import pytest

import analisis
import analizar

HOY = pd.Timestamp("2026-12-23")
ACT = pd.DataFrame({"actividad_id": ["1", "2"], "fecha": [HOY, HOY - pd.Timedelta(days=9)], "deporte": "WeightTraining"})
CTX = {
    "fuerza_sin_series": ["1"],
    "fechas_a_planificar": ["2026-12-24"],
    "por_analizar": [{"id": "1", "nombre": "Pesas", "pulso_medio": 95, "ritmo": "5:08", "huella": "h"}],
}


@pytest.fixture(autouse=True)
def archivo(tmp_path, monkeypatch):
    monkeypatch.setattr(analisis, "ARCHIVO", tmp_path / "claude" / "analisis.json")


def respuesta(**cambios) -> dict:
    entreno = {"actividad_id": "1", "veredicto": "Bien", "analisis": "A 5:08 y 95 ppm.", "mejora": "m", "siguiente": "s"}
    return {
        "strava_7_dias": ["1"],
        "series": [{"actividad_id": "1", "series": [{"ejercicio": "Bench Press", "repeticiones": 10, "peso_kg": 56}]}],
        "entrenos": [entreno | cambios],
        "semana": {"resumen": "r", "consejo": "c"},
        "dias": [{"fecha": "2026-12-24", "sesion": "Descanso", "detalle": "", "intensidad": "Descanso"}],
    }


def test_guarda_lo_valido_y_lo_convierte_en_tablas():
    guardado = analisis.leer()
    assert analizar.incorporar(guardado, respuesta(), CTX, ACT, HOY) == []
    analisis.guardar(guardado)
    tablas = analisis.tablas(ACT, HOY)
    assert tablas["fct_analisis"]["veredicto"].tolist() == ["Bien"]
    assert tablas["fct_sesion_propuesta"]["dia"].tolist() == ["jue 24"]
    assert "coinciden" in tablas["fct_resumen_claude"]["comprobado"][0]
    assert analisis.tabla_series(ACT)[["ejercicio", "peso_kg"]].values.tolist() == [["Press banca", 56.0]]


def test_descarta_un_analisis_con_cifras_que_no_estan_en_los_datos():
    guardado = analisis.leer()
    avisos = analizar.incorporar(guardado, respuesta(analisis="Fuiste a 4:10 con 171 ppm."), CTX, ACT, HOY)
    assert not guardado["entrenos"]
    assert "171, 4:10" in avisos[0]


def test_una_diferencia_de_pulso_no_es_una_cifra_inventada():
    assert not analisis.cifras_inventadas("10 ppm menos, a 5:08", CTX)
    assert analisis.cifras_inventadas("a 15:08", CTX) == {"15:08"}


def test_avisa_si_strava_tiene_otra_actividad():
    assert "faltan 1 y sobran 0" in analizar.comprobar_strava(["1", "9"], ACT, HOY)
    assert "Sin comprobar" in analizar.comprobar_strava(None, ACT, HOY)


def test_sin_analisis_las_tablas_salen_vacias_con_sus_columnas():
    assert {n: len(t) for n, t in analisis.tablas(ACT, HOY).items()} == {
        "fct_analisis": 0, "fct_resumen_claude": 0, "fct_sesion_propuesta": 0,
    }


def test_los_dias_pasados_del_plan_no_se_ensenan():
    guardado = analisis.leer()
    analizar.incorporar(guardado, respuesta(), CTX, ACT, HOY)
    analisis.guardar(guardado)
    assert analisis.tablas(ACT, HOY + pd.Timedelta(days=2))["fct_sesion_propuesta"].empty


def test_llama_a_claude_sin_clave_de_api_y_solo_con_lectura(monkeypatch):
    llamada = {}

    def falso(orden, **opciones):
        llamada.update(opciones, orden=orden)
        return subprocess.CompletedProcess(orden, 0, json.dumps({"structured_output": {"ok": 1}}), "")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(subprocess, "run", falso)
    assert analizar.preguntar("claude", "hola") == {"ok": 1}
    assert "ANTHROPIC_API_KEY" not in llamada["env"]
    assert llamada["orden"][llamada["orden"].index("--tools") + 1] == "Skill,ToolSearch"


def test_un_fallo_de_claude_da_un_mensaje_claro(monkeypatch):
    salida = subprocess.CompletedProcess([], 1, json.dumps({"is_error": True, "result": "Please run /login"}), "")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: salida)
    with pytest.raises(RuntimeError, match="login"):
        analizar.preguntar("claude", "hola")
