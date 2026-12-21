import hashlib
import json
import time

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import requests
import xarray as xr


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "docs" / "data" / "snow_grid"

CACHE = ROOT / ".snow_grid_cache" / "historical"

WEIGHTS_FILE = OUTPUT / "grid_weights.npz"

WEIGHTS_METADATA = (
    OUTPUT / "grid_weights_metadata.json"
)

API = (
    "https://dataset.api.hub.geosphere.at/v1/"
    "grid/historical/snowgrid_cl-v2-1d-1km"
)

RESOURCE_ID = "snowgrid_cl-v2-1d-1km"

YEARS = list(range(1961, 2026))

CHRISTMAS_DAYS = [24, 25, 26]

GRID_CRS = "EPSG:3416"

THRESHOLD_M = 0.01

THRESHOLD_CM = 1

MIN_COVERAGE = 95.0

MAX_ATTEMPTS = 5

MISSING = 255

PERIODS = [
    (1961, 1990),
    (1991, 2020),
]


# =============================================
# 1. FLÄCHENGEWICHTE LADEN
# =============================================

def load_weights():

    if not WEIGHTS_FILE.exists():

        raise RuntimeError(
            "Rastergewichte fehlen."
        )

    metadata = json.loads(

        WEIGHTS_METADATA.read_text(
            encoding="utf-8"
        )

    )

    with np.load(
        WEIGHTS_FILE,
        allow_pickle=False,
    ) as data:

        x = data["x"].copy()

        y = data["y"].copy()

        weights = data["area_km2"].copy()

        reference_mask = (
            data["reference_valid_mask"].copy()
        )

    expected_shape = (
        len(y),
        len(x),
    )

    if weights.shape != expected_shape:

        raise RuntimeError(
            "Ungültige Dimension der Gewichte."
        )

    if reference_mask.shape != expected_shape:

        raise RuntimeError(
            "Ungültige Referenzmaske."
        )

    if not np.all(
        np.isfinite(weights)
    ):

        raise RuntimeError(
            "Ungültige Flächengewichte."
        )

    if np.any(weights < 0):

        raise RuntimeError(
            "Negative Flächengewichte."
        )

    total_area = float(
        weights.sum()
    )

    print("\n=== GRID WEIGHTS ===")

    print(
        "Raster shape:",
        expected_shape,
    )

    print(
        "Austrian cells:",
        int((weights > 0).sum()),
    )

    print(
        "Total area km²:",
        round(total_area, 6),
    )

    return (
        x,
        y,
        weights,
        reference_mask,
        metadata,
    )


# =============================================
# 2. EIN WEIHNACHTSFEST HERUNTERLADEN
# =============================================

def download_year(
    session,
    year,
    bbox,
):

    CACHE.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = CACHE / f"christmas_{year}.nc"

    if path.exists():

        print(
            f"{year}: cached"
        )

        return path

    params = {

        "parameters": "snow_depth",

        "start": f"{year}-12-24",

        "end": f"{year}-12-26",

        "bbox": bbox,

        "output_format": "netcdf",

    }

    for attempt in range(
        1,
        MAX_ATTEMPTS + 1,
    ):

        try:

            response = session.get(

                API,

                params=params,

                timeout=240,

            )

            response.raise_for_status()

            temporary = path.with_suffix(
                ".tmp"
            )

            temporary.write_bytes(
                response.content
            )

            # Sicherstellen, dass der Download
            # tatsächlich lesbares NetCDF enthält.

            with xr.open_dataset(
                temporary
            ) as dataset:

                if "snow_depth" not in dataset:

                    raise RuntimeError(
                        "Schneevariable fehlt."
                    )

            temporary.replace(path)

            print(

                f"{year}: downloaded "
                f"{path.stat().st_size:,} bytes"

            )

            return path

        except Exception as error:

            print(

                f"{year}: attempt "
                f"{attempt}/{MAX_ATTEMPTS}: "
                f"{error}"

            )

            if attempt == MAX_ATTEMPTS:

                raise

            time.sleep(
                min(60, 2 ** attempt)
            )

    raise RuntimeError(
        f"Download failed: {year}"
    )


# =============================================
# 3. RASTERWERTE EINES JAHRES EINLESEN
# =============================================

def read_year(
    path,
    year,
    expected_x,
    expected_y,
):

    with xr.open_dataset(
        path
    ) as dataset:

        if dataset.attrs.get("crs") != GRID_CRS:

            raise RuntimeError(
                f"{year}: CRS mismatch."
            )

        if not np.array_equal(

            dataset.x.values,

            expected_x,

        ):

            raise RuntimeError(
                f"{year}: X coordinate mismatch."
            )

        if not np.array_equal(

            dataset.y.values,

            expected_y,

        ):

            raise RuntimeError(
                f"{year}: Y coordinate mismatch."
            )

        snow = dataset["snow_depth"]

        if snow.attrs.get("units") != "m":

            raise RuntimeError(
                f"{year}: Unit mismatch."
            )

        if set(snow.dims) != {
            "time", "y", "x"
        }:

            raise RuntimeError(
                f"{year}: Dimension mismatch."
            )

        snow = snow.transpose(
            "time", "y", "x"
        )

        available = [

            str(value)[:10]

            for value in snow.time.values

        ]

        required = [

            f"{year}-12-{day}"

            for day in CHRISTMAS_DAYS

        ]

        indices = []

        for date in required:

            if available.count(date) != 1:

                raise RuntimeError(
                    f"{year}: Missing or "
                    f"duplicate date {date}."
                )

            indices.append(
                available.index(date)
            )

        values = np.asarray(

            snow.isel(
                time=indices
            ).values,

            dtype=np.float64,

        )

        return values


# =============================================
# 4. SCHNEETAGE KLASSIFIZIEREN
# =============================================

def classify_year(
    values,
    weights,
):

    inside = weights > 0

    valid_daily = (

        np.isfinite(values)

        & (values >= 0)

    )

    valid = (

        np.all(
            valid_daily,
            axis=0,
        )

        & inside

    )

    snow_days = np.sum(

        values >= THRESHOLD_M,

        axis=0,

    )

    classes = np.full(

        weights.shape,

        MISSING,

        dtype=np.uint8,

    )

    classes[valid] = (
        snow_days[valid].astype(
            np.uint8
        )
    )

    return (
        classes,
        valid,
    )


# =============================================
# 5. FLÄCHENSTATISTIK PRO JAHR
# =============================================

def calculate_year_statistics(
    year,
    classes,
    valid,
    weights,
    reference_mask,
):

    total_area = float(
        weights.sum()
    )

    valid_area = float(
        weights[valid].sum()
    )

    missing_area = (
        total_area - valid_area
    )

    if valid_area <= 0:

        raise RuntimeError(
            f"{year}: No valid area."
        )

    coverage = (

        valid_area
        / total_area
        * 100

    )

    if coverage < MIN_COVERAGE:

        raise RuntimeError(

            f"{year}: Coverage "
            f"{coverage:.4f}% is below "
            f"{MIN_COVERAGE}%."

        )

    areas = []

    for category in range(4):

        mask = (

            valid

            & (classes == category)

        )

        areas.append(

            float(
                weights[mask].sum()
            )

        )

    if not np.isclose(

        sum(areas),

        valid_area,

        rtol=0,

        atol=0.00001,

    ):

        raise RuntimeError(
            f"{year}: Area sum mismatch."
        )

    percentages = [

        area / valid_area * 100

        for area in areas

    ]

    snowy_area = sum(
        areas[1:]
    )

    snowy_percentage = (

        snowy_area
        / valid_area
        * 100

    )

    reference_valid = (

        reference_mask

        & (weights > 0)

    )

    mask_changes = int(

        np.count_nonzero(

            valid != reference_valid

        )

    )

    cells = [

        int(
            np.count_nonzero(
                valid
                & (classes == category)
            )
        )

        for category in range(4)

    ]

    result = {

        "year": year,

        "total_area_km2": total_area,

        "valid_area_km2": valid_area,

        "missing_area_km2": missing_area,

        "coverage_percentage": coverage,

        "valid_cells": int(valid.sum()),

        "missing_cells": int(

            np.count_nonzero(

                (weights > 0) & ~valid

            )

        ),

        "mask_difference_from_2025": (
            mask_changes
        ),

        "days_0_area_km2": areas[0],

        "days_1_area_km2": areas[1],

        "days_2_area_km2": areas[2],

        "days_3_area_km2": areas[3],

        "days_0_percentage": percentages[0],

        "days_1_percentage": percentages[1],

        "days_2_percentage": percentages[2],

        "days_3_percentage": percentages[3],

        "days_0_cells": cells[0],

        "days_1_cells": cells[1],

        "days_2_cells": cells[2],

        "days_3_cells": cells[3],

        "snowy_area_km2": snowy_area,

        "snowy_percentage": snowy_percentage,

        "all_three_days_percentage": (
            percentages[3]
        ),

    }

    return result


# =============================================
# 6. KLIMAREFERENZPERIODEN
# =============================================

def calculate_period_statistics(
    results,
):

    output = {}

    for start, end in PERIODS:

        selected = [

            result

            for result in results

            if start <= result["year"] <= end

        ]

        expected_count = (
            end - start + 1
        )

        if len(selected) != expected_count:

            raise RuntimeError(
                "Unvollständige Referenzperiode."
            )

        percentage = float(

            np.mean([

                result["snowy_percentage"]

                for result in selected

            ])

        )

        three_days = float(

            np.mean([

                result[
                    "all_three_days_percentage"
                ]

                for result in selected

            ])

        )

        category_percentages = [

            float(

                np.mean([

                    result[
                        f"days_{category}_percentage"
                    ]

                    for result in selected

                ])

            )

            for category in range(4)

        ]

        output[
            f"period_{start}_{end}"
        ] = {

            "start_year": start,

            "end_year": end,

            "valid_years": len(selected),

            "percentage": percentage,

            "all_three_days_percentage": (
                three_days
            ),

            "days_0_percentage": (
                category_percentages[0]
            ),

            "days_1_percentage": (
                category_percentages[1]
            ),

            "days_2_percentage": (
                category_percentages[2]
            ),

            "days_3_percentage": (
                category_percentages[3]
            ),

        }

    old = output[
        "period_1961_1990"
    ]["percentage"]

    recent = output[
        "period_1991_2020"
    ]["percentage"]

    output[
        "change_percentage_points"
    ] = recent - old

    return output


# =============================================
# 7. SCHNEEHÄUFIGKEIT PRO RASTERZELLE
# =============================================

def calculate_frequency(
    all_classes,
    start,
    end,
):

    indices = [

        index

        for index, year in enumerate(YEARS)

        if start <= year <= end

    ]

    selected = all_classes[
        indices
    ]

    valid = (
        selected != MISSING
    )

    snowy = (

        valid

        & (selected >= 1)

        & (selected <= 3)

    )

    valid_years = np.sum(

        valid,

        axis=0,

    )

    snowy_years = np.sum(

        snowy,

        axis=0,

    )

    frequency = np.full(

        valid_years.shape,

        np.nan,

        dtype=np.float32,

    )

    # Für den Klimaperiodenvergleich nur
    # vollständig vorhandene 30 Jahre
    # je Rasterzelle verwenden.

    complete = (

        valid_years
        == (end - start + 1)

    )

    frequency[complete] = (

        snowy_years[complete]

        / valid_years[complete]

        * 100

    )

    return (

        frequency,

        valid_years.astype(
            np.uint8
        ),

        snowy_years.astype(
            np.uint8
        ),

    )


# =============================================
# 8. KLIMAVERÄNDERUNG PRO RASTERZELLE
# =============================================

def calculate_frequency_maps(
    all_classes,
    weights,
):

    old, old_valid, old_snowy = (
        calculate_frequency(

            all_classes,

            1961,

            1990,

        )
    )

    recent, recent_valid, recent_snowy = (
        calculate_frequency(

            all_classes,

            1991,

            2020,

        )
    )

    comparable = (

        np.isfinite(old)

        & np.isfinite(recent)

        & (weights > 0)

    )

    change = np.full(

        weights.shape,

        np.nan,

        dtype=np.float32,

    )

    change[comparable] = (

        recent[comparable]

        - old[comparable]

    )

    comparable_area = float(

        weights[comparable].sum()

    )

    decrease = (

        comparable

        & (
            recent_snowy < old_snowy
        )

    )

    increase = (

        comparable

        & (
            recent_snowy > old_snowy
        )

    )

    unchanged = (

        comparable

        & (
            recent_snowy == old_snowy
        )

    )

    statistics = {

        "comparable_area_km2": (
            comparable_area
        ),

        "comparable_area_percentage": (

            comparable_area

            / float(weights.sum())

            * 100

        ),

        "decrease_area_km2": float(

            weights[decrease].sum()

        ),

        "increase_area_km2": float(

            weights[increase].sum()

        ),

        "unchanged_area_km2": float(

            weights[unchanged].sum()

        ),

    }

    if comparable_area <= 0:

        raise RuntimeError(
            "No comparable climate area."
        )

    for category in [

        "decrease",

        "increase",

        "unchanged",

    ]:

        statistics[
            f"{category}_percentage"
        ] = (

            statistics[
                f"{category}_area_km2"
            ]

            / comparable_area

            * 100

        )

    return {

        "frequency_1961_1990": old,

        "frequency_1991_2020": recent,

        "change_percentage_points": change,

        "valid_years_1961_1990": old_valid,

        "valid_years_1991_2020": recent_valid,

        "snowy_years_1961_1990": old_snowy,

        "snowy_years_1991_2020": recent_snowy,

    }, statistics


# =============================================
# 9. JSON-DATEIEN SPEICHERN
# =============================================

def save_json(
    filename,
    data,
):

    path = OUTPUT / filename

    path.write_text(

        json.dumps(

            data,

            ensure_ascii=False,

            indent=2,

            allow_nan=False,

        ),

        encoding="utf-8",

    )

    return path


# =============================================
# 10. ALLE ERGEBNISSE SPEICHERN
# =============================================

def save_results(

    x,

    y,

    weights,

    all_classes,

    all_depths,

    results,

    period_statistics,

    frequency_maps,

    frequency_statistics,

    weights_metadata,

):

    OUTPUT.mkdir(

        parents=True,

        exist_ok=True,

    )

    generated_at = datetime.now(

        timezone.utc

    ).isoformat()

    metadata = {

        "source": (
            "GeoSphere Austria "
            "SNOWGRID Klima v2.1"
        ),

        "resource_id": RESOURCE_ID,

        "api": API,

        "parameter": "snow_depth",

        "license": "CC BY 4.0",

        "boundary_source": (
            "BEV Verwaltungsgrenzen 1:50.000"
        ),

        "boundary_date": "2025-10-01",

        "grid_crs": GRID_CRS,

        "area_crs": "EPSG:3035",

        "resolution_km": 1,

        "threshold_cm": THRESHOLD_CM,

        "years": YEARS,

        "christmas_days": CHRISTMAS_DAYS,

        "reference_periods": PERIODS,

        "width": len(x),

        "height": len(y),

        "bbox": weights_metadata["bbox"],

        "y_order": "south_to_north",

        "missing_class": MISSING,

        "snow_depth_unit": "m",

        "snow_depth_dtype": "float32",

        "total_area_km2": float(
            weights.sum()
        ),

        "generated_at": generated_at,

        "weights_sha256": hashlib.sha256(

            WEIGHTS_FILE.read_bytes()

        ).hexdigest(),

        "definition": (
            "At least 1 cm of snow on at least "
            "one of December 24, 25 or 26."
        ),

        "area_method": (
            "Area-weighted SNOWGRID cells "
            "intersected with the Austrian "
            "state boundary. Missing data "
            "excluded from valid area."
        ),

        "period_method": (
            "Arithmetic mean of annual "
            "snow-covered area percentages."
        ),

        "frequency_map_method": (
            "Percentage of Christmas periods "
            "with snow in each grid cell. "
            "Requires complete observations "
            "for all 30 years in each period."
        ),

    }

    national = {

        "metadata": metadata,

        "metric": (
            "Share of valid Austrian area "
            "with snow on at least one "
            "Christmas day."
        ),

        "results": results,

        **period_statistics,

    }

    reference_periods = {

        "metadata": metadata,

        **period_statistics,

        "spatial_change": frequency_statistics,

    }

    national_path = save_json(

        "national_area.json",

        national,

    )

    periods_path = save_json(

        "reference_periods.json",

        reference_periods,

    )

    metadata_path = save_json(

        "metadata.json",

        metadata,

    )

    # Kompakter Datensatz mit allen
    # Weihnachtsklassifikationen.

    classes_path = (

        OUTPUT / "christmas_classes.npz"

    )

    np.savez_compressed(

        classes_path,

        years=np.asarray(
            YEARS,
            dtype=np.int16,
        ),

        x=x,

        y=y,

        classes=all_classes,

    )

    # Originale Schneehöhen in Metern
    # für spätere zusätzliche Auswertungen.

    depths_path = (

        OUTPUT / "christmas_snow_depth.npz"

    )

    np.savez_compressed(

        depths_path,

        years=np.asarray(
            YEARS,
            dtype=np.int16,
        ),

        days=np.asarray(
            CHRISTMAS_DAYS,
            dtype=np.uint8,
        ),

        x=x,

        y=y,

        snow_depth_m=all_depths,

    )

    # Klimaperioden und Rückgangskarte.

    frequency_path = (

        OUTPUT / "christmas_frequency.npz"

    )

    np.savez_compressed(

        frequency_path,

        x=x,

        y=y,

        **frequency_maps,

    )

    print("\n=== OUTPUT ===")

    for path in [

        national_path,

        periods_path,

        metadata_path,

        classes_path,

        depths_path,

        frequency_path,

    ]:

        print(

            path.relative_to(ROOT),

            f"{path.stat().st_size:,} bytes",

        )


# =============================================
# 11. ERGEBNISSE ZUSAMMENFASSEN
# =============================================

def print_summary(
    results,
    periods,
    frequency_statistics,
):

    print("\n=== NATIONAL SUMMARY ===")

    print(
        "Years:",
        len(results),
    )

    print(
        "First year:",
        results[0]["year"],
    )

    print(
        "Last year:",
        results[-1]["year"],
    )

    print(

        "Minimum coverage:",

        round(

            min(

                result["coverage_percentage"]

                for result in results

            ),

            6,

        ),

    )

    print(

        "Maximum coverage:",

        round(

            max(

                result["coverage_percentage"]

                for result in results

            ),

            6,

        ),

    )

    print(

        "Years with different data masks:",

        sum(

            result[
                "mask_difference_from_2025"
            ] > 0

            for result in results

        ),

    )

    ordered = sorted(

        results,

        key=lambda result: (
            result["snowy_percentage"]
        ),

    )

    print(
        "\nFive least snowy Christmas periods:"
    )

    for result in ordered[:5]:

        print(

            result["year"],

            round(
                result["snowy_percentage"],
                3,
            ),

            "%",

        )

    print(
        "\nFive snowiest Christmas periods:"
    )

    for result in reversed(
        ordered[-5:]
    ):

        print(

            result["year"],

            round(
                result["snowy_percentage"],
                3,
            ),

            "%",

        )

    print("\n=== REFERENCE PERIODS ===")

    print(

        json.dumps(

            periods,

            ensure_ascii=False,

            indent=2,

        )

    )

    print("\n=== SPATIAL CHANGE ===")

    print(

        json.dumps(

            frequency_statistics,

            ensure_ascii=False,

            indent=2,

        )

    )


# =============================================
# 12. HAUPTPROGRAMM
# =============================================

def main():

    (

        x,

        y,

        weights,

        reference_mask,

        weights_metadata,

    ) = load_weights()

    shape = (
        len(y),
        len(x),
    )

    all_classes = np.full(

        (len(YEARS), *shape),

        MISSING,

        dtype=np.uint8,

    )

    all_depths = np.full(

        (
            len(YEARS),
            len(CHRISTMAS_DAYS),
            *shape,
        ),

        np.nan,

        dtype=np.float32,

    )

    results = []

    with requests.Session() as session:

        session.headers.update({

            "User-Agent": (
                "KURIER-White-Christmas-Analysis/1.0"
            )

        })

        for index, year in enumerate(YEARS):

            print(

                f"\n=== YEAR {year} "
                f"({index + 1}/{len(YEARS)}) ==="

            )

            path = download_year(

                session,

                year,

                weights_metadata["bbox"],

            )

            values = read_year(

                path,

                year,

                x,

                y,

            )

            classes, valid = classify_year(

                values,

                weights,

            )

            statistics = calculate_year_statistics(

                year,

                classes,

                valid,

                weights,

                reference_mask,

            )

            all_classes[index] = classes

            valid_depth = (

                np.isfinite(values)

                & (values >= 0)

                & (weights > 0)[None, :, :]

            )

            all_depths[index] = np.where(

                valid_depth,

                values,

                np.nan,

            ).astype(
                np.float32
            )

            results.append(
                statistics
            )

            print(

                "Coverage:",

                round(

                    statistics[
                        "coverage_percentage"
                    ],

                    6,

                ),

                "%",

            )

            print(

                "Snow-covered area:",

                round(

                    statistics[
                        "snowy_percentage"
                    ],

                    3,

                ),

                "%",

            )

            time.sleep(0.5)

    period_statistics = (
        calculate_period_statistics(
            results
        )
    )

    frequency_maps, frequency_statistics = (
        calculate_frequency_maps(

            all_classes,

            weights,

        )
    )

    save_results(

        x,

        y,

        weights,

        all_classes,

        all_depths,

        results,

        period_statistics,

        frequency_maps,

        frequency_statistics,

        weights_metadata,

    )

    print_summary(

        results,

        period_statistics,

        frequency_statistics,

    )

    print(
        "\nCHRISTMAS GRID SUCCESSFUL"
    )


if __name__ == "__main__":
    main()
