import pandas as pd

from .config import RAW_FILES


def load_routes():
    df = pd.read_csv(RAW_FILES["routes"], encoding="utf-16", sep="\t")
    df.columns = ["denumli", "denomli_ar", "denomli_fr"]
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)
    df["denumli"] = df["denumli"].astype(str)
    return df


def load_schedule():
    df = pd.read_csv(RAW_FILES["schedule"], encoding="utf-16", sep="\t")
    df.columns = [
        "denumli", "denomli_ar", "denomli_fr",
        "depart_heure_aller", "retour_heure_aller",
        "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
    ]
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)
    df["denumli"] = df["denumli"].astype(str)
    # Normalize time columns
    df["depart_heure_aller"] = df["depart_heure_aller"].fillna("").astype(str).str.strip()
    df["retour_heure_aller"] = df["retour_heure_aller"].fillna("").astype(str).str.strip()
    # Ensure day columns are integers
    day_cols = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    for col in day_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    return df


def load_route_stops():
    df = pd.read_csv(RAW_FILES["route_stops"], encoding="utf-16", sep="\t")
    df.columns = [
        "denumli", "denomli_ar", "denomli_fr",
        "cod_station", "delstation", "station_fr",
        "DENUMAR", "DEKMSTA", "duree_inter_station_mn",
    ]
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)
    df["denumli"] = df["denumli"].astype(str)
    df["cod_station"] = df["cod_station"].astype(str)
    df["DENUMAR"] = pd.to_numeric(df["DENUMAR"], errors="coerce").fillna(0).astype(int)
    df["duree_inter_station_mn"] = pd.to_numeric(df["duree_inter_station_mn"], errors="coerce").fillna(0).astype(int)
    return df


def load_stations():
    df = pd.read_csv(RAW_FILES["stations"], encoding="utf-16", sep="\t")
    df.columns = ["cod_station", "delstation", "station_fr"]
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)
    df["cod_station"] = df["cod_station"].astype(str)
    return df


def load_infrastructure():
    df = pd.read_csv(RAW_FILES["infrastructure"], encoding="latin-1", sep=";")
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    return df


def load_all():
    return {
        "routes": load_routes(),
        "schedule": load_schedule(),
        "route_stops": load_route_stops(),
        "stations": load_stations(),
        "infrastructure": load_infrastructure(),
    }
