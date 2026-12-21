import json
import zipfile
from pathlib import Path

import geopandas as gpd
import requests

from shapely import make_valid
from shapely.ops import unary_union


ROOT = Path(__file__).resolve().parents[1]

CACHE = ROOT / ".boundary_cache"

OUTPUT = ROOT / "docs" / "data" / "snow_grid"

SOURCE_URL = (
    "https://data.bev.gv.at/download/"
    "Verwaltungsgrenzen/shp/20251001/"
    "VGD_Oesterreich_gen_50_20251001.zip"
)

SOURCE_NAME = (
    "BEV Verwaltungsgrenzen 1:50.000"
)

SOURCE_DATE = "2025-10-01"

GRID_CRS = "EPSG:3416"

AREA_CRS = "EPSG:3035"


def download_boundaries():

    CACHE.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = CACHE / "austria_boundaries.zip"

    if path.exists():

        if zipfile.is_zipfile(path):

            print(
                "Verwaltungsgrenzen aus Cache."
            )

            return path

        path.unlink()

    print(
        "Amtliche Verwaltungsgrenzen "
        "werden heruntergeladen."
    )

    response = requests.get(
        SOURCE_URL,
        timeout=240,
    )

    response.raise_for_status()

    path.write_bytes(
        response.content
    )

    if not zipfile.is_zipfile(path):

        path.unlink()

        raise RuntimeError(
            "Download ist keine ZIP-Datei."
        )

    print(
        "Dateigröße:",
        path.stat().st_size,
        "Bytes",
    )

    return path


def extract_boundaries(path):

    target = CACHE / "extracted"

    target.mkdir(
        parents=True,
        exist_ok=True,
    )

    with zipfile.ZipFile(path) as archive:

        for member in archive.infolist():

            destination = (
                target / member.filename
            ).resolve()

            if not destination.is_relative_to(
                target.resolve()
            ):

                raise RuntimeError(
                    "Ungültiger Archivpfad."
                )

        archive.extractall(target)

    files = sorted(
        target.rglob("*.shp")
    )

    print("\n=== SHAPEFILES ===")

    for file in files:

        print(
            file.relative_to(target)
        )

    if not files:

        raise RuntimeError(
            "Keine Shapefiles gefunden."
        )

    return files


def select_boundary_files(files):

    # Bevorzugt die Staatsgrenze.
    # Alternativ werden die Bundesländer
    # zu einer Staatsfläche vereinigt.

    national = []
    regional = []

    for path in files:

        name = path.stem.lower()

        if (
            "staatsgrenze" in name
            or "staatsgebiet" in name
            or "staat_" in name
            or name == "staat"
        ):

            national.append(path)

        elif (
            "bundesland" in name
            or "bundeslaender" in name
            or "bundesländer" in name
            or "bl_" in name
            or name == "bl"
        ):

            regional.append(path)

    if national:

        print(
            "\nStaatsgrenze gefunden:"
        )

        return national

    if regional:

        print(
            "\nBundesländer werden vereinigt:"
        )

        return regional

    # Fallback: passende Polygon-Layer
    # anhand ihrer Flächensumme erkennen.

    candidates = []

    for path in files:

        try:

            frame = gpd.read_file(path)

            if frame.empty or frame.crs is None:

                continue

            if not frame.geometry.geom_type.isin(
                ["Polygon", "MultiPolygon"]
            ).all():

                continue

            if len(frame) > 10:

                continue

            area_frame = frame.to_crs(
                AREA_CRS
            )

            area = float(
                area_frame.geometry.area.sum()
                / 1_000_000
            )

            if 83000 <= area <= 85000:

                candidates.append(
                    (abs(area - 83879), path)
                )

        except Exception as error:

            print(
                f"Layer übersprungen: "
                f"{path.name}: {error}"
            )

    if candidates:

        candidates.sort(
            key=lambda item: item[0]
        )

        return [
            candidates[0][1]
        ]

    raise RuntimeError(
        "Keine geeignete Staatsgrenze gefunden. "
        "Bitte Shapefile-Liste prüfen."
    )


def build_boundary(files):

    geometries = []

    used_files = []

    for path in files:

        print(
            "\nVerarbeite:",
            path.name,
        )

        frame = gpd.read_file(path)

        print(
            "Features:",
            len(frame),
        )

        print(
            "Original-CRS:",
            frame.crs,
        )

        if frame.crs is None:

            raise RuntimeError(
                f"Koordinatensystem fehlt: "
                f"{path.name}"
            )

        frame = frame.to_crs(
            GRID_CRS
        )

        for geometry in frame.geometry:

            if (
                geometry is None
                or geometry.is_empty
            ):

                continue

            geometry = make_valid(
                geometry
            )

            geometries.append(
                geometry
            )

        used_files.append(
            path.name
        )

    if not geometries:

        raise RuntimeError(
            "Keine gültigen Geometrien."
        )

    boundary = make_valid(
        unary_union(geometries)
    )

    if boundary.geom_type not in (
        "Polygon",
        "MultiPolygon",
    ):

        raise RuntimeError(
            "Unerwarteter Geometrietyp: "
            + boundary.geom_type
        )

    result = gpd.GeoDataFrame(
        {
            "name": ["Österreich"],
        },
        geometry=[boundary],
        crs=GRID_CRS,
    )

    return result, used_files


def validate_boundary(frame):

    geometry = frame.geometry.iloc[0]

    print("\n=== BOUNDARY VALIDATION ===")

    print(
        "Geometry type:",
        geometry.geom_type,
    )

    print(
        "Valid geometry:",
        geometry.is_valid,
    )

    print(
        "Grid CRS:",
        frame.crs,
    )

    print(
        "Bounds EPSG:3416:",
        frame.total_bounds.tolist(),
    )

    if not geometry.is_valid:

        raise RuntimeError(
            "Ungültige Staatsgrenze."
        )

    equal_area = frame.to_crs(
        AREA_CRS
    )

    area_km2 = float(
        equal_area.geometry.area.sum()
        / 1_000_000
    )

    print(
        "Area in km²:",
        round(area_km2, 3),
    )

    if not 83000 <= area_km2 <= 85000:

        raise RuntimeError(
            "Unplausible Staatsfläche: "
            + str(area_km2)
        )

    geographic = frame.to_crs(
        "EPSG:4326"
    )

    bounds = (
        geographic.total_bounds.tolist()
    )

    print(
        "Bounds EPSG:4326:",
        bounds,
    )

    west, south, east, north = bounds

    if not (
        9.0 < west < 10.0
        and 46.0 < south < 46.5
        and 17.0 < east < 18.0
        and 48.5 < north < 50.0
    ):

        raise RuntimeError(
            "Unplausible geografische Grenzen."
        )

    return area_km2


def save_boundary(frame, area_km2, used_files):

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    # GeoPackage für die spätere
    # Verarbeitung im SNOWGRID-Koordinatensystem.

    gpkg = (
        OUTPUT / "austria_boundary.gpkg"
    )

    if gpkg.exists():

        gpkg.unlink()

    frame.to_file(
        gpkg,
        layer="austria",
        driver="GPKG",
        index=False,
    )

    # GeoJSON in geografischen Koordinaten
    # für spätere Web-Anwendungen.

    geojson = (
        OUTPUT / "austria_boundary.geojson"
    )

    geographic = frame.to_crs(
        "EPSG:4326"
    )

    geographic.to_file(
        geojson,
        driver="GeoJSON",
        index=False,
    )

    metadata = {

        "name": "Österreich",

        "source": SOURCE_NAME,

        "source_url": SOURCE_URL,

        "source_date": SOURCE_DATE,

        "license": "CC BY 4.0",

        "attribution": (
            "Bundesamt für Eich- "
            "und Vermessungswesen (BEV)"
        ),

        "grid_crs": GRID_CRS,

        "area_crs": AREA_CRS,

        "geojson_crs": "EPSG:4326",

        "area_km2": round(
            area_km2,
            6,
        ),

        "source_files": used_files,

        "bounds_grid_crs": (
            frame.total_bounds.tolist()
        ),

        "bounds_wgs84": (
            geographic.total_bounds.tolist()
        ),

    }

    metadata_path = (
        OUTPUT / "boundary_metadata.json"
    )

    metadata_path.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n=== OUTPUT ===")

    for path in [
        gpkg,
        geojson,
        metadata_path,
    ]:

        print(
            path.relative_to(ROOT),
            path.stat().st_size,
            "Bytes",
        )


def main():

    archive = download_boundaries()

    files = extract_boundaries(
        archive
    )

    selected = select_boundary_files(
        files
    )

    print("\n=== SELECTED FILES ===")

    for file in selected:

        print(file.name)

    boundary, used_files = build_boundary(
        selected
    )

    area_km2 = validate_boundary(
        boundary
    )

    save_boundary(
        boundary,
        area_km2,
        used_files,
    )

    print(
        "\nAUSTRIA BOUNDARY SUCCESSFUL"
    )


if __name__ == "__main__":
    main()
