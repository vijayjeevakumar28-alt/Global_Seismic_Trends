import requests
import pandas as pd
from datetime import datetime, timedelta
import calendar
import time
import os

# USGS Earthquake API endpoint
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

def fetch_earthquake_data(start_date, end_date, min_magnitude=4):
    """Fetch earthquake data from USGS API for a given date range."""
    params = {
        "format": "geojson",
        "starttime": start_date,
        "endtime": end_date,
        "minmagnitude": min_magnitude,
        "orderby": "time"
    }

    try:
        response = requests.get(URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        records = []
        for feature in data.get("features", []):
            props = feature.get("properties", {})
            geom = feature.get("geometry", {})
            coords = geom.get("coordinates", [None, None, None])

            record = {
                "id":               feature.get("id"),
                "time":             props.get("time"),
                "updated":          props.get("updated"),
                "latitude":         coords[1],
                "longitude":        coords[0],
                "depth_km":         coords[2],
                "mag":              props.get("mag"),
                "magType":          props.get("magType"),
                "place":            props.get("place"),
                "status":           props.get("status"),
                "tsunami":          props.get("tsunami"),
                "sig":              props.get("sig"),
                "net":              props.get("net"),
                "nst":              props.get("nst"),
                "dmin":             props.get("dmin"),
                "rms":              props.get("rms"),
                "gap":              props.get("gap"),
                "magError":         props.get("magError"),
                "depthError":       props.get("depthError"),
                "magNst":           props.get("magNst"),
                "locationSource":   props.get("locationSource"),
                "magSource":        props.get("magSource"),
                "types":            props.get("types"),
                "ids":              props.get("ids"),
                "sources":          props.get("sources"),
                "type":             props.get("type"),
            }
            records.append(record)

        return records

    except requests.exceptions.RequestException as e:
        print(f"  [ERROR] Request failed for {start_date} to {end_date}: {e}")
        return []


def collect_data_by_month(start_year=2020, end_year=2024, min_magnitude=4):
    """Loop through each month/year and collect data."""
    all_records = []

    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            # Don't fetch future months
            if year == end_year and month > datetime.now().month:
                break

            first_day = f"{year}-{month:02d}-01"
            last_day_num = calendar.monthrange(year, month)[1]
            last_day = f"{year}-{month:02d}-{last_day_num}"

            print(f"  Fetching {year}-{month:02d} ...", end="")
            records = fetch_earthquake_data(first_day, last_day, min_magnitude)
            print(f" {len(records)} records")
            all_records.extend(records)

            # Be polite to the API
            time.sleep(0.5)

    return all_records


def main():
    print("=" * 60)
    print("  Global Seismic Trends - Data Collection")
    print("=" * 60)

    print("\n[1] Collecting earthquake data (2020-2024, mag >= 4)...")
    records = collect_data_by_month(start_year=2020, end_year=2024, min_magnitude=4)

    print(f"\n[2] Total records collected: {len(records)}")

    # Convert to DataFrame
    df = pd.DataFrame(records)

    # Convert timestamps from milliseconds to datetime
    df["time"]    = pd.to_datetime(df["time"], unit="ms", utc=True)
    df["updated"] = pd.to_datetime(df["updated"], unit="ms", utc=True)

    print(f"[3] DataFrame shape: {df.shape}")
    print(f"[4] Columns: {list(df.columns)}")
    print("\nSample rows:")
    print(df[["id","time","mag","place","depth_km"]].head(5).to_string(index=False))

    # Save raw data
    os.makedirs("data", exist_ok=True)
    output_path = "data/earthquakes_raw.csv"
    df.to_csv(output_path, index=False)
    print(f"\n[5] Raw data saved to: {output_path}")

    return df


if __name__ == "__main__":
    df = main()