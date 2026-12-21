import argparse
import csv
import hashlib
import io
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
CACHE = ROOT / ".christmas_cache"

API = (
    "https://dataset.api.hub.geosphere.at/v1/"
    "timeseries/historical/snowgrid_cl-v2-1d-1km"
)

SOURCE = "GeoSphere Austria – SNOWGRID Klima v2.1"
PARAMETER = "snow_depth"

FIRST_YEAR = 1961
LAST_YEAR = 2025
YEARS = list(range(FIRST_YEAR, LAST_YEAR + 1))

THRESHOLD_CM = 1.0
BATCH_SIZE = 15
TIMEOUT = 240
RETRIES = 6

TEST_IDS = {
    "90001",  # Wien
    "50101",  # Salzburg
    "70101",  # Innsbruck
    "60101",  # Graz
    "10101",  # Eisenstadt
    "20101",  # Klagenfurt
}

DATES = {
    f"{year}-12-{day}"
    for year in YEARS
    for day in (24, 25, 26)
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    temporary.replace(path)


def load_municipalities(mode):
    source = json.loads(
        (DATA / "municipalities.json").read_text(
            encoding="utf-8"
        )
    )

    columns = source["columns"]

    places = [
        dict(zip(columns, row))
        for row in source["municipalities"]
    ]

    if mode == "test":
        places = [
            p for p in places
            if str(p["id"]) in TEST_IDS
        ]

        if len(places) != len(TEST_IDS):
            raise RuntimeError(
                "Testgemeinden fehlen."
            )

    return places


def unique_grids(places):
    grids = {}

    for place in places:
        grid_id = place["grid_id"]

        grids[grid_id] = {
            "id": grid_id,
            "lat": float(place["grid_lat"]),
            "lon": float(place["grid_lon"]),
        }

    return [
        grids[key]
        for key in sorted(grids)
    ]


def chunks(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def parse_float(value):
    try:
        number = float(
            str(value).replace(",", ".")
        )

        if math.isfinite(number):
            return number

    except (ValueError, TypeError):
        pass

    return None


def find_column(fields, names):
    lookup = {
        str(field).strip().lower(): field
        for field in fields
    }

    for name in names:
        if name in lookup:
            return lookup[name]

    for name in names:
        for key, original in lookup.items():
            if name in key:
                return original

    raise RuntimeError(
        f"CSV-Spalte fehlt: {names}. "
        f"Vorhanden: {fields}"
    )


def request_csv(grids):
    params = [
        ("parameters", PARAMETER),
        ("start", f"{FIRST_YEAR}-01-01"),
        ("end", f"{LAST_YEAR}-12-27"),
        ("output_format", "csv"),
    ]

    params.extend(
        (
            "lat_lon",
            f"{grid['lat']:.6f},{grid['lon']:.6f}",
        )
        for grid in grids
    )

    for attempt in range(RETRIES):
        try:
            response = requests.get(
                API,
                params=params,
                timeout=TIMEOUT,
            )

            response.raise_for_status()

            print(
                "API erfolgreich:",
                response.headers.get(
                    "datapoint-count", "unbekannt"
                ),
                "Datenpunkte",
                flush=True,
            )

            return response.text

        except requests.RequestException as error:
            if attempt == RETRIES - 1:
                raise

            wait = 5 * (2 ** attempt)

            print(
                f"API-Fehler: {error}. "
                f"Neuer Versuch in {wait}s.",
                flush=True,
            )

            time.sleep(wait)


def parse_christmas_rows(text, grids):
    reader = csv.DictReader(
        io.StringIO(text.lstrip("\ufeff"))
    )

    fields = reader.fieldnames or []

    time_col = find_column(
        fields, ["time", "date", "timestamp"]
    )

    lat_col = find_column(
        fields, ["latitude", "lat"]
    )

    lon_col = find_column(
        fields, ["longitude", "lon"]
    )

    snow_col = find_column(
        fields, ["snow_depth", "snow depth"]
    )

    coordinates = {
        (
            round(grid["lat"], 6),
            round(grid["lon"], 6),
        ): grid["id"]
        for grid in grids
    }

    result = {
        grid["id"]: {}
        for grid in grids
    }

    for row in reader:
        day = str(row.get(time_col, ""))[:10]

        if day not in DATES:
            continue

        lat = parse_float(row.get(lat_col))
        lon = parse_float(row.get(lon_col))

        if lat is None or lon is None:
            continue

        key = (round(lat, 6), round(lon, 6))
        grid_id = coordinates.get(key)

        if grid_id is None:
            nearest = min(
                grids,
                key=lambda g: (
                    (g["lat"] - lat) ** 2
                    + (g["lon"] - lon) ** 2
                ),
            )

            distance = math.hypot(
                nearest["lat"] - lat,
                nearest["lon"] - lon,
            )

            if distance > 0.0001:
                raise RuntimeError(
                    "Unerwarteter Rasterpunkt: "
                    f"{lat}, {lon}"
                )

            grid_id = nearest["id"]

        snow_m = parse_float(row.get(snow_col))

        if snow_m is None or snow_m < 0:
            snow_cm = None
        else:
            snow_cm = snow_m * 100.0

        if (
            day in result[grid_id]
            and result[grid_id][day] != snow_cm
        ):
            raise RuntimeError(
                f"Widersprüchliche Werte: "
                f"{grid_id}, {day}"
            )

        result[grid_id][day] = snow_cm

    for grid_id, values in result.items():
        valid = sum(
            value is not None
            for value in values.values()
        )

        if valid == 0:
            raise RuntimeError(
                f"Keine gültigen Werte: {grid_id}"
            )

        if valid < len(DATES):
            print(
                f"WARNUNG: {grid_id}: "
                f"{valid}/{len(DATES)} gültige Werte",
                flush=True,
            )

    return result


def cache_path(grids):
    identity = json.dumps(
        {
            "version": 1,
            "api": API,
            "first": FIRST_YEAR,
            "last": LAST_YEAR,
            "grids": grids,
        },
        sort_keys=True,
    )

    digest = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()

    return CACHE / f"{digest}.json"


def fetch_all(grids):
    batches = list(chunks(grids, BATCH_SIZE))
    result = {}

    for index, batch in enumerate(batches, 1):
        path = cache_path(batch)

        print(
            f"Batch {index}/{len(batches)}: "
            f"{len(batch)} Rasterpunkte",
            flush=True,
        )

        if path.exists():
            values = json.loads(
                path.read_text(encoding="utf-8")
            )

            print("Aus Cache geladen.", flush=True)

        else:
            text = request_csv(batch)
            values = parse_christmas_rows(
                text, batch
            )

            write_json(path, values)

            time.sleep(2)

        result.update(values)

    return result


def period_statistics(values, start, end):
    selected = [
        values[year - FIRST_YEAR]
        for year in range(start, end + 1)
    ]

    valid = [
        value for value in selected
        if value is not None
    ]

    snowy = sum(
        value > 0 for value in valid
    )

    all_three = sum(
        value == 3 for value in valid
    )

    return {
        "valid_years": len(valid),
        "snowy_years": snowy,
        "all_three_days": all_three,
        "percentage": (
            round(100 * snowy / len(valid), 1)
            if valid else None
        ),
    }


def build_place(place, history):
    yearly = []
    daily = []

    for year in YEARS:
        depths = [
            history.get(f"{year}-12-{day}")
            for day in (24, 25, 26)
        ]

        daily.append([
            round(value, 3)
            if value is not None else None
            for value in depths
        ])

        if any(value is None for value in depths):
            yearly.append(None)

        else:
            yearly.append(
                sum(
                    value >= THRESHOLD_CM
                    for value in depths
                )
            )

    valid = [
        value for value in yearly
        if value is not None
    ]

    snowy_years = [
        year
        for year, value in zip(YEARS, yearly)
        if value is not None and value > 0
    ]

    old = period_statistics(
        yearly, 1961, 1990
    )

    recent = period_statistics(
        yearly, 1991, 2020
    )

    return {
        "id": str(place["id"]),
        "name": place["name"],
        "state": place["state"],
        "state_slug": place["state_slug"],
        "lat": place["grid_lat"],
        "lon": place["grid_lon"],
        "days_with_snow": yearly,
        "snow_depth_cm": daily,
        "valid_years": len(valid),
        "snowy_years": len(snowy_years),
        "all_three_days": sum(
            value == 3 for value in valid
        ),
        "last_snowy_christmas": (
            max(snowy_years)
            if snowy_years else None
        ),
        "period_1961_1990": old,
        "period_1991_2020": recent,
        "change_percentage_points": (
            round(
                100 * recent["snowy_years"] / recent["valid_years"]
                - 100 * old["snowy_years"] / old["valid_years"], 1
            )
            if old["percentage"] is not None
            and recent["percentage"] is not None
            else None
        ),
    }


def build_national(places):
    results = []

    for index, year in enumerate(YEARS):
        values = [
            p["days_with_snow"][index]
            for p in places
        ]

        valid = [
            value for value in values
            if value is not None
        ]

        counts = [
            valid.count(day)
            for day in range(4)
        ]

        snowy = sum(counts[1:])

        results.append({
            "year": year,
            "valid_municipalities": len(valid),
            "missing_municipalities": (
                len(values) - len(valid)
            ),
            "days_0": counts[0],
            "days_1": counts[1],
            "days_2": counts[2],
            "days_3": counts[3],
            "snowy_municipalities": snowy,
            "snowy_percentage": (
                round(100 * snowy / len(valid), 1)
                if valid else None
            ),
        })

    return results


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["test", "full"],
        default="test",
    )

    args = parser.parse_args()

    places = load_municipalities(args.mode)
    grids = unique_grids(places)

    print(
        f"Modus: {args.mode}\n"
        f"Gemeinden: {len(places)}\n"
        f"Rasterpunkte: {len(grids)}\n"
        f"Zeitraum: {FIRST_YEAR}-{LAST_YEAR}",
        flush=True,
    )

    histories = fetch_all(grids)

    records = [
        build_place(
            place,
            histories[place["grid_id"]],
        )
        for place in places
    ]

    records.sort(
        key=lambda p: (
            p["name"].casefold(),
            p["id"],
        )
    )

    metadata = {
        "source": SOURCE,
        "resource_id": "snowgrid_cl-v2-1d-1km",
        "parameter": PARAMETER,
        "license": "CC BY 4.0",
        "resolution_km": 1,
        "threshold_cm": THRESHOLD_CM,
        "years": YEARS,
        "reference_periods": [[1961, 1990], [1991, 2020]],
        "christmas_days": [24, 25, 26],
        "mode": args.mode,
        "count": len(records),
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    output = (
        DATA / "christmas"
        if args.mode == "full"
        else DATA / "christmas_test"
    )

    write_json(
        output / "municipalities.json",
        {
            **metadata,
            "municipalities": records,
        },
    )

    write_json(
        output / "national.json",
        {
            **metadata,
            "metric": (
                "Unweighted share of municipalities "
                "with snow on at least one Christmas day"
            ),
            "results": build_national(records),
        },
    )

    print("\nErgebnisse:", flush=True)

    if args.mode == "test":
        for record in records:
            print(
                f"{record['name']}: "
                f"{record['snowy_years']}/"
                f"{record['valid_years']} "
                f"Weihnachten mit Schnee. "
                f"Zuletzt: "
                f"{record['last_snowy_christmas']}",
                flush=True,
            )

    print(f"\nGespeichert in: {output}", flush=True)


if __name__ == "__main__":
    main()
