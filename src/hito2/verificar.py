"""Contraste de los resultados a partir de los archivos exportados, sin reentrenar."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import pandas as pd
from datos import ROOT, RAW, entradas, festivos
from evaluacion import diagnostico


def verificar(out, raw=RAW):
    def leer(name, **kwargs):
        return pd.read_csv(out/(name+".csv"), **kwargs)
    def serie(name):
        return leer(name, index_col="inicio", parse_dates=["inicio"])
    fuentes = leer("fuentes")
    assert len(fuentes) == 96
    for f in fuentes.itertuples():
        assert hashlib.sha256((raw/f.archivo).read_bytes()).hexdigest() == f.sha256
    y = serie("serie").MWh
    assert len(y) == 70128 and y.index.is_unique and (y>0).all()
    assert (y.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()
    p = serie("pronosticos_desde_2023")
    m = leer("metricas_global").set_index("modelo")
    pred = leer("predicciones", parse_dates=["inicio"])
    assert set(m.index) == {"Semanal","Ridge","Árboles"} and len(pred) == 3*17544
    np.testing.assert_allclose(p.Semanal, y.shift(168).loc[p.index])
    np.testing.assert_allclose(p.real, y.loc[p.index])
    for col in m.index:
        df = pred[pred.modelo==col].set_index("inicio")
        assert df.index.equals(y.loc["2024":].index)
        np.testing.assert_allclose(df.real,y.loc[df.index])
        np.testing.assert_allclose(df.pronostico,p.loc[df.index,col])
        e = df.real - df.pronostico
        correctos = [e.abs().mean(), (e.pow(2).mean())**.5, 100*e.abs().sum()/df.real.sum()]
        np.testing.assert_allclose(m.loc[col,["MAE","RMSE","WAPE"]].astype(float), correctos)
        err = (p.real-p[col]).abs().to_numpy().reshape(-1,24)
        # Ordenación completa alternativa, desplazada dos días para cada horizonte.
        fijo = np.sort(err[:364], axis=0)[328]
        movil = np.array([np.sort(err[i:i+364],axis=0)[328] for i in range(731)])
        for modo, q in [("fija",np.tile(fijo,731)),("movil",movil.ravel())]:
            np.testing.assert_allclose(df["q_"+modo], q, atol=1e-7)
            low, high = df.pronostico-q, df.pronostico+q
            cob = df.real.between(low, high).mean()*100
            ancho = high-low
            score = ancho+20*((low-df.real).clip(lower=0)+(df.real-high).clip(lower=0))
            np.testing.assert_allclose([cob,ancho.mean(),score.mean()],
                                       [m.loc[col,k+"_"+modo] for k in ("cob","ancho","IS")])
    # Perturbar D-1 y el futuro no debe alterar las entradas ni señales del día D.
    d = pd.Timestamp("2024-07-12")
    alterada = y.copy()
    alterada.loc[d-pd.Timedelta(days=1):] *= 10
    idx = pd.date_range(d, periods=24, freq="h")
    pd.testing.assert_frame_equal(entradas(y).loc[idx], entradas(alterada).loc[idx])
    cols = ["nivel_pct","perfil_pct","aviso"]
    pd.testing.assert_series_equal(diagnostico(y)[0].loc[d,cols],diagnostico(alterada)[0].loc[d,cols])
    assert pd.Timestamp("2024-01-08").date() in festivos(2024)
    assert pd.Timestamp("2024-01-06").date() not in festivos(2024)
    assert pd.Timestamp("2025-04-18").date() in festivos(2025)
    print("Verificados 96 archivos, continuidad, rezagos, límites de información, 52.632 predicciones, radios y métricas globales.")


if __name__ == "__main__":
    verificar(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"reports/hito2",
              Path(sys.argv[2]) if len(sys.argv)>2 else RAW)
