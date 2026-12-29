import sys, glob, os, unicodedata, pandas as pd, pyreadstat
R="/tmp/inec_raw"; OUT="/tmp/work/agg"; os.makedirs(OUT,exist_ok=True)
y=int(sys.argv[1])
P={2012:glob.glob(f"{R}/2012/x/*.sav")[0],2013:glob.glob(f"{R}/2013/x/*/*.sav")[0],2014:f"{R}/2014/x/ESI_2014.sav",
2015:f"{R}/2015/x/ESI_2015.csv",2016:f"{R}/2016s/x/ESI_2016.sav",2017:glob.glob(f"{R}/2017/x/*/ESI_2017.csv")[0],2018:f"{R}/2018/y/esi_2018.csv",
2019:f"{R}/2019/y/ESI_2019.csv",2020:f"{R}/2020s/y/esi_2020.dta",2021:glob.glob(f"{R}/2021/x/*/esi_2021.csv")[0],2022:f"{R}/2022s/y/esi_2022.dta",
2023:f"{R}/2023/y/Metadatos_ESI_2023/esi2023.csv",2024:f"{R}/2024/y/Metadatos_ESI_2024/esi_2024.csv",2025:f"{R}/2025/y/ESI2025.csv"}[y]
cols=["tip_movi","tip_naci","anio_movi","ani_movi","mes_movi","via_tran","jef_migr","pro_jefm","can_jefm","pais_res","nac_migr"]
def norm(s):
    s=s.astype("string").str.strip().str.lower()
    return s.str.normalize("NFKD").str.encode("ascii","ignore").str.decode("ascii")
def chunks():
    if P.endswith(".sav"):
        df,_=pyreadstat.read_sav(P,apply_value_formats=True,usecols=[c for c in cols if True] if False else None); yield df
    elif P.endswith(".dta"):
        with pd.io.stata.StataReader(P) as r:
            df=r.read(convert_categoricals=False); vl=r.value_labels()
        lab=r.variable_labels() if False else None
        mp={"jef_migr":"jefatura","pais_res":"pais","nac_migr":"pais"}
        for c in ["tip_movi","tip_naci","via_tran","jef_migr","pro_jefm","can_jefm","pais_res","nac_migr","mes_movi"]:
            k=mp.get(c,c)
            if c in df.columns and k in vl: df[c]=df[c].map(vl[k])
        yield df
    else:
        with open(P,"rb") as f: h=f.readline()
        enc="latin-1" if y in (2017,2020) else "utf-8-sig"
        line=h.decode(enc); sep=";" if line.count(";")>line.count(",") else ","
        for c in pd.read_csv(P,encoding=enc,sep=sep,dtype=str,chunksize=500000,usecols=lambda c:c.strip('"') in cols,low_memory=False,quotechar='"'):
            yield c
parts=[]; tot=0; tipos=[]
for c in chunks():
    for k in cols:
        if k not in c.columns: c[k]=None
    c["anio"]=c["anio_movi"].fillna(c["ani_movi"])
    tot+=len(c)
    for k in ["tip_movi","tip_naci","via_tran","jef_migr","pro_jefm","can_jefm","pais_res","nac_migr","mes_movi"]:
        c[k]=norm(c[k])
    c["anio"]=c["anio"].astype("string").str.replace(r"\.0$","",regex=True)
    tipos.append(c.groupby(["anio","tip_movi","tip_naci"],dropna=False).size().rename("n").reset_index())
    m=c[c["tip_movi"].str.contains("entrada",na=False) & c["can_jefm"].str.contains("guayaquil",na=False)]
    parts.append(m.groupby(["anio","mes_movi","tip_naci","via_tran","jef_migr","pro_jefm","can_jefm","pais_res","nac_migr"],dropna=False).size().rename("n").reset_index())
k=["anio","mes_movi","tip_naci","via_tran","jef_migr","pro_jefm","can_jefm","pais_res","nac_migr"]
res=pd.concat(parts).groupby(k,dropna=False)["n"].sum().reset_index()
res.to_csv(f"{OUT}/gye_{y}.csv",index=False)
pd.concat(tipos).groupby(["anio","tip_movi","tip_naci"],dropna=False)["n"].sum().reset_index().to_csv(f"{OUT}/tipos_{y}.csv",index=False)
print(y,"filas",tot,"canton-guayaquil-entradas",res.n.sum(),flush=True)
