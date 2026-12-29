import csv
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AZUL = "#1f5fbf"
GRIS = "#6b7280"
TINTA = "#1b2430"
COLUMNAS = ["Mes", "h", "Pronóstico", "Mín. 80 %", "Máx. 80 %", "Mín. 95 %", "Máx. 95 %", "Año anterior", "Diferencia"]
CLAVES = ["mes", "h", "valor", "li80", "ls80", "li95", "ls95", "anterior", "diferencia"]


def miles(v):
    return f"{v:,.0f}".replace(",", ".")


def notas(p, serie):
    aviso = [serie["aviso"]] if serie["aviso"] else []
    return aviso + p["advertencias"] + [f"Fuente: {p['fuente']}", f"Generado: {p['generado']}. Versión {p['version']}."]


def exportar_csv(p, serie, destino):
    with open(destino, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Serie", "Modelo", *COLUMNAS])
        for fila in serie["pronostico"]:
            w.writerow([f"{serie['id']} {serie['nombre']}", serie["modelo"], *(fila[c] for c in CLAVES)])
        w.writerow([])
        w.writerows([n] for n in notas(p, serie))


def exportar_pdf(p, serie, destino):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(.08, .945, "Pronóstico de entradas de extranjeros no residentes", size=15, weight="bold", color=TINTA)
    fig.text(.08, .922, f"Aeropuerto José Joaquín de Olmedo, Guayaquil. Abril a diciembre de {p['corte'] + 1}", size=10, color=GRIS)
    fig.text(.08, .888, f"{serie['id']} {serie['nombre']}  |  Modelo: {serie['modelo']}", size=11, color=TINTA)

    historia = pd.DataFrame(serie["historia"]).tail(36)
    pron = pd.DataFrame(serie["pronostico"])
    x_h, x_p = pd.to_datetime(historia.mes), pd.to_datetime(pron.mes)
    ax = fig.add_axes([.11, .58, .81, .28])
    ax.fill_between(x_p, pron.li95, pron.ls95, color=AZUL, alpha=.14, lw=0, label="Intervalo 95 %")
    ax.fill_between(x_p, pron.li80, pron.ls80, color=AZUL, alpha=.28, lw=0, label="Intervalo 80 %")
    ax.plot(x_h, historia.valor, color=GRIS, lw=1.6, label="Observado")
    ax.plot(x_p, pron.valor, color=AZUL, lw=2, marker="o", ms=4, label="Pronóstico")
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(lambda v, _: miles(v))
    ax.set_ylabel("Entradas por mes", color=GRIS, size=9)
    ax.tick_params(labelsize=8, colors=GRIS)
    ax.grid(axis="y", color="#e5e7eb", lw=.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(ncol=4, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.1))

    ax = fig.add_axes([.08, .28, .84, .23])
    ax.axis("off")
    celdas = [[f["mes"], f["h"], *(miles(f[c]) for c in CLAVES[2:])] for f in serie["pronostico"]]
    tabla = ax.table(celdas, colLabels=COLUMNAS, loc="center", cellLoc="right", bbox=[0, 0, 1, 1])
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(8)
    for (fila, _), celda in tabla.get_celld().items():
        celda.set_edgecolor("#d1d5db")
        celda.set_linewidth(.5)
        celda.visible_edges = "B"
        if fila == 0:
            celda.set_text_props(weight="bold")

    y = .245
    for nota in notas(p, serie):
        lineas = textwrap.wrap(nota, 112)
        fig.text(.08, y, "\n".join(lineas), size=8, color=TINTA, va="top", linespacing=1.4)
        y -= .015 * len(lineas) + .007
    fig.savefig(destino, format="pdf")
    plt.close(fig)
