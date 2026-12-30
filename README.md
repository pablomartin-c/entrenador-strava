# Entrenador personal con IA y datos

Proyecto personal de Pablo Martín. Junta los entrenos de Strava con el sueño, el pulso y la actividad de Polar, los modela en Python y los enseña en Power BI, en una app para el móvil y en un widget.

![App y widget, con datos de ejemplo](docs/img/portada.webp)

```mermaid
flowchart LR
  S[API de Strava] --> P[Python: descarga y limpieza]
  O[API de Polar] --> P
  P --> M[(Parquet: modelo en estrella)]
  M --> B[Power BI]
  M --> A[App móvil]
  M --> C[Claude: análisis]
  C -- cifras comprobadas --> M
```

- **Modelo:** 7 dimensiones, 16 tablas de hechos y 170 medidas DAX. Está en [docs/modelo_estrella.md](docs/modelo_estrella.md).
- **IA con control:** Python hace los cálculos y Claude solo los interpreta. Si el análisis cita un ritmo o un pulso que no está en los datos, se descarta (`src/analisis.py`).
- **Automático:** un agente revisa el entreno cada noche y los datos de Polar se actualizan en la app dos veces al día. Se ejecutan como tareas programadas de Claude, fuera de este repositorio. El informe de Power BI se actualiza a mano, con `actualizar.bat`.
- **Pruebas:** 80, con datos inventados.

Aquí no hay datos personales ni claves. Los de `app/datos` son inventados.

## Ver la app

```
cd app
python -m http.server 8000
```

Abre <http://localhost:8000> con la ventana en tamaño de móvil. Los datos de ejemplo acaban el 30-12-2026.

## El informe de Power BI

Datos de Strava, limpieza en Python y dashboard en Power BI.

## Primera vez (Windows, PowerShell)

1. Crea tu app en <https://www.strava.com/settings/api>. Hace falta suscripción a Strava. En *Authorization Callback Domain* escribe `localhost`.
2. En la carpeta del proyecto:

   ```powershell
   py -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   copy .env.ejemplo .env
   ```

3. Abre `.env` y pega tu Client ID y tu Client Secret. No los compartas ni los subas a Git.

## Actualizar los datos

Con Power BI cerrado, haz doble clic en `actualizar.bat`. Descarga lo nuevo, limpia los datos, los analiza con Claude y abre el informe. Después pulsa **Actualizar** en Power BI.

Hace lo mismo que esto:

```powershell
.venv\Scripts\python src\descargar.py
.venv\Scripts\python src\limpiar.py
.venv\Scripts\python src\analizar.py
```

- La primera vez se abre el navegador para que autorices el acceso. Después ya no.
- Solo se descarga lo nuevo, más un repaso de los últimos 14 días por si has editado algo.
- Strava limita las peticiones. Si se alcanza el límite de 15 minutos, el script espera; si es el diario, se para y sigue donde lo dejó cuando lo repitas.
- Para empezar por lo reciente: `src\descargar.py --desde 2026-01-01`. La lista de actividades se baja siempre entera.
- Para rehacer una actividad concreta, borra sus archivos de `data\raw\detalle` y `data\raw\series`.

## Análisis con Claude

`analizar.py` pide a Claude que analice los entrenos nuevos, con tu cuenta, tu skill `entrenador-strava` y tu conexión de Strava. Se ve en los próximos 7 días de Inicio y en cada entreno de Actividades.

Para activarlo, una sola vez:

1. Abre PowerShell y ejecuta `irm https://claude.ai/install.ps1 | iex`.
2. Cierra PowerShell, ábrelo otra vez, escribe `claude` y entra con la misma cuenta que usas en claude.ai.
3. Escribe `/mcp`: tiene que aparecer Strava. Sal con `/exit`.

Cómo funciona:

- Los números los calcula siempre `limpiar.py`. Claude los recibe hechos y solo escribe el texto y el plan de los próximos 7 días.
- Si en un análisis aparece un ritmo o un pulso que no está en tus datos, se descarta y se avisa en la ventana.
- Con la conexión de Strava copia las series de fuerza, que la API no da, y comprueba que las actividades de los últimos 7 días son las mismas. En los días que ya están en `series_fuerza.csv` manda tu archivo.
- Analiza los entrenos de los últimos 14 días, 5 como mucho cada vez, y no repite los que no han cambiado. `src\analizar.py --todo` los rehace.
- A Claude se le envían tus métricas, nombres y descripciones de actividades. No se envían coordenadas.
- Gasta del límite de uso de tu plan de Claude. No se usa ninguna clave de API.
- Sin Claude Code o sin internet, el dashboard se abre con el último análisis guardado, en `data\claude\analisis.json`.

## Polar

Strava no da el sueño, la recuperación, el pulso de todo el día, los pasos ni la tolerancia. `polar.py` los baja de Polar Flow:

1. En https://admin.polaraccesslink.com crea un cliente con `http://localhost:5000/oauth2_callback` como *Authorization redirect URL*.
2. Pon `POLAR_CLIENT_ID` y `POLAR_CLIENT_SECRET` en `.env`.
3. Ejecuta `actualizar.bat`. La primera vez se abre el navegador para que des permiso.

- Los entrenos siguen saliendo de Strava. De los de Polar solo se usa el esfuerzo de 1 a 10 que pones en la app Polar Flow, y solo si no lo pusiste ya en `sensaciones.csv` o en Strava. Se emparejan por la hora de inicio.
- *Esfuerzo* es tu carga cardiovascular media de 7 días y *tolerancia*, la de 28. El estado (productiva, sobrecarga...) lo decide Polar. Su escala no es la de la tarjeta "Carga de entreno".
- De los pasos y calorías se pide el último año la primera vez. Ni ellos ni el pulso de hoy salen hasta mañana, porque está a medias.
- La API da el sueño y la recuperación de los últimos 28 días, y los entrenos subidos después de conectarla. Lo descargado se guarda en `data/raw/polar`.
- Sin conectar, todo lo demás funciona igual.

## Lo que rellenas tú

Cinco archivos en `data\manual`, que se abren con Excel. Después de cambiarlos, ejecuta `limpiar.py`.

| Archivo | Columnas |
|---|---|
| `plan_semanal.csv` | desde, tipo (Running, Fuerza o Fútbol), sesiones_min, sesiones_max |
| `series_fuerza.csv` | fecha, ejercicio, serie, repeticiones, peso_kg |
| `marcas_oficiales.csv` | fecha, carrera, distancia_m, tiempo (h:mm:ss) |
| `objetivos.csv` | fecha, carrera, distancia_m, tiempo que buscas (h:mm:ss) |
| `sensaciones.csv` | esfuerzo (1 a 10) y pulso_dudoso (sí o no). El resto se rellena solo |

Cada fila del plan vale desde la semana de su fecha hasta que otra del mismo tipo la sustituya. Para una semana de vacaciones, añade una fila con 0 y otra con el objetivo normal desde la semana siguiente. Lo hecho se cuenta solo, a partir de Strava.

`limpiar.py` añade a `sensaciones.csv` los entrenos de los últimos 28 días que falten, sin tocar lo que ya has escrito. Si pones el esfuerzo percibido en Strava, no hace falta repetirlo aquí. En `pulso_dudoso`, "sí" saca el entreno de las zonas y de las medias de pulso, "no" lo mantiene aunque el programa sospeche, y vacío lo decide el programa.

La API de Strava no devuelve las series de fuerza. Con Claude activado se copian solas si las apuntas en Strava; si no, escríbelas en `series_fuerza.csv`.

## Abrir en Power BI

1. Abre `powerbi\Entrenamiento.pbip` con Power BI Desktop y pulsa **Actualizar**.
2. La primera vez, o si mueves el proyecto de carpeta, pon tu ruta a `data\processed` en el parámetro `CarpetaDatos`, en *Transformar datos > Editar parámetros*.

Tras cada `limpiar.py`, basta con pulsar **Actualizar**. Las medidas están en la tabla `Medidas`, por carpetas y con descripción.

Los filtros "Esta semana" y "Este año" se calculan en `limpiar.py`: si pasan días sin ejecutarlo, señalan a la última actualización.

### Páginas

- **Inicio**: la semana, la carga, si mejoras, km acumulados, fuerza, fútbol, último entreno, próximos 7 días, recuperación, pulso del día, esfuerzo y tolerancia, y actividad diaria. Con el filtro de arriba, o pulsando una barra de carga, ves otra semana.
- **Actividades**: pulsa un día del calendario o un entreno de la lista y cambia todo lo demás. En naranja vivo, lo hecho; en naranja oscuro, lo previsto.
- **Carrera**: km, ritmo, zonas, temporada con tus carreras, forma y fatiga, marcas y zapatillas.
- **Fuerza y fútbol**: mapa muscular, próxima fuerza, ejercicios y partidos. Pulsa un músculo para ver sus ejercicios.

Las tarjetas entran con movimiento al abrir una página. En el mapa muscular, cada serie suma 1 al músculo principal y 0,5 a los que ayudan; el reparto está en `src/musculos.py`.

"¿Estoy mejorando?" compara los últimos 28 días con los 28 anteriores.

### Fútbol

Los km de fútbol son los que registra el GPS. Bajo techo se pierde: esos partidos salen como *Incompleto* y sus km no cuentan.

### Descanso, comida y estiramientos

Se calculan con cada `limpiar.py`, en `src/consejos.py`. Son orientativos. Las reglas y sus fuentes están en `docs/consejos.md`. Si pones tu peso en `PESO_KG`, dentro de `src/config.py`, la comida sale en gramos al día.

### Tarjetas dibujadas

`src/tarjetas.py` dibuja las tarjetas en SVG con tus datos y las guarda en `fct_tarjeta` y `dim_actividad`; Power BI solo las enseña. Los colores están al principio de `src/svg.py`. Si cambias algo, ejecuta `limpiar.py` y pulsa **Actualizar**. Los gráficos con ejes son normales de Power BI y usan `powerbi\temas\entrenamiento.json`.

## Comprobar

`limpiar.py` deja `data\processed\comprobacion.csv` con actividades, km y horas por mes y tipo, para compararlos con Strava.

## Estructura

| Ruta | Qué hay |
|---|---|
| `src/config.py` | FC máxima, zonas, grupos de entreno y umbrales |
| `src/strava_api.py` | autorización y límites de la API |
| `src/descargar.py` | Strava a `data/raw/` |
| `src/polar.py`, `src/salud.py` | Polar a `data/raw/polar/` y de ahí a tablas |
| `src/limpiar.py` | `data/raw/` a tablas Parquet en `data/processed/` |
| `src/consejos.py` | reglas de descanso, comida, estiramientos y carga |
| `src/tarjetas.py`, `src/svg.py` | tarjetas del informe y sus piezas |
| `src/musculos.py` | qué músculos trabaja cada ejercicio y el mapa muscular |
| `src/analizar.py` | análisis de cada entreno con Claude |
| `src/analisis.py` | comprueba y guarda lo que escribe Claude |
| `src/app_movil.py` | datos de la app del iPhone |
| `app/` | app web para el móvil, con datos inventados |
| `widget/` | widget de la semana para iPhone |
| `powerbi/` | proyecto PBIP: modelo, medidas DAX, informe y temas |
| `docs/modelo_estrella.md` | modelo aprobado |
| `tests/` | pruebas con datos inventados: `.venv\Scripts\python -m pytest` |

`data/`, `.env` y `.strava_tokens.json` están en `.gitignore`: contienen datos personales, GPS y credenciales.

## La app del iPhone

`app_movil.py` guarda en `data/app` los datos de la app que junta Strava y Polar. `actualizar.bat` ya lo ejecuta. La app añade sola los entrenos nuevos de Strava; el sueño, el pulso, los pasos y la carga llegan cuando se le suben los archivos de `data/app`.

Polar no da el pulso continuo durante los entrenos: ese hueco se rellena con el de Strava.
