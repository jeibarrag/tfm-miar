"""Reconstrucción horaria y calendario nacional colombiano. Sin acceso de red por defecto."""
import calendar
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from dateutil.easter import easter

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/xm"
URL = "https://servapibi.xm.com.co/hourly"
REZAGOS = (2, 3, 7, 14, 21, 28)


def meses():
    for year in range(2018, 2026):
        for month in range(1, 13):
            last = calendar.monthrange(year, month)[1]
            key = f"{year}-{month:02d}"
            yield f"xm_DemaReal_{year}_{month:02d}.json", dict(
                MetricId="DemaReal", Entity="Sistema", StartDate=key+"-01", EndDate=f"{key}-{last}")


def descargar(destino):
    """Consulta opcional. Nunca sobrescribe el corte de referencia."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=False)
    for name, payload in meses():
        req = Request(URL, json.dumps(payload).encode(), {"Content-Type": "application/json"})
        with urlopen(req, timeout=60) as response:
            raw = response.read()
        if not json.loads(raw)["Items"]:
            raise ValueError(name)
        (destino/name).write_bytes(raw)


def cargar(folder=RAW):
    filas, fuentes = [], []
    for name, payload in meses():
        data = (folder/name).read_bytes()
        obj = json.loads(data)
        if obj["Metric"]["Id"] != "DemaReal":
            raise ValueError(name)
        fuentes.append(dict(archivo=name, sha256=hashlib.sha256(data).hexdigest(), **payload))
        for dia in obj["Items"]:
            fecha = dia["Date"][:10]
            if not payload["StartDate"] <= fecha <= payload["EndDate"]:
                raise ValueError(fecha)
            entidad, = dia["HourlyEntities"]
            if entidad["Id"] != "Sistema":
                raise ValueError(entidad["Id"])
            for h in range(24):
                filas.append((f"{fecha} {h:02d}:00", float(entidad["Values"][f"Hour{h+1:02d}"])/1000))
    df = pd.DataFrame(filas, columns=["inicio", "MWh"]).sort_values("inicio")
    df.index = pd.to_datetime(df.pop("inicio"))
    esperado = pd.date_range("2018-01-01", "2025-12-31 23:00", freq="h")
    calidad = dict(horas=len(df), ausentes=len(esperado.difference(df.index)),
                   duplicadas=int(df.index.duplicated().sum()), no_finitas=int((~np.isfinite(df.MWh)).sum()),
                   no_positivas=int((df.MWh <= 0).sum()), zona="UTC-05:00", meses=len(fuentes))
    if not df.index.equals(esperado) or any(calidad[k] for k in ("no_finitas", "no_positivas")):
        raise ValueError(calidad)
    return df.MWh, pd.DataFrame(fuentes), calidad


def festivos(year):
    """Ley 51 de 1983, art. 1. Un conjunto evita contar dos veces las coincidencias."""
    fijos = {(1, 1), (5, 1), (7, 20), (8, 7), (12, 8), (12, 25)}
    moviles = {(1, 6), (3, 19), (6, 29), (8, 15), (10, 12), (11, 1), (11, 11)}
    pascua = easter(year)
    dias = {date(year, m, d) for m, d in fijos}
    dias.update(pascua + timedelta(days=k) for k in (-3, -2, 43, 64, 71))
    for m, d in moviles:
        fecha = date(year, m, d)
        dias.add(fecha + timedelta(days=(-fecha.weekday()) % 7))
    return dias


def calendario(t):
    fechas = pd.to_datetime(sorted(set.union(*(festivos(a) for a in range(2018, 2026)))))
    return pd.Series(t.normalize().isin(fechas), index=t, name="festivo")


def entradas(y):
    t = y.index
    fer = calendario(t)
    X = pd.DataFrame({f"d{k}": y.shift(k*24) for k in REZAGOS})
    X["festivo"] = fer.astype(float)
    X["festivo_semana_previa"] = X.festivo.shift(168)
    for v, periodo, name in [(t.dayofyear, 365.25, "anual"), (t.hour, 24, "diario")]:
        for f in (np.sin, np.cos):
            X[f"{name}_{f.__name__}"] = f(2*np.pi*v/periodo)
    for k in range(7):
        X[f"dia{k}"] = (t.weekday == k).astype(float)
    for k in range(24):
        X[f"hora{k}"] = (t.hour == k).astype(float)
        X[f"fin{k}"] = ((t.hour == k) & (t.weekday >= 5)).astype(float)
        X[f"fer{k}"] = ((t.hour == k) & fer).astype(float)
    X = X.iloc[24*max(REZAGOS):]
    assert np.isfinite(X.to_numpy()).all() and min(REZAGOS) >= 2
    return X


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("destino_nuevo", help="Directorio nuevo para la descarga opcional de XM")
    descargar(cli.parse_args().destino_nuevo)
