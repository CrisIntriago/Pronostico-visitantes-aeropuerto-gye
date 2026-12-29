import os
import shutil
import tempfile
import zipfile

import pandas as pd

HOJA = "series_mensuales"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
COLUMNAS_INEC = ["tip_movi", "tip_naci", "anio_movi", "mes_movi", "via_tran", "can_jefm", "pais_res", "nac_migr"]
NACIONALIDADES = {"EEUU": ["estados unidos", "estados unidos de america"], "España": ["espana"],
                  "Colombia": ["colombia"], "Perú": ["peru"], "Chile": ["chile"], "Brasil": ["brasil"]}
OBLIGATORIAS = ["EEUU", "España", "Colombia", "Chile"]
FILAS_POR_LOTE = 500_000


class ArchivoInvalido(Exception):
    pass


def normalizar(columna):
    s = columna.astype("string").str.strip().str.lower()
    return s.str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")


def extraer_csv(ruta, carpeta):
    if not zipfile.is_zipfile(ruta):
        return ruta
    with zipfile.ZipFile(ruta) as z:
        archivos = [i for i in z.infolist() if i.filename.lower().endswith((".csv", ".zip"))]
        if not archivos:
            raise ArchivoInvalido("El ZIP no contiene ningún archivo CSV.")
        mayor = max(archivos, key=lambda i: i.file_size)
        destino = tempfile.mktemp(dir=carpeta)
        with z.open(mayor) as origen, open(destino, "wb") as f:
            shutil.copyfileobj(origen, f, 1 << 20)
    return extraer_csv(destino, carpeta) if mayor.filename.lower().endswith(".zip") else destino


def formato(ruta):
    with open(ruta, "rb") as f:
        muestra = f.read(1 << 20)
    try:
        muestra[:muestra.rfind(b"\n") + 1].decode("utf-8-sig")
        codificacion = "utf-8-sig"
    except UnicodeDecodeError:
        codificacion = "latin-1"
    encabezado = muestra.split(b"\n", 1)[0].decode(codificacion)
    separador = ";" if encabezado.count(";") > encabezado.count(",") else ","
    columnas = {c.strip().strip('"').lower() for c in encabezado.split(separador)}
    faltan = [c for c in COLUMNAS_INEC if c not in columnas]
    if faltan:
        raise ArchivoInvalido(f"Faltan columnas del INEC: {', '.join(faltan)}.")
    return {"encoding": codificacion, "sep": separador}


def agregar(ruta):
    embudo = dict.fromkeys(["filas", "entradas_gye", "extranjeros", "via_aerea", "no_residentes"], 0)
    sin_residencia, sin_nacionalidad, anios, partes = 0, 0, set(), []
    lector = pd.read_csv(ruta, dtype=str, chunksize=FILAS_POR_LOTE, **formato(ruta),
                         usecols=lambda c: c.strip().lower() in COLUMNAS_INEC)
    for lote in lector:
        lote.columns = [c.strip().lower() for c in lote.columns]
        embudo["filas"] += len(lote)
        anios.update(lote.anio_movi.dropna().str.replace(r"\.0$", "", regex=True).unique())
        d = lote[normalizar(lote.tip_movi).str.contains("entrada", na=False)
                 & normalizar(lote.can_jefm).str.contains("guayaquil", na=False)]
        embudo["entradas_gye"] += len(d)
        d = d[normalizar(d.tip_naci).str.startswith("extranj", na=False)]
        embudo["extranjeros"] += len(d)
        d = d[normalizar(d.via_tran).str.contains("aerea", na=False)]
        embudo["via_aerea"] += len(d)
        residencia = normalizar(d.pais_res)
        sin_residencia += int(residencia.isna().sum())
        d = d[residencia.notna() & (residencia != "ecuador")]
        embudo["no_residentes"] += len(d)
        sin_nacionalidad += int(d.nac_migr.isna().sum())
        partes.append(pd.DataFrame({"mes": normalizar(d.mes_movi).replace("setiembre", "septiembre"),
                                    "nac": normalizar(d.nac_migr)}).value_counts(dropna=False))
    if len(anios) != 1 or not next(iter(anios)).isdigit():
        raise ArchivoInvalido(f"El archivo debe tener un solo año. Se encontró: {', '.join(sorted(anios)) or 'ninguno'}.")
    conteos = pd.concat(partes).rename("n").reset_index()
    return int(anios.pop()), conteos, embudo, {"sin_residencia": sin_residencia, "sin_nacionalidad": sin_nacionalidad}


def construir_series(anio, conteos):
    faltan = [m for m in MESES if m not in set(conteos.mes)]
    if faltan:
        raise ArchivoInvalido(f"El archivo de {anio} está incompleto. Faltan entradas de: {', '.join(faltan)}.")
    tabla = pd.DataFrame({"S0 total": conteos.groupby("mes").n.sum()})
    for nombre, valores in NACIONALIDADES.items():
        tabla[nombre] = conteos[conteos.nac.isin(valores)].groupby("mes").n.sum()
    tabla = tabla.reindex(MESES).fillna(0).astype(int)
    vacias = [n for n in OBLIGATORIAS if tabla[n].sum() == 0]
    if vacias:
        raise ArchivoInvalido(f"No hay entradas de {', '.join(vacias)} en {anio}. Revisa los nombres de nacionalidad.")
    tabla.index = [f"{anio}-{m:02d}" for m in range(1, 13)]
    return tabla.rename_axis("mes")


def actualizar(ruta_archivo, ruta_serie, destino, carpeta):
    serie = pd.read_excel(ruta_serie, sheet_name=HOJA, dtype={"mes": str}).set_index("mes")
    ultimo = int(serie.index[-1][:4])
    anio, conteos, embudo, sin_dato = agregar(extraer_csv(ruta_archivo, carpeta))
    if anio not in (ultimo, ultimo + 1):
        raise ArchivoInvalido(f"El archivo es de {anio}. Se puede reemplazar {ultimo} o agregar {ultimo + 1}.")
    nueva = construir_series(anio, conteos)
    anterior = serie.loc[serie.index.str.startswith(str(anio)), "S0 total"]
    serie = pd.concat([serie[~serie.index.str.startswith(str(anio))], nueva[serie.columns]])
    serie.to_excel(destino, sheet_name=HOJA)
    return {"anio": anio, "embudo": embudo, **sin_dato,
            "meses_en_cero": {n: int((nueva[n] == 0).sum()) for n in ["S0 total", *OBLIGATORIAS]},
            "totales": {n: int(nueva[n].sum()) for n in ["S0 total", *OBLIGATORIAS]},
            "total_anterior": int(anterior.sum()) if len(anterior) else None}


def borrar(carpeta):
    shutil.rmtree(carpeta, ignore_errors=True)


def cargar_archivo(ruta_archivo, ruta_serie, destino):
    carpeta = tempfile.mkdtemp(prefix="inec_", dir=os.path.dirname(os.path.abspath(ruta_archivo)))
    try:
        return actualizar(ruta_archivo, ruta_serie, destino, carpeta)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, zipfile.BadZipFile) as e:
        raise ArchivoInvalido("No se pudo leer el archivo como CSV del INEC.") from e
    finally:
        borrar(carpeta)
