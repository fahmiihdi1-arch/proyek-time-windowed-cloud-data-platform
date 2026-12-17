import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

st.set_page_config(
    page_title="Earthquake Analytics Platform (IPDS)",
    page_icon="🌍",
    layout="wide",
)

# Koneksi aman melalui Streamlit Secrets
@st.cache_resource
def get_connection():
    return psycopg2.connect(st.secrets["SUPABASE_DB_URL"])

@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(st.secrets["SUPABASE_DB_URL"])
    df_fact = pd.read_sql("SELECT * FROM fact_earthquakes ORDER BY event_time_utc DESC", conn)
    df_audit = pd.read_sql("SELECT * FROM pipeline_run_audit ORDER BY created_at DESC", conn)
    conn.close()
    df_fact["event_time_utc"] = pd.to_datetime(df_fact["event_time_utc"], utc=True)
    return df_fact, df_audit

st.title("🌍 Time-Windowed Earthquake Analytics Dashboard")
st.caption("Powered by Public REST API → PySpark (Colab) → Supabase PostgreSQL → Streamlit Cloud")

try:
    df, df_audit = load_data()
except Exception as e:
    st.error(f"Gagal terhubung ke Supabase PostgreSQL: {e}")
    st.stop()

if df.empty:
    st.warning("Database masih kosong. Jalankan notebook ETL di Google Colab terlebih dahulu.")
    st.stop()

# ==================== SIDEBAR FILTERS ====================
st.sidebar.header("🔍 Filter Interaktif")

# 1. Filter Rentang Tanggal / Waktu UTC
min_date = df["event_time_utc"].dt.date.min()
max_date = df["event_time_utc"].dt.date.max()
date_range = st.sidebar.date_input(
    "Rentang Tanggal (UTC)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

# 2. Filter Negara / Wilayah
all_regions = sorted(df["region"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect("Negara / Wilayah", options=all_regions, default=[])

# 3. Filter Magnitudo (Slider & Kategori)
min_mag, max_mag = float(df["magnitude"].min()), float(df["magnitude"].max())
mag_range = st.sidebar.slider("Rentang Magnitudo", min_mag, max_mag, (min_mag, max_mag), step=0.1)
mag_cats = st.sidebar.multiselect(
    "Kategori Magnitudo",
    options=sorted(df["magnitude_category"].dropna().unique().tolist()),
    default=[],
)

# 4. Filter Kedalaman (Slider & Kategori)
min_dep, max_dep = float(df["depth_km"].min()), float(df["depth_km"].max())
dep_range = st.sidebar.slider("Rentang Kedalaman (km)", min_dep, max_dep, (min_dep, max_dep), step=1.0)
dep_cats = st.sidebar.multiselect(
    "Kategori Kedalaman",
    options=sorted(df["depth_category"].dropna().unique().tolist()),
    default=[],
)

# 5. Filter Risiko Domain
st.sidebar.subheader("⚠️ Risiko Domain")
tsunami_only = st.sidebar.checkbox("Hanya Event dengan Flag Tsunami")
selected_alerts = st.sidebar.multiselect(
    "Level Alert",
    options=sorted(df["alert"].dropna().unique().tolist()),
    default=[],
)
selected_types = st.sidebar.multiselect(
    "Tipe Event",
    options=sorted(df["event_type"].dropna().unique().tolist()),
    default=[],
)

# ==================== APPLY FILTERS ====================
filtered = df.copy()

if isinstance(date_range, tuple) and len(date_range) == 2:
    filtered = filtered[
        (filtered["event_time_utc"].dt.date >= date_range[0])
        & (filtered["event_time_utc"].dt.date <= date_range[1])
    ]

if selected_regions:
    filtered = filtered[filtered["region"].isin(selected_regions)]

filtered = filtered[
    (filtered["magnitude"] >= mag_range[0]) & (filtered["magnitude"] <= mag_range[1])
]
if mag_cats:
    filtered = filtered[filtered["magnitude_category"].isin(mag_cats)]

filtered = filtered[
    (filtered["depth_km"] >= dep_range[0]) & (filtered["depth_km"] <= dep_range[1])
]
if dep_cats:
    filtered = filtered[filtered["depth_category"].isin(dep_cats)]

if tsunami_only:
    filtered = filtered[filtered["tsunami"] == 1]
if selected_alerts:
    filtered = filtered[filtered["alert"].isin(selected_alerts)]
if selected_types:
    filtered = filtered[filtered["event_type"].isin(selected_types)]

# ==================== KPI CARDS ====================
c1, c2, c3, c4 = st.columns(4)
c1.metric("Event Terfilter / Total DB", f"{len(filtered):,} / {len(df):,}")
c2.metric("Rata-rata Magnitudo", f"{filtered['magnitude'].mean():.2f}" if not filtered.empty else "-")
c3.metric("Magnitudo Tertinggi", f"{filtered['magnitude'].max():.2f}" if not filtered.empty else "-")
c4.metric("Event Tsunami Flag", f"{int(filtered['tsunami'].sum()):,}" if not filtered.empty else "0")

st.divider()

# ==================== MULTI-VIEW ANALYTICS ====================
tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ Peta & Tren Waktu",
    "📊 Distribusi & Wilayah",
    "🔎 Data Explorer",
    "🧾 Riwayat Audit Pipeline",
])

with tab1:
    st.subheader("Peta Episentrum Interaktif")
    if not filtered.empty:
        fig_map = px.scatter_mapbox(
            filtered,
            lat="latitude",
            lon="longitude",
            color="magnitude_category",
            size="magnitude",
            hover_name="place",
            hover_data=["magnitude", "depth_km", "event_time_utc", "depth_category", "tsunami"],
            zoom=1,
            height=450,
            mapbox_style="open-street-map",
        )
        fig_map.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0})
        st.plotly_chart(fig_map, use_container_width=True)

        st.subheader("Tren Time-Series Harian (UTC)")
        daily = (
            filtered.groupby(filtered["event_time_utc"].dt.date)
            .size()
            .reset_index(name="event_count")
            .rename(columns={"event_time_utc": "date_utc"})
        )
        fig_line = px.line(daily, x="date_utc", y="event_count", markers=True, title="Jumlah Event per Hari (UTC)")
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("Tidak ada data yang cocok dengan filter.")

with tab2:
    if not filtered.empty:
        col_a, col_b = st.columns(2)
        with col_a:
            mag_dist = filtered["magnitude_category"].value_counts().reset_index()
            mag_dist.columns = ["magnitude_category", "count"]
            fig_mag = px.bar(mag_dist, x="magnitude_category", y="count", color="magnitude_category", title="Distribusi Kategori Magnitudo")
            st.plotly_chart(fig_mag, use_container_width=True)
        with col_b:
            dep_dist = filtered["depth_category"].value_counts().reset_index()
            dep_dist.columns = ["depth_category", "count"]
            fig_dep = px.pie(dep_dist, names="depth_category", values="count", title="Distribusi Zona Kedalaman")
            st.plotly_chart(fig_dep, use_container_width=True)

        top_regions = filtered["region"].value_counts().head(10).reset_index()
        top_regions.columns = ["region", "event_count"]
        fig_reg = px.bar(top_regions, x="event_count", y="region", orientation="h", title="10 Negara/Wilayah Paling Terdampak")
        fig_reg.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_reg, use_container_width=True)

with tab3:
    st.subheader("Data Explorer")
    search_q = st.text_input("Cari lokasi (place/region):")
    show_df = filtered.copy()
    if search_q:
        show_df = show_df[
            show_df["place"].fillna("").str.contains(search_q, case=False)
            | show_df["region"].fillna("").str.contains(search_q, case=False)
        ]
    st.dataframe(show_df, use_container_width=True)

with tab4:
    st.subheader("Riwayat Eksekusi Pipeline (Audit Log)")
    st.dataframe(df_audit, use_container_width=True)
