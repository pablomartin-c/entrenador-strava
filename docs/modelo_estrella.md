# Modelo en estrella (aprobado el 23-12-2026)

## Dimensiones

| Tabla | Una fila por | Contenido principal |
|---|---|---|
| dim_calendario | día | año, mes, semana ISO, inicio de semana (lunes) |
| dim_tipo_entreno | deporte de Strava | grupo: running, fuerza, fútbol, otros |
| dim_actividad | actividad | nombre, tipo de sesión (rodaje, series, competición, trail), descripción, hora local, zapatilla, aviso de FC dudosa, trazado del recorrido (SVG) |
| dim_zapatilla | zapatilla o bici | marca, modelo, km acumulados |
| dim_ejercicio | ejercicio | nombre |
| dim_zona_fc | zona | límites en ppm, calculados con FC máx. 190 |

## Hechos

| Tabla | Una fila por | Medidas principales |
|---|---|---|
| fct_actividad | actividad | distancia, duración, tiempos, desnivel, FC, cadencia, potencia, calorías, esfuerzo relativo, esfuerzo percibido, carga, tiempo |
| fct_vuelta | vuelta | distancia, tiempo, FC, cadencia, potencia, pendiente |
| fct_muestra | segundo, minuto (tramos de 15 s, para los gráficos) | FC, ritmo, cadencia, potencia, altitud, pendiente, temperatura, posición |
| fct_mejor_esfuerzo | actividad y distancia | tiempo en 400 m, 1 km, 1 milla, 5 km, 10 km, etc. |
| fct_segmento | paso por segmento | tiempo, FC, potencia |
| fct_serie_fuerza | serie | ejercicio, repeticiones, peso |
| fct_marca_oficial | carrera | tiempo oficial (manual; no sale del GPS) |
| fct_plan | semana y tipo | sesiones previstas (mínimo y máximo) y hechas |
| fct_consejo | tema | consejo y motivo de esta semana, sin relación con el resto |
| fct_tarjeta | tarjeta y, en semana y carga, semana | imagen SVG dibujada en Python, sin relación |
| dim_musculo | músculo | series de 28 días, color y dibujos de su mapa y sus ejercicios, sin relación |
| fct_salud | día | sueño, recuperación, variabilidad, pulso, pasos, calorías, esfuerzo y tolerancia, de Polar, sin relación |
| fct_pulso_dia | 5 minutos | pulso de todo el día, de Polar, sin relación |
| fct_analisis | actividad | texto de Claude: veredicto, análisis, mejora y siguiente. Unida solo a dim_actividad |
| fct_resumen_claude | una sola fila | resumen de la semana, consejo y comprobación con Strava, sin relación |
| fct_sesion_propuesta | día | sesión propuesta para los próximos 7 días, sin relación |

## Relaciones

- Todas uno a varios y con filtro en un solo sentido, de dimensión a hecho.
- Todos los hechos llevan fecha y tipo de entreno, y se unen a dim_calendario y dim_tipo_entreno.
- Los que salen de una actividad se unen también a dim_actividad por su id, guardado como texto. fct_plan no: Python cuenta las sesiones hechas de cada semana y tipo.
- dim_zapatilla se une a fct_actividad; dim_ejercicio, a fct_serie_fuerza; dim_zona_fc, a fct_muestra (la zona se asigna en Python).

## Reglas

- Unidades: metros, segundos, ppm, pasos por minuto y vatios. El ritmo se calcula en DAX como tiempo / distancia, nunca como media de ritmos.
- Fecha local, no UTC.
- Duración: tiempo en movimiento, salvo en fútbol, donde se usa el total porque el GPS falla bajo techo.
- La API de Strava no devuelve las series de fuerza: fct_serie_fuerza, fct_marca_oficial y fct_plan salen de los CSV de data/manual/.
- Carga principal: suma de minutos en cada zona de FC por el número de zona (método de Edwards). El esfuerzo relativo de Strava se guarda para comparar.
- Tipo de sesión: competición si está marcada en Strava o coincide con marcas_oficiales.csv; series, por el tipo de Strava o por el nombre (PATRON_SERIES en config.py); trail, por el deporte; el resto, rodaje.
- Cumplimiento: sesiones hechas, hasta el mínimo de cada tipo, entre el mínimo previsto. Hacer de más un tipo no compensa otro.
- Marcas: se muestran por separado la oficial y la del GPS.
- Las muestras con posición GPS se quedan en data/ y no se suben a Git.

## Mapa de recorridos

- Python simplifica el recorrido GPS de cada actividad y guarda su trazado como SVG en dim_actividad.
- Una medida DAX lo dibuja como esquema, sin mapa de fondo y sin enviar coordenadas a ningún servicio.
- Las actividades sin GPS (fuerza, por ejemplo) no muestran recorrido.
- Opcional: recorridos sobre un mapa real con un visual de mapas, que sí envía las coordenadas a su proveedor.
