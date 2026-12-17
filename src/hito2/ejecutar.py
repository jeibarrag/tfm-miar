"""Ejecutar desde cualquier directorio con python src/hito2/ejecutar.py."""
import os
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import argparse
import json
import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from datos import ROOT, RAW, cargar, calendario, entradas
from modelos import entrenar, intervalos, SEED, VENTANA
from evaluacion import diagnostico, evaluar


def ejecutar(raw=RAW, out=ROOT/"reports/hito2", graficos=True):
    out.mkdir(parents=True, exist_ok=True)
    def guardar(nombre, x, indice=False):
        x.to_csv(out/(nombre+".csv"), index=indice, encoding="utf-8-sig", float_format="%.10f")
    y, fuentes, calidad = cargar(raw)
    guardar("fuentes", fuentes)
    guardar("serie", y, True)
    guardar("anual", y.groupby(y.index.year).agg(["size","mean","std","min","median","max"]), True)
    guardar("mensual", y.groupby(y.index.strftime("%Y-%m")).mean(), True)
    f = calendario(y.index)
    clase = np.select([f, y.index.weekday>=5], ["Festivo", "Fin de semana"], default="Lunes a viernes")
    perfil = y.groupby([clase, y.index.hour]).mean().unstack(0)
    guardar("perfil", perfil, True)
    guardar("festivos", f[f].index[::24].to_frame(index=False))
    avisos, umbrales = diagnostico(y)
    guardar("avisos", avisos, True)
    X = entradas(y)
    pred, seleccion, bloques = entrenar(X, y)
    guardar("seleccion", seleccion)
    guardar("bloques", bloques)
    guardar("pronosticos_desde_2023", pred.assign(real=y.loc[pred.index]), True)
    modelos = {nombre:intervalos(y, pred[nombre]) for nombre in pred}
    metricas = evaluar(modelos, avisos)
    guardar("metricas", metricas)
    for corte, bloque in metricas.groupby("corte"):
        guardar("metricas_"+corte, bloque)
    guardar("predicciones", pd.concat(modelos, names=["modelo","inicio"]), True)
    info = dict(calidad=calidad, semilla=SEED, columnas=list(X.columns), ventana=VENTANA,
                umbrales=umbrales, python=platform.python_version(),
                entorno={s:version(s) for s in ("numpy","scipy","pandas","scikit-learn","matplotlib","python-dateutil")},
                estadisticas=y.describe().to_dict(),
                correlaciones={str(i):y.autocorr(i) for i in (24,168)},
                inicio_min=str(y.idxmin()), inicio_max=str(y.idxmax()))
    (out/"ejecucion.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf8")
    if graficos:
        from figuras import dibujar
        dibujar(y, perfil, metricas, out)
    print(metricas[metricas.corte=="global"].round(3).to_string(index=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--raw", type=Path, default=RAW)
    cli.add_argument("--out", type=Path, default=ROOT/"reports/hito2")
    cli.add_argument("--sin-figuras", action="store_true")
    args = cli.parse_args()
    ejecutar(args.raw, args.out, not args.sin_figuras)
