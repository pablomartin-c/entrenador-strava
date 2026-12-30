import pytest

from musculos import MUSCULOS, reparto


@pytest.mark.parametrize("ejercicio, principal", [
    ("Press banca", "Pecho"), ("Press hombro", "Hombro"), ("Extensión de tríceps sobre la cabeza", "Tríceps"), ("Elevaciones laterales", "Hombro"),
    ("Sentadilla búlgara", "Cuádriceps"), ("Curl femoral", "Isquios"), ("Curl de bíceps", "Bíceps"), ("Dominadas", "Dorsal"), ("Fondos", "Pecho"),
    ("Aperturas", "Pecho"), ("Peso muerto rumano", "Isquios"), ("Elevaciones de piernas", "Abdomen"), ("Remo con mancuerna", "Dorsal"),
])
def test_musculo_principal(ejercicio, principal):
    r = reparto(ejercicio)
    assert r[principal] == 1 and set(r) <= set(MUSCULOS)


def test_ejercicio_desconocido():
    assert reparto("Baile") == {}
