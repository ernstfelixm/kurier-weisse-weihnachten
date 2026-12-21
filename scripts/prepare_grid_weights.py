import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import requests
import shapely
import xarray as xr

from pyproj import Transformer
from shapely.ops import transform


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "docs" / "data" / "snow_grid"

CACHE = ROOT / ".snow_grid_cache"

BOUNDARY = OUTPUT / "austria_boundary.gpkg"

API = (
    "https://dataset.api.hub.geosphere.at/v1/"
    "grid/historical/snowgrid_cl-v2-1d-1km"
)

GRID_CRS = "EPSG:3416"

AREA_CRS = "EPSG:3035"

RESOLUTION = 1000

HALF_CELL = RESOLUTION / 2

BBOX = (
    "46.15661379652522,"
    "9.386722653137136,"
    "49.18202316439182,"
    "17.389375741207555"
)

EXPECTED_X = np.arange(
    112500,
    695501,
    1000,
)

EXPECTED_Y = np.arange(
    258500,
    586501,
    1000,
)

DATES = [
    "2025-12-24",
    "2025-12-25",
    "2025-12-26",
]


# =============================================
# 1. REFERENZRASTER HERUNTERLADEN
# =============================================

def download_reference_grid():

    CACHE.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = (
        CACHE / "reference_2025.nc"
    )

    if path.exists():

        print(
            "Referenzraster aus Cache."
        )

        return path

    params = {

        "parameters": "snow_depth",

        "start": "2025-12-24",

        "end": "2025-12-26",

        "bbox": BBOX,

        "output_format": "netcdf",

    }

    print(
        "Referenzraster wird geladen."
    )

    response = requests.get(

        API,

        params=params,

        timeout=240,

    )

    print(
        "URL:",
        response.url,
    )

    print(
        "HTTP status:",
        response.status_code,
    )

    if not response.ok:

        print(
            response.text[:5000]
        )

    response.raise_for_status()

    path.write_bytes(
        response.content
    )

    print(
        "File size:",
        path.stat().st_size,
    )

    return path


# =============================================
# 2. RASTERSTRUKTUR ÜBERPRÜFEN
# =============================================

def load_reference_grid(path):

    with xr.open_dataset(path) as dataset:

        if dataset.attrs.get("crs") != GRID_CRS:

            raise RuntimeError(
                "Unerwartetes Koordinatensystem."
            )

        if "snow_depth" not in dataset:

            raise RuntimeError(
                "Schneevariable fehlt."
            )

        snow = dataset["snow_depth"]

        if snow.attrs.get("units") != "m":

            raise RuntimeError(
                "Unerwartete Schneehöheneinheit."
            )

        if set(snow.dims) != {
            "time", "y", "x"
        }:

            raise RuntimeError(
                f"Unerwartete Dimensionen: "
                f"{snow.dims}"
            )

        snow = snow.transpose(
            "time", "y", "x"
        )

        x = np.asarray(
            dataset.x.values,
            dtype=float,
        )

        y = np.asarray(
            dataset.y.values,
            dtype=float,
        )

        if not np.array_equal(
            x, EXPECTED_X
        ):

            raise RuntimeError(
                "X-Koordinaten stimmen nicht "
                "mit dem getesteten Raster überein."
            )

        if not np.array_equal(
            y, EXPECTED_Y
        ):

            raise RuntimeError(
                "Y-Koordinaten stimmen nicht "
                "mit dem getesteten Raster überein."
            )

        available = [
            str(value)[:10]
            for value in snow.time.values
        ]

        if any(
            date not in available
            for date in DATES
        ):

            raise RuntimeError(
                "Weihnachtstage fehlen."
            )

        indices = [
            available.index(date)
            for date in DATES
        ]

        values = np.asarray(

            snow.isel(
                time=indices
            ).values,

            dtype=float,

        )

        masks = (

            np.isfinite(values)

            & (values >= 0)

        )

        common = np.all(
            masks,
            axis=0,
        )

        identical = bool(

            np.all(
                masks == masks[0]
            )

        )

        print("\n=== GRID ===")

        print(
            "Raster width:",
            len(x),
        )

        print(
            "Raster height:",
            len(y),
        )

        print(
            "Raster cells:",
            len(x) * len(y),
        )

        print(
            "Valid cells:",
            int(common.sum()),
        )

        print(
            "Identical daily masks:",
            identical,
        )

        if not identical:

            raise RuntimeError(
                "Unterschiedliche Tagesmasken."
            )

        if not common.any():

            raise RuntimeError(
                "Keine gültigen Schneerasterwerte."
            )

        return x, y, common


# =============================================
# 3. AMTLICHE STAATSGRENZE LADEN
# =============================================

def load_boundary():

    if not BOUNDARY.exists():

        raise RuntimeError(
            "Amtliche Staatsgrenze fehlt."
        )

    frame = gpd.read_file(

        BOUNDARY,

        layer="austria",

    )

    if frame.empty:

        raise RuntimeError(
            "Staatsgrenze ist leer."
        )

    if frame.crs is None:

        raise RuntimeError(
            "Koordinatensystem fehlt."
        )

    frame = frame.to_crs(
        GRID_CRS
    )

    geometry = shapely.union_all(
        frame.geometry.values
    )

    if not geometry.is_valid:

        geometry = shapely.make_valid(
            geometry
        )

    if geometry.is_empty:

        raise RuntimeError(
            "Keine gültige Staatsgrenze."
        )

    return geometry


# =============================================
# 4. FLÄCHENTREUE TRANSFORMATION
# =============================================

def area_transformer():

    transformer = Transformer.from_crs(

        GRID_CRS,

        AREA_CRS,

        always_xy=True,

    )

    return transformer.transform


def calculate_area_km2(
    geometry,
    project,
):

    if geometry.is_empty:

        return 0.0

    equal_area = transform(

        project,

        geometry,

    )

    return float(

        equal_area.area
        / 1_000_000

    )


# =============================================
# 5. RASTERZELLEN GEWICHTEN
# =============================================

def calculate_weights(
    x,
    y,
    boundary,
):

    weights = np.zeros(

        (len(y), len(x)),

        dtype=np.float64,

    )

    project = area_transformer()

    boundary_area = calculate_area_km2(

        boundary,

        project,

    )

    west, south, east, north = (
        boundary.bounds
    )

    # Nur Rasterzellen innerhalb der
    # Bounding Box berücksichtigen.

    candidate_x = np.where(

        (x + HALF_CELL >= west)

        & (x - HALF_CELL <= east)

    )[0]

    candidate_y = np.where(

        (y + HALF_CELL >= south)

        & (y - HALF_CELL <= north)

    )[0]

    xx, yy = np.meshgrid(

        candidate_x,

        candidate_y,

    )

    rows = yy.ravel()

    columns = xx.ravel()

    centers_x = x[columns]

    centers_y = y[rows]

    cells = shapely.box(

        centers_x - HALF_CELL,

        centers_y - HALF_CELL,

        centers_x + HALF_CELL,

        centers_y + HALF_CELL,

    )

    print("\n=== AREA WEIGHTS ===")

    print(
        "Boundary area km²:",
        round(boundary_area, 6),
    )

    print(
        "Candidate cells:",
        len(cells),
    )

    shapely.prepare(
        boundary
    )

    inside = shapely.covers(

        boundary,

        cells,

    )

    intersecting = shapely.intersects(

        boundary,

        cells,

    )

    border = intersecting & ~inside

    print(
        "Completely inside:",
        int(inside.sum()),
    )

    print(
        "Border cells:",
        int(border.sum()),
    )

    print(
        "Outside:",
        int((~intersecting).sum()),
    )

    # Vollständig innerhalb Österreichs
    # liegende Rasterzellen.
    #
    # Auch diese werden in der
    # flächentreuen Projektion berechnet,
    # da EPSG:3416 nicht flächentreu ist.

    indices = np.flatnonzero(
        inside
    )

    print(
        "\nCalculating interior cell areas..."
    )

    for number, index in enumerate(
        indices, 1
    ):

        weights[
            rows[index],
            columns[index]
        ] = calculate_area_km2(

            cells[index],

            project,

        )

        if number % 10000 == 0:

            print(
                f"Interior: "
                f"{number}/{len(indices)}"
            )

    # Rasterzellen an der Staatsgrenze
    # mit der tatsächlichen Grenze schneiden.

    indices = np.flatnonzero(
        border
    )

    print(
        "\nCalculating border cell areas..."
    )

    for number, index in enumerate(
        indices, 1
    ):

        clipped = shapely.intersection(

            cells[index],

            boundary,

        )

        weights[
            rows[index],
            columns[index]
        ] = calculate_area_km2(

            clipped,

            project,

        )

        if number % 500 == 0:

            print(
                f"Border: "
                f"{number}/{len(indices)}"
            )

    total = float(
        weights.sum()
    )

    deviation = abs(

        total - boundary_area

    )

    deviation_percent = (

        deviation / boundary_area * 100

    )

    print("\n=== AREA VALIDATION ===")

    print(
        "Boundary area km²:",
        round(boundary_area, 6),
    )

    print(
        "Weighted raster area km²:",
        round(total, 6),
    )

    print(
        "Absolute deviation km²:",
        round(deviation, 6),
    )

    print(
        "Relative deviation percent:",
        round(deviation_percent, 8),
    )

    if deviation_percent > 0.05:

        raise RuntimeError(
            "Rasterfläche weicht zu stark "
            "von der Staatsfläche ab."
        )

    if np.any(weights < 0):

        raise RuntimeError(
            "Negative Flächengewichte."
        )

    if not np.all(
        np.isfinite(weights)
    ):

        raise RuntimeError(
            "Ungültige Flächengewichte."
        )

    return weights, boundary_area


# =============================================
# 6. DATENABDECKUNG ÜBERPRÜFEN
# =============================================

def validate_coverage(
    weights,
    valid_mask,
):

    inside = weights > 0

    covered = inside & valid_mask

    uncovered = inside & ~valid_mask

    outside_valid = ~inside & valid_mask

    total_area = float(

        weights.sum()

    )

    covered_area = float(

        weights[covered].sum()

    )

    uncovered_area = float(

        weights[uncovered].sum()

    )

    coverage_percent = (

        covered_area
        / total_area
        * 100

    )

    print("\n=== SNOWGRID COVERAGE ===")

    print(
        "Cells intersecting Austria:",
        int(inside.sum()),
    )

    print(
        "Covered Austrian cells:",
        int(covered.sum()),
    )

    print(
        "Uncovered Austrian cells:",
        int(uncovered.sum()),
    )

    print(
        "Valid cells outside Austria:",
        int(outside_valid.sum()),
    )

    print(
        "Total area km²:",
        round(total_area, 6),
    )

    print(
        "Covered area km²:",
        round(covered_area, 6),
    )

    print(
        "Uncovered area km²:",
        round(uncovered_area, 6),
    )

    print(
        "Coverage percent:",
        round(coverage_percent, 6),
    )

    if coverage_percent < 95:

        raise RuntimeError(
            "SNOWGRID deckt weniger als "
            "95 Prozent Österreichs ab."
        )

    return {

        "total_area_km2": total_area,

        "covered_area_km2": covered_area,

        "uncovered_area_km2": uncovered_area,

        "coverage_percentage": coverage_percent,

        "austrian_cells": int(
            inside.sum()
        ),

        "covered_cells": int(
            covered.sum()
        ),

        "uncovered_cells": int(
            uncovered.sum()
        ),

        "valid_cells_outside_austria": int(
            outside_valid.sum()
        ),

    }


# =============================================
# 7. GEWICHTE UND METADATEN SPEICHERN
# =============================================

def save_results(
    x,
    y,
    weights,
    valid_mask,
    boundary_area,
    coverage,
):

    OUTPUT.mkdir(

        parents=True,

        exist_ok=True,

    )

    weights_path = (

        OUTPUT / "grid_weights.npz"

    )

    np.savez_compressed(

        weights_path,

        x=x,

        y=y,

        area_km2=weights,

        reference_valid_mask=valid_mask,

    )

    metadata = {

        "source": (
            "GeoSphere Austria "
            "SNOWGRID Klima v2.1"
        ),

        "boundary_source": (
            "BEV Verwaltungsgrenzen 1:50.000"
        ),

        "boundary_date": "2025-10-01",

        "license": "CC BY 4.0",

        "grid_crs": GRID_CRS,

        "area_crs": AREA_CRS,

        "resolution_m": RESOLUTION,

        "width": len(x),

        "height": len(y),

        "x_min": float(x.min()),

        "x_max": float(x.max()),

        "y_min": float(y.min()),

        "y_max": float(y.max()),

        "y_order": "south_to_north",

        "bbox": BBOX,

        "boundary_area_km2": boundary_area,

        "reference_year": 2025,

        "reference_dates": DATES,

        "coverage": coverage,

        "area_method": (
            "Grid cells intersected with "
            "official Austrian boundary. "
            "Areas calculated in EPSG:3035."
        ),

        "missing_data_method": (
            "Missing snow values are excluded "
            "from valid area and reported "
            "separately."
        ),

    }

    metadata_path = (

        OUTPUT / "grid_weights_metadata.json"

    )

    metadata_path.write_text(

        json.dumps(

            metadata,

            ensure_ascii=False,

            indent=2,

            allow_nan=False,

        ),

        encoding="utf-8",

    )

    print("\n=== OUTPUT ===")

    for path in [

        weights_path,

        metadata_path,

    ]:

        print(

            path.relative_to(ROOT),

            path.stat().st_size,

            "Bytes",

        )


# =============================================
# 8. HAUPTPROGRAMM
# =============================================

def main():

    path = download_reference_grid()

    x, y, valid_mask = (
        load_reference_grid(path)
    )

    boundary = load_boundary()

    weights, boundary_area = (
        calculate_weights(
            x,
            y,
            boundary,
        )
    )

    coverage = validate_coverage(

        weights,

        valid_mask,

    )

    save_results(

        x,

        y,

        weights,

        valid_mask,

        boundary_area,

        coverage,

    )

    print(
        "\nGRID WEIGHTS SUCCESSFUL"
    )


if __name__ == "__main__":
    main()
