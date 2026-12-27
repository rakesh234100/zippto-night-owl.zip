import pandas as pd, streamlit as st
import os; os.chdir(os.path.dirname(os.path.abspath(__file__)))
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    f = pd.read_parquet("data/fact.parquet")
    f["week"] = (f.ist - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    f["band"] = pd.cut(f.hr, [-1,1,3,11,17,21,23], labels=["00-02 night","02-04 night","06-12","12-18","18-22","22-24"]).astype(str)
    return f

f = load()
st.title("Zippto Night Owl: unit economics")
s = st.sidebar
city = s.multiselect("City", sorted(f.city.unique()))
band = s.multiselect("Hour band (IST)", sorted(f.band.unique()))
week = s.slider("Week (9 = night launch, 28 Sep)", 1, 16, (9, 16))
grp = s.multiselect("Experiment group (assigned 28 Sep)", ["control","free_delivery"])
d = f[f.week.between(*week)]
for col, sel in [("city",city),("band",band),("grp",grp)]:
    if sel: d = d[d[col].isin(sel)]
if d.empty:
    st.info("No orders match these filters."); st.stop()

def kpis(x):
    per = x.groupby("customer_id").size()
    return {"Orders": len(x), "GMV (Rs)": x.gmv.sum(), "AOV (Rs)": x.gmv.mean(),
            "Margin/order (Rs)": x.cm.mean(), "Repeat rate %": 100*(per>=2).mean(), "On-time %": 100*x.on_time.mean()}
for c,(k,v) in zip(st.columns(6), kpis(d).items()):
    c.metric(k, f"{v:,.0f}" if k in ("Orders","GMV (Rs)") else f"{v:,.1f}")
st.caption("Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost. Refunds are not deducted. "
           "Repeat rate = customers with 2+ orders inside the current filter.")

def table(col): return pd.DataFrame({k: kpis(g) for k,g in d.groupby(col)}).T.round(1)
w = table("week")
tabs = st.tabs(["Weekly trend", "Night vs day", "Experiment", "Drill-down"])
with tabs[0]:
    m = st.selectbox("Metric", list(w.columns))
    st.line_chart(w[m]); st.dataframe(w)
with tabs[1]:
    st.dataframe(table("band"))
    st.bar_chart(d.groupby("band").cm.mean())
with tabs[2]:
    users = pd.read_csv("data/experiment_assignment.csv").experiment_group.value_counts()
    n = d[d.is_night & d.post]
    if n.empty: st.info("No night orders in this selection.")
    else:
        t = n.groupby(["week","grp"]).size().unstack() / users
        st.subheader("Night orders per assigned user (all assigned users in denominator)")
        st.line_chart(t)
        if city or band: st.caption("City/band filters shrink orders but not the denominator: compare the two lines, not the level.")
        st.dataframe(pd.read_csv("outputs/experiment_effects.csv").round(4))
        st.caption("Table above: full 8-week readout, unaffected by filters.")
with tabs[3]:
    st.dataframe(table("city"))
    c = st.selectbox("City to open", sorted(d.city.unique()))
    x = d[d.city==c]
    st.dataframe(pd.DataFrame({k: kpis(g) for k,g in x.groupby("store_id")}).T.round(1))
    sid = st.selectbox("Store to open", sorted(x.store_id.unique()))
    st.dataframe(x[x.store_id==sid].sort_values("ist", ascending=False).head(500)[["order_id","ist","gmv","discount","delivery_fee","rider","store_cost","cm","on_time","grp"]], hide_index=True)
