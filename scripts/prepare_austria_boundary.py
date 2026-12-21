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

SOURCE_NAME = "BEV Verwaltungsgrenzen 1:50.000"

SOURCE_DATE = "2025-10-01"

SOURCE_SHAPEFILE = "VGD_50_generalisiert.shp"

GRID_CRS = "EPSG:3416"

AREA_CRS = "EPSG:3035"


# =============================================
# 1. AMTLICHE VERWALTUNGSGRENZEN HERUNTERLADEN
# =============================================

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


# =============================================
# 2. ZIP-DATEI ENTPACKEN
# =============================================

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


# =============================================
# 3. TATSÄCHLICHE BEV-SHAPEFILE AUSWÄHLEN
# =============================================

def select_boundary_file(files):

    matches = [
        path
        for path in files
        if path.name.casefold()
        == SOURCE_SHAPEFILE.casefold()
    ]

    if len(matches) != 1:

        raise RuntimeError(
            "Erwartete BEV-Shapefile "
            "nicht eindeutig gefunden: "
            + SOURCE_SHAPEFILE
        )

    selected = matches[0]

    print("\n=== SELECTED SHAPEFILE ===")

    print(selected.name)

    return selected


# =============================================
# 4. NUR POLYGONFLÄCHEN ÜBERNEHMEN
# =============================================

def polygon_parts(geometry):

    if geometry is None:

        return []

    if geometry.is_empty:

        return []

    if geometry.geom_type == "Polygon":

        return [geometry]

    if geometry.geom_type in (
        "MultiPolygon",
        "GeometryCollection",
    ):

        result = []

        for part in geometry.geoms:

            result.extend(
                polygon_parts(part)
            )

        return result

    return []


# =============================================
# 5. KATASTRALGEMEINDEN EINLESEN
# =============================================

def load_boundary_file(path):

    print("\n=== SOURCE DATA ===")

    frame = gpd.read_file(path)

    if frame.empty:

        raise RuntimeError(
            "Die BEV-Shapefile ist leer."
        )

    if frame.crs is None:

        raise RuntimeError(
            "Koordinatensystem fehlt."
        )

    print(
        "Features:",
        len(frame),
    )

    print(
        "Original CRS:",
        frame.crs,
    )

    print(
        "Columns:",
        frame.columns.tolist(),
    )

    print(
        "Geometry types:",
        frame.geometry.geom_type
        .value_counts()
        .to_dict(),
    )

    # Spaltennamen unabhängig von
    # Groß- und Kleinschreibung erkennen.

    columns = {
        str(column).upper(): column
        for column in frame.columns
    }

    # Staatszuordnung prüfen.

    if "ST" in columns:

        state_column = columns["ST"]

        names = (
            frame[state_column]
            .astype(str)
            .str.strip()
            .str.casefold()
        )

        print(
            "States:",
            frame[state_column]
            .value_counts()
            .to_dict(),
        )

        austria = names.isin([
            "österreich",
            "oesterreich",
            "austria",
        ])

        if austria.any():

            frame = frame.loc[
                austria
            ].copy()

        else:

            raise RuntimeError(
                "Österreich konnte im Feld ST "
                "nicht identifiziert werden."
            )

    if "BL" in columns:

        print(
            "Federal states:",
            frame[columns["BL"]]
            .value_counts()
            .to_dict(),
        )

        federal_states = (
            frame[columns["BL"]]
            .dropna()
            .astype(str)
            .str.strip()
            .replace("", None)
            .dropna()
            .nunique()
        )

        if federal_states != 9:

            raise RuntimeError(
                "Nicht alle neun Bundesländer "
                "sind vorhanden."
            )

    if "KG_NR" in columns:

        print(
            "Cadastral municipalities:",
            frame[columns["KG_NR"]]
            .nunique(),
        )

    if "GKZ" in columns:

        print(
            "Municipality codes:",
            frame[columns["GKZ"]]
            .nunique(),
        )

    print(
        "Selected features:",
        len(frame),
    )

    return frame


# =============================================
# 6. STAATSGRENZE AUS TEILFLÄCHEN ERZEUGEN
# =============================================

def build_boundary(frame):

    print("\n=== BUILD AUSTRIA BOUNDARY ===")

    source_count = len(frame)

    # Zunächst gültige Polygongeometrien
    # im ursprünglichen CRS herstellen.

    geometries = []

    invalid_count = 0

    for geometry in frame.geometry:

        if geometry is None:

            continue

        if geometry.is_empty:

            continue

        if not geometry.is_valid:

            invalid_count += 1

            geometry = make_valid(
                geometry
            )

        geometries.extend(
            polygon_parts(geometry)
        )

    if not geometries:

        raise RuntimeError(
            "Keine gültigen Polygonflächen."
        )

    print(
        "Invalid source geometries repaired:",
        invalid_count,
    )

    print(
        "Polygon parts:",
        len(geometries),
    )

    print(
        "Merging all cadastral areas..."
    )

    boundary = unary_union(
        geometries
    )

    boundary = make_valid(
        boundary
    )

    parts = polygon_parts(
        boundary
    )

    if not parts:

        raise RuntimeError(
            "Keine Staatsfläche nach Vereinigung."
        )

    boundary = unary_union(
        parts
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

        crs=frame.crs,

    )

    # Erst nach der Vereinigung in das
    # SNOWGRID-Koordinatensystem umwandeln.

    result = result.to_crs(
        GRID_CRS
    )

    geometry = make_valid(
        result.geometry.iloc[0]
    )

    geometry = unary_union(
        polygon_parts(geometry)
    )

    result = gpd.GeoDataFrame(

        {
            "name": ["Österreich"],
        },

        geometry=[geometry],

        crs=GRID_CRS,

    )

    print(
        "Merged source features:",
        source_count,
    )

    print(
        "Result geometry type:",
        geometry.geom_type,
    )

    return result, source_count


# =============================================
# 7. STAATSGRENZE VALIDIEREN
# =============================================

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

    if geometry.is_empty:

        raise RuntimeError(
            "Staatsgrenze ist leer."
        )

    if not geometry.is_valid:

        raise RuntimeError(
            "Ungültige Staatsgrenze."
        )

    if geometry.geom_type not in (
        "Polygon",
        "MultiPolygon",
    ):

        raise RuntimeError(
            "Staatsgrenze ist keine Polygonfläche."
        )

    print(
        "Bounds EPSG:3416:",
        frame.total_bounds.tolist(),
    )

    # Flächenberechnung in einer
    # flächentreuen Projektion.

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

    # Plausibilitätsprüfung.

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

    print(
        "Boundary validation successful."
    )

    return area_km2


# =============================================
# 8. DATEIEN SPEICHERN
# =============================================

def save_boundary(
    frame,
    area_km2,
    source_file,
    source_count,
):

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    # GeoPackage:
    # Für die spätere Rasterverarbeitung.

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

    # GeoJSON:
    # Für spätere Web-Anwendungen.

    geojson = (
        OUTPUT / "austria_boundary.geojson"
    )

    geographic = frame.to_crs(
        "EPSG:4326"
    )

    if geojson.exists():

        geojson.unlink()

    geographic.to_file(

        geojson,

        driver="GeoJSON",

        index=False,

    )

    # Quellen und Methodik dokumentieren.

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

        "source_files": [
            source_file.name,
        ],

        "source_feature_count": (
            source_count
        ),

        "boundary_method": (
            "Union of official Austrian "
            "cadastral municipality polygons"
        ),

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

            allow_nan=False,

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


# =============================================
# 9. HAUPTPROGRAMM
# =============================================

def main():

    archive = download_boundaries()

    files = extract_boundaries(
        archive
    )

    selected = select_boundary_file(
        files
    )

    frame = load_boundary_file(
        selected
    )

    boundary, source_count = build_boundary(
        frame
    )

    area_km2 = validate_boundary(
        boundary
    )

    save_boundary(

        boundary,

        area_km2,

        selected,

        source_count,

    )

    print(
        "\nAUSTRIA BOUNDARY SUCCESSFUL"
    )


if __name__ == "__main__":
    main()
