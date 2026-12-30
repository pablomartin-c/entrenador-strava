"""Rutas y parámetros del proyecto. Es el único archivo que hay que tocar para ajustarlo."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
MANUAL = RAIZ / "data" / "manual"  # lo que rellenas tú: plan, series de fuerza y marcas
ARCHIVO_ENV = RAIZ / ".env"
ARCHIVO_TOKENS = RAIZ / ".strava_tokens.json"

FC_MAX = 190  # ppm
PESO_KG = None  # si lo pones, los consejos de comida salen en gramos al día

# Límite inferior de cada zona, como fracción de la FC máxima. Son los porcentajes de Strava:
# con la misma FC máxima en tu perfil, las zonas coinciden.
ZONAS_FC = {1: 0, 2: 0.65, 3: 0.81, 4: 0.89, 5: 0.97}

# Otras zonas, solo para calcular la carga por pulso (método de Edwards).
# Por debajo de la primera no se suma carga.
ZONAS_CARGA = {1: 0.50, 2: 0.60, 3: 0.70, 4: 0.80, 5: 0.90}

# La carga pasa a ser esfuerzo x minutos cuando has apuntado el esfuerzo de esta parte
# de los entrenos de los últimos 28 días. Las dos escalas no se pueden mezclar.
ESFUERZO_MINIMO = 0.8

# Grupo de cada deporte de Strava. Lo que no esté aquí cae en "Otros".
GRUPOS = {
    "Run": "Running",
    "TrailRun": "Running",
    "VirtualRun": "Running",
    "WeightTraining": "Fuerza",
    "Soccer": "Fútbol",
}

# Deporte con el que se une cada tipo del plan semanal a la dimensión de tipos.
DEPORTE_DEL_PLAN = {"Running": "Run", "Fuerza": "WeightTraining", "Fútbol": "Soccer"}

# Carreras que no son rodajes: se detectan por el nombre o por el tipo marcado en Strava.
PATRON_SERIES = r"\d+\s*x\s*\d+|series|fartlek|tempo|umbral|cuestas|interval"

# En fútbol el "tiempo en movimiento" depende del GPS y falla bajo techo: se usa el total.
GRUPOS_TIEMPO_TOTAL = {"Fútbol"}

# Un partido tiene el GPS completo si se detectó movimiento al menos en esta parte del tiempo.
GPS_MINIMO = 0.5

# Strava guarda la cadencia de una sola pierna en estos deportes: hay que doblarla.
DEPORTES_A_PIE = {"Run", "TrailRun", "VirtualRun", "Walk", "Hike", "Snowshoe"}

# Una pausa del reloj deja un hueco entre muestras: no se cuenta como tiempo de esfuerzo.
HUECO_MAXIMO_S = 10

# Pulso dudoso: correr rápido en llano con el pulso demasiado bajo.
FC_DUDOSA = {
    "ritmo_min_ms": 4.0,  # 4:10 /km
    "fraccion_fc_max": 0.70,
    "pendiente_max": 3.0,  # %
    "ignorar_inicio_s": 180,  # el pulso tarda en subir
    "ventana_s": 30,
    "segundos_minimos": 30,
}
