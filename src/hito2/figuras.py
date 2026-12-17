"""Gráficos de la memoria. Datos en horas locales de Colombia."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
import pandas as pd

AZUL, NARANJA, VERDE = "#214E70", "#BB4D19", "#007C73"


def formato(ax, unidad):
    ax.set_ylabel(unidad)
    ax.grid(axis="y", color="#D6DEE3", linewidth=.7)
    ax.set_axisbelow(True)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#8A989F")
    ax.tick_params(length=0, pad=5)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))


def dibujar(y, perfil, metricas, out):
    plt.rcParams.update({"font.size":10, "text.color":"#1E303B","axes.labelcolor":"#1E303B"})
    def save(fig, name):
        fig.savefig(out/(name+".png"), dpi=220, facecolor="white")
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.4,2.65), layout="constrained")
    m = y.resample("MS").mean()
    ax.plot(m, color=AZUL, lw=2.2)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(m.index.min(), m.index.max())
    ax.scatter(pd.Timestamp("2020-04-01"), m["2020-04-01"], c=NARANJA, zorder=3)
    ax.annotate("Abril de 2020", (pd.Timestamp("2020-04-01"), m["2020-04-01"]),
                xytext=(12,3), textcoords="offset points", color=NARANJA)
    formato(ax, "Media horaria (MWh)")
    save(fig, "01_mensual")

    fig, ax = plt.subplots(figsize=(7.4,3.05), layout="constrained")
    for nombre, color, ls in zip(["Lunes a viernes","Fin de semana","Festivo"],
                                  [AZUL,VERDE,NARANJA], ["-","--","-."]):
        ax.plot(perfil[nombre], label=nombre, color=color, lw=2.3, ls=ls)
    ax.set_xticks([0,3,6,9,12,15,18,21,23])
    ax.set_xlabel("Hora de inicio del intervalo (UTC−5)")
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(.5,1), ncols=3)
    formato(ax,"Media horaria (MWh)")
    save(fig,"02_perfil")

    fig, ax = plt.subplots(figsize=(7.4,2.95), layout="constrained")
    a = metricas.query("corte == 'horizonte' and modelo == 'Árboles'")
    h = a.periodo.astype(int)
    ax.axhline(90, ls="--", color="#636D73", lw=1.3, label="Objetivo del 90 %")
    ax.plot(h,a.cob_fija, color=NARANJA, label="Fija", marker="o",ms=4)
    ax.plot(h,a.cob_movil, color=AZUL, label="Móvil", marker="s",ms=4)
    ax.set_xticks([1,3,6,9,12,15,18,21,24])
    ax.set_xlabel("Horizonte horario (1 corresponde a 00–01 h)")
    ax.set_yticks([82,84,86,88,90,92])
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(.5,1), ncols=3)
    formato(ax, "Cobertura (%)")
    save(fig,"03_cobertura")
