# SORETRAS GTFS — Data Mapping Specification

This document defines the exact mapping from raw source data to GTFS output files.

## Source Files

### File A: Routes Master
- **Filename**: `1116c720-..._ef32041e-...csv`
- **Encoding**: UTF-16-LE with BOM
- **Delimiter**: Tab (`\t`)
- **Columns**: `denumli` | `denomli_ar` | `denomli_fr`

### File B: Schedule
- **Filename**: `62332d69-..._ec31c1de-...csv`
- **Encoding**: UTF-16-LE with BOM
- **Delimiter**: Tab (`\t`)
- **Columns**: `denumli` | `denomli_ar` | `denomli`¹ | `depart_heure_aller` | `retour_heure_aller` | `lundi` | `mardi` | `mercredi` | `jeudi` | `vendredi` | `samedi` | `dimanche`

¹ The 3rd column is named `denumli` in the file but contains the French route name. Renamed to `denomli_fr` during loading.

### File C: Route Stops
- **Filename**: `3e9ce443-..._00bf8e24-...csv`
- **Encoding**: UTF-16-LE with BOM
- **Delimiter**: Tab (`\t`)
- **Columns**: `denumli` | `denomli_ar` | `denomli_fr` | `cod_station` | `delstation` | _(unnamed)_² | `DENUMAR` | `DEKMSTA` | `durée_inter_station (mn)`

² Unnamed 6th column contains French stop name. Renamed to `station_fr` during loading.

### File D: Station Master
- **Filename**: `6ffd5a67-..._1073e1d4-...csv`
- **Encoding**: UTF-16-LE with BOM
- **Delimiter**: Tab (`\t`)
- **Columns**: `cod_station` | `delstation` | _(unnamed)_³

³ Unnamed 3rd column contains French station name. Renamed to `station_fr` during loading.

### File E: Stop Infrastructure
- **Filename**: `d7948165-..._9da6a1ee-...csv`
- **Encoding**: ISO-8859-1 (Latin-1)
- **Delimiter**: Semicolon (`;`)
- **Columns**: `Societe` | `agence` | `Nom de la station` | `station commune` | `Proprietaire de la station` | `lon` | `lat` | `joindre des photos` | `Type de la station` | `Type de mobilier` | `Existence de bancs` | `Existence eclairage` | `Existence poubelle` | `Existence acces PMR` | `Type TNRP` | `Commune` | `Delegation` | `Gouvernorat`

---

## GTFS Output Mappings

### `agency.txt`

| GTFS Field | Value | Source |
|---|---|---|
| `agency_id` | `SORETRAS` | Hardcoded |
| `agency_name` | `SORETRAS - Société Régionale de Transport de Sfax` | Hardcoded |
| `agency_url` | `https://www.soretras.tn` | Hardcoded |
| `agency_timezone` | `Africa/Tunis` | Hardcoded |
| `agency_lang` | `fr` | Hardcoded |
| `agency_phone` | _(empty)_ | Not available |

### `stops.txt`

| GTFS Field | Source | Transformation |
|---|---|---|
| `stop_id` | File D: `cod_station` | Direct mapping, as string |
| `stop_name` | File D: `station_fr` (unnamed col 3) | Strip whitespace, title case |
| `stop_desc` | File D: `delstation` | Arabic name, strip whitespace |
| `stop_lat` | File E: `lat` | Fuzzy-matched by stop name (see matching rules) |
| `stop_lon` | File E: `lon` | Fuzzy-matched by stop name (see matching rules) |
| `location_type` | `0` | All stops are regular stops |

**Stop coordinate matching rules:**
1. Normalize both File D `station_fr` and File E `Nom de la station` (uppercase, strip accents/whitespace).
2. Use `rapidfuzz.fuzz.token_sort_ratio` with threshold ≥ 80.
3. Validate coordinates: latitude in [34.0, 35.5], longitude in [9.5, 11.5] (Sfax region bounding box). Reject outliers.
4. Unmatched stops receive placeholder coordinates: `lat=34.7406, lon=10.7603` (Sfax city center).
5. Generate `reports/stop_match_report.csv` with match scores and status.

### `routes.txt`

| GTFS Field | Source | Transformation |
|---|---|---|
| `route_id` | File A: `denumli` | Direct mapping |
| `route_short_name` | File A: `denumli` | Direct mapping (e.g., "100") |
| `route_long_name` | File A: `denomli_fr` | Strip whitespace, title case |
| `route_desc` | File A: `denomli_ar` | Arabic name |
| `route_type` | `3` | Hardcoded (Bus) |
| `agency_id` | `SORETRAS` | Hardcoded |

### `calendar.txt`

| GTFS Field | Source | Transformation |
|---|---|---|
| `service_id` | Derived | Hash of unique day-of-week pattern (see below) |
| `monday` | File B: `lundi` | Binary 0/1 |
| `tuesday` | File B: `mardi` | Binary 0/1 |
| `wednesday` | File B: `mercredi` | Binary 0/1 |
| `thursday` | File B: `jeudi` | Binary 0/1 |
| `friday` | File B: `vendredi` | Binary 0/1 |
| `saturday` | File B: `samedi` | Binary 0/1 |
| `sunday` | File B: `dimanche` | Binary 0/1 |
| `start_date` | `20260101` | Hardcoded feed start |
| `end_date` | `20261231` | Hardcoded feed end |

**Service ID generation:**
- Extract all unique 7-bit day patterns from File B (e.g., `1111110`, `0111011`).
- Generate a human-readable `service_id`: `SVC_{pattern}` where pattern is the 7-digit string (Mon→Sun).

### `trips.txt`

| GTFS Field | Source | Transformation |
|---|---|---|
| `route_id` | File B: `denumli` | Direct mapping |
| `service_id` | Derived from day columns | Matches `calendar.txt` service_id |
| `trip_id` | Derived | `{route_id}_{direction}_{depart_time}_{service_id}` |
| `trip_headsign` | File A: `denomli_fr` | Route French name (outbound); first stop name (return) |
| `direction_id` | Derived | `0` = outbound (depart_heure_aller), `1` = return (retour_heure_aller) |

**Trip generation rules:**
1. For each row in File B, create one **outbound trip** (direction=0) using `depart_heure_aller`.
2. If `retour_heure_aller` is non-empty, create one **return trip** (direction=1) with stop sequence reversed.
3. Trip ID format: `{route_id}_0_{HHMM}_{service_id}` for outbound, `{route_id}_1_{HHMM}_{service_id}` for return.

### `stop_times.txt`

| GTFS Field | Source | Transformation |
|---|---|---|
| `trip_id` | From `trips.txt` | Matching trip |
| `arrival_time` | Computed | See timing rules below |
| `departure_time` | Computed | Same as arrival_time (no dwell time) |
| `stop_id` | File C: `cod_station` | From route's stop sequence |
| `stop_sequence` | File C: `DENUMAR` | Direct mapping (outbound); reversed for return trips |

**Timing computation:**
1. Look up the route's stop sequence from File C, ordered by `DENUMAR`.
2. First stop: `arrival_time = departure_time = trip departure time` from `trips.txt`.
3. Each subsequent stop: `arrival_time = previous_arrival + durée_inter_station (mn)` (converted to HH:MM:SS).
4. Times may exceed 24:00:00 per GTFS spec (e.g., `25:30:00` for after-midnight service).
5. For return trips (direction=1): reverse the stop sequence and use the same inter-station durations in reverse order.

### `feed_info.txt`

| GTFS Field | Value |
|---|---|
| `feed_publisher_name` | `SORETRAS GTFS Project` |
| `feed_publisher_url` | `https://khammami.github.io/soretras-gtfs/` |
| `feed_lang` | `fr` |
| `feed_start_date` | `20260101` |
| `feed_end_date` | `20261231` |
| `feed_version` | `1.0.0` |
| `feed_contact_url` | `https://github.com/khammami/soretras-gtfs/issues` |

---

## Edge Cases & Decisions

1. **Duplicate `denumli` column in File B**: The 3rd column (index 2) is named `denumli` but contains the French route name. Handled by positional renaming during load.
2. **Unnamed columns in Files C & D**: The French name columns have empty headers. Assigned names `station_fr` during load.
3. **DEKMSTA column in File C**: Purpose unclear (possibly cumulative distance in km). Not used in GTFS generation.
4. **Empty `retour_heure_aller`**: No return trip generated for that schedule entry.
5. **Coordinate validation**: Stops with lat/lon outside Sfax bounding box [34.0–35.5, 9.5–11.5] are excluded from matching (likely data errors).
6. **Multiple infrastructure entries per stop name**: If multiple GPS entries match the same station master stop, use the first match.
7. **Source data corruption (File E)**: Two rows had fields corrupted by an erroneous find-and-replace in the GIS Cloud source system. "Rabeba5" (feature 268) had `Station_TGM` injected into lon, lat, photo URLs, and `Type de la station`. "Club karim" (feature 317) had `Station_Metro` injected into photo URLs and `Type de la station`. Both have been cleaned; Rabeba5 coordinates are approximate.
8. **Coordinate outlier — "20-mars" (feature 5)**: Recorded at lat=36.82, lon=10.19 (near Tunis), far outside the Sfax region. Excluded by the bounding-box filter.

---

## Implementation Status

The current `main.py` pipeline implements a **stops-only** feed:
- Loads File E (stop infrastructure)
- Filters to valid `Arret_Bus` stops within the Sfax bounding box
- Generates `agency.txt`, `stops.txt`, `feed_info.txt`
- Packages into `output/soretras-gtfs.zip`
- Generates `output/stops.geojson` and station map

The full pipeline (routes, trips, stop_times, calendar, and fuzzy stop matching via the station master) is implemented in `build_gtfs.py` and `match_stops.py` but **not yet wired into `main.py`**.
