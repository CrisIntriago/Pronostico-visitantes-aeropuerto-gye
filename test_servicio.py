import json

import pandas as pd
import pytest

import servicio
from cargar_inec import ArchivoInvalido
from pronosticar import PronosticoInvalido
from test_cargar import archivo


@pytest.fixture
def estado(tmp_path):
    ruta = str(tmp_path / "estado")
    servicio.iniciar(ruta)
    return ruta


def publicacion(estado):
    with open(f"{estado}/publicacion.json", encoding="utf-8") as f:
        return json.load(f)


def test_inicia_con_el_pronostico_publicado(estado):
    p = publicacion(estado)
    assert servicio.resumen(estado)["pronostico"]["vigente"]
    assert list(p["series"]) == ["S0", "S1", "S2", "S3", "S4", "S5"]
    for s in p["series"].values():
        assert [f["mes"] for f in s["pronostico"]] == [f"2026-{m:02d}" for m in range(4, 13)]
        assert sum(m["elegido"] for m in s["comparacion"]) == 1
        assert not any(m["elegido"] for m in s["comparacion"] if not m["compite"])


def test_datos_nuevos_dejan_el_pronostico_sin_vigencia(estado, tmp_path):
    r = servicio.cargar_anio(estado, archivo(tmp_path / "a.csv", 2026), "a.csv", "provisional", "")
    assert r["ultimo_mes"] == "2026-12"
    assert not r["pronostico"]["vigente"]


def test_un_archivo_invalido_conserva_el_estado(estado, tmp_path):
    antes = servicio.resumen(estado)
    with pytest.raises(ArchivoInvalido):
        servicio.cargar_anio(estado, archivo(tmp_path / "a.csv", 2026, quitar=["nac_migr"]), "a.csv", "provisional", "")
    assert servicio.resumen(estado) == antes


def test_un_pronostico_invalido_no_reemplaza_al_publicado(estado, monkeypatch):
    def falla(*_):
        raise PronosticoInvalido("S1 a S4 suman más que S0.")
    antes = publicacion(estado)
    monkeypatch.setattr("pronosticar.emitir", falla)
    with pytest.raises(PronosticoInvalido):
        servicio.pronosticar(estado)
    assert publicacion(estado) == antes


@pytest.mark.parametrize("serie", ["S0", "S5"])
def test_reportes(estado, tmp_path, serie):
    servicio.reportar(estado, serie, "csv", tmp_path / "r.csv")
    servicio.reportar(estado, serie, "pdf", tmp_path / "r.pdf")
    texto = (tmp_path / "r.csv").read_text(encoding="utf-8-sig")
    assert "INEC" in texto and "no personas" in texto
    assert len(pd.read_csv(tmp_path / "r.csv", nrows=9)) == 9
    assert (tmp_path / "r.pdf").read_bytes().startswith(b"%PDF")
