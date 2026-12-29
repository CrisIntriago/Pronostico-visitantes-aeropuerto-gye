import numpy as np
import pandas as pd

SERIES = ["S0", "S1", "S2", "S3", "S4"]
NOMBRES = {"S0": "Total", "S1": "EEUU", "S2": "España", "S3": "Colombia", "S4": "Chile", "S5": "Resto"}
COLUMNAS = {"S0 total": "S0", "EEUU": "S1", "España": "S2", "Colombia": "S3", "Chile": "S4"}
PANDEMIA = (pd.Period("2020-03", "M"), pd.Period("2021-12", "M"))
H = list(range(4, 13))
VARIABLES = ["h", "mes_sin", "mes_cos", "s12", "sprom", "ult3"]


def cargar(ruta):
    df = pd.read_excel(ruta, sheet_name="series_mensuales")
    df["mes"] = pd.PeriodIndex(df["mes"], freq="M")
    df = df.set_index("mes").rename(columns=COLUMNAS)[SERIES].astype(float)
    df["S5"] = df["S0"] - df[["S1", "S2", "S3", "S4"]].sum(axis=1)
    return df


def es_pandemia(p):
    return PANDEMIA[0] <= p <= PANDEMIA[1]


class Serie:
    def __init__(self, y):
        self.y = y
        self.logy = np.log(y.clip(lower=1))
        self.todas = None

    def nivel(self, T):
        meses = pd.period_range(T - 11, T, freq="M")
        if T - 11 < self.y.index[0] or any(es_pandemia(p) for p in meses):
            return None
        return self.y.loc[T - 11:T].mean()

    def perfil(self, mes, T):
        vals = []
        for anio in range(self.y.index[0].year, T.year + 1):
            dic = pd.Period(f"{anio}-12", "M")
            if dic > T or anio in (2020, 2021):
                continue
            niv = self.y.loc[pd.Period(f"{anio}-01", "M"):dic].mean()
            vals.append(self.logy.loc[pd.Period(f"{anio}-{mes:02d}", "M")] - np.log(niv))
        return np.mean(vals) if vals else None

    def fila(self, T, h):
        m = T + h
        if es_pandemia(m) or es_pandemia(m - 12) or m - 12 < self.y.index[0]:
            return None
        niv = self.nivel(T)
        sp = self.perfil(m.month, T)
        if niv is None or sp is None:
            return None
        ln = np.log(niv)
        ang = 2 * np.pi * (m.month - 1) / 12
        hay = m in self.y.index
        return {
            "origen": T, "mes": m, "h": h,
            "mes_sin": np.sin(ang), "mes_cos": np.cos(ang),
            "s12": self.logy.loc[m - 12] - ln,
            "sprom": sp,
            "ult3": np.log(self.y.loc[T - 2:T].mean()) - ln,
            "log_nivel": ln,
            "y": self.y.loc[m] if hay else np.nan,
            "z": self.logy.loc[m] - ln if hay else np.nan,
        }

    def tabla(self, origenes):
        filas = [self.fila(T, h) for T in origenes for h in H]
        return pd.DataFrame([f for f in filas if f is not None])

    def entrenamiento(self, corte):
        if self.todas is None:
            self.todas = self.tabla(pd.period_range(self.y.index[0] + 11, self.y.index[-1] - 4, freq="M"))
        t = self.todas
        return t[t["mes"] <= corte].reset_index(drop=True)
