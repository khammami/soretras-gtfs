import json
import shutil
import zipfile
from pathlib import Path

from .config import OUTPUT_DIR, REPORTS_DIR, SFAX_BBOX
from .load_raw import load_infrastructure
from .build_gtfs import (
    build_agency,
    build_feed_info,
    build_stops_from_infra,
)


def run():
    print("=" * 60)
    print("SORETRAS GTFS Feed Generator (stops only)")
    print("=" * 60)

    # Step 1: Load infrastructure data (real GPS coordinates)
    print("\n[1/4] Loading infrastructure data...")
    infrastructure = load_infrastructure()
    print(f"  Infrastructure: {len(infrastructure)} rows")

    # Step 2: Build GTFS tables (stops only)
    print("\n[2/4] Building GTFS tables...")
    agency_df = build_agency()
    feed_info_df = build_feed_info()
    stops_df = build_stops_from_infra(infrastructure)

    print(f"  agency.txt: {len(agency_df)} rows")
    print(f"  stops.txt: {len(stops_df)} rows")
    print(f"  feed_info.txt: {len(feed_info_df)} rows")

    # Step 3: Write GTFS files to zip
    print("\n[3/4] Packaging GTFS feed...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = OUTPUT_DIR / "soretras-gtfs.zip"

    gtfs_files = {
        "agency.txt": agency_df,
        "stops.txt": stops_df,
        "feed_info.txt": feed_info_df,
    }

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, df in gtfs_files.items():
            csv_content = df.to_csv(index=False)
            zf.writestr(filename, csv_content)

    print(f"  GTFS feed written to {zip_path}")

    # Step 4: Generate map
    print("\n[4/4] Generating station map...")
    _generate_map(infrastructure, stops_df)

    # Summary
    print("\n  Summary")
    print(f"  Output: {zip_path}")
    print(f"  Stops published: {len(stops_df)}")
    print("\nDone!")


def _generate_map(infrastructure, stops_df):
    """Generate GeoJSON files and copy the map HTML to output/."""
    # Infrastructure stops GeoJSON (all surveyed stops with real coords)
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

    # GTFS stops GeoJSON (only stops with real GPS coordinates)
    gtfs_features = []
    for _, r in stops_df.iterrows():
        gtfs_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(r["stop_lon"]), float(r["stop_lat"])]},
            "properties": {
                "stop_id": str(r["stop_id"]),
                "stop_name": str(r["stop_name"]),
            },
        })
    with open(OUTPUT_DIR / "stops_gtfs.geojson", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": gtfs_features}, f, ensure_ascii=False)

    # Copy map HTML
    map_src = Path(__file__).parent.parent / "map.html"
    if map_src.exists():
        shutil.copy2(map_src, OUTPUT_DIR / "index.html")

    print(f"  Map: {OUTPUT_DIR / 'index.html'}")
    print(f"  Infrastructure stops: {len(infra_features)}")
    print(f"  GTFS stops: {len(gtfs_features)}")


if __name__ == "__main__":
    run()
