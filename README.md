# SORETRAS GTFS Feed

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

The pipeline generates the following GTFS files packaged as `output/soretras-gtfs.zip`:

- `agency.txt` — SORETRAS agency information
- `stops.txt` — Bus stops with names and GPS coordinates
- `routes.txt` — Bus routes with French and Arabic names
- `trips.txt` — Individual trips (outbound and return)
- `stop_times.txt` — Arrival/departure times at each stop per trip
- `calendar.txt` — Service patterns (day-of-week schedules)
- `feed_info.txt` — Feed metadata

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
1. Load and normalize all raw CSV files
2. Fuzzy-match stop names to GPS coordinates
3. Generate all GTFS files
4. Package them into `output/soretras-gtfs.zip`
5. Write a stop matching report to `reports/stop_match_report.csv`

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

- **Incomplete GPS coverage**: Not all stops from the station master have GPS coordinates in the infrastructure survey. Unmatched stops are assigned a placeholder at Sfax city center (34.7406, 10.7603) and flagged in the match report.
- **Coordinate outliers**: Some stops in the infrastructure data have coordinates far from Sfax — these are flagged and excluded from matching.
- **Return trips**: Return trips are only generated when `retour_heure_aller` is populated in the schedule data. Routes without explicit return times have outbound-only trips.
- **No fare data**: Fare information is not available in the source data.
- **No route shapes**: GPS traces for route paths are not available.

## License

This project is provided as-is for the purpose of improving public transit data availability in Tunisia.
