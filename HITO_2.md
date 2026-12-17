# Predicción de demanda eléctrica horaria en Colombia

El Hito 2 estudia la predicción horaria a 24 horas y la fiabilidad de los intervalos del 90 % cuando cambia el consumo. La propuesta inicial de electrificación del transporte quedó descartada.

Para revisar el trabajo, consultar el [capítulo 4 de la memoria](docs/TFM_MIAR%20Memoria%20Grupal.docx), el [cuaderno ejecutado](notebooks/01_grupo_demanda_hito2.ipynb), las [métricas globales](reports/hito2/metricas_global.csv) y los [resultados por pares de días](reports/hito2/metricas_pares.csv). La evaluación de 2024–2025 es exploratoria. Se asume que al emitir el pronóstico se conoce la demanda hasta dos días antes. La LSTM queda para la siguiente fase.

## Reproducción desde la carpeta raíz

Entorno probado en Windows con Python 3.12.0, CPU y un hilo de cálculo. En PowerShell, desde la carpeta que contiene este archivo, ejecutar en orden las siguientes líneas.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r src/hito2/requirements.txt
if (-not (Test-Path data/raw/xm)) {
    .\.venv\Scripts\python.exe src/hito2/datos.py data/raw/xm
}
.\.venv\Scripts\python.exe src/hito2/ejecutar.py --out reports/replica
.\.venv\Scripts\python.exe src/hito2/verificar.py reports/replica
~~~

Para revisar los resultados desde Jupyter o VS Code, abrir notebooks/01_grupo_demanda_hito2.ipynb y seleccionar ese entorno como núcleo. Las seis celdas de código ya están ejecutadas. El cuaderno vuelve a calcular todo en una carpeta temporal y compara las salidas con reports/hito2. El argumento --out permite preservar el directorio de referencia al ejecutar el programa por separado. Sin argumento, se regeneran las salidas en reports/hito2.

## Datos y procedencia

El corte de referencia corresponde a 96 consultas mensuales a https://servapibi.xm.com.co/hourly del 3 de diciembre de 2026. El [manifiesto](reports/hito2/fuentes.csv) conserva por mes la métrica, la entidad, las fechas y el SHA-256. Se publican los resultados agregados. Los datos brutos, la serie y los dos archivos de pronósticos horarios se generan localmente.

En un clon nuevo, la primera descarga requiere conexión a XM. Si se dispone de la instantánea original, se pueden copiar sus 96 JSON en `data/raw/xm` antes de ejecutar los comandos. La validación del cuaderno compara también las huellas con las originales. Una nueva descarga puede diferir por revisiones de XM o cambios de formato. En ese caso, comprobar primero qué meses cambiaron. Para repetir la descarga en una carpeta independiente, usar el entorno anterior y un directorio de destino que todavía no exista.

~~~powershell
.\.venv\Scripts\python.exe src/hito2/datos.py data/raw/xm_nuevo
.\.venv\Scripts\python.exe src/hito2/ejecutar.py --raw data/raw/xm_nuevo --out reports/nueva_descarga
.\.venv\Scripts\python.exe src/hito2/verificar.py reports/nueva_descarga data/raw/xm_nuevo
~~~

## Cómo leer los resultados

- datos.py lee las respuestas mensuales, comprueba el índice y transforma kWh a MWh. La columna inicio identifica la hora local colombiana UTC−5, sin cambio estacional. Hour01 se asigna a las 00:00. Los festivos se derivan de la Ley 51 de 1983, artículo 1. Los festivos coincidentes cuentan una vez.
- modelos.py compara la referencia semanal y dos correcciones supervisadas. La búsqueda emplea 2022. El ajuste definitivo de este piloto incluye los días hasta el 30 de diciembre de 2022. Para la primera emisión de 2024 se calibra desde el 1 de enero hasta el 30 de diciembre de 2023. El día 31 se incorpora a la ventana móvil el 2 de enero. No hay actualización de pesos en 2024–2025.
- evaluacion.py aplica cortes por año, mes, horizonte, condición de festivo, festivo una semana antes y pares comparables. Para la distancia entre perfiles se usa la mitad de la suma de diferencias absolutas de participaciones, multiplicada por 100. El percentil 95 se obtiene por interpolación lineal con 1.418 fechas válidas de 2018–2021. Se exige disponer del historial completo de 43 días y al menos nueve pares no festivos.
- figuras.py genera las tres ilustraciones. ejecutar.py integra el proceso y registra las versiones, la semilla y los predictores en ejecucion.json. verificar.py verifica las huellas, la continuidad, el desfase semanal, los radios, las métricas globales y la estabilidad de las entradas de una emisión al alterar su futuro.
- serie.csv, anual.csv, mensual.csv, perfil.csv y festivos.csv sustentan la caracterización. bloques.csv corresponde a la tabla 1. seleccion.csv recoge los candidatos y sus MAE. El parámetro es la penalización de Ridge o el número máximo de hojas para los árboles. Las tablas 2 y 3 proceden de metricas_global.csv y la 4 de metricas_pares.csv.
- pronosticos_desde_2023.csv incluye la calibración. predicciones.csv contiene 52.632 filas, una por modelo y hora de evaluación. Para construir los límites, restar y sumar al pronóstico el radio q_fija o q_movil. Las cifras del documento se redondean después del cálculo, incluidos los límites del ejemplo del 1 de enero de 2025.
- metricas.csv reúne todos los cortes, también guardados por separado. Cada fila indica modelo, tipo de corte, periodo y cantidad de horas. MAE, RMSE, ancho e IS están en MWh. WAPE y coberturas están en porcentaje. Un IS menor es preferible. El horizonte 1 comienza a las 00:00. Los resultados de distintos cortes no se suman.
- avisos.csv contiene el número de pares válidos de días anteriores, el cambio de nivel con signo, la distancia de perfil, los indicadores de superación y la fecha de control asignada. En la tabla 4 se ponderan los controles según sus apariciones. Los controles son retrospectivos y no afectan a las predicciones.

## Fuentes

- XM, documentación de la API. https://github.com/EquipoAnaliticaXM/API_XM
- UPME, catálogo de métricas, página 8. https://docs.upme.gov.co/CIO-Sectorial/Documents/Lineamientos_UPME_Challenge_2024.pdf
- Congreso de Colombia, Ley 51 de 1983. https://www.cancilleria.gov.co/sites/default/files/Normograma/docs/pdf/ley_0051_1983.pdf
- Hyndman y Athanasopoulos, evaluación temporal. https://otexts.com/fpp3/toolbox.html
- Gneiting y Raftery, puntuación de intervalo. https://doi.org/10.1198/016214506000001437
- Oliveira y colaboradores, límites de la validez bajo dependencia. https://jmlr.org/papers/v25/23-1553.html
