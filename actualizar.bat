@echo off
rem Descarga lo nuevo de Strava, limpia los datos, los analiza con Claude y abre el informe.
cd /d "%~dp0"

echo Descargando actividades nuevas de Strava...
.venv\Scripts\python src\descargar.py || goto error

echo.
echo Descargando sueno, recuperacion y pulso de Polar...
.venv\Scripts\python src\polar.py || echo Polar ha fallado: se sigue con lo que ya habia.

echo.
echo Limpiando los datos...
.venv\Scripts\python src\limpiar.py || goto error

echo.
echo Analizando con Claude...
.venv\Scripts\python src\analizar.py || echo El analisis ha fallado: el informe se abre sin el.

echo.
echo Preparando los datos de la app del iPhone...
.venv\Scripts\python src\app_movil.py || echo Los datos de la app han fallado: el informe se abre igual.

echo.
echo Listo. Se abre Power BI: pulsa Actualizar en la pestana Inicio.
start "" "powerbi\Entrenamiento.pbip"
timeout /t 8
exit /b 0

:error
echo.
echo Algo ha fallado. El mensaje de arriba dice que ha pasado.
pause
exit /b 1
