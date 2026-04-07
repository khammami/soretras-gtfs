import pandas as pd

from .config import AGENCY, FEED_INFO, ROUTE_TYPE_BUS, SFAX_BBOX


def build_agency():
    return pd.DataFrame([AGENCY])


def build_feed_info():
    return pd.DataFrame([FEED_INFO])


def _normalize_name(s):
    """Title case and collapse multiple spaces."""
    return " ".join(s.strip().title().split())


def _is_in_sfax_bbox(lat, lon):
    return (
        SFAX_BBOX["lat_min"] <= lat <= SFAX_BBOX["lat_max"]
        and SFAX_BBOX["lon_min"] <= lon <= SFAX_BBOX["lon_max"]
    )


def build_stops_from_infra(infrastructure_df):
    """Build GTFS stops directly from infrastructure survey data (real GPS coords)."""
    df = infrastructure_df.dropna(subset=["lat", "lon"]).copy()
    # Filter to Sfax bbox
    df = df[df.apply(lambda r: _is_in_sfax_bbox(r["lat"], r["lon"]), axis=1)]
    # Keep only bus stops
    df = df[df["Type de la station"].fillna("") == "Arret_Bus"]
    # Drop rows with blank station name
    df = df[df["Nom de la station"].fillna("").str.strip() != ""]
    df = df.reset_index(drop=True)

    return pd.DataFrame({
        "stop_id": [f"INFRA_{i+1}" for i in range(len(df))],
        "stop_name": df["Nom de la station"].apply(_normalize_name),
        "stop_desc": df["Delegation"].fillna(""),
        "stop_lat": df["lat"],
        "stop_lon": df["lon"],
        "location_type": 0,
    })


def build_stops(stations_with_coords):
    df = pd.DataFrame({
        "stop_id": stations_with_coords["cod_station"],
        "stop_name": stations_with_coords["station_fr"].fillna("").apply(_normalize_name),
        "stop_desc": stations_with_coords["delstation"].fillna(""),
        "stop_lat": stations_with_coords["stop_lat"],
        "stop_lon": stations_with_coords["stop_lon"],
        "location_type": 0,
    })
    # Drop rows with empty stop_id or missing coordinates
    df = df[df["stop_id"].astype(str).str.strip() != ""]
    df = df.dropna(subset=["stop_lat", "stop_lon"])
    return df


def build_routes(routes_df):
    df = pd.DataFrame({
        "route_id": routes_df["denumli"],
        "agency_id": AGENCY["agency_id"],
        "route_short_name": routes_df["denumli"],
        "route_long_name": routes_df["denomli_fr"].fillna("").apply(_normalize_name),
        "route_desc": routes_df["denomli_ar"].fillna(""),
        "route_type": ROUTE_TYPE_BUS,
    })
    # Deduplicate routes by route_id (keep first occurrence)
    df = df.drop_duplicates(subset=["route_id"], keep="first")
    return df


def build_calendar(schedule_df):
    day_cols = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    patterns = schedule_df[day_cols].drop_duplicates()

    rows = []
    for _, pat in patterns.iterrows():
        bits = "".join(str(int(pat[c])) for c in day_cols)
        service_id = f"SVC_{bits}"
        rows.append({
            "service_id": service_id,
            "monday": int(pat["lundi"]),
            "tuesday": int(pat["mardi"]),
            "wednesday": int(pat["mercredi"]),
            "thursday": int(pat["jeudi"]),
            "friday": int(pat["vendredi"]),
            "saturday": int(pat["samedi"]),
            "sunday": int(pat["dimanche"]),
            "start_date": FEED_INFO["feed_start_date"],
            "end_date": FEED_INFO["feed_end_date"],
        })

    return pd.DataFrame(rows).drop_duplicates(subset=["service_id"])


def _make_service_id(row):
    day_cols = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    bits = "".join(str(int(row[c])) for c in day_cols)
    return f"SVC_{bits}"


def _time_str_to_seconds(t):
    parts = t.split(":")
    h = int(parts[0])
    m = int(parts[1]) if len(parts) > 1 else 0
    return h * 3600 + m * 60


def _seconds_to_gtfs_time(s):
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    return f"{h:02d}:{m:02d}:{sec:02d}"


def build_trips_and_stop_times(schedule_df, route_stops_df, routes_df, valid_stop_ids=None):
    # Build route headsign lookup
    headsign_lookup = dict(
        zip(routes_df["denumli"], routes_df["denomli_fr"].fillna("").apply(_normalize_name))
    )

    # Build route stop sequences: route_id -> list of (cod_station, duree_mn) ordered by DENUMAR
    route_stop_seqs = {}
    for route_id, grp in route_stops_df.groupby("denumli"):
        grp_sorted = grp.sort_values("DENUMAR")
        seq = list(zip(
            grp_sorted["cod_station"].astype(str),
            grp_sorted["duree_inter_station_mn"].astype(int),
            grp_sorted["station_fr"].fillna(""),
        ))
        route_stop_seqs[route_id] = seq

    trips_rows = []
    stop_times_rows = []
    seen_trip_ids = {}

    for _, sched_row in schedule_df.iterrows():
        route_id = str(sched_row["denumli"])
        service_id = _make_service_id(sched_row)
        depart_time = sched_row["depart_heure_aller"]
        retour_time = sched_row["retour_heure_aller"]

        if not depart_time or route_id not in route_stop_seqs:
            continue

        stop_seq = route_stop_seqs[route_id]
        depart_hhmm = depart_time.replace(":", "")
        headsign = headsign_lookup.get(route_id, "")

        # Outbound trip (direction 0) — deduplicate trip IDs
        base_trip_id = f"{route_id}_0_{depart_hhmm}_{service_id}"
        seen_trip_ids[base_trip_id] = seen_trip_ids.get(base_trip_id, 0) + 1
        if seen_trip_ids[base_trip_id] > 1:
            trip_id = f"{base_trip_id}_{seen_trip_ids[base_trip_id]}"
        else:
            trip_id = base_trip_id
        trips_rows.append({
            "route_id": route_id,
            "service_id": service_id,
            "trip_id": trip_id,
            "trip_headsign": headsign,
            "direction_id": 0,
        })

        # duree_inter_station for stop N = travel time from stop N-1 to stop N
        # Stop 1 always has duree=0 (it's the origin)
        base_seconds = _time_str_to_seconds(depart_time)
        cumulative = base_seconds
        for seq_num, (stop_id, duree_mn, _name) in enumerate(stop_seq, start=1):
            cumulative += duree_mn * 60
            time_str = _seconds_to_gtfs_time(cumulative)
            stop_times_rows.append({
                "trip_id": trip_id,
                "arrival_time": time_str,
                "departure_time": time_str,
                "stop_id": stop_id,
                "stop_sequence": seq_num,
            })

        # Return trip (direction 1) — only if retour_heure_aller is populated
        if retour_time:
            retour_hhmm = retour_time.replace(":", "")
            base_ret_id = f"{route_id}_1_{retour_hhmm}_{service_id}"
            seen_trip_ids[base_ret_id] = seen_trip_ids.get(base_ret_id, 0) + 1
            if seen_trip_ids[base_ret_id] > 1:
                trip_id_ret = f"{base_ret_id}_{seen_trip_ids[base_ret_id]}"
            else:
                trip_id_ret = base_ret_id
            first_stop_name = _normalize_name(stop_seq[0][2]) if stop_seq else headsign
            trips_rows.append({
                "route_id": route_id,
                "service_id": service_id,
                "trip_id": trip_id_ret,
                "trip_headsign": first_stop_name or headsign,
                "direction_id": 1,
            })

            # Reverse the stop sequence; use duree values from the original
            # forward order (stop N's duree = time from N-1 to N) but in reverse
            reversed_seq = list(reversed(stop_seq))
            # Shift durees: in reverse, the travel time from reversed_stop[i] to
            # reversed_stop[i+1] is the duree of the original stop before it
            ret_durees = [0] + [stop_seq[len(stop_seq) - 1 - i][1] for i in range(len(reversed_seq) - 1)]

            ret_base = _time_str_to_seconds(retour_time)
            cumulative = ret_base
            for seq_num, ((stop_id, _d, _name), duree_mn) in enumerate(
                zip(reversed_seq, ret_durees), start=1
            ):
                cumulative += duree_mn * 60
                time_str = _seconds_to_gtfs_time(cumulative)
                stop_times_rows.append({
                    "trip_id": trip_id_ret,
                    "arrival_time": time_str,
                    "departure_time": time_str,
                    "stop_id": stop_id,
                    "stop_sequence": seq_num,
                })

    trips_df = pd.DataFrame(trips_rows)
    stop_times_df = pd.DataFrame(stop_times_rows)

    # Filter to only stops with real GPS coordinates
    if valid_stop_ids is not None and not stop_times_df.empty:
        stop_times_df = stop_times_df[stop_times_df["stop_id"].isin(valid_stop_ids)]
        # Re-sequence stops within each trip (must be contiguous from 1)
        stop_times_df = stop_times_df.copy()
        stop_times_df["stop_sequence"] = stop_times_df.groupby("trip_id").cumcount() + 1
        # Drop trips with fewer than 2 stops (GTFS requirement)
        valid_trips = stop_times_df.groupby("trip_id").size()
        valid_trips = valid_trips[valid_trips >= 2].index
        stop_times_df = stop_times_df[stop_times_df["trip_id"].isin(valid_trips)]
        trips_df = trips_df[trips_df["trip_id"].isin(valid_trips)]

    return trips_df, stop_times_df
