# SORETRAS GTFS Feed

![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)

A Python pipeline to generate a [GTFS](https://gtfs.org/) (General Transit Feed Specification) feed from raw schedule and stop data for **SORETRAS** (Société Régionale de Transport de Sfax), the regional bus transport operator serving the Sfax Governorate in Tunisia.

## Data Sources

The raw data in `data-raw/` was collected from SORETRAS operational datasets and a GIS-based stop infrastructure survey. It includes:

| File | Content | Format |
|---|---|---|
| Routes master | ~36 bus routes with Arabic & French names | UTF-16 TSV |
| Schedule | Departure/return times per route with day-of-week flags | UTF-16 TSV |
| Route stops | Ordered stop sequences per route with inter-station durations | UTF-16 TSV |
| Station master | ~224 stop codes with Arabic & French names | UTF-16 TSV |
| Stop infrastructure | ~974 GPS-located bus stops with amenity metadata | ISO-8859-1 CSV (`;` separated) |

## GTFS Output

The pipeline currently generates a **stops-only** GTFS feed packaged as `output/soretras-gtfs.zip`:

- `agency.txt` — SORETRAS agency information
- `stops.txt` — Bus stops with names and GPS coordinates (from infrastructure survey)
- `feed_info.txt` — Feed metadata

It also generates `output/stops.geojson` and a Leaflet map (`output/index.html`) for visual inspection.

### Not yet generated

The following GTFS files have mapping logic implemented in `build_gtfs.py` but are **not wired into the current pipeline** (`main.py`):

`routes.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`

### Not included (no source data)

`shapes.txt`, `fare_attributes.txt`, `fare_rules.txt`, `frequencies.txt`, `transfers.txt`

## Setup

### Requirements

- Python 3.9+
- [MobilityData GTFS Validator](https://github.com/MobilityData/gtfs-validator) (optional, for validation — requires Java 11+)

### Install dependencies

```bash
pip install -r requirements.txt
```

## Usage

### Generate the GTFS feed

```bash
python -m src.main
```

This will:
1. Load the stop infrastructure survey (GPS coordinates)
2. Filter to valid bus stops within the Sfax region
3. Generate `agency.txt`, `stops.txt`, and `feed_info.txt`
4. Package them into `output/soretras-gtfs.zip`
5. Generate `output/stops.geojson` and a station map

### Validate the feed (optional)

Download the [GTFS Validator JAR](https://github.com/MobilityData/gtfs-validator/releases) and run:

```bash
python -m src.validate --validator-path /path/to/gtfs-validator.jar
```

Or manually:

```bash
java -jar gtfs-validator.jar -i output/soretras-gtfs.zip -o reports/
```

## Project Structure

```
soretras-gtfs/
├── README.md
├── SPEC.md              # Data mapping specification
├── requirements.txt
├── .gitignore
├── data-raw/            # Original CSV files (unchanged)
├── src/
│   ├── __init__.py
│   ├── config.py        # File paths, constants
│   ├── load_raw.py      # CSV loading & normalization
│   ├── match_stops.py   # Fuzzy stop name → GPS matching
│   ├── build_gtfs.py    # GTFS file generators
│   ├── validate.py      # GTFS validation wrapper
│   └── main.py          # CLI entry point
├── output/              # Generated GTFS zip
└── reports/             # Match reports, validation output
```

## Known Limitations

- **Stops-only feed**: The current pipeline generates only stop data. Route, trip, stop-time, and calendar generation code exists in `build_gtfs.py` but is not yet integrated into `main.py`.
- **Coordinate outliers**: Some stops in the infrastructure data have coordinates far from Sfax (e.g., "20-mars" recorded near Tunis) — these are excluded by the Sfax bounding-box filter.
- **Source data corruption**: Two rows in the infrastructure survey had corrupted fields from a find-and-replace accident ("Station_TGM"/"Station_Metro" injected into coordinates, URLs, and type fields). These have been cleaned, but the "Rabeba5" stop coordinates are approximate.
- **Non-SORETRAS stops**: The infrastructure file contains ~122 rows from other transport operators (inter-city stations). These are included in the data but do not affect the SORETRAS-specific pipeline.
- **No fare data**: Fare information is not available in the source data.
- **No route shapes**: GPS traces for route paths are not available.

## License

This project is provided as-is for the purpose of improving public transit data availability in Tunisia.
