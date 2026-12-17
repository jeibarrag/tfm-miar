"""Métricas puntuales, de intervalo y señales de variación independientes de los modelos."""
import numpy as np
import pandas as pd
from datos import calendario


def diagnostico(y):
    # Todos los cálculos se fechan en el día de emisión D, sin observar D ni D-1.
    dias = y.index[::24]
    perfiles = pd.DataFrame(y.to_numpy().reshape(-1, 24), index=dias)
    tot = perfiles.sum(axis=1)
    partes = perfiles.div(tot, axis=0)
    fer = calendario(dias)
    pares = ~(fer | fer.shift(28, fill_value=True))
    cambio = (100*(tot/tot.shift(28)-1)).where(pares)
    forma = 50*(partes-partes.shift(28)).abs().sum(axis=1).where(pares)
    s = pd.DataFrame({"pares":cambio.shift(2).rolling(14, min_periods=1).count(),
                      "nivel_pct":cambio.shift(2).rolling(14, min_periods=9).median(),
                      "perfil_pct":forma.shift(2).rolling(14, min_periods=9).median()})
    s.loc[:dias[42], ["nivel_pct","perfil_pct"]] = np.nan
    ref = s.loc["2018":"2021"].abs().quantile(.95)
    s["aviso_nivel"] = s.nivel_pct.abs() > ref.nivel_pct
    s["aviso_perfil"] = s.perfil_pct > ref.perfil_pct
    s["aviso"] = s.aviso_nivel | s.aviso_perfil
    s["valido"] = s.nivel_pct.notna()
    s["festivo"] = fer
    s["control"] = pd.NaT
    # Emparejamiento descriptivo con reemplazo. Nunca interviene en la predicción.
    for d in s.index[(dias.year>=2024) & s.aviso & ~fer]:
        cand = dias[(dias.year==d.year) & (dias.month==d.month) & (dias.weekday==d.weekday())
                    & ~fer & ~s.aviso & s.valido]
        if len(cand):
            s.loc[d, "control"] = cand[np.argmin(abs(cand-d))]
    return s, ref[["nivel_pct", "perfil_pct"]].to_dict()


def medidas(df):
    e = np.abs(df.real - df.pronostico)
    m = dict(n=len(e), MAE=e.mean(), RMSE=np.sqrt(np.mean(e**2)), WAPE=100*e.sum()/df.real.sum())
    for tipo in ("fija", "movil"):
        q = df["q_"+tipo]
        m["cob_"+tipo] = 100*(e<=q).mean()
        m["ancho_"+tipo] = (2*q).mean()
        m["IS_"+tipo] = (2*q+20*(e-q).clip(lower=0)).mean()
    return m


def evaluar(pred, avisos):
    filas = []
    for modelo, df in pred.items():
        def registrar(tipo, periodo, bloque):
            if len(bloque):
                filas.append(dict(modelo=modelo, corte=tipo, periodo=periodo, **medidas(bloque)))
        t = df.index
        registrar("global", "2024-2025", df)
        for tipo, grupos in [("año", t.year), ("mes", t.strftime("%Y-%m")), ("horizonte", t.hour+1),
                              ("festivo", calendario(t)), ("festivo_d7", calendario(t-pd.Timedelta(days=7)).values)]:
            for k, g in df.groupby(grupos):
                registrar(tipo, str(k), g)
        matched = avisos.dropna(subset=["control"])
        for tipo, fechas in [("aviso", matched.index), ("control", matched.control)]:
            horas = pd.DatetimeIndex([d+pd.Timedelta(hours=h) for d in fechas for h in range(24)])
            registrar("pares", tipo, df.loc[horas])
    return pd.DataFrame(filas)
