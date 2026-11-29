# Rebuild of notebooks 02 (leak-free GBM) and 03 (corrected hybrid), same code, local paths
import sys, zipfile, io
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
P = Path(sys.argv[1]); OUT = Path(sys.argv[2])
df = pd.read_csv(P/"data/T32_cedint_f1_model_ready.csv.gz", low_memory=False)
target_series = [("NE","HVAC"),("NE","Plugs & Sockets"),("NW","HVAC"),("NW","Lighting"),("NW","Plugs & Sockets"),
                 ("SE","HVAC"),("SE","Lighting"),("SE","Plugs & Sockets"),("SW","Lighting"),("SW","Plugs & Sockets")]
parts=[]
for zone, load in target_series:                       # cell 14 + cell 18
    s = df[(df.zone==zone)&(df.load_type==load)].copy()
    s["timestamp_utc"]=pd.to_datetime(s.timestamp_utc,utc=True); s=s.sort_values("timestamp_utc").set_index("timestamp_utc")
    def lag(c,h):
        x=s[c].copy(); x.index=x.index+pd.Timedelta(hours=h); return x.reindex(s.index)
    s["energy_lag_24"]=lag("energy_wh_model",24); s["energy_lag_168"]=lag("energy_wh_model",168)
    r=s["energy_wh_model"].asfreq("h").rolling(24,min_periods=24).mean(); r.index=r.index+pd.Timedelta(hours=24)
    s["roll_mean_24_safe"]=r.reindex(s.index)
    for c in ["temp_c","occupancy","lum_lux"]: s[c+"_lag24"]=lag(c,24)
    s["dh_heat_safe"]=(18-s.temp_c_lag24).clip(lower=0); s["dh_cool_safe"]=(s.temp_c_lag24-24).clip(lower=0)
    parts.append(s.reset_index())
safe=pd.concat(parts,ignore_index=True)
F=["hour_local","dayofweek_local","month_local","is_weekend","is_holiday","temp_c_lag24","dh_cool_safe","dh_heat_safe",
   "occupancy_lag24","lum_lux_lag24","energy_lag_24","energy_lag_168","roll_mean_24_safe"]
res=[]
for zone, load in target_series:                       # cell 25
    s=safe[(safe.zone==zone)&(safe.load_type==load)].dropna(subset=["energy_wh_model","energy_lag_168","roll_mean_24_safe"])
    tr=s.include_train==1; ev=s.include_eval==1
    m=GradientBoostingRegressor(n_estimators=100,learning_rate=0.1,max_depth=4,random_state=42).fit(s.loc[tr,F].fillna(0),s.loc[tr,"energy_wh_model"])
    r=s.loc[ev,["timestamp_utc","zone","load_type","split","energy_wh_model"]].copy(); r["y_pred"]=m.predict(s.loc[ev,F].fillna(0)); res.append(r)
g=pd.concat(res,ignore_index=True).rename(columns={"energy_wh_model":"y_true"}); g["model"]="gbm_leakfree"
g["timestamp_utc"]=g.timestamp_utc.dt.tz_convert(None)
g=g[["timestamp_utc","zone","load_type","model","split","y_true","y_pred"]]
g.to_csv(OUT/"GBM_Corrected_Predictions_10series.csv",index=False,date_format="%Y-%m-%d %H:%M:%S")
nw=g[(g.zone=="NW")&(g.load_type=="HVAC")&(g.split=="test_2023")]
print("GBM rows",len(g),"(nb: 46007) | NW HVAC 2023 CV %.1f (nb ~49.5)"%(100*np.sqrt(((nw.y_true-nw.y_pred)**2).mean())/nw.y_true.mean()))
# ---- notebook 03
ch=[]
for zp in sorted((P/"archive").glob("*_Chronos.zip")):
    with zipfile.ZipFile(zp) as z:
        for n in z.namelist():
            if n.lower().endswith(".csv") and "__MACOSX" not in n:
                d=pd.read_csv(io.BytesIO(z.read(n)))
                if {"timestamp_utc","zone","load_type","model","y_true","y_pred"}.issubset(d.columns): ch.append(d)
ch=pd.concat(ch,ignore_index=True); ch["timestamp_utc"]=pd.to_datetime(ch.timestamp_utc,utc=True)
print("Chronos models:",ch.model.unique())
gb=g.copy(); gb["timestamp_utc"]=pd.to_datetime(gb.timestamp_utc,utc=True)
h=gb.rename(columns={"y_true":"energy_wh_model","y_pred":"pred_corrected"})[["timestamp_utc","zone","load_type","energy_wh_model","pred_corrected"]].merge(
  ch[["timestamp_utc","zone","load_type","y_pred"]].rename(columns={"y_pred":"pred_chronos"}),on=["timestamp_utc","zone","load_type"],how="inner",validate="one_to_one")
t=h.timestamp_utc; h["per"]="OTHER"
h.loc[(t>="2022-07-01")&(t<"2022-10-16"),"per"]="FIT"; h.loc[(t>="2022-10-16")&(t<"2023-01-01"),"per"]="SEL"
out=[];W=[]
for (z,l),grp in h.groupby(["zone","load_type"]):
    X=lambda d: np.column_stack([d.pred_chronos,d.pred_corrected,np.ones(len(d))])
    fit=grp[grp.per=="FIT"]; full=grp[grp.per.isin(["FIT","SEL"])]
    wf=np.linalg.lstsq(X(fit),fit.energy_wh_model,rcond=None)[0]; wF=np.linalg.lstsq(X(full),full.energy_wh_model,rcond=None)[0]
    grp=grp.copy(); grp["y_pred"]=np.where(grp.per.isin(["FIT","SEL"]),X(grp)@wf,X(grp)@wF); out.append(grp)
    W.append(dict(zone=z,load_type=l,w_chronos_fit=wf[0],w_gbm_fit=wf[1],b_fit=wf[2],w_chronos_full=wF[0],w_gbm_full=wF[1],b_full=wF[2]))
hy=pd.concat(out).rename(columns={"energy_wh_model":"y_true"}); hy["model"]="hybrid_leakfree"; ts=hy.timestamp_utc
hy["split"]=np.select([(ts>="2022-07-01")&(ts<"2023-01-01"),(ts>="2023-01-01")&(ts<"2023-03-01"),(ts>="2025-08-18")&(ts<"2025-10-14")],
                      ["validation","test_2023","test_2025"],"other")
hy=hy[hy.split!="other"]; hy["timestamp_utc"]=hy.timestamp_utc.dt.tz_convert(None)
hy[["timestamp_utc","zone","load_type","model","split","y_true","y_pred"]].sort_values(["zone","load_type","timestamp_utc"]).to_csv(
  OUT/"Hybrid_Corrected_Predictions_10series.csv",index=False,date_format="%Y-%m-%d %H:%M:%S")
pd.DataFrame(W).to_csv(OUT/"Hybrid_Corrected_Weights_10series.csv",index=False)
print("Hybrid rows",len(hy)); print(pd.DataFrame(W).round(3).to_string(index=False))
