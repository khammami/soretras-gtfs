import json
import shutil
import zipfile
from pathlib import Path

from .config import OUTPUT_DIR, REPORTS_DIR, SFAX_BBOX
from .load_raw import load_all
from .match_stops import match_stops, save_match_report
from .build_gtfs import (
    build_agency,
    build_feed_info,
    build_stops,
    build_routes,
    build_calendar,
    build_trips_and_stop_times,
)


def run():
    print("=" * 60)
    print("SORETRAS GTFS Feed Generator")
    print("=" * 60)

    # Step 1: Load raw data
    print("\n[1/5] Loading raw data...")
    data = load_all()
    print(f"  Routes: {len(data['routes'])} rows")
    print(f"  Schedule: {len(data['schedule'])} rows")
    print(f"  Route stops: {len(data['route_stops'])} rows")
    print(f"  Stations: {len(data['stations'])} rows")
    print(f"  Infrastructure: {len(data['infrastructure'])} rows")

    # Step 2: Match stops to GPS coordinates
    print("\n[2/5] Matching stops to GPS coordinates...")
    stations_with_coords, match_report = match_stops(
        data["stations"], data["infrastructure"]
    )
    save_match_report(match_report)

    # Step 3: Build GTFS tables
    print("\n[3/5] Building GTFS tables...")
    agency_df = build_agency()
    feed_info_df = build_feed_info()
    stops_df = build_stops(stations_with_coords)
    valid_stop_ids = set(stops_df["stop_id"].astype(str))
    routes_df = build_routes(data["routes"])
    calendar_df = build_calendar(data["schedule"])
    trips_df, stop_times_df = build_trips_and_stop_times(
        data["schedule"], data["route_stops"], data["routes"],
        valid_stop_ids=valid_stop_ids,
    )

    print(f"  agency.txt: {len(agency_df)} rows")
    print(f"  stops.txt: {len(stops_df)} rows")
    print(f"  routes.txt: {len(routes_df)} rows")
    print(f"  calendar.txt: {len(calendar_df)} rows")
    print(f"  trips.txt: {len(trips_df)} rows")
    print(f"  stop_times.txt: {len(stop_times_df)} rows")
    print(f"  feed_info.txt: {len(feed_info_df)} rows")

    # Step 4: Write GTFS files to zip
    print("\n[4/5] Packaging GTFS feed...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = OUTPUT_DIR / "soretras-gtfs.zip"

    gtfs_files = {
        "agency.txt": agency_df,
        "stops.txt": stops_df,
        "routes.txt": routes_df,
        "calendar.txt": calendar_df,
        "trips.txt": trips_df,
        "stop_times.txt": stop_times_df,
        "feed_info.txt": feed_info_df,
    }

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, df in gtfs_files.items():
            csv_content = df.to_csv(index=False)
            zf.writestr(filename, csv_content)

    print(f"  GTFS feed written to {zip_path}")

    # Step 5: Generate map
    print("\n[5/6] Generating station map...")
    _generate_map(data["infrastructure"], match_report)

    # Step 6: Summary
    print("\n[6/6] Summary")
    print(f"  Output: {zip_path}")
    print(f"  Reports: {REPORTS_DIR}")
    print("\n  To validate, run:")
    print("    python -m src.validate --validator-path /path/to/gtfs-validator.jar")
    print("\nDone!")


def _generate_map(infrastructure, match_report):
    """Generate GeoJSON files and copy the map HTML to output/."""
    # Infrastructure stops GeoJSON
    infra_valid = infrastructure.dropna(subset=["lat", "lon"])
    infra_features = []
    for _, r in infra_valid.iterrows():
        infra_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(r["lon"]), float(r["lat"])]},
            "properties": {
                "name": str(r.get("Nom de la station", "")),
                "type": str(r.get("Type de la station", "")),
                "mobilier": str(r.get("Type de mobilier", "")),
                "commune": str(r.get("Commune", "")),
                "delegation": str(r.get("Delegation", "")),
                "bancs": str(r.get("Existence de bancs", "")),
                "eclairage": str(r.get("Existence eclairage", "")),
                "pmr": str(r.get("Existence acces PMR", "")),
            },
        })
    with open(OUTPUT_DIR / "stops_infra.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": infra_features}, f, ensure_ascii=False)

    # Matched GTFS stops GeoJSON
    matched = match_report[match_report["status"] == "matched"]
    gtfs_features = []
    for _, r in matched.iterrows():
        gtfs_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(r["stop_lon"]), float(r["stop_lat"])]},
            "properties": {
                "cod_station": str(r["cod_station"]),
                "station_fr": str(r["station_fr"]),
                "station_ar": str(r.get("station_ar", "")),
                "matched_to": str(r["matched_infra_name"]),
                "score": float(r["match_score"]),
            },
        })
    with open(OUTPUT_DIR / "stops_gtfs_matched.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": gtfs_features}, f, ensure_ascii=False)

    # Copy map HTML
    map_src = Path(__file__).parent.parent / "map.html"
    if map_src.exists():
        shutil.copy2(map_src, OUTPUT_DIR / "index.html")

    print(f"  Map: {OUTPUT_DIR / 'index.html'}")
    print(f"  Infrastructure stops: {len(infra_features)}")
    print(f"  Matched GTFS stops: {len(gtfs_features)}")


if __name__ == "__main__":
    run()
