import argparse
import hashlib
import json
import platform

import keras
import numpy as np
import pandas as pd
import sklearn
import tensorflow as tf

import evaluar as ev
from datos import NOMBRES, SERIES, VARIABLES, Serie, cargar
from modelos import SEMILLA, abrir, entrenar, guardar, predecir_log


class PronosticoInvalido(Exception):
    pass


def verificar_historia(datos):
    ultimo = datos.index[-1]
    if ultimo.month != 12:
        raise PronosticoInvalido(f"El último mes cargado es {ultimo}. Se necesita el año completo hasta diciembre.")
    esperados = pd.period_range(datos.index[0], ultimo, freq="M")
    faltan = esperados.difference(datos.dropna().index)
    if len(faltan):
        raise PronosticoInvalido(f"Faltan meses en la historia: {', '.join(map(str, faltan))}.")
    return ultimo.year


def validar(pron):
    if pron.duplicated(["serie", "mes"]).any() or set(pron.groupby("serie").size()) != {9} or pron.serie.nunique() != 6:
        raise PronosticoInvalido("Cada serie S0 a S5 debe tener nueve meses, de abril a diciembre.")
    if not np.isfinite(pron[["yhat", "li80", "ls80", "li95", "ls95"]].to_numpy()).all():
        raise PronosticoInvalido("Hay valores vacíos o infinitos.")
    malos = pron[pron.yhat < 0]
    if not malos.empty:
        detalle = "; ".join(f"{r.serie} {r.mes}: {r.yhat:.0f}" for r in malos.itertuples())
        raise PronosticoInvalido(f"S1 a S4 suman más que S0. No se publica. {detalle}")
    if not pron.li95.le(pron.li80).all() or not pron.ls80.le(pron.ls95).all():
        raise PronosticoInvalido("Los intervalos del 80 % deben quedar dentro de los del 95 %.")
    tabla = pron.pivot(index="mes", columns="serie", values="yhat")
    if not np.allclose(tabla["S0"], tabla[["S1", "S2", "S3", "S4", "S5"]].sum(axis=1)):
        raise PronosticoInvalido("S1 a S5 no suman S0.")


def emitir(ruta_datos, resultados, salida, modelos):
    datos = cargar(ruta_datos)
    corte = verificar_historia(datos)
    sel = pd.read_csv(f"{resultados}/seleccion.csv").set_index("serie")
    hip = pd.read_csv(f"{resultados}/hiperparametros.csv")
    hip = hip[hip.corte == min(corte, hip.corte.max())].set_index(["serie", "modelo"]).hiper
    todas = pd.read_csv(f"{resultados}/predicciones_todas.csv")
    with open(ruta_datos, "rb") as f:
        huella = hashlib.sha256(f.read()).hexdigest()

    fichas, partes, historias = {}, [], []
    for ser in SERIES:
        nombre, p = sel.modelo[ser], json.loads(hip[(ser, sel.modelo[ser])])
        s = Serie(datos[ser])
        tabla = s.entrenamiento(ev.diciembre(corte))
        modelo, epocas = entrenar(nombre, p, tabla)
        fichas[ser] = {
            "serie": ser, "nombre": NOMBRES[ser], "modelo": nombre, "hiperparametros": p, "epocas": epocas,
            "corte": f"{corte}-12", "variables": VARIABLES, "objetivo": "log(y) - log(nivel de 12 meses)",
            "normalizacion": "incluida en el archivo del modelo" if nombre in ("Lineal", "kNN", "MLP") else "no necesita",
            "filas_entrenamiento": len(tabla), "semilla": SEMILLA, "datos_sha256": huella,
            "MAE_seleccion": round(float(sel.MAE_seleccion[ser]), 1),
            "supera_ingenua_en_seleccion": bool(sel.supera_ingenua[ser]),
            "versiones": {"python": platform.python_version(), "tensorflow": tf.__version__,
                          "keras": keras.__version__, "scikit-learn": sklearn.__version__}}
        guardar(modelo, fichas[ser], f"{modelos}/{ser}")
        modelo, _ = abrir(f"{modelos}/{ser}")
        prueba = s.tabla([ev.diciembre(corte)])
        historia = todas[(todas.serie == ser) & (todas.modelo == nombre) & (todas.hiper == hip[(ser, nombre)])]
        historias.append(historia)
        pron = prueba[["mes", "h"]].assign(serie=ser, modelo=nombre, origen=corte, y=np.nan,
                                           yhat=np.exp(predecir_log(modelo, prueba)))
        partes.append(ev.poner_intervalos(pron, historia))

    pron = pd.concat(partes, ignore_index=True)
    w = {s: d.set_index(["mes", "h"]) for s, d in pron.groupby("serie")}
    s5 = pd.DataFrame({"yhat": ev.restar(w, "yhat")}).reset_index().assign(serie="S5", modelo="S0 - (S1+S2+S3+S4)")
    pron = pd.concat([pron, ev.poner_intervalos(s5, ev.serie_s5(pd.concat(historias)))], ignore_index=True)
    validar(pron)

    version = f"{corte}-12_" + hashlib.sha256(json.dumps(fichas, sort_keys=True).encode()).hexdigest()[:8]
    pron["mes"] = pron.mes.astype(str)
    pron["nombre"] = pron.serie.map(NOMBRES)
    pron["version"] = version
    pron["aviso"] = pron.serie.map(lambda s: "" if s == "S5" or sel.supera_ingenua[s]
                                   else "No supera a la ingenua en la selección")
    cols = ["version", "serie", "nombre", "modelo", "mes", "h", "yhat", "li80", "ls80", "li95", "ls95", "aviso"]
    pron[cols].round(1).to_csv(f"{salida}/pronostico_{corte + 1}.csv", index=False)
    with open(f"{modelos}/publicacion.json", "w") as f:
        json.dump({"version": version, "series": fichas}, f, indent=2, ensure_ascii=False)
    return pron[cols], version


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default=ev.DATOS)
    ap.add_argument("--resultados", default="resultados")
    ap.add_argument("--modelos", default="modelos_guardados")
    a = ap.parse_args()
    pron, version = emitir(a.datos, a.resultados, a.resultados, a.modelos)
    print(f"Versión publicada: {version}")
    print(pron[["serie", "modelo", "mes", "yhat", "li80", "ls80"]].round(0).to_string(index=False))


if __name__ == "__main__":
    main()
