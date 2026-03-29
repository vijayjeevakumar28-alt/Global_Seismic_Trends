import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from urllib.parse import quote_plus
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(page_title="Global Seismic Trends", page_icon="🌍", layout="wide")

@st.cache_resource
def get_engine():
    pw = quote_plus("WelcomeGlobal1@")
    return create_engine(f"mysql+mysqlconnector://root:{pw}@127.0.0.1:3306/earthquake_db")

@st.cache_data(ttl=600)
def load_data():
    engine = get_engine()
    df = pd.read_sql("SELECT * FROM earthquakes", con=engine)
    df["time"] = pd.to_datetime(df["time"], errors="coerce")
    return df

def sidebar_filters(df):
    st.sidebar.title("🔍 Filters")
    years = sorted(df["year"].dropna().unique().astype(int))
    selected_years = st.sidebar.multiselect("Year", years, default=years)
    mag_range = st.sidebar.slider("Magnitude Range", float(df["mag"].min()), float(df["mag"].max()), (float(df["mag"].min()), float(df["mag"].max())))
    depth_cats = df["depth_category"].dropna().unique().tolist()
    selected_depth = st.sidebar.multiselect("Depth Category", depth_cats, default=depth_cats)
    filtered = df[df["year"].isin(selected_years) & df["mag"].between(*mag_range) & df["depth_category"].isin(selected_depth)]
    return filtered

def show_kpis(df):
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("🌐 Total Events", f"{len(df):,}")
    col2.metric("⚡ Max Magnitude", f"{df['mag'].max():.1f}")
    col3.metric("📏 Avg Depth (km)", f"{df['depth_km'].mean():.1f}")
    col4.metric("🌊 Tsunami Events", f"{df['tsunami'].sum():,}")
    col5.metric("🗺️ Countries", f"{df['country'].nunique()}")

def tab_map(df):
    st.subheader("🗺️ Global Earthquake Map")
    sample = df.dropna(subset=["latitude","longitude"]).sample(min(3000, len(df)), random_state=42)
    fig = px.scatter_geo(sample, lat="latitude", lon="longitude", color="mag", size=sample["mag"].clip(lower=4), hover_name="place", hover_data={"mag": True, "depth_km": True}, color_continuous_scale="Reds", projection="natural earth", title="Earthquake Locations")
    fig.update_layout(height=550)
    st.plotly_chart(fig, use_container_width=True)

def tab_time(df):
    st.subheader("📅 Time Analysis")
    c1, c2 = st.columns(2)
    with c1:
        yearly = df.groupby("year").size().reset_index(name="count")
        st.plotly_chart(px.bar(yearly, x="year", y="count", title="Earthquakes per Year", color="count", color_continuous_scale="Blues"), use_container_width=True)
    with c2:
        monthly = df.groupby("month").size().reset_index(name="count")
        st.plotly_chart(px.line(monthly, x="month", y="count", markers=True, title="Earthquakes by Month"), use_container_width=True)
    c3, c4 = st.columns(2)
    with c3:
        dow = df.groupby("day_of_week").size().reset_index(name="count")
        st.plotly_chart(px.bar(dow, x="day_of_week", y="count", title="Earthquakes by Day of Week", color="count", color_continuous_scale="Purples"), use_container_width=True)
    with c4:
        hourly = df.groupby("hour").size().reset_index(name="count")
        st.plotly_chart(px.bar(hourly, x="hour", y="count", title="Earthquakes by Hour", color="count", color_continuous_scale="Oranges"), use_container_width=True)

def tab_magnitude(df):
    st.subheader("⚡ Magnitude & Depth")
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(px.histogram(df, x="mag", nbins=40, title="Magnitude Distribution", color_discrete_sequence=["#e74c3c"]), use_container_width=True)
    with c2:
        st.plotly_chart(px.histogram(df, x="depth_km", nbins=40, title="Depth Distribution (km)", color_discrete_sequence=["#3498db"]), use_container_width=True)
    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(px.scatter(df.sample(min(2000,len(df)), random_state=1), x="depth_km", y="mag", color="depth_category", title="Magnitude vs Depth", opacity=0.5), use_container_width=True)
    with c4:
        dc = df["depth_category"].value_counts().reset_index()
        dc.columns = ["depth_category","count"]
        st.plotly_chart(px.pie(dc, names="depth_category", values="count", title="Depth Category Distribution"), use_container_width=True)
    st.subheader("🏆 Top 10 Strongest Earthquakes")
    st.dataframe(df.nlargest(10,"mag")[["time","place","mag","depth_km","country","tsunami"]].reset_index(drop=True), use_container_width=True)

def tab_country(df):
    st.subheader("🌍 Country Analysis")
    top_n = st.slider("Show Top N Countries", 5, 30, 15)
    c1, c2 = st.columns(2)
    with c1:
        top_freq = df[df["country"] != "Unknown"].groupby("country").size().nlargest(top_n).reset_index(name="count")
        fig = px.bar(top_freq, x="count", y="country", orientation="h", title=f"Top {top_n} by Frequency", color="count", color_continuous_scale="Reds")
        fig.update_layout(yaxis={"categoryorder":"total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        top_mag = df[df["country"] != "Unknown"].groupby("country")["mag"].mean().nlargest(top_n).reset_index()
        top_mag.columns = ["country","avg_mag"]
        fig = px.bar(top_mag, x="avg_mag", y="country", orientation="h", title=f"Top {top_n} by Avg Magnitude", color="avg_mag", color_continuous_scale="Oranges")
        fig.update_layout(yaxis={"categoryorder":"total ascending"})
        st.plotly_chart(fig, use_container_width=True)

def tab_data(df):
    st.subheader("📋 Raw Data")
    st.write(f"Showing {len(df):,} records")
    st.dataframe(df[["time","place","country","mag","depth_km","depth_category","tsunami","year","month"]].reset_index(drop=True), use_container_width=True, height=400)
    st.download_button("⬇️ Download CSV", df.to_csv(index=False).encode("utf-8"), "earthquake_data.csv", "text/csv")

def main():
    st.title("🌍 Global Seismic Trends: Data-Driven Earthquake Insights")
    st.markdown("*GUVI | HCL Capstone Project*")
    st.markdown("---")
    with st.spinner("Loading data from MySQL..."):
        try:
            df = load_data()
        except Exception as e:
            st.error(f"❌ Database Error: {e}")
            st.stop()
    filtered_df = sidebar_filters(df)
    st.caption(f"Filtered: **{len(filtered_df):,}** records")
    show_kpis(filtered_df)
    st.markdown("---")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🗺️ World Map", "📅 Time Analysis", "⚡ Magnitude & Depth", "🌍 Country Analysis", "📋 Raw Data"])
    with tab1: tab_map(filtered_df)
    with tab2: tab_time(filtered_df)
    with tab3: tab_magnitude(filtered_df)
    with tab4: tab_country(filtered_df)
    with tab5: tab_data(filtered_df)

if __name__ == "__main__":
    main()