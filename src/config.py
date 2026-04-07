from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = PROJECT_ROOT / "data-raw"
OUTPUT_DIR = PROJECT_ROOT / "output"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Raw file mappings (UUID filenames -> logical names)
RAW_FILES = {
    "routes": DATA_RAW_DIR / "1116c720-46f0-4450-89b4-3c2cda6bcf8f_ef32041e-96c9-4942-a694-689c3686e4b7.csv",
    "schedule": DATA_RAW_DIR / "62332d69-180d-4209-86b1-c0c3aa0a8f99_ec31c1de-e212-4013-a6f3-bbb48f7d4bb9.csv",
    "route_stops": DATA_RAW_DIR / "3e9ce443-d2a8-4340-a552-434a0c9b9e80_00bf8e24-f965-4c34-9f5c-53f6c5cdba62.csv",
    "stations": DATA_RAW_DIR / "6ffd5a67-c256-490d-b87b-2be0ddd53ca3_1073e1d4-d04d-4e75-97fd-c2714db916ba.csv",
    "infrastructure": DATA_RAW_DIR / "d7948165-1c4c-40e6-bd01-9581e3ab78f0_9da6a1ee-ca88-4a30-8c60-43eb8e29e0e6.csv",
}

# Agency constants
AGENCY = {
    "agency_id": "SORETRAS",
    "agency_name": "SORETRAS - Société Régionale de Transport de Sfax",
    "agency_url": "https://www.soretras.tn",
    "agency_timezone": "Africa/Tunis",
    "agency_lang": "fr",
}

# Feed info
FEED_INFO = {
    "feed_publisher_name": "SORETRAS GTFS Project",
    "feed_publisher_url": "https://khammami.github.io/soretras-gtfs/",
    "feed_lang": "fr",
    "feed_start_date": "20260101",
    "feed_end_date": "20261231",
    "feed_version": "1.0.0",
    "feed_contact_url": "https://github.com/khammami/soretras-gtfs/issues",
}

# GTFS constants
ROUTE_TYPE_BUS = 3

# Sfax region bounding box for coordinate validation
SFAX_BBOX = {
    "lat_min": 34.0,
    "lat_max": 35.5,
    "lon_min": 9.5,
    "lon_max": 11.5,
}

# Placeholder coordinates for unmatched stops (Sfax city center)
SFAX_CENTER_LAT = 34.7406
SFAX_CENTER_LON = 10.7603

# Fuzzy matching threshold (0-100)
MATCH_THRESHOLD = 80
