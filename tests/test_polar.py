"""Polar con una API falsa y con archivos inventados."""

import json
import threading
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest

import polar
import salud

HOY = date.today().isoformat()
RESPUESTAS = {
    "/users/sleep": {"nights": [{"date": HOY, "light_sleep": 14400, "deep_sleep": 5400, "rem_sleep": 6000, "sleep_score": 80}]},
    "/users/nightly-recharge": {"recharges": [{"date": HOY, "nightly_recharge_status": 5, "ans_charge": 2.1, "heart_rate_avg": 48,
                                               "heart_rate_variability_avg": 62, "breathing_rate_avg": 14.1}]},
    "/users/activities": [{"start_time": f"{HOY}T00:00:00", "steps": 8823, "calories": 2500, "active_calories": 900, "active_duration": "PT3H11M"}],
    "/users/cardio-load/period/months/6": [
        {"date": "2026-01-01", "cardio_load_status": "LOAD_STATUS_NOT_AVAILABLE", "cardio_load": -1.0, "strain": 0.3, "tolerance": 0.4},
        {"date": HOY, "cardio_load_status": "PRODUCTIVE", "cardio_load": 80.0, "strain": 55.5, "tolerance": 50.0, "cardio_load_ratio": 1.11}],
    "/exercises": [{"id": "abc", "start_time": "2026-12-23T17:45:40", "duration": "PT1H2M52S",
                    "training_load_pro": {"perceived-load": 377.2, "cardio-load": 30.0, "user-rpe": "UNKNOWN"}}],
    f"/users/continuous-heart-rate/{HOY}": {"date": HOY, "heart_rate_samples": [{"heart_rate": 50, "sample_time": "00:02:08"}, {"heart_rate": 90, "sample_time": "12:00:00"}]},
}


@pytest.fixture
def servidor(monkeypatch, tmp_path):
    peticiones = []

    class Api(BaseHTTPRequestHandler):
        def responder(self, codigo, datos=None):
            self.send_response(codigo)
            self.end_headers()
            self.wfile.write(json.dumps(datos).encode())

        def do_POST(self):
            cuerpo = self.rfile.read(int(self.headers["Content-Length"])).decode()
            peticiones.append((self.path, self.headers["Authorization"], cuerpo))
            self.responder(200, {"access_token": "tok"}) if self.path == "/token" else self.responder(409)

        def do_GET(self):
            assert self.headers["Authorization"] == "Bearer tok"
            datos = RESPUESTAS.get(urlparse(self.path).path)
            self.responder(200 if datos else 404, datos)

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), Api)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_port}"
    monkeypatch.setattr(polar, "URL_API", base)
    monkeypatch.setattr(polar, "URL_TOKEN", f"{base}/token")
    monkeypatch.setattr(polar, "ARCHIVO_TOKENS", tmp_path / "t.json")
    monkeypatch.setattr(polar, "ARCHIVO_ENV", tmp_path / ".env")
    monkeypatch.setattr(polar, "PUERTO", 5057)
    monkeypatch.setattr(polar, "RAW", tmp_path)
    monkeypatch.setattr(salud, "RAW", tmp_path)

    def navegador(url):
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        threading.Thread(target=lambda: urllib.request.urlopen(f"{q['redirect_uri']}?code=z&state={q['state']}").read()).start()

    monkeypatch.setattr(polar.webbrowser, "open", navegador)
    yield peticiones
    s.shutdown()


def test_autoriza_registra_descarga_y_hace_las_tablas(servidor, monkeypatch, capsys):
    monkeypatch.setenv("POLAR_CLIENT_ID", "id")
    monkeypatch.setenv("POLAR_CLIENT_SECRET", "secreto")
    polar.main()
    polar.main()  # la segunda vez usa el token guardado
    assert [p[0] for p in servidor] == ["/token", "/users"]
    assert servidor[0][1].startswith("Basic ") and "secreto" not in capsys.readouterr().out
    tabla = salud.tabla_salud(salud.muestras_pulso())
    dia = tabla.iloc[-1]
    assert (dia["sueno_s"], dia["recuperacion"], dia["pulso_noche"], dia["pulso_minimo"], dia["pulso_medio"]) == (25800, 5, 48, 50, 70)
    assert (dia["pasos"], dia["activo_s"], dia["esfuerzo_7d"], dia["tolerancia_28d"], dia["estado_carga"]) == (8823, 11460, 55.5, 50, "Productiva")
    assert tabla.iloc[0][["carga_cardio", "esfuerzo_7d", "tolerancia_28d", "estado_carga"]].isna().all()


def test_el_esfuerzo_de_polar_va_a_su_entreno_de_strava(servidor, monkeypatch):
    monkeypatch.setenv("POLAR_CLIENT_ID", "id")
    monkeypatch.setenv("POLAR_CLIENT_SECRET", "secreto")
    polar.main()
    act = pd.DataFrame({"actividad_id": ["1", "2"], "inicio_local": pd.to_datetime(["2026-12-22 17:34:06", "2026-12-23 17:45:31"])})
    r = salud.emparejar(act, salud.tabla_entrenos())
    assert pd.isna(r.loc["1", "esfuerzo"]) and r.loc["2", "esfuerzo"] == 6


def test_sin_claves_no_hace_nada(servidor, monkeypatch, capsys):
    monkeypatch.delenv("POLAR_CLIENT_ID", raising=False)
    monkeypatch.delenv("POLAR_CLIENT_SECRET", raising=False)
    polar.main()
    assert "no está conectado" in capsys.readouterr().out and not servidor


def test_sin_datos_las_tablas_salen_vacias_y_con_sus_tipos(monkeypatch, tmp_path):
    monkeypatch.setattr(salud, "RAW", tmp_path)
    pulso = salud.pulso_por_tramos(salud.muestras_pulso())
    df = salud.tabla_salud(pulso)
    assert df.empty and df["fecha"].dtype.kind == "M" and pulso["momento"].dtype.kind == "M"


def test_un_entreno_no_infla_la_media_del_dia():
    # 10 minutos a 150 con una muestra por segundo y 50 minutos a 60 con una cada 5 minutos
    momentos = list(pd.date_range("2026-12-24 10:00", periods=600, freq="s")) + list(pd.date_range("2026-12-24 10:10", periods=10, freq="5min"))
    muestras = pd.DataFrame({"fecha": pd.Timestamp("2026-12-24"), "momento": momentos, "fc": [150.0] * 600 + [60.0] * 10})
    tramos = salud.pulso_por_tramos(muestras)
    assert len(tramos) == 12 and tramos["fc"].mean() == 75


def test_recuperarse_de_una_sobrecarga_no_es_sobrecarga():
    assert salud.ESTADOS["RECOVERY_AFTER_OVERREACHING"] == "Recuperación" and salud.ESTADOS["PRODUCTIVE_DROPPED_FROM_OVERREACHING"] == "Productiva"


def test_el_pulso_del_entreno_se_completa_con_strava():
    hora = pd.Timestamp("2026-12-24 10:00")
    polar_ = pd.DataFrame({"fecha": hora.normalize(), "momento": [hora, hora + pd.Timedelta(minutes=30)], "fc": [60.0, 80.0]})
    series = pd.DataFrame({"actividad_id": "1", "segundo": [0, 600, 900], "fc": [100.0, 150.0, 160.0]})
    todo = salud.con_entrenos(polar_, series, pd.Series({"1": hora}))
    assert todo["fc"].tolist() == [60, 150, 160, 80]
    otro_dia = salud.con_entrenos(polar_, series, pd.Series({"1": hora + pd.Timedelta(days=3)}))
    assert len(otro_dia) == 2
