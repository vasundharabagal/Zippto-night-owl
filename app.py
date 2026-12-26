import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")

# Plain names for what is in the data
BANDS = {"00-02": "12–2 AM", "02-04": "2–4 AM", "06-12": "6 AM–12 PM",
         "12-17": "12–5 PM", "17-22": "5–10 PM", "22-24": "10 PM–12 AM"}
GROUPS = {"control": "Paid delivery (control)", "free_delivery": "Free night delivery"}
ALL = list(BANDS)
VIEWS = {"Night orders since launch": (ALL[:2], (9, 16)),
         "Day orders since launch": (ALL[2:], (9, 16)),
         "All orders since launch": (ALL, (9, 16)),
         "All 16 weeks": (ALL, (1, 16))}
INFO = {"Orders": ("Orders", "Delivered orders after cleaning."),
        "GMV (₹)": ("Total sales (GMV)", "Value of goods ordered, before discounts and refunds."),
        "AOV (₹)": ("Average order value", "Total sales divided by orders."),
        "Margin per order (₹)": ("Margin per order", "What is left after rider, packaging and night store cost. Refunds not deducted."),
        "Repeat rate (%)": ("Repeat rate", "Customers in this selection with 2 or more orders."),
        "On-time (%)": ("On-time delivery", "Delivered within the promise: 10 minutes by day, 15 at night.")}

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

def fmt(name, v):
    if name == "Orders":
        return f"{v:,.0f}"
    if "₹" in name:
        return ("-" if v < 0 else "") + (f"₹{abs(v):,.0f}" if name == "GMV (₹)" else f"₹{abs(v):,.2f}")
    return f"{v:.2f}%"

df = load()
cities_all = sorted(df.city.unique())
side = st.sidebar
view = side.radio("1. Choose a view", list(VIEWS))
cities = side.multiselect("2. Choose cities", cities_all, cities_all)
with side.expander("More filters"):
    bands = st.multiselect("Time of day", ALL, VIEWS[view][0], format_func=BANDS.get, key=f"b_{view}")
    first, last = st.slider("Week", 1, 16, VIEWS[view][1], key=f"w_{view}",
                            help="Week 1 starts 3 Aug 2026. Night delivery starts in week 9 (28 Sep).")
    groups = st.multiselect("Customer group", list(GROUPS), list(GROUPS), format_func=GROUPS.get)
side.caption("Refresh the page to start again.")

st.title("🦉 Zippto Night Owl")
st.caption("Are late-night orders making or losing money?")
st.info("**Our advice: change nights, don't stop them.** Charge ₹25 at night, keep Bengaluru "
        "and Mumbai, pause Gurugram and Hyderabad.\n\n"
        "- Only 1 of 16 night stores covers its cost.\n"
        "- The free-delivery boost fell from +37% in the first week of night delivery to 0% in the eighth.\n"
        "- Free delivery cut margin per user by ₹7.47 over 8 weeks (before store cost).")

d = df[df.city.isin(cities) & df.band.isin(bands) & df.week.between(first, last) & df.grp.isin(groups)]
if d.empty:
    st.warning("No orders match. Choose at least one city, time of day and customer group.")
    st.stop()

values = kpis(d)
margin = values["Margin per order (₹)"]
st.subheader("Your selection")
if margin < 0:
    st.error(f"**Losing money:** each order here loses ₹{-margin:,.2f}.")
else:
    st.success(f"**Making money:** each order here earns ₹{margin:,.2f}.")
cols = st.columns(3)
for i, (name, value) in enumerate(values.items()):
    cols[i % 3].metric(INFO[name][0], fmt(name, value), help=INFO[name][1], border=True)

trend, places = st.tabs(["📈 Week by week", "📍 Cities and stores"])
with trend:
    metric = st.selectbox("What do you want to see?", list(values), format_func=lambda k: INFO[k][0])
    lines = pd.DataFrame({GROUPS[g]: table(x, "week")[metric] for g, x in d.groupby("grp")})
    st.line_chart(lines, x_label="Week", y_label=INFO[metric][0])
    if view.startswith("Night"):
        st.caption("Look at Orders: the free-delivery line starts above the paid line and meets it by week 16.")
with places:
    by_city = table(d, "city")
    st.write("**Margin per order by city (₹)**")
    st.bar_chart(by_city["Margin per order (₹)"])
    st.dataframe(by_city)
    city = st.selectbox("Step 1: open a city to see its stores", list(by_city.index))
    in_city = d[d.city == city]
    st.dataframe(table(in_city, "store"))
    store = st.selectbox("Step 2: open a store to see each hour", sorted(in_city.store.unique()))
    st.dataframe(table(in_city[in_city.store == store], "hour"))
