import unicodedata

import pandas as pd
from rapidfuzz import fuzz, process

from .config import MATCH_THRESHOLD, SFAX_BBOX, SFAX_CENTER_LAT, SFAX_CENTER_LON, REPORTS_DIR


def _normalize(name):
    if not isinstance(name, str):
        return ""
    # Remove accents
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_str = "".join(c for c in nfkd if not unicodedata.combining(c))
    return ascii_str.upper().strip()


def _is_in_sfax_bbox(lat, lon):
    return (
        SFAX_BBOX["lat_min"] <= lat <= SFAX_BBOX["lat_max"]
        and SFAX_BBOX["lon_min"] <= lon <= SFAX_BBOX["lon_max"]
    )


def match_stops(stations_df, infrastructure_df):
    """Fuzzy match station master stops to GPS coordinates from infrastructure data.

    Returns:
        stations_df with added stop_lat, stop_lon columns and a match report DataFrame.
    """
    # Filter infrastructure to valid coordinates within Sfax bbox
    infra = infrastructure_df.dropna(subset=["lat", "lon"]).copy()
    infra = infra[infra.apply(lambda r: _is_in_sfax_bbox(r["lat"], r["lon"]), axis=1)]

    # Build lookup: normalized infra stop name -> (lat, lon, original name)
    infra_names = infra["Nom de la station"].dropna().unique().tolist()
    infra_norm = {_normalize(n): n for n in infra_names}

    # Build a mapping from infra name to first matching coords
    infra_coords = {}
    for _, row in infra.iterrows():
        name = row["Nom de la station"]
        if pd.isna(name) or not name.strip():
            continue
        key = _normalize(name)
        if key and key not in infra_coords:
            infra_coords[key] = (row["lat"], row["lon"])

    # Match each station
    results = []
    norm_infra_keys = list(infra_coords.keys())

    for _, station in stations_df.iterrows():
        station_name_fr = station.get("station_fr", "")
        station_name_ar = station.get("delstation", "")
        cod = station["cod_station"]
        norm_station = _normalize(station_name_fr)

        match_name = ""
        match_score = 0
        lat = SFAX_CENTER_LAT
        lon = SFAX_CENTER_LON
        status = "unmatched"

        if norm_station and norm_infra_keys:
            # Try token_set_ratio first (handles partial name matches better)
            result_set = process.extractOne(
                norm_station, norm_infra_keys, scorer=fuzz.token_set_ratio
            )
            result_sort = process.extractOne(
                norm_station, norm_infra_keys, scorer=fuzz.token_sort_ratio
            )
            # Take the best of both scorers
            if result_set and result_sort:
                if result_set[1] >= result_sort[1]:
                    result = result_set
                else:
                    result = result_sort
            else:
                result = result_set or result_sort

            if result:
                best_match, score, _ = result
                if score >= MATCH_THRESHOLD:
                    lat, lon = infra_coords[best_match]
                    match_name = infra_norm.get(best_match, best_match)
                    match_score = score
                    status = "matched"
                else:
                    match_name = infra_norm.get(best_match, best_match)
                    match_score = score
                    status = "below_threshold"

        results.append({
            "cod_station": cod,
            "station_fr": station_name_fr,
            "station_ar": station_name_ar,
            "matched_infra_name": match_name,
            "match_score": match_score,
            "status": status,
            "stop_lat": lat,
            "stop_lon": lon,
        })

    report_df = pd.DataFrame(results)

    # Merge coords back to stations
    coords = report_df[["cod_station", "stop_lat", "stop_lon"]].copy()
    stations_with_coords = stations_df.merge(coords, on="cod_station", how="left")
    stations_with_coords["stop_lat"] = stations_with_coords["stop_lat"].fillna(SFAX_CENTER_LAT)
    stations_with_coords["stop_lon"] = stations_with_coords["stop_lon"].fillna(SFAX_CENTER_LON)

    return stations_with_coords, report_df


def save_match_report(report_df):
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORTS_DIR / "stop_match_report.csv"
    report_df.to_csv(path, index=False, encoding="utf-8-sig")
    matched = (report_df["status"] == "matched").sum()
    total = len(report_df)
    print(f"Stop matching: {matched}/{total} matched ({matched/total*100:.1f}%)")
    print(f"Match report saved to {path}")
    return path
