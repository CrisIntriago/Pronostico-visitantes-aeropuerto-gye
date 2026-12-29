import itertools
import json
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import joblib
import keras
import numpy as np
import tensorflow as tf
from keras import layers, regularizers
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from datos import VARIABLES

SEMILLA = 42
EPOCAS_MAX = 1000
PACIENCIA = 30
LOTE = 32
FRACCION_VALIDACION = 0.15


def rejilla(**opciones):
    return [dict(zip(opciones, v)) for v in itertools.product(*opciones.values())]


REJILLAS = {
    "Lineal": [{"l1": 0.0, "l2": 1e-4}, {"l1": 0.0, "l2": 1e-2}, {"l1": 1e-4, "l2": 0.0}, {"l1": 1e-2, "l2": 0.0}],
    "kNN": rejilla(n_neighbors=[5, 10, 20]),
    "RandomForest": rejilla(n_estimators=[300], max_depth=[4, 8], min_samples_leaf=[5]),
    "GradientBoosting": rejilla(n_estimators=[100, 300], max_depth=[2, 3], learning_rate=[0.05]),
    "MLP": rejilla(capas=[[16], [32, 16]], l2=[1e-4, 1e-2]),
}
REFERENCIAS = ["Ingenua", "PromedioMes"]
EN_KERAS = ["Lineal", "MLP"]


def separar_por_tiempo(tabla):
    conteo = tabla.groupby("mes").size().sort_index(ascending=False).cumsum()
    inicio = conteo[conteo >= FRACCION_VALIDACION * len(tabla)].index[0]
    return tabla[tabla["mes"] < inicio], tabla[tabla["mes"] >= inicio]


def lotes(tabla, mezclar):
    x = tabla[VARIABLES].to_numpy("float32")
    z = tabla["z"].to_numpy("float32")
    d = tf.data.Dataset.from_tensor_slices((x, z)).cache()
    if mezclar:
        d = d.shuffle(len(tabla), seed=SEMILLA)
    return d.batch(LOTE if mezclar else 256)


def construir_red(p, tabla):
    keras.utils.set_random_seed(SEMILLA)
    capas = p.get("capas", [])
    reg = regularizers.L1L2(l1=p.get("l1", 0.0), l2=p["l2"])
    norm = layers.Normalization()
    norm.adapt(tabla[VARIABLES].to_numpy("float32"))
    red = keras.Sequential([keras.Input(shape=(len(VARIABLES),)), norm])
    for n in capas:
        red.add(layers.Dense(n, activation="relu", kernel_regularizer=reg))
    red.add(layers.Dense(1, kernel_regularizer=reg))
    red.compile(optimizer=keras.optimizers.Adam(1e-3 if capas else 1e-2), loss="mse")
    return red


def entrenar_red(p, tabla):
    entren, valid = separar_por_tiempo(tabla)
    parar = keras.callbacks.EarlyStopping(monitor="val_loss", patience=PACIENCIA)
    hist = construir_red(p, entren).fit(lotes(entren, True), validation_data=lotes(valid, False),
                                        epochs=EPOCAS_MAX, shuffle=False, callbacks=[parar], verbose=0)
    epocas = int(np.argmin(hist.history["val_loss"])) + 1
    red = construir_red(p, tabla)
    red.fit(lotes(tabla, True), epochs=epocas, shuffle=False, verbose=0)
    return red, epocas


def construir_sklearn(nombre, p):
    if nombre == "kNN":
        return make_pipeline(StandardScaler(), KNeighborsRegressor(**p))
    if nombre == "RandomForest":
        return RandomForestRegressor(random_state=SEMILLA, **p)
    return GradientBoostingRegressor(random_state=SEMILLA, **p)


def entrenar(nombre, p, tabla):
    if nombre in EN_KERAS:
        return entrenar_red(p, tabla)
    return construir_sklearn(nombre, p).fit(tabla[VARIABLES].to_numpy(), tabla["z"].to_numpy()), None


def predecir_log(modelo, tabla):
    x = tabla[VARIABLES].to_numpy()
    if isinstance(modelo, keras.Model):
        z = modelo.predict(x.astype("float32"), verbose=0).ravel()
    else:
        z = modelo.predict(x)
    return z + tabla["log_nivel"].to_numpy()


def predecir_referencia(nombre, tabla):
    return (tabla["s12" if nombre == "Ingenua" else "sprom"] + tabla["log_nivel"]).to_numpy()


def guardar(modelo, ficha, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    if isinstance(modelo, keras.Model):
        ficha["archivo"] = "modelo.keras"
        modelo.save(f"{carpeta}/modelo.keras")
    else:
        ficha["archivo"] = "modelo.joblib"
        joblib.dump(modelo, f"{carpeta}/modelo.joblib")
    with open(f"{carpeta}/ficha.json", "w") as f:
        json.dump(ficha, f, indent=2, ensure_ascii=False)


def abrir(carpeta):
    with open(f"{carpeta}/ficha.json") as f:
        ficha = json.load(f)
    ruta = f"{carpeta}/{ficha['archivo']}"
    return (keras.models.load_model(ruta) if ruta.endswith(".keras") else joblib.load(ruta)), ficha
