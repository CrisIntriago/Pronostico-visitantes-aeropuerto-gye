import numpy as np
import pandas as pd
import pytest
from sklearn.neighbors import KNeighborsRegressor

from datos import Serie, cargar, es_pandemia
from evaluar import DATOS, diciembre
from modelos import (REJILLAS, KnnPonderado, abrir, entrenar, guardar, pesos_recientes, predecir_log,
                     separar_por_tiempo)
from pronosticar import PronosticoInvalido, validar


@pytest.fixture(scope="module")
def datos():
    return cargar(DATOS)


def pronostico(s0):
    filas = []
    for m in range(4, 13):
        valores = {"S0": s0, "S1": 100.0, "S2": 50.0, "S3": 50.0, "S4": 20.0}
        valores["S5"] = s0 - 220.0
        filas += [{"serie": s, "mes": f"2026-{m:02d}", "yhat": v, "li95": v * .7, "li80": v * .8,
                   "ls80": v * 1.2, "ls95": v * 1.3} for s, v in valores.items()]
    return pd.DataFrame(filas)


def test_s5_negativo_no_se_publica():
    with pytest.raises(PronosticoInvalido, match="S1 a S4 suman más que S0"):
        validar(pronostico(200.0))


def test_pronostico_coherente_se_publica():
    validar(pronostico(300.0))


def test_entrenamiento_no_usa_el_futuro(datos):
    corte = diciembre(2022)
    normal = Serie(datos["S0"]).entrenamiento(corte)
    alterada = datos["S0"].copy()
    alterada.loc[corte + 1:] = 999999.0
    pd.testing.assert_frame_equal(normal, Serie(alterada).entrenamiento(corte))
    pd.testing.assert_frame_equal(Serie(datos["S0"]).tabla([corte]).drop(columns=["y", "z"]),
                                  Serie(alterada).tabla([corte]).drop(columns=["y", "z"]))
    assert normal.mes.max() <= corte
    assert not normal.mes.map(es_pandemia).any()


def test_validacion_posterior_al_entrenamiento(datos):
    tabla = Serie(datos["S0"]).entrenamiento(diciembre(2024))
    entren, valid = separar_por_tiempo(tabla)
    assert entren.mes.max() < valid.mes.min()
    assert len(entren) + len(valid) == len(tabla)


@pytest.mark.parametrize("nombre", ["Lineal", "kNN", "RandomForest", "GradientBoosting"])
def test_guardar_y_abrir_da_lo_mismo(datos, tmp_path, nombre):
    s = Serie(datos["S4"])
    modelo, _ = entrenar(nombre, REJILLAS[nombre][0], s.entrenamiento(diciembre(2014)))
    prueba = s.tabla([diciembre(2014)])
    guardar(modelo, {}, tmp_path)
    otro, _ = abrir(tmp_path)
    np.testing.assert_allclose(predecir_log(modelo, prueba), predecir_log(otro, prueba), rtol=1e-6)


def test_pesos_recientes(datos):
    tabla = Serie(datos["S0"]).entrenamiento(diciembre(2024))
    w = pd.Series(pesos_recientes(tabla, 3), index=tabla.mes).groupby(level=0).first()
    assert w[pd.Period("2024-12", "M")] / w[pd.Period("2018-12", "M")] == pytest.approx(4)
    assert (pesos_recientes(tabla, None) == 1).all()


def test_knn_ponderado_sin_pesos_es_knn(datos):
    x = np.random.default_rng(42).normal(size=(60, 3))
    normal = KNeighborsRegressor(n_neighbors=5).fit(x, x[:, 0]).predict(x[:10])
    np.testing.assert_allclose(KnnPonderado(n_neighbors=5).fit(x, x[:, 0]).predict(x[:10]), normal)
