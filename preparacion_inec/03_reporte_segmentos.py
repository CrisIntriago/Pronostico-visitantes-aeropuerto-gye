import pandas as pd, numpy as np
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
d=pd.read_pickle("d.pkl"); b=d[d.ext&d.aereo]; nr=b[~b.res_ec&~b.res_na].copy(); nr["nac"]=nr.nac_migr.str.strip().replace({"estados unidos":"EEUU","estados unidos de america":"EEUU"})
idx=pd.period_range("2012-01","2025-12",freq="M")
def mser(g): 
    s=g.groupby(["anio","mes"]).n.sum(); return pd.Series({pd.Period(f"{a}-{m:02d}"):v for (a,m),v in s.items()}).reindex(idx)
segs={"S0 total":mser(nr)}
for k,n in [("EEUU","EEUU"),("España","espana"),("Colombia","colombia"),("Perú","peru"),("Chile","chile"),("Brasil","brasil")]:
    segs[k]=mser(nr[nr.nac==n]).fillna(0)
pand=idx[(idx>=pd.Period("2020-03"))&(idx<=pd.Period("2021-12"))]
rows=[]
for k,s in segs.items():
    first=s.first_valid_index(); last=s.last_valid_index()
    miss=int(s.isna().sum()); zero=int((s==0).sum())
    uso=s.drop(pand)
    rows.append({"segmento":k,"primer_mes":str(first),"ultimo_mes":str(last),"meses_calendario":len(s),"meses_con_dato":int(s.notna().sum()),"meses_faltantes":miss,"meses_en_cero":zero,"meses_pandemia_marcados":len(pand),"meses_utilizables_sin_pandemia":int(uso.notna().sum()),"total_entradas":int(s.sum()),"media_mensual_sin_pandemia":int(uso.mean()),"min_sin_pandemia":int(uso.min()),"max_sin_pandemia":int(uso.max())})
rep=pd.DataFrame(rows); rep.to_csv("reporte_segmentos.csv",index=False); print(rep.T)
pd.DataFrame(segs).rename_axis("mes").to_csv("series_mensuales_S0_y_nacionalidades.csv")
print({k:[str(p) for p in v.index[v==0]] for k,v in segs.items() if (v==0).any()})
# Perú vs Chile 2022 y acumulados
print({k:int(v["2022":"2022"].sum()) for k,v in segs.items()})
# cobertura vía: entradas de extranjeros aéreo GYE total (residentes + no) para el embudo de filtros 2025 y 2024
ent=d[(d.tip_naci.fillna("").str.len()>0)]
for a in (2023,2025):
    g=d[d.anio==a]; print(a,"cantón Guayaquil, entradas, todo:",int(g.n.sum()),"extranjeros:",int(g[g.ext].n.sum()),"aéreo:",int(g[g.ext&g.aereo].n.sum()),"no residentes:",int(g[g.ext&g.aereo&~g.res_ec&~g.res_na].n.sum()))
