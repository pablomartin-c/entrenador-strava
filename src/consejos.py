"""Consejos de la semana: reglas sencillas sobre tu carga, tu plan y tus últimos entrenos.

Son orientativos. No diagnostican, no predicen lesiones y no sustituyen a un profesional.
Las fuentes de cada regla están en docs/consejos.md.
"""

import pandas as pd

from config import ESFUERZO_MINIMO, FC_MAX, GRUPOS, PESO_KG, ZONAS_FC

SESION = {"Running": "carrera", "Fuerza": "sesión de fuerza", "Fútbol": "partido de fútbol"}
CON_ARTICULO = {"Running": "correr", "Fuerza": "la fuerza", "Fútbol": "el fútbol"}

ESTIRAMIENTOS = {
    "Fútbol": "Aductores, isquios, cuádriceps y gemelos",
    "Running": "Gemelos, sóleo, isquios y flexores de cadera",
    "Fuerza": "Pecho, dorsales, cadera y tobillos",
}


def numero(x: float, decimales: int = 0) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def plural(n: int, nombre: str) -> str:
    if n == 1:
        return f"1 {nombre}"
    primera, *resto = nombre.split(" ")
    primera = primera.replace("sesión", "sesione")
    return " ".join([f"{n} {primera}s", *resto])


def unir(partes: list[str]) -> str:
    return " y ".join([", ".join(partes[:-1]), partes[-1]]) if len(partes) > 1 else partes[0]


def por_peso(minimo: float, maximo: float) -> str:
    """Gramos al día si has puesto tu peso en config.py; si no, gramos por kilo."""
    if PESO_KG:
        return f"{minimo * PESO_KG:.0f}-{maximo * PESO_KG:.0f} g"
    return f"{minimo:g}-{maximo:g} g por kg de peso".replace(".", ",")


def resumen(
    actividades: pd.DataFrame, muestras: pd.DataFrame, plan: pd.DataFrame, hoy: pd.Timestamp,
    dudosas: frozenset = frozenset(), origen: str = "pulso",
) -> dict:
    """Los números en los que se basan los consejos."""
    df = actividades[actividades["fecha"] <= hoy].assign(grupo=lambda d: d["deporte"].map(GRUPOS))
    df["carga"] = df[f"carga_{origen}"]
    dias = (hoy - df["fecha"]).dt.days
    mes = df[dias < 28]
    carreras = df[(df["grupo"] == "Running") & (dias < 30)]

    zonas = pd.Series(dtype=float)
    if not muestras.empty and "zona_fc" in muestras:
        corriendo = muestras[
            (muestras["deporte"].map(GRUPOS) == "Running")
            & muestras["fecha"].between(hoy - pd.Timedelta(days=27), hoy)
        ]
        zonas = corriendo.groupby("zona_fc")["duracion_s"].sum()

    lunes = hoy - pd.Timedelta(days=hoy.day_of_week)
    vigente = plan[plan["fecha"] == lunes]
    minimos = {GRUPOS[d]: n for d, n in zip(vigente["deporte"], vigente["sesiones_min"])}
    semanas = [lunes - pd.Timedelta(weeks=n) for n in range(5)]
    hechas = {
        g: [int(((df["grupo"] == g) & df["fecha"].between(s, s + pd.Timedelta(days=6))).sum()) for s in semanas]
        for g in minimos
    }
    ultimas = df.assign(dias=dias).sort_values("dias", kind="stable")
    # La comida mira los dos últimos días completos, y también hoy si ya has entrenado.
    desde = 0 if (dias == 0).any() else 1
    ultimo_dia = ultimas[ultimas["dias"] == ultimas["dias"].min()]
    return {
        "hoy": hoy,
        "carga_7": df.loc[dias < 7, "carga"].sum(),
        "carga_media": mes["carga"].sum() / 4,
        "sin_carga": int(mes["carga"].isna().sum()),
        "origen": origen,
        "entrenos_mes": len(mes),
        "sin_esfuerzo": int(mes["esfuerzo_percibido"].isna().sum()),
        "dudosas": int(mes["actividad_id"].isin(dudosas).sum()),
        "dias_entrenados": int(df.loc[dias < 7, "fecha"].nunique()),
        "minutos_dia": df.loc[dias.between(desde, desde + 1), "duracion_s"].sum() / 60 / 2,
        "no_suave": zonas[zonas.index >= 3].sum() / zonas.sum() if zonas.sum() else None,
        "km_larga": carreras["distancia_m"].max() / 1000 if len(carreras) else 0,
        "minimos": minimos,
        "faltan": {g: max(n - hechas[g][0], 0) for g, n in minimos.items()},
        "cumplidas": {g: sum(h >= minimos[g] for h in hechas[g][1:]) for g in minimos},
        # Si hoy ya has entrenado, los días que quedan empiezan mañana.
        "dias_quedan": 7 - hoy.day_of_week - int((dias == 0).any()),
        # Si doblaste, los estiramientos van con lo que más carga la pierna.
        "ultimo": next((g for g in ESTIRAMIENTOS if (ultimo_dia["grupo"] == g).any()), None),
    }


def tabla_consejos(
    actividades: pd.DataFrame, muestras: pd.DataFrame, plan: pd.DataFrame, dim: pd.DataFrame,
    origen: str = "pulso", hoy: pd.Timestamp | None = None,
) -> pd.DataFrame:
    dudosas = frozenset(dim.loc[dim["fc_dudosa"], "actividad_id"])
    r = resumen(actividades, muestras, plan, hoy or pd.Timestamp.today().normalize(), dudosas, origen)
    entrenar = [carga(r), esta_semana(r), intensidad(r), tirada_larga(r), constancia(r)]
    cuidarte = [descansar(r), comer(r), estirar(r), datos(r)]
    filas = [
        {"grupo": grupo, "area": area, "consejo": consejo, "motivo": motivo}
        for grupo, lista in (("Entrenar", entrenar), ("Cuidarte", cuidarte))
        for area, consejo, motivo in lista
    ]
    df = pd.DataFrame(filas)
    df.insert(0, "orden", range(1, len(df) + 1))
    df.insert(1, "fecha", r["hoy"])
    df["origen_carga"] = origen
    return df


# --- Entrenar --------------------------------------------------------------------


def carga(r: dict) -> tuple[str, str, str]:
    if not r["carga_media"]:
        return "Carga", "Empieza suave y con pocas sesiones.", "No hay datos de carga en los últimos 28 días."
    cambio = r["carga_7"] / r["carga_media"] - 1
    if cambio > 0.3:
        texto = "Baja un poco: quita una sesión dura o acorta las próximas dos."
    elif cambio < -0.3:
        texto = "Tienes margen para sumar una sesión, mejor suave que intensa."
    else:
        texto = "Vas en tu línea: mantén el volumen de esta semana."
    motivo = f"7 días: {r['carga_7']:.0f}. Tu media semanal: {r['carga_media']:.0f} ({cambio:+.0%})."
    motivo += f" Medida por {r['origen']}."
    if r["sin_carga"]:
        motivo += f" Sin contar: {r['sin_carga']}."
    return "Carga", texto, motivo


def esta_semana(r: dict) -> tuple[str, str, str]:
    if not r["minimos"]:
        return "Esta semana", "Escribe tu plan en plan_semanal.csv.", "Sin plan no se puede saber qué te falta."
    faltan = [plural(n, SESION[g]) for g, n in r["faltan"].items() if n]
    quedan = f"Quedan {r['dias_quedan']} días." if r["dias_quedan"] != 1 else "Queda 1 día."
    if not faltan:
        return "Esta semana", "Plan cumplido. Lo que añadas, que sea suave.", f"Ya tienes el mínimo de todo. {quedan}"
    texto = f"Te falta: {unir(faltan)}."
    if sum(r["faltan"].values()) > r["dias_quedan"]:
        texto += " No cabe sin doblar: prioriza lo que más falla."
    elif r["faltan"].get("Fuerza") and r["faltan"].get("Running"):
        texto += " Deja un día entre la fuerza de pierna y la carrera más dura."
    return "Esta semana", texto, f"Es lo que queda para el mínimo de tu plan. {quedan}"


def intensidad(r: dict) -> tuple[str, str, str]:
    techo = f"{ZONAS_FC[3] * FC_MAX:.0f} ppm"
    if r["no_suave"] is None:
        return "Intensidad", f"Haz tus rodajes por debajo de {techo}.", "No hay pulso de carrera en 28 días."
    if r["no_suave"] > 0.3:
        texto = f"Haz el próximo rodaje por debajo de {techo}, a un ritmo que te deje hablar."
    elif r["no_suave"] < 0.1:
        texto = "Puedes meter una sesión de calidad: 5 x 3 min fuertes con 2 min suaves."
    else:
        texto = "Buen reparto: una sesión dura por semana y el resto suave."
    return "Intensidad", texto, f"{r['no_suave']:.0%} del tiempo corriendo por encima de Z2 en 28 días. De referencia, cerca del 20%."


def tirada_larga(r: dict) -> tuple[str, str, str]:
    if not r["km_larga"]:
        return "Tirada larga", "Vuelve con 4 o 5 km suaves.", "No hay carreras en los últimos 30 días."
    tope = numero(r["km_larga"] * 1.1, 1)
    return (
        "Tirada larga",
        f"No pases de {tope} km en tu próxima carrera larga.",
        f"La más larga en 30 días: {numero(r['km_larga'], 1)} km. Subir más de un 10% de golpe se asocia a más lesiones.",
    )


def constancia(r: dict) -> tuple[str, str, str]:
    if not r["cumplidas"]:
        return "Constancia", "Marca un mínimo semanal que puedas cumplir.", "Aún no hay plan con el que comparar."
    peor = min(r["cumplidas"], key=r["cumplidas"].get)
    n = r["cumplidas"][peor]
    if n == 4:
        return "Constancia", "Sigue igual: es lo que más te hace mejorar.", "Has llegado al mínimo 4 semanas seguidas."
    dias = "un día fijo" if r["minimos"][peor] == 1 else f"{r['minimos'][peor]} días fijos"
    return (
        "Constancia",
        f"Lo que más falla es {CON_ARTICULO[peor]}: ponle {dias} en el calendario.",
        f"Llegaste al mínimo en {n} de las últimas 4 semanas cerradas, según tu plan de ahora.",
    )


# --- Cuidarte --------------------------------------------------------------------


def estirar(r: dict) -> tuple[str, str, str]:
    zonas = ESTIRAMIENTOS.get(r["ultimo"], "Cadera, isquios y gemelos")
    return (
        "Estiramientos",
        f"{zonas}: 2 x 30 s por lado, después de entrenar.",
        "Ayudan a la movilidad. No está demostrado que quiten agujetas ni aceleren la recuperación.",
    )


def comer(r: dict) -> tuple[str, str, str]:
    mucho = r["minutos_dia"] >= 45
    hidratos = por_peso(5, 7) if mucho else por_peso(3, 5)
    texto = f"Hidratos: {hidratos}. Proteína: {por_peso(1.2, 2)}, repartida en 4 comidas."
    nivel = "sube los hidratos para reponer" if mucho else "no hace falta cargar de hidratos"
    return "Comida de hoy", texto, f"{r['minutos_dia']:.0f} min de entreno al día en los últimos 2 días: {nivel}."


def descansar(r: dict) -> tuple[str, str, str]:
    libres = 7 - r["dias_entrenados"]
    if libres < 2:
        texto = "Coge un día entero libre esta semana."
    elif r["minutos_dia"] >= 45:
        texto = "Vienes de dos días cargados: hoy, descanso o algo suave."
    elif libres >= 4:
        texto = "Llevas pocos días de entreno: hoy es buen día para moverte."
    else:
        texto = "Descanso suficiente: puedes entrenar con normalidad."
    return (
        "Descanso",
        f"{texto} Duerme 7 h o más.",
        f"{plural(libres, 'día')} sin entrenar en los últimos 7 y {r['minutos_dia']:.0f} min al día en los últimos 2.",
    )


def datos(r: dict) -> tuple[str, str, str]:
    if r["origen"] == "esfuerzo" and not r["dudosas"]:
        return "Tus datos", "Sigue apuntando el esfuerzo de cada entreno.", "La carga ya no depende del pulso."
    if r["origen"] == "esfuerzo":
        return "Tus datos", "Sigue apuntando el esfuerzo de cada entreno.", f"Pulso dudoso, fuera de las zonas: {r['dudosas']}."
    motivo = f"Con el {ESFUERZO_MINIMO:.0%} del último mes, la carga deja de depender del pulso."
    if r["dudosas"]:
        motivo += f" Pulso dudoso: {r['dudosas']}."
    return (
        "Tus datos",
        f"Apunta de 1 a 10 el esfuerzo de {r['sin_esfuerzo']} de tus {r['entrenos_mes']} últimos entrenos, en sensaciones.csv.",
        motivo,
    )
