import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl")
st.write("Recommendation: charge ₹25 at night, keep Bengaluru and Mumbai, "
         "pause night delivery in Gurugram and Hyderabad.")

@st.cache_data
def load():
    return pd.read_parquet("dashboard_data.parquet")

def kpis(d):
    return {"Orders": len(d), "GMV (₹)": d.gmv.sum(), "AOV (₹)": d.gmv.mean(),
            "Margin per order (₹)": d.margin.mean(),
            "Repeat rate (%)": 100 * (d.customer.value_counts() >= 2).mean(),
            "On-time (%)": 100 * d.on_time.mean()}

def table(d, by):
    return pd.DataFrame({key: kpis(g) for key, g in d.groupby(by)}).T.round(2)

df = load()
side = st.sidebar
side.header("Filters")
cities = side.multiselect("City", sorted(df.city.unique()), sorted(df.city.unique()))
bands = side.multiselect("Hour band (IST)", sorted(df.band.unique()), sorted(df.band.unique()))
first, last = side.slider("Week (night delivery starts in week 9)", 1, 16, (9, 16))
groups = side.multiselect("Experiment group", ["control", "free_delivery"], ["control", "free_delivery"])

d = df[df.city.isin(cities) & df.band.isin(bands) & df.week.between(first, last) & df.grp.isin(groups)]
if d.empty:
    st.warning("No orders match. Add a city, hour band or group in the filters.")
    st.stop()

cols = st.columns(3)
for i, (name, value) in enumerate(kpis(d).items()):
    cols[i % 3].metric(name, f"{value:,.0f}" if value > 1000 else f"{value:,.2f}")
st.caption("Margin is before refunds. Night store cost is spread over each store-night's orders, "
           "so compare experiment groups on the report's per-user figures.")

st.subheader("Week by week")
metric = st.selectbox("Measure", list(kpis(d)))
st.line_chart(pd.DataFrame({g: table(x, "week")[metric] for g, x in d.groupby("grp")}))

st.subheader("Drill down: city, then store, then hour")
st.dataframe(table(d, "city"))
city = st.selectbox("Open a city", sorted(d.city.unique()))
in_city = d[d.city == city]
st.dataframe(table(in_city, "store"))
store = st.selectbox("Open a store", sorted(in_city.store.unique()))
st.dataframe(table(in_city[in_city.store == store], "hour"))
