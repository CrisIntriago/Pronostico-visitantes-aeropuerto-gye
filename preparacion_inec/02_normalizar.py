import pandas as pd, glob, numpy as np
d=pd.concat([pd.read_csv(f,dtype={"anio":str}) for f in sorted(glob.glob("agg/gye_*.csv"))])
meses=["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
d["mes_movi"]=d["mes_movi"].astype(str).str.lower().replace({"setiembre":"septiembre"})
num=d["mes_movi"].str.extract(r"^(\d+)")[0]
d["mes"]=d["mes_movi"].map({m:i+1 for i,m in enumerate(meses)})
d.loc[d.mes.isna()&num.notna(),"mes"]=num[d.mes.isna()&num.notna()].astype(float)
d["anio"]=d.anio.astype(float).astype(int)
print("meses sin mapear:",d[d.mes.isna()].mes_movi.unique())
d["mes"]=d.mes.astype(int)
d["ext"]=d.tip_naci.fillna("").str.startswith("extranj")
d["aereo"]=d.via_tran.fillna("").str.contains("aerea")
d["apt"]=d.jef_migr.fillna("").str.contains("olmedo")
d["res_ec"]=d.pais_res.fillna("").str.strip().str.contains("^ecuador$")
d["res_na"]=d.pais_res.isna()
d["nac_na"]=d.nac_migr.isna()
d.to_pickle("d.pkl")
# validación del proxy (cantón + vía aérea) contra jefatura GYE, años con jef_migr
ex=d[d.ext]
chk=ex[ex.anio>=2017].groupby("anio").apply(lambda g: pd.Series({"jef_olmedo":g[g.apt].n.sum(),"canton_aereo":g[g.aereo].n.sum(),"canton_aereo_y_olmedo":g[g.aereo&g.apt].n.sum()}))
print(chk)
print(d[d.anio<2017].groupby("anio").jef_migr.apply(lambda s:s.notna().sum()))
