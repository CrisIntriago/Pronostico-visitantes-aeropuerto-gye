import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = sys.argv[1] if len(sys.argv) > 1 else "resultados"
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
AZUL, NARANJA, VERDE = "#257de0", "#f47230", "#00b894"
NOMBRE = {"Lineal": "Regresión lineal", "kNN": "kNN", "RandomForest": "Random forest",
          "GradientBoosting": "Gradient boosting", "MLP": "MLP", "PromedioMes": "Promedio del mismo mes"}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False})


def pronosticos_s0():
    p = pd.read_csv(f"{R}/predicciones.csv")
    p = p[p.serie == "S0"]
    mod = pd.read_csv(f"{R}/seleccion.csv").set_index("serie").modelo["S0"]
    fig, ejes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    for a, (corte, d) in zip(ejes, p.groupby("corte")):
        e = d[d.modelo == mod].sort_values("h")
        i = d[d.modelo == "Ingenua"].sort_values("h")
        a.fill_between(e.h, e.li80, e.ls80, color=NARANJA, alpha=.15, lw=0, label="Intervalo del 80 %")
        a.plot(e.h, e.y, color=TXT, lw=2, label="Real")
        a.plot(i.h, i.yhat, color=AZUL, lw=2, marker="o", ms=5, label="Ingenua")
        a.plot(e.h, e.yhat, color=NARANJA, lw=2, marker="s", ms=5, label=f"{NOMBRE[mod]} (elegido)")
        a.set_title(f"Corte {corte}, prueba {corte + 1}", color=TXT, fontsize=10, loc="left")
        a.set_xticks(range(4, 13), list("AMJJASOND"))
        a.grid(axis="y", color=GRID, lw=.8)
    ejes[0].set_ylabel("Entradas al mes, S0")
    ejes[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f} mil"))
    fig.legend(*ejes[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(.5, 1.06))
    fig.tight_layout()
    fig.savefig(f"{R}/fig_s0_pronosticos.png", dpi=200, bbox_inches="tight")


def comparacion():
    m = pd.read_csv(f"{R}/metricas.csv")
    sel = pd.read_csv(f"{R}/seleccion.csv").set_index("serie").modelo
    series = ["S0", "S1", "S2", "S3", "S4"]
    titulos = ["S0 Total", "S1 Estados Unidos", "S2 España", "S3 Colombia", "S4 Chile"]
    fig, ejes = plt.subplots(1, 5, figsize=(13, 3.4), sharey=True)
    for a, s, t in zip(ejes, series, titulos):
        d = m[(m.serie == s)].pivot(index="modelo", columns="bloque", values="MAE_relativo").loc[list(NOMBRE)]
        for k, (col, color, marca) in {"Selección (18 meses)": ("seleccion", AZUL, "o"),
                                       "Prueba 2025 (9 meses)": ("prueba_final", NARANJA, "s")}.items():
            a.scatter(d[col], range(len(d)), color=color, marker=marca, s=45, label=k, zorder=3)
        a.axvline(1, color=TXT2, lw=1, ls="--", label="Igual a la ingenua")
        a.axhspan(list(NOMBRE).index(sel[s]) - .4, list(NOMBRE).index(sel[s]) + .4, color=VERDE, alpha=.15, lw=0, label="Elegido")
        a.set_title(t, color=TXT, fontsize=10, loc="left")
        a.set_yticks(range(len(d)), [NOMBRE[x] for x in d.index])
        a.grid(axis="x", color=GRID, lw=.8)
    ejes[0].invert_yaxis()
    ejes[2].set_xlabel("Error (MAE) dividido para el de la ingenua; menor que 1 es mejor")
    fig.legend(*ejes[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(.5, 1.06))
    fig.tight_layout()
    fig.savefig(f"{R}/fig_comparacion.png", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    pronosticos_s0()
    comparacion()
