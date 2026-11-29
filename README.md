# TFM — Máster en Inteligencia Artificial (VIU)

Repositorio de trabajo colaborativo del Trabajo de Fin de Máster.

**Tema propuesto (en evaluación):** Modelos predictivos y de optimización basados en inteligencia artificial para la electrificación del transporte de carga en Colombia.

## Objetivo

Cruzar la demanda potencial de recarga de camiones eléctricos en corredores de carga (p. ej. Ruta‑E Bogotá–Cartagena) con la oferta eléctrica y las restricciones de la red, usando técnicas de IA:

| Componente | Técnica |
|---|---|
| Predicción de flujos de carga, precio y demanda eléctrica | Redes neuronales / aprendizaje supervisado |
| Agrupación de corredores y perfiles de operación | Aprendizaje no supervisado |
| Ubicación de estaciones y programación de recarga | Algoritmos de optimización (genéticos) |
| Priorización con criterios inciertos | Razonamiento aproximado (lógica difusa) |

## Fuentes de datos

| Fuente | Contenido | Estado |
|---|---|---|
| SiMEM / API de XM | Precio de bolsa horario (EC6945), demanda por área operativa (d91840) | Verificada |
| ANI – tráfico de peajes | Tráfico mensual por peaje y categoría vehicular desde 2014 | Verificada (sin origen‑destino) |
| RNDC – datos.gov.co | Registro Nacional de Despachos de Carga (MinTransporte) | Por confirmar nivel de detalle |
| IDEAM / NOAA (ENSO) | Clima e índice ENSO | Por confirmar |

## Estructura del repositorio

```
├── data/
│   ├── raw/          # Datos originales descargados (no se versionan)
│   ├── interim/      # Datos intermedios
│   └── processed/    # Datos listos para modelar
├── notebooks/        # Exploración y prototipos (prefijo NN_autor_tema.ipynb)
├── src/              # Código reutilizable (descarga, limpieza, modelos, optimización)
├── models/           # Modelos entrenados (no se versionan)
├── reports/
│   └── figures/      # Gráficos para la memoria
├── docs/             # Memoria del TFM, propuesta, bibliografía, actas
├── requirements.txt
└── README.md
```

## Cómo empezar

```bash
git clone https://github.com/jeibarrag/tfm-miar.git
cd tfm-miar
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Forma de trabajo

- `main` contiene siempre una versión estable.
- Cada tarea en su propia rama: `feature/descarga-xm`, `exp/lstm-demanda`, `docs/estado-arte`.
- Cambios a `main` mediante Pull Request revisado por el otro integrante.
- Tareas y pendientes en **Issues**; seguimiento en la pestaña **Projects**.
- Los datos pesados no se suben al repo: cada script en `src/` debe poder regenerarlos.

## Integrantes

- @jeibarrag
- *Compañero/a por agregar*
