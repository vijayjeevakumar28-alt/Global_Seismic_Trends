import pandas as pd
import numpy as np
import re
import os
from sqlalchemy import create_engine
from urllib.parse import quote_plus

# ─────────────────────────────────────────────
# 1. LOAD DATA
# ─────────────────────────────────────────────
def load_data(filepath="data/earthquakes_raw.csv"):
    print(f"[1] Loading data from {filepath} ...")
    df = pd.read_csv(filepath)
    print(f"    Shape: {df.shape}")
    for col in ["time", "updated"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, errors="coerce")
    return df

# ─────────────────────────────────────────────
# 2. CLEAN TEXT FIELDS
# ─────────────────────────────────────────────
def extract_country(place_str):
    if not isinstance(place_str, str):
        return "Unknown"
    match = re.search(r",\s*([^,]+)$", place_str)
    if match:
        return match.group(1).strip()
    return place_str.strip()

def clean_text_fields(df):
    print("[2] Cleaning text fields ...")
    df["country"] = df["place"].apply(extract_country)
    str_cols = ["magType", "status", "type", "net", "sources",
                "types", "locationSource", "magSource"]
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.lower()
            df[col] = df[col].replace("nan", None)
    df["place"] = df["place"].astype(str).str.strip()
    return df

# ─────────────────────────────────────────────
# 3. CLEAN NUMERIC FIELDS
# ─────────────────────────────────────────────
def clean_numeric_fields(df):
    print("[3] Cleaning numeric fields ...")
    numeric_cols = ["mag", "depth_km", "nst", "dmin", "rms", "gap",
                    "magError", "depthError", "magNst", "sig",
                    "latitude", "longitude", "tsunami"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["mag", "depth_km", "nst", "dmin", "rms", "gap",
                "magError", "depthError", "magNst"]:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())
    df["sig"]     = df["sig"].fillna(0).astype(int)
    df["tsunami"] = df["tsunami"].fillna(0).astype(int)
    return df

# ─────────────────────────────────────────────
# 4. ADD DERIVED COLUMNS
# ─────────────────────────────────────────────
def add_derived_columns(df):
    print("[4] Adding derived columns ...")
    df["year"]        = df["time"].dt.year
    df["month"]       = df["time"].dt.month
    df["day"]         = df["time"].dt.day
    df["hour"]        = df["time"].dt.hour
    df["day_of_week"] = df["time"].dt.day_name()

    def categorize_depth(d):
        if pd.isna(d):  return "Unknown"
        if d < 70:      return "Shallow"
        if d < 300:     return "Intermediate"
        return "Deep"

    def categorize_mag(m):
        if pd.isna(m):  return "Unknown"
        if m < 4.0:     return "Minor"
        if m < 5.0:     return "Light"
        if m < 6.0:     return "Moderate"
        if m < 7.0:     return "Strong"
        if m < 8.0:     return "Major"
        return "Great"

    df["depth_category"] = df["depth_km"].apply(categorize_depth)
    df["mag_category"]   = df["mag"].apply(categorize_mag)
    return df

# ─────────────────────────────────────────────
# 5. STORE IN MYSQL
# ─────────────────────────────────────────────
def store_to_mysql(df, host="127.0.0.1", user="root",
                   password="WelcomeGlobal1@", database="earthquake_db"):
    print(f"\n[5] Connecting to MySQL ({database}) ...")
    try:
        pw = quote_plus(password)
        engine = create_engine(
            f"mysql+mysqlconnector://{user}:{pw}@{host}:3306/{database}"
        )
        df_mysql = df.copy()
        for col in ["time", "updated"]:
            if col in df_mysql.columns:
                df_mysql[col] = df_mysql[col].dt.tz_localize(None)
        cols_to_store = [
            "id", "time", "updated", "latitude", "longitude", "depth_km",
            "mag", "magType", "place", "status", "tsunami", "sig",
            "net", "nst", "dmin", "rms", "gap", "magError", "depthError",
            "magNst", "locationSource", "magSource", "types", "ids",
            "sources", "type", "country", "year", "month", "day", "hour",
            "day_of_week", "depth_category", "mag_category"
        ]
        cols_to_store = [c for c in cols_to_store if c in df_mysql.columns]
        df_mysql = df_mysql[cols_to_store]
        df_mysql.to_sql("earthquakes", con=engine, if_exists="replace",
                        index=False, chunksize=500)
        print(f"    SUCCESS! {len(df_mysql)} rows inserted!")
        engine.dispose()
    except Exception as e:
        print(f"    ERROR: {e}")

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    print("=" * 50)
    print("  Global Seismic Trends - Data Cleaning")
    print("=" * 50)

    df = load_data("data/earthquakes_raw.csv")
    df = clean_text_fields(df)
    df = clean_numeric_fields(df)
    df = add_derived_columns(df)

    print(f"\n    Total records : {len(df)}")
    print(f"    Columns       : {len(df.columns)}")

    df.to_csv("data/earthquakes_cleaned.csv", index=False)
    print("    Cleaned CSV saved!")

    store_to_mysql(df)

if __name__ == "__main__":
    main()