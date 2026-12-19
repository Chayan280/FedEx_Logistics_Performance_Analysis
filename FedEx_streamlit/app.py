import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

warnings.filterwarnings("ignore")

# ----------------------------------------------------------------------------
# 1. PAGE CONFIG + THEME CONSTANTS
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="FedEx Logistics Analytics",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = Path(__file__).parent / "data" / "SCMS_Delivery_History_Dataset.csv"

NAVY, BLUE, SKY = "#0B3D9E", "#4C8DF6", "#A5D8FF"
GREEN, PINK, LAV = "#8FDC8A", "#F78FA3", "#B9B8FF"
INK, GRID = "#1F2A44", "#E8ECF6"
PALETTE = [BLUE, GREEN, PINK, LAV, SKY, NAVY, "#FFD38A", "#8FE3D6"]
STATUS_COLORS = {"Early": GREEN, "On Time": BLUE, "Late": PINK}

NUM_COLS = [
    "Line Item Quantity",
    "Line Item Value",
    "Pack Price",
    "Unit Price",
    "Weight (Kilograms)",
    "Freight Cost (USD)",
    "Line Item Insurance (USD)",
]

# ----------------------------------------------------------------------------
# 2. CSS  (design reference: light-blue canvas, white rounded cards, pastel KPIs)
# ----------------------------------------------------------------------------
CSS = f"""
<style>
.stApp {{ background: #EEF2FB; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1500px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
section[data-testid="stSidebar"] {{ background: #FFFFFF; border-right: 1px solid {GRID}; }}

/* header */
.page-title {{ font-size: 1.9rem; font-weight: 800; color: {INK}; margin: 0; }}
.page-sub   {{ color: #6B7794; font-size: .9rem; margin-bottom: .8rem; }}
.pill {{ display:inline-block; background:#fff; border:1px solid {GRID}; border-radius:10px;
         padding:6px 12px; font-size:.82rem; color:{INK}; }}

/* KPI cards */
.kpi {{ border-radius: 16px; padding: 16px 18px; height: 112px; }}
.kpi-label {{ font-size: .8rem; font-weight: 600; opacity: .85; }}
.kpi-value {{ font-size: 1.75rem; font-weight: 800; line-height: 1.25; margin-top: 2px; }}
.kpi-sub   {{ font-size: .74rem; opacity: .75; }}
.kpi-dark  {{ background: {NAVY}; color: #fff; }}
.kpi-blue  {{ background: #DCEBFF; color: {INK}; }}
.kpi-green {{ background: #DDF5DA; color: {INK}; }}
.kpi-pink  {{ background: #FFDDE3; color: {INK}; }}
.kpi-lav   {{ background: #E2E1FF; color: {INK}; }}
.kpi-sand  {{ background: #FFF0D2; color: {INK}; }}

/* white chart cards */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: #fff; border: 1px solid {GRID} !important; border-radius: 18px;
    box-shadow: 0 1px 2px rgba(20,40,90,.04);
}}
.card-title {{ font-weight: 700; color: {INK}; font-size: 1rem; margin-bottom: 2px; }}
.card-note  {{ color: #6B7794; font-size: .78rem; margin-bottom: 4px; }}

/* pill style tabs */
div[data-baseweb="tab-list"] {{
    background: #fff; border-radius: 12px; padding: 4px; gap: 4px;
    width: fit-content; border: 1px solid {GRID};
}}
button[data-baseweb="tab"] {{ border-radius: 9px; padding: 6px 16px; height: auto; }}
button[data-baseweb="tab"][aria-selected="true"] {{ background: {NAVY}; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: #fff !important; }}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {{ display: none; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 3. SMALL HELPERS
# ----------------------------------------------------------------------------
def human(n: float, prefix: str = "") -> str:
    """12345678 -> 12.3M  (for KPI cards)."""
    if n is None or pd.isna(n):
        return "N/A"
    for unit, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= div:
            return f"{prefix}{n / div:,.1f}{unit}"
    return f"{prefix}{n:,.0f}"


def kpi(label: str, value: str, sub: str, cls: str) -> str:
    return (
        f"<div class='kpi {cls}'><div class='kpi-label'>{label}</div>"
        f"<div class='kpi-value'>{value}</div><div class='kpi-sub'>{sub}</div></div>"
    )


def card(title: str, note: str = ""):
    """White rounded container with a title - use as `with card('x'):`."""
    box = st.container(border=True)
    box.markdown(f"<div class='card-title'>{title}</div>", unsafe_allow_html=True)
    if note:
        box.markdown(f"<div class='card-note'>{note}</div>", unsafe_allow_html=True)
    return box


def style(fig: go.Figure, height: int = 340) -> go.Figure:
    """Apply a common look to every plotly chart."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=10, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=12, color=INK),
        colorway=PALETTE,
        legend=dict(orientation="h", y=-0.22, title_text=""),
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def show(fig: go.Figure) -> None:
    """Version-safe plotly render (Streamlit changed the width argument)."""
    try:
        st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})


def show_df(df: pd.DataFrame) -> None:
    try:
        st.dataframe(df, width="stretch", height=420)
    except TypeError:
        st.dataframe(df, use_container_width=True, height=420)


def top_n(series: pd.Series, n: int = 10) -> pd.DataFrame:
    out = series.value_counts().head(n).rename_axis("label").reset_index(name="count")
    return out


def hbar(df: pd.DataFrame, x: str, y: str, color: str = BLUE, height: int = 340) -> go.Figure:
    fig = px.bar(df.sort_values(x), x=x, y=y, orientation="h", color_discrete_sequence=[color])
    fig.update_layout(yaxis_title=None, xaxis_title=None)
    return style(fig, height)


# ----------------------------------------------------------------------------
# 4. DATA LOADING + CLEANING (cached)
# ----------------------------------------------------------------------------
def _parse_dates(s: pd.Series) -> pd.Series:
    """Dataset dates look like '2-Jun-06'. Try that first, then a generic parse."""
    out = pd.to_datetime(s, format="%d-%b-%y", errors="coerce")
    rest = out.isna() & s.notna()
    if rest.any():
        out[rest] = pd.to_datetime(s[rest], errors="coerce")
    return out


@st.cache_data(show_spinner="Loading data...")
def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = df.columns.str.strip()

    # text -> numeric (values like '1,234.5' or 'See ASN-8 ...' become NaN)
    for col in ["Freight Cost (USD)", "Weight (Kilograms)"]:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", "", regex=False), errors="coerce"
        )

    # dates
    for col in ["Scheduled Delivery Date", "Delivered to Client Date"]:
        df[col] = _parse_dates(df[col])

    # NOTE: we do NOT dropna() on the whole frame (that throws away ~20% rows and
    # almost every non-ARV product). Missing values are handled per chart instead.
    df["Shipment Mode"] = df["Shipment Mode"].fillna("Unknown")

    # feature engineering
    df["Delivery Delay (Days)"] = (
        df["Delivered to Client Date"] - df["Scheduled Delivery Date"]
    ).dt.days
    df["Delivery Status"] = np.select(
        [df["Delivery Delay (Days)"] < 0, df["Delivery Delay (Days)"] == 0, df["Delivery Delay (Days)"] > 0],
        ["Early", "On Time", "Late"],
        default="Unknown",
    )
    ok = (df["Weight (Kilograms)"] > 0) & (df["Freight Cost (USD)"].notna())
    df["Freight per Kg (USD)"] = np.where(ok, df["Freight Cost (USD)"] / df["Weight (Kilograms)"], np.nan)
    return df


def read_csv_safely(source) -> pd.DataFrame:
    try:
        return pd.read_csv(source, encoding="utf-8")
    except UnicodeDecodeError:
        if hasattr(source, "seek"):
            source.seek(0)
        return pd.read_csv(source, encoding="latin-1")


def load_data() -> pd.DataFrame:
    if DATA_PATH.exists():
        return clean_data(read_csv_safely(DATA_PATH))
    st.warning(
        "Dataset not found at `data/SCMS_Delivery_History_Dataset.csv`. "
        "Upload the CSV below (or copy it into the `data` folder)."
    )
    up = st.file_uploader("Upload SCMS_Delivery_History_Dataset.csv", type="csv")
    if up is None:
        st.stop()
    return clean_data(read_csv_safely(up))


df_all = load_data()

# ----------------------------------------------------------------------------
# 5. SIDEBAR FILTERS
# ----------------------------------------------------------------------------
st.sidebar.markdown("### 🎛️ Filters")


def multi(label: str, col: str) -> list:
    options = sorted(df_all[col].dropna().unique().tolist())
    return st.sidebar.multiselect(label, options, placeholder="All")


f_country = multi("Country", "Country")
f_mode = multi("Shipment Mode", "Shipment Mode")
f_group = multi("Product Group", "Product Group")
f_inco = multi("Vendor INCO Term", "Vendor INCO Term")
f_managed = multi("Managed By", "Managed By")

d_min = df_all["Delivered to Client Date"].min().date()
d_max = df_all["Delivered to Client Date"].max().date()
f_dates = st.sidebar.date_input("Delivered between", (d_min, d_max), min_value=d_min, max_value=d_max)

df = df_all
for col, sel in [
    ("Country", f_country), ("Shipment Mode", f_mode), ("Product Group", f_group),
    ("Vendor INCO Term", f_inco), ("Managed By", f_managed),
]:
    if sel:
        df = df[df[col].isin(sel)]

if isinstance(f_dates, (tuple, list)) and len(f_dates) == 2 and (f_dates[0], f_dates[1]) != (d_min, d_max):
    start, end = pd.Timestamp(f_dates[0]), pd.Timestamp(f_dates[1])
    df = df[df["Delivered to Client Date"].between(start, end)]

st.sidebar.caption(f"Showing **{len(df):,}** of {len(df_all):,} shipments")

if df.empty:
    st.warning("No shipments match the selected filters. Please widen your filters.")
    st.stop()

# ----------------------------------------------------------------------------
# 6. HEADER + KPI CARDS
# ----------------------------------------------------------------------------
h1, h2 = st.columns([3, 1])
h1.markdown("<p class='page-title'>📦 Logistics Analytics</p>", unsafe_allow_html=True)
h1.markdown(
    "<p class='page-sub'>FedEx Logistics · SCMS delivery history · Shipments, cost & delivery performance</p>",
    unsafe_allow_html=True,
)
h2.markdown(
    f"<div style='text-align:right'><span class='pill'>🗓️ {d_min:%d %b %Y} – {d_max:%d %b %Y}</span></div>",
    unsafe_allow_html=True,
)

known_delay = df["Delivery Delay (Days)"].dropna()
on_time = (known_delay <= 0).mean() * 100 if len(known_delay) else np.nan
freight_known = df["Freight Cost (USD)"].dropna()

k = st.columns(6)
k[0].markdown(kpi("Total Shipments", f"{len(df):,}", f"{df['Country'].nunique()} countries", "kpi-dark"), unsafe_allow_html=True)
k[1].markdown(kpi("Total Order Value", human(df["Line Item Value"].sum(), "$"), "Sum of line item value", "kpi-blue"), unsafe_allow_html=True)
k[2].markdown(kpi("Total Freight Cost", human(freight_known.sum(), "$"), f"{len(freight_known):,} shipments with cost", "kpi-green"), unsafe_allow_html=True)
k[3].markdown(kpi("On-time / Early", f"{on_time:.1f}%", "Delivered on or before schedule", "kpi-lav"), unsafe_allow_html=True)
k[4].markdown(kpi("Late Shipments", f"{(known_delay > 0).mean() * 100:.1f}%", f"Avg delay {known_delay.mean():+.1f} days", "kpi-pink"), unsafe_allow_html=True)
k[5].markdown(kpi("Total Weight", human(df["Weight (Kilograms)"].sum()) + " kg", f"{df['Weight (Kilograms)'].notna().sum():,} shipments with weight", "kpi-sand"), unsafe_allow_html=True)

st.write("")

tab_ov, tab_cost, tab_del, tab_prod, tab_vend, tab_corr, tab_ins, tab_data = st.tabs(
    ["Overview", "Cost & Freight", "Delivery", "Products", "Vendors & Terms", "Correlation", "Insights", "Data"]
)

# ----------------------------------------------------------------------------
# 7. TAB - OVERVIEW
# ----------------------------------------------------------------------------
with tab_ov:
    c1, c2 = st.columns([2, 1])
    with c1, card("Monthly Shipment Volume", "Total line-item quantity delivered per month"):
        m = (
            df.dropna(subset=["Delivered to Client Date"])
            .groupby(pd.Grouper(key="Delivered to Client Date", freq="MS"))["Line Item Quantity"]
            .sum()
            .reset_index()
        )
        fig = px.area(m, x="Delivered to Client Date", y="Line Item Quantity", color_discrete_sequence=[BLUE])
        fig.update_layout(xaxis_title=None, yaxis_title="Quantity")
        show(style(fig))
    with c2, card("Shipment Mode Share"):
        s = top_n(df["Shipment Mode"], 10)
        fig = px.pie(s, names="label", values="count", hole=0.6, color_discrete_sequence=PALETTE)
        fig.update_traces(textinfo="percent")
        show(style(fig))

    c3, c4 = st.columns(2)
    with c3, card("Top 10 Countries by Shipments"):
        show(hbar(top_n(df["Country"], 10), "count", "label", BLUE))
    with c4, card("Shipments by Product Group"):
        s = top_n(df["Product Group"], 10)
        fig = px.bar(s, x="label", y="count", color="label", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None)
        show(style(fig))

# ----------------------------------------------------------------------------
# 8. TAB - COST & FREIGHT
# ----------------------------------------------------------------------------
with tab_cost:
    st.caption(
        "ℹ️ Freight cost is only available for shipments where it is a numeric value "
        "(others say 'See ASN...' or 'Freight included in commodity cost')."
    )
    cdf = df.dropna(subset=["Freight Cost (USD)"])

    c1, c2 = st.columns(2)
    with c1, card("Freight Cost Distribution"):
        fig = px.histogram(cdf, x="Freight Cost (USD)", nbins=50, color_discrete_sequence=[BLUE])
        fig.update_layout(yaxis_title="Shipments")
        show(style(fig))
    with c2, card("Average Freight Cost by Shipment Mode"):
        a = cdf.groupby("Shipment Mode")["Freight Cost (USD)"].mean().reset_index()
        fig = px.bar(a.sort_values("Freight Cost (USD)", ascending=False), x="Shipment Mode",
                     y="Freight Cost (USD)", color="Shipment Mode", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, xaxis_title=None)
        show(style(fig))

    c3, c4 = st.columns(2)
    with c3, card("Freight Cost Spread by Mode (Box Plot)"):
        log_y = st.toggle("Log scale", value=False, key="box_log")
        fig = px.box(cdf, x="Shipment Mode", y="Freight Cost (USD)", color="Shipment Mode",
                     color_discrete_sequence=PALETTE, log_y=log_y)
        fig.update_layout(showlegend=False, xaxis_title=None)
        show(style(fig))
    with c4, card("Freight Cost vs Order Value"):
        fig = px.scatter(cdf, x="Line Item Value", y="Freight Cost (USD)", color="Shipment Mode",
                         opacity=0.6, color_discrete_sequence=PALETTE)
        show(style(fig))

    c5, c6 = st.columns(2)
    with c5, card("Median Freight per Kg by Mode", "Cost efficiency - lower is better"):
        a = df.dropna(subset=["Freight per Kg (USD)"]).groupby("Shipment Mode")["Freight per Kg (USD)"].median().reset_index()
        fig = px.bar(a, x="Shipment Mode", y="Freight per Kg (USD)", color="Shipment Mode", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, xaxis_title=None)
        show(style(fig))
    with c6, card("Top 10 Countries by Total Freight Spend"):
        a = cdf.groupby("Country")["Freight Cost (USD)"].sum().nlargest(10).reset_index()
        show(hbar(a, "Freight Cost (USD)", "Country", PINK))

# ----------------------------------------------------------------------------
# 9. TAB - DELIVERY
# ----------------------------------------------------------------------------
with tab_del:
    st.caption("Delay = Delivered date − Scheduled date.  Negative = early, 0 = on time, positive = late.")
    ddf = df.dropna(subset=["Delivery Delay (Days)"])

    c1, c2 = st.columns(2)
    with c1, card("Delivery Delay Distribution"):
        trim = st.toggle("Hide extreme outliers (beyond ±60 days)", value=True, key="delay_trim")
        d = ddf[ddf["Delivery Delay (Days)"].between(-60, 60)] if trim else ddf
        fig = px.histogram(d, x="Delivery Delay (Days)", nbins=60, color_discrete_sequence=[BLUE])
        fig.add_vline(x=0, line_dash="dash", line_color=NAVY)
        fig.update_layout(yaxis_title="Shipments")
        show(style(fig))
    with c2, card("Average Delay by Shipment Mode"):
        a = ddf.groupby("Shipment Mode")["Delivery Delay (Days)"].mean().reset_index()
        a["Result"] = np.where(a["Delivery Delay (Days)"] > 0, "Late", "Early")
        fig = px.bar(a.sort_values("Delivery Delay (Days)"), x="Shipment Mode", y="Delivery Delay (Days)",
                     color="Result", color_discrete_map=STATUS_COLORS)
        fig.update_layout(xaxis_title=None)
        show(style(fig))

    c3, c4 = st.columns(2)
    with c3, card("Delivery Status by Mode (%)"):
        ct = pd.crosstab(ddf["Shipment Mode"], ddf["Delivery Status"], normalize="index").mul(100).round(1)
        ct = ct.reset_index().melt(id_vars="Shipment Mode", var_name="Status", value_name="Percent")
        fig = px.bar(ct, x="Shipment Mode", y="Percent", color="Status", color_discrete_map=STATUS_COLORS)
        fig.update_layout(barmode="stack", xaxis_title=None)
        show(style(fig))
    with c4, card("Monthly On-time / Early Rate (%)"):
        m = (
            ddf.assign(ok=(ddf["Delivery Delay (Days)"] <= 0) * 100)
            .groupby(pd.Grouper(key="Delivered to Client Date", freq="QS"))["ok"].mean().reset_index()
        )
        fig = px.line(m, x="Delivered to Client Date", y="ok", markers=True, color_discrete_sequence=[NAVY])
        fig.update_layout(xaxis_title=None, yaxis_title="% on-time (quarterly)")
        show(style(fig))

    with card("Average Delay - Top 10 Busiest Countries"):
        top = ddf["Country"].value_counts().head(10).index
        a = ddf[ddf["Country"].isin(top)].groupby("Country")["Delivery Delay (Days)"].mean().reset_index()
        a["Result"] = np.where(a["Delivery Delay (Days)"] > 0, "Late", "Early")
        fig = px.bar(a.sort_values("Delivery Delay (Days)"), x="Delivery Delay (Days)", y="Country",
                     orientation="h", color="Result", color_discrete_map=STATUS_COLORS)
        fig.update_layout(yaxis_title=None)
        show(style(fig))

# ----------------------------------------------------------------------------
# 10. TAB - PRODUCTS
# ----------------------------------------------------------------------------
with tab_prod:
    c1, c2 = st.columns(2)
    with c1, card("Sub Classification"):
        show(hbar(top_n(df["Sub Classification"], 10), "count", "label", LAV))
    with c2, card("Top 10 Dosage Forms"):
        show(hbar(top_n(df["Dosage Form"], 10), "count", "label", SKY))
    c3, c4 = st.columns(2)
    with c3, card("Top 10 Molecules / Test Types"):
        show(hbar(top_n(df["Molecule/Test Type"], 10), "count", "label", GREEN))
    with c4, card("Order Value by Product Group"):
        a = df.groupby("Product Group")["Line Item Value"].sum().reset_index()
        fig = px.pie(a, names="Product Group", values="Line Item Value", hole=0.55, color_discrete_sequence=PALETTE)
        show(style(fig))

# ----------------------------------------------------------------------------
# 11. TAB - VENDORS & TERMS
# ----------------------------------------------------------------------------
with tab_vend:
    c1, c2 = st.columns(2)
    with c1, card("Vendor INCO Terms"):
        s = top_n(df["Vendor INCO Term"], 10)
        fig = px.bar(s, x="label", y="count", color="label", color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None)
        show(style(fig))
    with c2, card("Top 10 Vendors by Shipments"):
        show(hbar(top_n(df["Vendor"], 10), "count", "label", NAVY))
    c3, c4 = st.columns(2)
    with c3, card("Fulfill Via"):
        s = top_n(df["Fulfill Via"], 10)
        fig = px.pie(s, names="label", values="count", hole=0.55, color_discrete_sequence=PALETTE)
        show(style(fig))
    with c4, card("Managed By"):
        show(hbar(top_n(df["Managed By"], 10), "count", "label", BLUE))

# ----------------------------------------------------------------------------
# 12. TAB - CORRELATION
# ----------------------------------------------------------------------------
with tab_corr:
    num = df[NUM_COLS]
    with card("Correlation Heatmap", "Lower triangle only; values closer to ±1 mean a stronger relationship"):
        corr = num.corr()
        masked = corr.where(np.tril(np.ones(corr.shape, dtype=bool), k=-1))
        fig = px.imshow(masked, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
        fig.update_layout(coloraxis_colorbar=dict(title=""))
        show(style(fig, 460))
    with card("Pair Plot (random sample of 1,500 rows)"):
        cols = ["Line Item Quantity", "Line Item Value", "Weight (Kilograms)", "Freight Cost (USD)"]
        sample = df[cols].dropna()
        sample = sample.sample(min(1500, len(sample)), random_state=42) if len(sample) else sample
        if len(sample) > 1:
            fig = px.scatter_matrix(sample, dimensions=cols, opacity=0.5, color_discrete_sequence=[BLUE])
            fig.update_traces(diagonal_visible=False, marker=dict(size=3))
            show(style(fig, 560))
        else:
            st.info("Not enough rows for a pair plot with the current filters.")

# ----------------------------------------------------------------------------
# 13. TAB - INSIGHTS (auto-generated from the filtered data)
# ----------------------------------------------------------------------------
with tab_ins:
    with card("Key Insights (update automatically with filters)"):
        bullets = []
        mode_share = df["Shipment Mode"].value_counts(normalize=True) * 100
        bullets.append(f"**Shipment mode:** `{mode_share.index[0]}` is the most used mode ({mode_share.iloc[0]:.1f}% of shipments).")
        cs = df["Country"].value_counts()
        bullets.append(f"**Top market:** `{cs.index[0]}` with {cs.iloc[0]:,} shipments; top 3 countries cover {cs.head(3).sum() / len(df) * 100:.1f}% of volume.")
        if len(known_delay):
            bullets.append(
                f"**Delivery:** {on_time:.1f}% of shipments arrive on time or early; "
                f"{(known_delay > 0).mean() * 100:.1f}% arrive late (average {known_delay.mean():+.1f} days vs schedule)."
            )
            worst = df.dropna(subset=["Delivery Delay (Days)"]).groupby("Shipment Mode")["Delivery Delay (Days)"].mean()
            bullets.append(f"**Slowest mode:** `{worst.idxmax()}` has the highest average delay ({worst.max():+.1f} days).")
        if len(freight_known):
            fm = df.groupby("Shipment Mode")["Freight Cost (USD)"].mean().dropna()
            bullets.append(
                f"**Freight:** median freight cost is ${freight_known.median():,.0f} but mean is ${freight_known.mean():,.0f} "
                f"- a few very expensive shipments pull the average up."
            )
            if len(fm):
                bullets.append(f"**Costliest mode:** `{fm.idxmax()}` (avg ${fm.max():,.0f} per shipment).")
            pair = df[["Weight (Kilograms)", "Freight Cost (USD)", "Line Item Value"]].corr()
            bullets.append(
                f"**Cost driver:** correlation of freight with weight is {pair.loc['Weight (Kilograms)', 'Freight Cost (USD)']:.2f} "
                f"vs {pair.loc['Line Item Value', 'Freight Cost (USD)']:.2f} with order value."
            )
        miss = df["Freight Cost (USD)"].isna().mean() * 100
        bullets.append(f"**Data quality:** freight cost is not numeric for {miss:.1f}% of rows - treat cost averages with care.")
        for b in bullets:
            st.markdown(f"- {b}")

# ----------------------------------------------------------------------------
# 14. TAB - DATA
# ----------------------------------------------------------------------------
with tab_data:
    with card("Filtered Data"):
        show_df(df.head(1000))
        st.caption(f"Showing first 1,000 of {len(df):,} rows")
        st.download_button(
            "⬇️ Download filtered data (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            file_name="fedex_filtered_data.csv",
            mime="text/csv",
        )
