# Predicción probabilística de la demanda eléctrica horaria en Colombia: comparación de aprendizaje automático y redes neuronales bajo cambios de patrón

Trabajo Fin de Máster en Inteligencia Artificial · Universidad Internacional de Valencia (VIU) · Curso 2026–2027

[Javier Eduardo Ibarra Gutiérrez](https://github.com/jeibarrag) y [Miguel Augusto Laversa Gutiérrez](https://github.com/miguellaversa)

**Hito 2 · Resultados preliminares** · [Memoria en Word](docs/TFM_MIAR%20Memoria%20Grupal.docx) · [Notebook ejecutado](notebooks/01_grupo_demanda_hito2.ipynb) · [Guía de reproducción](HITO_2.md)

## Pregunta de investigación

¿Con qué precisión se puede anticipar la demanda eléctrica de cada una de las próximas 24 horas? Cuando cambia el consumo, ¿siguen siendo fiables los intervalos que acompañan a esas predicciones?

Un lunes festivo puede diferir del lunes anterior por un efecto conocido del calendario. También puede cambiar el consumo total durante varias semanas o desplazarse la demanda de unas horas a otras. El trabajo estudia cómo se comportan los modelos en estas situaciones y si actualizar los intervalos con errores recientes mejora la estimación de la incertidumbre.

## Datos y diseño del Hito 2

Se utilizaron **70.128 observaciones horarias de 2018 a 2025** publicadas por XM, la empresa que coordina la operación del sistema eléctrico interconectado colombiano. La serie `DemaReal` recoge la demanda de los usuarios regulados y no regulados del Sistema Interconectado Nacional y excluye el alumbrado público. Los datos de la [API de XM](https://github.com/EquipoAnaliticaXM/API_XM) se convirtieron de kWh a MWh por intervalo de una hora. Se verificaron los [96 archivos mensuales](reports/hito2/fuentes.csv) sin encontrar horas ausentes ni duplicadas.

El experimento simula un pronóstico diario a medianoche, hora de Colombia (UTC−5). Se supone que en ese momento se conoce la demanda hasta el cierre de dos días antes. Este supuesto también se aplica a la actualización de los intervalos y está pendiente de contrastarse con los tiempos de publicación de XM.

1. **Predicción puntual.** La referencia semanal repite la demanda de la misma hora de la semana anterior. La regresión *ridge* y los árboles con *boosting* aprenden a corregir esa estimación a partir de la demanda pasada, la hora, el día de la semana y los festivos colombianos.
2. **Intervalos de predicción.** Para cada modelo se mantiene el mismo pronóstico puntual y se comparan dos formas de calcular el margen de error. La calibración fija conserva los márgenes iniciales. La móvil los actualiza cada día con los últimos 364 errores disponibles para cada hora. El objetivo es cubrir el 90 % de las observaciones de cada horizonte horario.
3. **Cambios de patrón.** Se analiza por separado cuánto varía el consumo diario y cómo cambia su distribución entre las 24 horas. Las fechas con señales de cambio se comparan con días del mismo mes, año y día de la semana, excluyendo festivos.

El [diseño temporal](reports/hito2/bloques.csv) separa el ajuste inicial (2018–2021), la selección de configuraciones (2022), el reajuste con datos hasta 2022 y la calibración inicial (2023). La evaluación de **2024–2025 es exploratoria** porque ambos años ya se habían examinado en el piloto.

## Resultados preliminares

Cada modelo se evaluó sobre las mismas 17.544 horas de 731 días. El error absoluto medio (MAE) mide cuánto se desvía el pronóstico del valor observado. La cobertura indica en qué porcentaje de las horas la demanda quedó dentro del intervalo.

| Modelo | MAE (MWh) | Cobertura fija | Cobertura móvil |
|---|---:|---:|---:|
| Referencia semanal | 323,52 | 88,49 % | 90,00 % |
| Regresión *ridge* | 248,11 | 87,10 % | 89,75 % |
| Árboles con *boosting* | 241,18 | 86,53 % | 89,67 % |

Los árboles redujeron el MAE un **25,45 %** frente a la referencia semanal y un **2,79 %** frente a la regresión. Con la calibración móvil, sus intervalos cubrieron el 89,67 % de las horas y su anchura media aumentó de 899,45 a 988,53 MWh. La cobertura bajó al **76,67 % en festivos** y al **87,40 % en los días con señal de cambio emparejados**.

![Cobertura de los intervalos de los árboles por horizonte horario en 2024 y 2025. La calibración móvil se acerca al objetivo del 90 % especialmente por la tarde y la noche.](reports/hito2/03_cobertura.png)

Entre las 20:00 y las 21:00 (horizonte 21), la cobertura pasó del 82,63 % al 90,01 %. Para interpretar esta mejora también se evaluó la puntuación de intervalo, que penaliza tanto la anchura como los errores fuera de los límites. En los árboles, la actualización diaria mejoró esa puntuación en 13 de los 24 meses.

[Métricas globales](reports/hito2/metricas_global.csv) · [Por hora](reports/hito2/metricas_horizonte.csv) · [Por mes](reports/hito2/metricas_mes.csv) · [Festivos](reports/hito2/metricas_festivo.csv) · [Días emparejados](reports/hito2/metricas_pares.csv)

## Cómo reproducir el análisis

La [guía del Hito 2](HITO_2.md) detalla la instalación con Python 3.12, la descarga desde XM y la verificación de resultados. Las [dependencias del experimento](src/hito2/requirements.txt) y los [scripts](src/hito2/) permiten regenerar la serie y las predicciones horarias en local. El [notebook](notebooks/01_grupo_demanda_hito2.ipynb) conserva las salidas para consultarlas sin volver a entrenar los modelos.

## Próximos pasos

- Evaluar una red neuronal recurrente LSTM con los mismos cortes temporales y la misma información disponible al emitir el pronóstico.
- Comprobar el retraso de publicación de XM y la sensibilidad de los intervalos a la longitud de la ventana de calibración.
- Distinguir cambios abruptos y graduales y definir un periodo de evaluación independiente.

## Trabajo en equipo

Cada cambio se desarrolla en una rama y se incorpora a `main` mediante un *pull request* revisado por el otro integrante. Los datos originales y las predicciones horarias completas se conservan fuera del repositorio.
