import contextlib
import datetime
import hashlib
import json
import os
import shutil
import sys

import pandas as pd

from cargar_inec import cargar_archivo
from datos import NOMBRES, SERIES, cargar

RAIZ = os.path.dirname(os.path.abspath(__file__))
SERIE_INICIAL = f"{RAIZ}/datos/serie_mensual_GYE.xlsx"
RESULTADOS = f"{RAIZ}/resultados"
MODELOS_INICIALES = f"{RAIZ}/modelos_guardados"
FUENTE = "INEC, Registro Estadístico de Entradas y Salidas Internacionales (CC BY 4.0)"
ADVERTENCIAS = [
    "Se cuentan movimientos de entrada, no personas: quien entra dos veces cuenta dos veces.",
    "Solo incluye el aeropuerto José Joaquín de Olmedo de Guayaquil.",
    "La nacionalidad no indica el país de origen del vuelo.",
    "No mide ocupación hotelera ni asistencia a eventos.",
    "No debe usarse para perfilar ni restringir el ingreso de personas.",
]
NOMBRES_MODELOS = {"Lineal": "Regresión lineal", "kNN": "kNN", "RandomForest": "Random forest",
                   "GradientBoosting": "Gradient boosting", "MLP": "MLP", "Ingenua": "Ingenua estacional",
                   "PromedioMes": "Promedio del mismo mes", "Elegidos": "S0 menos S1 a S4"}
RUPTURAS = [
    {"desde": "2016-09", "hasta": "2016-09", "texto": "Cambio al sistema SIMIEC"},
    {"desde": "2020-03", "hasta": "2021-12", "texto": "Pandemia, fuera del entrenamiento"},
    {"desde": "2022-01", "hasta": "2022-01", "texto": "Nuevas categorías de motivo de viaje"},
]


class SinPronostico(Exception):
    pass


def ahora():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def leer(ruta):
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def escribir(ruta, contenido):
    with open(f"{ruta}.tmp", "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False, allow_nan=False)
    os.replace(f"{ruta}.tmp", ruta)


def huella(datos):
    return hashlib.sha256(datos.to_csv().encode()).hexdigest()[:12]


def comparacion(ser, elegido):
    m = pd.read_csv(f"{RESULTADOS}/metricas.csv")
    m = m[m.serie == ser].pivot(index="modelo", columns="bloque", values=["MAE", "MAE_relativo", "cob80", "cob95"])
    orden = [n for n in NOMBRES_MODELOS if n in m.index]
    return [{"modelo": NOMBRES_MODELOS[n], "compite": n not in ("Ingenua", "PromedioMes"), "elegido": n == elegido,
             "mae_seleccion": round(m.loc[n, ("MAE", "seleccion")]),
             "relativo_seleccion": round(m.loc[n, ("MAE_relativo", "seleccion")], 2),
             "relativo_prueba": round(m.loc[n, ("MAE_relativo", "prueba_final")], 2),
             "cobertura80": round(m.loc[n, ("cob80", "tres_cortes")], 2),
             "cobertura95": round(m.loc[n, ("cob95", "tres_cortes")], 2)} for n in orden]


def aviso(elegido):
    if elegido["relativo_seleccion"] < 1:
        return ""
    veces = f"{elegido['relativo_seleccion']:.2f}".replace(".", ",")
    return f"En los 18 meses de selección, este pronóstico tuvo {veces} veces el error de la ingenua estacional."


def ficha_serie(ser, datos, pron, fichas):
    d = pron[pron.serie == ser].set_index("mes")
    filas = []
    for mes, r in d.iterrows():
        anterior = int(datos[ser].loc[pd.Period(mes, "M") - 12])
        valor = round(r.yhat)
        filas.append({"mes": mes, "h": int(r.h), "valor": valor, "anterior": anterior, "diferencia": valor - anterior,
                      **{c: round(r[c]) for c in ["li80", "ls80", "li95", "ls95"]}})
    elegido = "Elegidos" if ser == "S5" else fichas[ser]["modelo"]
    tabla = comparacion(ser, elegido)
    return {"id": ser, "nombre": NOMBRES[ser], "modelo": NOMBRES_MODELOS[elegido],
            "hiperparametros": None if ser == "S5" else fichas[ser]["hiperparametros"],
            "aviso": aviso(next(m for m in tabla if m["elegido"])),
            "mes_mayor": d.yhat.idxmax(), "mes_menor": d.yhat.idxmin(),
            "historia": [{"mes": str(m), "valor": int(v)} for m, v in datos[ser].items()],
            "pronostico": filas, "comparacion": tabla}


def publicar(estado, pron, version, fichas):
    datos = cargar(f"{estado}/serie.xlsx")
    escribir(f"{estado}/publicacion.json", {
        "version": version, "generado": ahora(), "corte": datos.index[-1].year, "huella": huella(datos),
        "fuente": FUENTE, "advertencias": ADVERTENCIAS, "rupturas": RUPTURAS,
        "series": {s: ficha_serie(s, datos, pron, fichas) for s in [*SERIES, "S5"]}})


def resumen(estado):
    datos = cargar(f"{estado}/serie.xlsx")
    pub = leer(f"{estado}/publicacion.json")
    return {"primer_mes": str(datos.index[0]), "ultimo_mes": str(datos.index[-1]),
            "carga": leer(f"{estado}/carga.json"),
            "pronostico": pub and {"version": pub["version"], "generado": pub["generado"], "corte": pub["corte"],
                                   "vigente": pub["huella"] == huella(datos)}}


def iniciar(estado):
    shutil.rmtree(estado, ignore_errors=True)
    os.makedirs(estado)
    shutil.copy(SERIE_INICIAL, f"{estado}/serie.xlsx")
    corte = cargar(SERIE_INICIAL).index[-1].year
    previa = leer(f"{MODELOS_INICIALES}/publicacion.json")
    publicar(estado, pd.read_csv(f"{RESULTADOS}/pronostico_{corte + 1}.csv"), previa["version"], previa["series"])
    return resumen(estado)


def cargar_anio(estado, archivo, nombre, situacion, publicado):
    nueva = f"{estado}/serie_nueva.xlsx"
    informe = cargar_archivo(archivo, f"{estado}/serie.xlsx", nueva)
    os.replace(nueva, f"{estado}/serie.xlsx")
    escribir(f"{estado}/carga.json", {"archivo": nombre, "situacion": situacion, "publicado": publicado,
                                      "cargado": ahora(), **informe})
    return resumen(estado)


def pronosticar(estado):
    from pronosticar import emitir
    nuevos = f"{estado}/emision"
    shutil.rmtree(nuevos, ignore_errors=True)
    os.makedirs(nuevos)
    try:
        pron, version = emitir(f"{estado}/serie.xlsx", RESULTADOS, nuevos, f"{nuevos}/modelos")
        fichas = leer(f"{nuevos}/modelos/publicacion.json")["series"]
        shutil.rmtree(f"{estado}/modelos", ignore_errors=True)
        os.replace(f"{nuevos}/modelos", f"{estado}/modelos")
        publicar(estado, pron, version, fichas)
    finally:
        shutil.rmtree(nuevos, ignore_errors=True)
    return resumen(estado)


def reportar(estado, ser, tipo, destino):
    from reporte import exportar_csv, exportar_pdf
    pub = leer(f"{estado}/publicacion.json")
    if pub is None:
        raise SinPronostico("Todavía no hay un pronóstico publicado.")
    {"csv": exportar_csv, "pdf": exportar_pdf}[tipo](pub, pub["series"][ser], destino)
    return {"archivo": destino}


ACCIONES = {"iniciar": iniciar, "cargar": cargar_anio, "pronosticar": pronosticar, "reportar": reportar,
            "resumen": resumen}


def main():
    accion, *argumentos = sys.argv[1:]
    codigo = 0
    with contextlib.redirect_stdout(sys.stderr):
        try:
            salida = ACCIONES[accion](*argumentos)
        except Exception as e:
            if type(e).__name__ not in ("ArchivoInvalido", "PronosticoInvalido", "SinPronostico"):
                raise
            salida, codigo = {"error": str(e)}, 2
    print(json.dumps(salida, ensure_ascii=False))
    sys.exit(codigo)


if __name__ == "__main__":
    main()
