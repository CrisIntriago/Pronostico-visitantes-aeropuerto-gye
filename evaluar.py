import argparse
import json
import multiprocessing
import os
import time

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import mean_absolute_error

from datos import SERIES, Serie, cargar, es_pandemia
from modelos import REFERENCIAS, REJILLAS, entrenar, predecir_log, predecir_referencia

DATOS = "datos/serie_mensual_GYE.xlsx"
CORTES = [2022, 2023, 2024]
CORTES_SELECCION = [2022, 2023]
CORTE_FINAL = 2024
CORTE_EMISION = 2025
ORIGENES_VALIDACION = [2017, 2018]
ORIGENES_RESIDUOS = [2014, 2015, 2016, 2017, 2018]
ORIGENES = ORIGENES_RESIDUOS + [2022, 2023, 2024]
NIVELES = [(.10, "li80"), (.90, "ls80"), (.025, "li95"), (.975, "ls95")]
CLAVE = ["origen", "mes", "h"]


def diciembre(anio):
    return pd.Period(f"{anio}-12", "M")


def previos(base, corte):
    return base + [a for a in ORIGENES if 2022 <= a < corte]


def grupo_h(h):
    return "4-6" if h <= 6 else "7-9" if h <= 9 else "10-12"


def correr(tarea):
    ruta, ser, nombre, p, anio, vida_media = tarea
    tf.config.threading.set_intra_op_parallelism_threads(1)
    tf.config.threading.set_inter_op_parallelism_threads(1)
    inicio = time.time()
    s = Serie(cargar(ruta)[ser])
    prueba = s.tabla([diciembre(anio)])
    epocas, filas = None, None
    if nombre in REFERENCIAS:
        log_hat = predecir_referencia(nombre, prueba)
    else:
        tabla = s.entrenamiento(diciembre(anio))
        modelo, epocas = entrenar(nombre, p, tabla, vida_media)
        log_hat, filas = predecir_log(modelo, prueba), len(tabla)
    return prueba[["mes", "h", "y"]].assign(
        serie=ser, modelo=nombre, hiper=json.dumps(p), origen=anio, yhat=np.exp(log_hat),
        epocas=epocas, filas=filas, segundos=round(time.time() - inicio, 1))


def todas_las_predicciones(ruta, vida_media=None):
    configs = [(n, p) for n, r in REJILLAS.items() for p in r] + [(n, {}) for n in REFERENCIAS]
    tareas = [(ruta, ser, n, p, a, vida_media) for n, p in configs for ser in SERIES for a in ORIGENES]
    partes = []
    with multiprocessing.get_context("spawn").Pool(min(4, os.cpu_count())) as pool:
        for i, d in enumerate(pool.imap_unordered(correr, tareas), 1):
            partes.append(d)
            if i % 50 == 0:
                print(f"{i} de {len(tareas)} ajustes", flush=True)
    return pd.concat(partes, ignore_index=True).sort_values(["serie", "modelo", "hiper", "origen", "h"])


def elegir_hiper(todas, corte):
    d = todas[todas.origen.isin(previos(ORIGENES_VALIDACION, corte))]
    mae = (d.y - d.yhat).abs().groupby([d.serie, d.modelo, d.hiper]).mean().rename("MAE_validacion").reset_index()
    return mae.loc[mae.groupby(["serie", "modelo"]).MAE_validacion.idxmin()].assign(corte=corte)


def restar(partes, col):
    return partes["S0"][col] - sum(partes[k][col] for k in ["S1", "S2", "S3", "S4"])


def serie_s5(d):
    partes = {s: x.set_index(CLAVE) for s, x in d.groupby("serie")}
    return pd.DataFrame({"y": restar(partes, "y"), "yhat": restar(partes, "yhat")}).dropna().reset_index().assign(serie="S5")


def poner_intervalos(pron, historia):
    log_error = np.log(historia.y) - np.log(historia.yhat)
    grupos = log_error.groupby(historia.h.map(grupo_h))
    for q, col in NIVELES:
        pron[col] = pron.yhat * np.exp(pron.h.map(grupo_h).map(grupos.quantile(q)))
    return pron


def predicciones_por_corte(todas, hiper):
    salida = []
    for corte in CORTES:
        h = hiper[hiper.corte == corte][["serie", "modelo", "hiper"]]
        d = todas.merge(h, on=["serie", "modelo", "hiper"])
        for (ser, mod), x in d.groupby(["serie", "modelo"]):
            pron = x[x.origen == corte].copy()
            salida.append(poner_intervalos(pron, x[x.origen.isin(previos(ORIGENES_RESIDUOS, corte))]).assign(corte=corte))
    return pd.concat(salida, ignore_index=True)


def predicciones_s5(todas, hiper, elegido):
    salida = []
    for corte in CORTES:
        h = hiper[hiper.corte == corte][["serie", "modelo", "hiper"]]
        d = todas.merge(h, on=["serie", "modelo", "hiper"])
        casos = {"Elegidos": d[d.modelo == d.serie.map(elegido)]}
        casos.update({r: d[d.modelo == r] for r in REFERENCIAS})
        for nombre, x in casos.items():
            s5 = serie_s5(x)
            pron = s5[s5.origen == corte].copy()
            salida.append(poner_intervalos(pron, s5[s5.origen.isin(previos(ORIGENES_RESIDUOS, corte))])
                          .assign(corte=corte, modelo=nombre))
    return pd.concat(salida, ignore_index=True)


def escala(y, corte):
    d = np.array([y[t] - y[t - 12] for t in y.index if t <= diciembre(corte) and t - 12 >= y.index[0]
                  and not es_pandemia(t) and not es_pandemia(t - 12)])
    return np.abs(d).mean(), np.sqrt((d ** 2).mean())


def interval_score(d, li, ls, alfa):
    return ((d[ls] - d[li]) + 2 / alfa * (d[li] - d.y).clip(lower=0) + 2 / alfa * (d.y - d[ls]).clip(lower=0)).mean()


def metricas(pred, datos, bloques):
    ing = pred[pred.modelo == "Ingenua"].set_index(["serie", "corte", "h"]).yhat
    filas = []
    for bloque, cortes in bloques.items():
        for (ser, mod), d in pred[pred.corte.isin(cortes)].groupby(["serie", "modelo"]):
            e = (d.y - d.yhat).abs()
            e_ing = (d.y - ing.reindex(pd.MultiIndex.from_frame(d[["serie", "corte", "h"]])).to_numpy()).abs()
            por_corte = [(x, *escala(datos[ser], c)) for c, x in d.groupby("corte")]
            filas.append({
                "bloque": bloque, "serie": ser, "modelo": mod, "pares": len(d),
                "MAE": mean_absolute_error(d.y, d.yhat), "MAE_ingenua": e_ing.mean(),
                "MAE_relativo": e.mean() / e_ing.mean(), "pares_ganados": int((e < e_ing).sum()),
                "MASE": np.mean([(x.y - x.yhat).abs().mean() / a for x, a, _ in por_corte]),
                "RMSSE": np.mean([np.sqrt(((x.y - x.yhat) ** 2).mean()) / r for x, _, r in por_corte]),
                "cob80": d.y.between(d.li80, d.ls80).mean(), "cob95": d.y.between(d.li95, d.ls95).mean(),
                "IS80": interval_score(d, "li80", "ls80", .2), "IS95": interval_score(d, "li95", "ls95", .05)})
    return pd.DataFrame(filas)


def elegir_modelo(res):
    d = res[(res.bloque == "seleccion") & res.modelo.isin(REJILLAS)]
    return d.loc[d.groupby("serie").MAE.idxmin()].set_index("serie").modelo.to_dict()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default=DATOS)
    ap.add_argument("--salida", default="resultados")
    ap.add_argument("--vida-media", type=float, default=None)
    ap.add_argument("--reusar", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    datos = cargar(a.datos)

    crudo = f"{a.salida}/predicciones_todas.csv"
    if not a.reusar:
        todas_las_predicciones(a.datos, a.vida_media).to_csv(crudo, index=False)
    todas = pd.read_csv(crudo)

    hiper = pd.concat([elegir_hiper(todas, c) for c in CORTES + [CORTE_EMISION]], ignore_index=True)
    hiper = hiper.merge(todas[["serie", "modelo", "hiper", "origen", "epocas", "filas"]].drop_duplicates(),
                        left_on=["serie", "modelo", "hiper", "corte"],
                        right_on=["serie", "modelo", "hiper", "origen"], how="left").drop(columns="origen")
    hiper.to_csv(f"{a.salida}/hiperparametros.csv", index=False)

    bloques = {"seleccion": CORTES_SELECCION, "prueba_final": [CORTE_FINAL], "tres_cortes": CORTES}
    bloques.update({f"corte_{c}": [c] for c in CORTES})
    pred = predicciones_por_corte(todas, hiper)
    elegido = elegir_modelo(metricas(pred, datos, bloques))
    pred = pd.concat([pred, predicciones_s5(todas, hiper, elegido)], ignore_index=True)
    res = metricas(pred, datos, bloques)

    cols = ["serie", "modelo", "corte", "mes", "h", "y", "yhat", "li80", "ls80", "li95", "ls95"]
    pred[cols].sort_values(["serie", "modelo", "corte", "h"]).to_csv(f"{a.salida}/predicciones.csv", index=False)
    res.to_csv(f"{a.salida}/metricas.csv", index=False)

    filas = []
    for ser, mod in elegido.items():
        m = res[(res.serie == ser) & (res.modelo == mod)].set_index("bloque")
        filas.append({"serie": ser, "modelo": mod, "MAE_seleccion": m.MAE["seleccion"],
                      "relativo_seleccion": m.MAE_relativo["seleccion"], "MAE_final": m.MAE["prueba_final"],
                      "relativo_final": m.MAE_relativo["prueba_final"],
                      "supera_ingenua": bool(m.MAE_relativo["seleccion"] < 1)})
    sel = pd.DataFrame(filas)
    sel.to_csv(f"{a.salida}/seleccion.csv", index=False)
    print(sel.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
