import zipfile

import numpy as np
import pandas as pd
import pytest

from cargar_inec import MESES, ArchivoInvalido, cargar_archivo
from datos import cargar
from evaluar import DATOS
from pronosticar import PronosticoInvalido, verificar_historia

PAISES = ["Estados Unidos de América", "España", "Colombia", "Perú", "Chile", "Brasil", "Francia"]


def movimiento(anio, mes, nacionalidad, **cambios):
    fila = {"tip_movi": "Entrada", "tip_naci": "Extranjero", "anio_movi": anio, "mes_movi": mes,
            "via_tran": "Vía Aérea", "can_jefm": "Guayaquil", "pais_res": "Panamá", "nac_migr": nacionalidad}
    return fila | cambios


def archivo(ruta, anio, meses=MESES, quitar=()):
    filas = [movimiento(anio, m.capitalize(), p) for m in meses for p in PAISES]
    filas += [movimiento(anio, meses[0].capitalize(), "España", **c) for c in (
        {"tip_movi": "Salida"}, {"tip_naci": "Ecuatoriano"}, {"via_tran": "Vía terrestre"},
        {"can_jefm": "Quito"}, {"pais_res": "Ecuador"}, {"pais_res": None})]
    pd.DataFrame(filas).drop(columns=list(quitar)).to_csv(ruta, index=False)
    return ruta


def test_agrega_el_anio_siguiente(tmp_path):
    informe = cargar_archivo(archivo(tmp_path / "a.csv", 2026), DATOS, tmp_path / "serie.xlsx")
    antes, despues = cargar(DATOS), cargar(tmp_path / "serie.xlsx")
    pd.testing.assert_frame_equal(antes, despues.loc[:antes.index[-1]])
    assert len(despues) == len(antes) + 12
    assert despues.loc["2026-01", ["S0", "S1", "S2", "S3", "S4", "S5"]].tolist() == [7, 1, 1, 1, 1, 3]
    assert informe["embudo"]["no_residentes"] == 84
    assert informe["sin_residencia"] == 1


def test_lee_el_zip_dentro_de_otro_zip(tmp_path):
    archivo(tmp_path / "a.csv", 2026)
    for origen, destino in (("a.csv", "b.zip"), ("b.zip", "c.zip")):
        with zipfile.ZipFile(tmp_path / destino, "w") as z:
            z.write(tmp_path / origen, origen)
    assert cargar_archivo(tmp_path / "c.zip", DATOS, tmp_path / "serie.xlsx")["anio"] == 2026


@pytest.mark.parametrize("anio, opciones, mensaje", [
    (2026, {"quitar": ["pais_res"]}, "Faltan columnas del INEC: pais_res"),
    (2026, {"meses": MESES[:10]}, "noviembre, diciembre"),
    (2028, {}, "Se puede reemplazar 2025 o agregar 2026"),
])
def test_archivo_invalido_no_guarda_nada(tmp_path, anio, opciones, mensaje):
    with pytest.raises(ArchivoInvalido, match=mensaje):
        cargar_archivo(archivo(tmp_path / "a.csv", anio, **opciones), DATOS, tmp_path / "serie.xlsx")
    assert [p.name for p in tmp_path.iterdir()] == ["a.csv"]


def test_historia_con_huecos_no_se_pronostica():
    datos = cargar(DATOS)
    assert verificar_historia(datos) == 2025
    with pytest.raises(PronosticoInvalido, match="año completo"):
        verificar_historia(datos.iloc[:-1])
    datos.loc["2023-05"] = np.nan
    with pytest.raises(PronosticoInvalido, match="2023-05"):
        verificar_historia(datos)
