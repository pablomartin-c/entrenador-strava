"""Piezas para dibujar tarjetas en SVG: textos, iconos, barras y líneas."""

import base64
import math
import re
from html import escape

NARANJA, BLANCO, GRIS, APAGADO, PISTA = "#FC4C02", "#F5F5F5", "#A6A6AD", "#6E6E76", "#2E2E33"
FUENTE = "'Segoe UI', Inter, sans-serif"

# Ancho aproximado de cada letra respecto al tamaño del texto, para saber cuándo cortar.
ANCHOS = dict.fromkeys("ijl.,:;'|!í", 0.27) | dict.fromkeys("frt()-/ ", 0.36) | dict.fromkeys("mwMW%", 0.86)

ICONOS = {
    "Running": '<circle cx="15" cy="4" r="2.4"/><path d="M4 11l4-4 5 1-3 6 4 3-1 5M13 8l3 3 4 0M10 14l-2 4-5 0"/>',
    "Fuerza": '<path d="M7 12h10M7 6v12M17 6v12M3.5 9v6M20.500 9v6"/>',
    "Fútbol": '<circle cx="12" cy="12" r="9"/><path d="M12 8l3.800 2.800-1.500 4.400h-4.600l-1.500-4.400zM12 3v5M20.500 9.500l-4.700 1.300M17.300 19.200l-3-4M6.700 19.200l3-4M3.500 9.500l4.700 1.300"/>',
    "Otros": '<path d="M2 19l7-12 4 7 2.500-4L22 19z"/>',
    "Corazón": '<path d="M12 20C4 14 3 10 3 8a4.500 4.500 0 0 1 9-1 4.500 4.500 0 0 1 9 1c0 2-1 6-9 12z"/>',
    "Descanso": '<path d="M20 14A8.500 8.500 0 1 1 10 4a7 7 0 0 0 10 10z"/>',
    "Comida": '<path d="M7 3v7M4 3v4a3 3 0 0 0 6 0V3M7 10v11M17 21V3c-3 1-4 5-4 9h4"/>',
    "Sueño": '<path d="M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-8v5"/><circle cx="6.500" cy="10.500" r="1.800"/>',
    "Estirar": '<circle cx="12" cy="4" r="2.400"/><path d="M3 8l9 2 9-2M12 10v5l-4 6M12 15l4 6"/>',
}


def ancho(texto: str, px: float) -> float:
    return px * sum(ANCHOS.get(c, 0.68 if c.isupper() else 0.56) for c in texto)


def recortar(texto: str, px: float, maximo: float) -> str:
    if ancho(texto, px) <= maximo:
        return texto
    while texto and ancho(texto + "…", px) > maximo:
        texto = texto[:-1]
    return texto.rstrip(" ,.") + "…"


def lineas(texto: str, px: float, maximo: float, tope: int) -> list[str]:
    """Parte un texto en líneas; si no cabe en `tope`, corta con puntos suspensivos."""
    salida, actual = [], ""
    for palabra in texto.split():
        if actual and ancho(f"{actual} {palabra}", px) > maximo:
            salida.append(actual)
            actual = palabra
        else:
            actual = f"{actual} {palabra}".strip()
    salida.append(actual)
    if len(salida) > tope:
        salida = [*salida[: tope - 1], recortar(" ".join(salida[tope - 1:]), px, maximo)]
    return salida


# --- Movimiento ------------------------------------------------------------------------
# Power BI a veces deja una animación parada en su primer instante. Por eso nada parte de invisible ni de
# un valor falso: debajo de cada barra y cada línea hay una copia tenue, y las cifras salen ya completas.

ANIMACIONES = {
    "ancha": ".ancha{transform-box:fill-box;transform-origin:left;animation:ancha .8s cubic-bezier(.2,.8,.2,1) backwards}"
             "@keyframes ancha{from{transform:scaleX(0)}}",
    "alta": ".alta{transform-box:fill-box;transform-origin:bottom;animation:alta .7s cubic-bezier(.2,.8,.2,1) backwards}"
            "@keyframes alta{from{transform:scaleY(0)}}",
    "traza": ".traza{stroke-dasharray:1;animation:traza 1.6s ease-in-out backwards}@keyframes traza{from{stroke-dashoffset:1}}",
    "sube": ".sube{animation:sube .6s ease-out backwards}@keyframes sube{from{opacity:.35;transform:translateY(8px)}}",
    "luz": ".luz{animation:luz .9s ease-out backwards}@keyframes luz{from{fill-opacity:.35}}",
}
TENUE = 'opacity=".35"'  # la copia fija que hay debajo de lo que se mueve


def anima(clase, retraso=0.0) -> str:
    """Atributos para que un elemento entre con movimiento."""
    return f'class="{clase}" style="animation-delay:{retraso:.2f}s"' if retraso else f'class="{clase}"'


def estilos(cuerpo) -> str:
    usadas = "".join(regla for clase, regla in ANIMACIONES.items() if f'class="{clase}"' in cuerpo)
    return f"<style>{usadas}</style>" if usadas else ""


# --- Piezas ----------------------------------------------------------------------------


def t(x, y, texto, px=14, color=BLANCO, peso=400, lado="start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{px}" fill="{color}" font-weight="{peso}" '
            f'text-anchor="{lado}">{escape(str(texto))}</text>')


def parrafo(x, y, texto, px, maximo, tope, color=GRIS, salto=1.4, peso=400) -> str:
    return "".join(t(x, y + i * px * salto, linea, px, color, peso) for i, linea in enumerate(lineas(texto, px, maximo, tope)))


def cifra(x, y, valor, unidad="", px=32, color=BLANCO) -> str:
    """Un número grande con su unidad pequeña al lado."""
    entrada = f" {anima('sube')}" if px >= 22 else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{px}" fill="{color}" font-weight="700"{entrada}>{escape(str(valor))}'
            f'<tspan font-size="{max(px * 0.48, 11):.1f}" fill="{GRIS}" font-weight="600" dx="4">{escape(unidad)}</tspan></text>')


def dato(x, y, etiqueta, valor, unidad="", px=22) -> str:
    return t(x, y, etiqueta, 12.5, GRIS) + cifra(x, y + px * 1.2, valor, unidad, px)


def caja(x, y, w, h, radio=10, color=PISTA, borde=None, mas="") -> str:
    linea = f' stroke="{borde}"' if borde else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{radio}" fill="{color}"{linea} {mas}/>'


def barra(x, y, w, h, radio=4, color=NARANJA, orden=0, vertical=False) -> str:
    """Una caja que crece al aparecer. `orden` la retrasa respecto a las demás."""
    return caja(x, y, w, h, radio, color, mas=TENUE) + caja(x, y, w, h, radio, color, mas=anima("alta" if vertical else "ancha", 0.1 + orden * 0.06))


def icono(nombre, x, y, lado=24, color=BLANCO, grosor=1.8) -> str:
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({lado / 24:.3f})" fill="none" stroke="{color}" '
            f'stroke-width="{grosor}" stroke-linecap="round" stroke-linejoin="round">{ICONOS.get(nombre, ICONOS["Otros"])}</g>')


def pastilla(x, y, texto, color=NARANJA, fondo="#3A1C0E", px=12) -> str:
    """Etiqueta redondeada alineada por la derecha en x."""
    w = ancho(texto, px) + 22
    return caja(x - w, y, w, 24, 12, fondo) + t(x - w / 2, y + 16.5, texto, px, color, 600, "middle")


def linea(valores, x, y, w, h, color=NARANJA, grosor=2.5, relleno=None, punto=True) -> str:
    """Línea de evolución. Los huecos (None) se saltan."""
    puntos = [(i, v) for i, v in enumerate(valores) if v is not None]
    if len(puntos) < 2:
        return ""
    bajo, alto = min(v for _, v in puntos), max(v for _, v in puntos)
    paso = w / (len(valores) - 1)
    xy = [(x + i * paso, y + h - (v - bajo) / ((alto - bajo) or 1) * h) for i, v in puntos]
    camino = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in xy)
    salida = ""
    if relleno:
        salida += f'<path d="{camino}L{xy[-1][0]:.1f} {y + h + 8:.1f}L{xy[0][0]:.1f} {y + h + 8:.1f}Z" fill="url(#{relleno})"/>'
    salida += f'<path d="{camino}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linejoin="round" {TENUE}/>'
    salida += (f'<path d="{camino}" fill="none" stroke="{color}" stroke-width="{grosor}" '
               f'stroke-linejoin="round" stroke-linecap="round" pathLength="1" {anima("traza")}/>')
    if punto:
        salida += f'<circle cx="{xy[-1][0]:.1f}" cy="{xy[-1][1]:.1f}" r="{grosor * 1.7:.1f}" fill="{BLANCO}" stroke="{color}" stroke-width="2"/>'
    return salida


def recorrido(trazado, x, y, w, h, grosor=2.4, km=0) -> str:
    """El trazado de limpiar.py, ampliado hasta llenar el hueco sin deformarlo.

    Con `km`, se dibuja al aparecer y lleva salida, meta y una marca por km. Las marcas reparten la
    distancia a lo largo del trazado, que está simplificado: son aproximadas.
    """
    n = [float(v) for v in re.findall(r"-?[\d.]+", trazado)]
    xs, ys = n[::2], n[1::2]
    largo, alto = max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)
    escala = min(w / largo, h / alto)
    dx = x + (w - largo * escala) / 2 - min(xs) * escala
    dy = y + (h - alto * escala) / 2 - min(ys) * escala
    puntos = [(dx + a * escala, dy + b * escala) for a, b in zip(xs, ys)]
    camino = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in puntos)
    comun = f'd="{camino}" fill="none" stroke-linejoin="round" stroke-linecap="round" stroke="{NARANJA}"'
    if not km:
        return f'<path {comun} stroke-width="{grosor}"/>'
    c = f'<path {comun} stroke-width="{grosor * 3}" stroke-opacity=".28"/>'
    c += f'<path {comun} stroke-width="{grosor}" pathLength="1" {anima("traza")}/>'
    tramos = [math.dist(p, q) for p, q in zip(puntos, puntos[1:])]
    total, salto = sum(tramos), 1 if km < 11 else 2 if km < 21 else 5
    for k in range(salto, int(km) + 1, salto):
        meta, hecho = total * k / km, 0
        for (a, b), (e, f), tramo in zip(puntos, puntos[1:], tramos):
            if hecho + tramo >= meta and tramo:
                u = (meta - hecho) / tramo
                a, b = a + (e - a) * u, b + (f - b) * u
                c += (f'<g {anima("sube", 0.2 + 1.4 * k / km)}><circle cx="{a:.1f}" cy="{b:.1f}" r="8" fill="#141416" stroke="{NARANJA}" '
                      f'stroke-width="1.500"/>{t(a, b + 3.2, k, 9, BLANCO, 700, "middle")}</g>')
                break
            hecho += tramo
    c += f'<circle cx="{puntos[-1][0]:.1f}" cy="{puntos[-1][1]:.1f}" r="5" fill="{NARANJA}" stroke="{BLANCO}" stroke-width="2"/>'
    return c + f'<circle cx="{puntos[0][0]:.1f}" cy="{puntos[0][1]:.1f}" r="5" fill="{BLANCO}"/>'


def tarjeta(w, h, cuerpo, titulo=None, derecha=None, fondo=True, radio=16, clave="") -> str:
    """Monta el SVG. Va en base64 porque así Power BI admite cualquier carácter."""
    marco = caja(0.5, 0.5, w - 1, h - 1, radio, "url(#fondo)", "#2B2B30") if fondo else ""
    cabecera = t(20, 32, titulo, 15, BLANCO, 600) if titulo else ""
    cabecera += t(w - 20, 32, derecha, 12.5, GRIS, 400, "end") if derecha else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FUENTE}">'
        '<defs><linearGradient id="fondo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1F1F23"/>'
        '<stop offset="1" stop-color="#141416"/></linearGradient>'
        '<linearGradient id="calor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FC4C02" stop-opacity=".4"/>'
        '<stop offset="1" stop-color="#FC4C02" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="mapa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2A2A30"/>'
        '<stop offset="1" stop-color="#17171A"/></linearGradient></defs>'
        f"{estilos(cuerpo)}<desc>{clave}</desc>{marco}{cabecera}{cuerpo}</svg>"
    )


def imagen(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
