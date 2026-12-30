# De dónde sale cada consejo

Las reglas están en `src/consejos.py` y se calculan con cada `limpiar.py`. Son orientativas: no diagnostican ni predicen lesiones.

| Consejo | Regla | Base |
|---|---|---|
| Carga | Últimos 7 días frente a la media semanal de 28. Ventanas completas, para no comparar semanas a medias. Avisa si cambia más de un 30 % | El 30 % es un umbral práctico elegido para este informe. El cociente entre carga reciente y habitual [no predice lesiones](https://health.au.dk/en/display/artikel/everything-we-thought-about-running-injury-development-was-wrong-study-shows) |
| Esta semana y Constancia | Lo hecho frente al mínimo de `plan_semanal.csv` | Tu plan. Las 4 semanas anteriores se comparan con el plan vigente |
| Intensidad | Avisa si pasas del 30 % del tiempo corriendo por encima de Z2 | Referencia habitual de entrenar cerca del 80 % suave. El umbral es práctico |
| Tirada larga | Hasta un 10 % más que la más larga de los últimos 30 días | [Estudio con unos 5.200 corredores](https://health.au.dk/en/display/artikel/everything-we-thought-about-running-injury-development-was-wrong-study-shows): más riesgo al superar ese salto en una sola carrera |
| Estiramientos | Según el último entreno | [Revisión de 2021](https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2021.677581/xml): sin pruebas de que estirar después mejore la recuperación o las agujetas |
| Comida | Más hidratos si has entrenado 45 min o más al día en los últimos dos días | [Posición de ACSM y las asociaciones de dietistas](https://blocks.zone/science/ref-063). El corte de 45 min es práctico |
| Descanso | Días libres en 7 y minutos de los dos últimos días, los mismos que usa Comida | [Consenso de 2021 sobre sueño](https://blocks.zone/science/ref-972): dormir menos de 7 h de forma habitual es poco para muchos deportistas, y la necesidad varía según la persona |

Si pones tu peso en `PESO_KG`, dentro de `src/config.py`, la comida sale en gramos al día.

## Carga

- **Por esfuerzo:** esfuerzo de 1 a 10 por minutos. No depende del reloj y sirve igual para fuerza y fútbol. Se activa sola cuando has apuntado al menos el 80 % de los entrenos de los últimos 28 días.
- **Por pulso:** mientras tanto, minutos en cada zona de Edwards por el número de la zona.

Son escalas distintas, así que nunca se suman. Al pasar a esfuerzo, las semanas sin apuntar salen sin carga.

## Zonas

Usan los porcentajes de Strava (65, 81, 89 y 97 % de la FC máxima) sobre una FC máxima de 190, que es un valor de ejemplo: pon la tuya en `src/config.py`. Para que coincidan con las de Strava, tu perfil tiene que tener el mismo máximo. Suave es Z1 y Z2, hasta 154 ppm.

## Ritmo ajustado al desnivel

Usa el gasto de energía por pendiente de Minetti (2002). Es una estimación y no tiene por qué coincidir con el de Strava.
