"""Selección temporal de correcciones a la referencia semanal e intervalos por hora."""
import math

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 127
GRID = {"Ridge": [0.1, 1, 10, 100, 1000], "Árboles": [7, 15, 31]}
VENTANA = 364


def construir(nombre, valor):
    if nombre == "Ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=valor, solver="cholesky"))
    return HistGradientBoostingRegressor(max_leaf_nodes=valor, max_iter=150,
        min_samples_leaf=30, learning_rate=0.07, l2_regularization=1,
        early_stopping=False, random_state=SEED)


def entrenar(X, y):
    t = X.index
    base = X.d7
    residuo = y.loc[t] - base
    bloques = {"ajuste": t < "2021-12-31",
               "seleccion": (t >= "2022-01-01") & (t < "2022-12-31"),
               "reajuste": t < "2022-12-31",
               "calibracion": (t >= "2023-01-01") & (t < "2023-12-31"),
               "evaluacion": t >= "2024-01-01"}
    cortes = []
    for b, mask in bloques.items():
        cortes.append(dict(etapa=b, desde=t[mask].min(), hasta=t[mask].max(), n=int(mask.sum())))
    train, val, refit = (bloques[k] for k in ["ajuste", "seleccion", "reajuste"])
    pred = pd.DataFrame({"Semanal": base.loc["2023":]})
    scores = []
    for model, grid in GRID.items():
        errores = []
        for v in grid:
            estimador = construir(model, v).fit(X[train], residuo[train])
            err = np.abs(residuo[val] - estimador.predict(X[val])).mean()
            errores.append(err)
            scores.append(dict(modelo=model, parametro=v, MAE_validacion=err))
        elegido = grid[int(np.argmin(errores))]
        estimador = construir(model, elegido).fit(X[refit], residuo[refit])
        pred[model] = pred.Semanal + estimador.predict(X.loc[pred.index])
    scores = pd.DataFrame(scores)
    scores["elegido"] = scores.groupby("modelo").MAE_validacion.transform("min").eq(scores.MAE_validacion)
    return pred, scores, pd.DataFrame(cortes)


def intervalos(y, pred):
    # Cada fila es un día y cada columna un horizonte horario.
    n = VENTANA
    k = math.ceil((n+1)*0.90)
    idx = pred.index
    test = idx[idx >= "2024-01-01"]
    origenes = test[::24]
    dias = idx[::24]
    dist = np.abs(y.loc[idx].to_numpy() - pred.to_numpy()).reshape(-1, 24)
    q = []
    for d in origenes:
        fin = dias.get_loc(d) - 1  # exclusivo; última fecha disponible = D-2
        assert dias[fin-1] == d-pd.Timedelta(days=2) and fin >= n
        q.append(np.partition(dist[fin-n:fin], k-1, axis=0)[k-1])
    m = pd.DataFrame({"real":y.loc[test], "pronostico":pred.loc[test],
                      "q_fija":np.tile(q[0], len(origenes)), "q_movil":np.ravel(q)})
    assert dias[0] == pd.Timestamp("2023-01-01") and dias[n-1] == pd.Timestamp("2023-12-30")
    return m
