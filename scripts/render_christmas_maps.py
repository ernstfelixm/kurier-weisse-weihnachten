import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely

from PIL import Image, ImageDraw

from matplotlib.colors import (
    to_rgba,
    LinearSegmentedColormap,
)


# =============================================
# 1. KONFIGURATION
# =============================================

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "docs" / "data" / "snow_grid"

MAPS = DATA / "maps"

ANNUAL = MAPS / "annual"

THUMBNAILS = MAPS / "thumbnails"

CLIMATE = MAPS / "climate"

GRID_CRS = "EPSG:3416"

YEARS = list(range(1961, 2026))

MISSING = 255

LARGE_WIDTH = 1400

SMALL_WIDTH = 440

PADDING_M = 4000

ANTIALIAS = 2

BORDER_COLOR = "#88979e"

BORDER_WIDTH = 1.0

MISSING_COLOR = "#d7d7d7"


# =============================================
# 2. FARBEN
# =============================================

ANNUAL_COLORS = {

    0: "#38644b",

    1: "#8ba9a4",

    2: "#b5d3e2",

    3: "#e9f4fc",

    MISSING: MISSING_COLOR,

}

FREQUENCY_COLORS = [

    "#38644b",

    "#608879",

    "#8ba9a4",

    "#b5d3e2",

    "#e9f4fc",

]

CHANGE_NEGATIVE = [

    "#8d3023",

    "#b64b35",

    "#d17c5e",

    "#e8b6a1",

    "#f4e3db",

]

CHANGE_NEUTRAL = "#f4f4f4"

CHANGE_POSITIVE = [

    "#dcecf3",

    "#afd0e1",

    "#75a8c2",

    "#457e9e",

    "#245572",

]

CHANGE_COLORS = (

    CHANGE_NEGATIVE

    + [CHANGE_NEUTRAL]

    + CHANGE_POSITIVE

)

# Symmetrische Farbskala für die
# Veränderung in Prozentpunkten.

CHANGE_LIMIT = 50.0


# =============================================
# 3. HILFSFUNKTIONEN
# =============================================

def rgba(color):

    return tuple(

        int(round(value * 255))

        for value in to_rgba(color)

    )


def read_json(path):

    return json.loads(

        path.read_text(
            encoding="utf-8"
        )

    )


def write_json(path, content):

    path.write_text(

        json.dumps(

            content,

            ensure_ascii=False,

            indent=2,

            allow_nan=False,

        ),

        encoding="utf-8",

    )


def create_directories():

    for directory in [

        MAPS,

        ANNUAL,

        THUMBNAILS,

        CLIMATE,

    ]:

        directory.mkdir(

            parents=True,

            exist_ok=True,

        )


# =============================================
# 4. DATENGRUNDLAGEN LADEN
# =============================================

def load_data():

    with np.load(

        DATA / "grid_weights.npz",

        allow_pickle=False,

    ) as source:

        x = source["x"].copy()

        y = source["y"].copy()

        weights = (
            source["area_km2"].copy()
        )

    with np.load(

        DATA / "christmas_classes.npz",

        allow_pickle=False,

    ) as source:

        years = source["years"].copy()

        classes = source["classes"].copy()

        if not np.array_equal(
            x, source["x"]
        ):

            raise RuntimeError(
                "X coordinates do not match."
            )

        if not np.array_equal(
            y, source["y"]
        ):

            raise RuntimeError(
                "Y coordinates do not match."
            )

    with np.load(

        DATA / "christmas_frequency.npz",

        allow_pickle=False,

    ) as source:

        if not np.array_equal(
            x, source["x"]
        ):

            raise RuntimeError(
                "Frequency X coordinates differ."
            )

        if not np.array_equal(
            y, source["y"]
        ):

            raise RuntimeError(
                "Frequency Y coordinates differ."
            )

        frequency_old = source[
            "frequency_1961_1990"
        ].copy()

        frequency_recent = source[
            "frequency_1991_2020"
        ].copy()

        change = source[
            "change_percentage_points"
        ].copy()

        old_valid = source[
            "valid_years_1961_1990"
        ].copy()

        recent_valid = source[
            "valid_years_1991_2020"
        ].copy()

        old_snowy = source[
            "snowy_years_1961_1990"
        ].copy()

        recent_snowy = source[
            "snowy_years_1991_2020"
        ].copy()

    national = read_json(

        DATA / "national_area.json"

    )

    periods = read_json(

        DATA / "reference_periods.json"

    )

    if list(years) != YEARS:

        raise RuntimeError(
            "Historical years are incomplete."
        )

    expected_shape = (
        len(y), len(x)
    )

    if classes.shape != (
        len(YEARS), *expected_shape
    ):

        raise RuntimeError(
            "Unexpected class dimensions."
        )

    if weights.shape != expected_shape:

        raise RuntimeError(
            "Unexpected weight dimensions."
        )

    if not np.isin(

        classes,

        [0, 1, 2, 3, MISSING],

    ).all():

        raise RuntimeError(
            "Unexpected snow classes."
        )

    if not np.all(
        np.diff(x) == 1000
    ):

        raise RuntimeError(
            "Invalid X grid spacing."
        )

    if not np.all(
        np.diff(y) == 1000
    ):

        raise RuntimeError(
            "Invalid Y grid spacing."
        )

    print("\n=== INPUT DATA ===")

    print("Years:", len(years))

    print("Raster shape:", classes.shape)

    print(
        "Austrian cells:",
        int((weights > 0).sum()),
    )

    return {

        "x": x,

        "y": y,

        "weights": weights,

        "years": years,

        "classes": classes,

        "frequency_old": frequency_old,

        "frequency_recent": frequency_recent,

        "change": change,

        "old_valid": old_valid,

        "recent_valid": recent_valid,

        "old_snowy": old_snowy,

        "recent_snowy": recent_snowy,

        "national": national,

        "periods": periods,

    }


# =============================================
# 5. STAATSGRENZE LADEN
# =============================================

def load_boundary():

    frame = gpd.read_file(

        DATA / "austria_boundary.gpkg",

        layer="austria",

    )

    frame = frame.to_crs(
        GRID_CRS
    )

    boundary = shapely.union_all(
        frame.geometry.values
    )

    if not boundary.is_valid:

        boundary = shapely.make_valid(
            boundary
        )

    if boundary.is_empty:

        raise RuntimeError(
            "Austria boundary is empty."
        )

    if boundary.geom_type not in [

        "Polygon",

        "MultiPolygon",

    ]:

        raise RuntimeError(
            "Invalid boundary geometry."
        )

    print("\n=== BOUNDARY ===")

    print(
        "Geometry type:",
        boundary.geom_type,
    )

    print(
        "Bounds:",
        boundary.bounds,
    )

    return boundary


def polygons(geometry):

    if geometry.geom_type == "Polygon":

        yield geometry

    elif geometry.geom_type in [

        "MultiPolygon",

        "GeometryCollection",

    ]:

        for part in geometry.geoms:

            yield from polygons(part)


# =============================================
# 6. EINHEITLICHER KARTENAUSSCHNITT
# =============================================

def calculate_extent(boundary):

    west, south, east, north = (
        boundary.bounds
    )

    return (

        west - PADDING_M,

        south - PADDING_M,

        east + PADDING_M,

        north + PADDING_M,

    )


def image_dimensions(extent, width):

    west, south, east, north = extent

    aspect_ratio = (

        (east - west)

        / (north - south)

    )

    height = round(

        width / aspect_ratio

    )

    return width, height


# =============================================
# 7. GEOGRAFISCHE KOORDINATEN IN PIXEL
# =============================================

def pixel_coordinates(

    coordinates,

    extent,

    width,

    height,

):

    west, south, east, north = extent

    result = []

    for x, y in coordinates:

        px = (

            (x - west)

            / (east - west)

            * width

        )

        py = (

            (north - y)

            / (north - south)

            * height

        )

        result.append(
            (px, py)
        )

    return result


# =============================================
# 8. TRANSPARENTE STAATSMASKE ERZEUGEN
# =============================================

def create_boundary_mask(

    boundary,

    extent,

    width,

    height,

):

    mask = Image.new(

        "L",

        (width, height),

        0,

    )

    draw = ImageDraw.Draw(mask)

    for polygon in polygons(boundary):

        exterior = pixel_coordinates(

            polygon.exterior.coords,

            extent,

            width,

            height,

        )

        draw.polygon(

            exterior,

            fill=255,

        )

        for interior in polygon.interiors:

            hole = pixel_coordinates(

                interior.coords,

                extent,

                width,

                height,

            )

            draw.polygon(

                hole,

                fill=0,

            )

    return mask


# =============================================
# 9. STAATSGRENZE ZEICHNEN
# =============================================

def create_boundary_outline(

    boundary,

    extent,

    width,

    height,

):

    outline = Image.new(

        "RGBA",

        (width, height),

        (0, 0, 0, 0),

    )

    draw = ImageDraw.Draw(
        outline
    )

    stroke_width = max(

        1,

        round(
            BORDER_WIDTH * ANTIALIAS
        ),

    )

    for polygon in polygons(boundary):

        exterior = pixel_coordinates(

            polygon.exterior.coords,

            extent,

            width,

            height,

        )

        draw.line(

            exterior,

            fill=rgba(BORDER_COLOR),

            width=stroke_width,

            joint="curve",

        )

        for interior in polygon.interiors:

            hole = pixel_coordinates(

                interior.coords,

                extent,

                width,

                height,

            )

            draw.line(

                hole,

                fill=rgba(BORDER_COLOR),

                width=stroke_width,

                joint="curve",

            )

    return outline


# =============================================
# 10. RASTERPIXEL VORBEREITEN
# =============================================

def create_render_context(

    boundary,

    extent,

    x,

    y,

    width,

):

    output_width, output_height = (

        image_dimensions(
            extent,
            width,
        )

    )

    render_width = (
        output_width * ANTIALIAS
    )

    render_height = (
        output_height * ANTIALIAS
    )

    west, south, east, north = extent

    pixel_x = (

        west

        + (
            np.arange(render_width)
            + 0.5
        )

        / render_width

        * (east - west)

    )

    pixel_y = (

        north

        - (
            np.arange(render_height)
            + 0.5
        )

        / render_height

        * (north - south)

    )

    grid_west = float(x[0]) - 500

    grid_south = float(y[0]) - 500

    columns = np.floor(

        (pixel_x - grid_west)
        / 1000

    ).astype(np.int32)

    rows = np.floor(

        (pixel_y - grid_south)
        / 1000

    ).astype(np.int32)

    valid_columns = (

        (columns >= 0)

        & (columns < len(x))

    )

    valid_rows = (

        (rows >= 0)

        & (rows < len(y))

    )

    valid_pixels = (

        valid_rows[:, None]

        & valid_columns[None, :]

    )

    columns = np.clip(

        columns,

        0,

        len(x) - 1,

    )

    rows = np.clip(

        rows,

        0,

        len(y) - 1,

    )

    mask = create_boundary_mask(

        boundary,

        extent,

        render_width,

        render_height,

    )

    outline = create_boundary_outline(

        boundary,

        extent,

        render_width,

        render_height,

    )

    return {

        "width": output_width,

        "height": output_height,

        "render_width": render_width,

        "render_height": render_height,

        "rows": rows,

        "columns": columns,

        "valid_pixels": valid_pixels,

        "mask": mask,

        "outline": outline,

    }


# =============================================
# 11. JAHRESKLASSEN EINFÄRBEN
# =============================================

def annual_rgba(classes):

    lookup = np.zeros(

        (256, 4),

        dtype=np.uint8,

    )

    for category, color in (

        ANNUAL_COLORS.items()

    ):

        lookup[category] = rgba(color)

    return lookup[classes]


# =============================================
# 12. SCHNEEHÄUFIGKEIT EINFÄRBEN
# =============================================

def frequency_rgba(values):

    cmap = LinearSegmentedColormap.from_list(

        "christmas_frequency",

        FREQUENCY_COLORS,

    )

    valid = np.isfinite(values)

    normalized = np.zeros(

        values.shape,

        dtype=float,

    )

    normalized[valid] = np.clip(

        values[valid] / 100,

        0,

        1,

    )

    colors = cmap(

        normalized,

        bytes=True,

    )

    colors[~valid] = rgba(
        MISSING_COLOR
    )

    return colors


# =============================================
# 13. RÜCKGANG EINFÄRBEN
# =============================================

def change_rgba(

    values,

    old_snowy,

    recent_snowy,

):

    valid = np.isfinite(values)

    # Exakte Differenz der Zahl weißer
    # Weihnachtsfeste verwenden.
    # Dadurch wird unverändert eindeutig
    # von Zu- oder Abnahme getrennt.

    difference = (

        recent_snowy.astype(np.int16)

        - old_snowy.astype(np.int16)

    )

    colors = np.zeros(

        (*values.shape, 4),

        dtype=np.uint8,

    )

    colors[:] = rgba(
        MISSING_COLOR
    )

    unchanged = (

        valid

        & (difference == 0)

    )

    colors[unchanged] = rgba(
        CHANGE_NEUTRAL
    )

    negative = (

        valid

        & (difference < 0)

    )

    positive = (

        valid

        & (difference > 0)

    )

    magnitude = (

        np.abs(difference)

        / 30

        * 100

    )

    # Fünf Klassen je Richtung:
    # 0 bis 10, 10 bis 20,
    # 20 bis 30, 30 bis 40,
    # 40 und mehr Prozentpunkte.

    category = np.clip(

        np.floor(

            magnitude / 10

        ).astype(np.int16),

        0,

        4,

    )

    negative_colors = list(

        reversed(CHANGE_NEGATIVE)

    )

    for index in range(5):

        colors[

            negative

            & (category == index)

        ] = rgba(

            negative_colors[index]

        )

        colors[

            positive

            & (category == index)

        ] = rgba(

            CHANGE_POSITIVE[index]

        )

    return colors


# =============================================
# 14. KARTE RENDERN
# =============================================

def render_map(

    grid_rgba,

    context,

):

    # Nearest-neighbor-Zuordnung:
    # Keine räumliche Interpolation
    # der ursprünglichen Rasterwerte.

    pixels = grid_rgba[

        context["rows"][:, None],

        context["columns"][None, :],

    ].copy()

    pixels[

        ~context["valid_pixels"]

    ] = rgba(MISSING_COLOR)

    image = Image.fromarray(

        pixels,

        mode="RGBA",

    )

    # Raster exakt an der
    # österreichischen Staatsgrenze
    # abschneiden.

    image.putalpha(

        context["mask"]

    )

    # Dünne Staatsgrenze ergänzen.

    image = Image.alpha_composite(

        image,

        context["outline"],

    )

    # Nur die Darstellung der Ränder
    # wird beim Verkleinern geglättet.
    # Die zugrunde liegenden Daten
    # bleiben unverändert.

    image = image.resize(

        (

            context["width"],

            context["height"],

        ),

        resample=Image.Resampling.BOX,

    )

    return image


# =============================================
# 15. WEBP SPEICHERN
# =============================================

def save_webp(image, path):

    image.save(

        path,

        format="WEBP",

        lossless=True,

        quality=100,

        method=6,

    )

    if not path.exists():

        raise RuntimeError(

            f"Missing output: {path.name}"

        )

    if path.stat().st_size <= 0:

        raise RuntimeError(

            f"Empty output: {path.name}"

        )


# =============================================
# 16. JÄHRLICHE KARTEN ERZEUGEN
# =============================================

def render_annual_maps(

    data,

    large_context,

    small_context,

):

    results = {

        item["year"]: item

        for item in data["national"]["results"]

    }

    manifest = []

    print("\n=== ANNUAL MAPS ===")

    for index, year in enumerate(YEARS):

        classes = data["classes"][index]

        colors = annual_rgba(
            classes
        )

        large_image = render_map(

            colors,

            large_context,

        )

        small_image = render_map(

            colors,

            small_context,

        )

        large_path = (

            ANNUAL / f"{year}.webp"

        )

        small_path = (

            THUMBNAILS / f"{year}.webp"

        )

        save_webp(

            large_image,

            large_path,

        )

        save_webp(

            small_image,

            small_path,

        )

        statistics = results[year]

        manifest.append({

            "year": year,

            "image": (
                f"annual/{year}.webp"
            ),

            "thumbnail": (
                f"thumbnails/{year}.webp"
            ),

            "snowy_percentage": (

                statistics[
                    "snowy_percentage"
                ]

            ),

            "coverage_percentage": (

                statistics[
                    "coverage_percentage"
                ]

            ),

            "days_0_percentage": (

                statistics[
                    "days_0_percentage"
                ]

            ),

            "days_1_percentage": (

                statistics[
                    "days_1_percentage"
                ]

            ),

            "days_2_percentage": (

                statistics[
                    "days_2_percentage"
                ]

            ),

            "days_3_percentage": (

                statistics[
                    "days_3_percentage"
                ]

            ),

        })

        print(

            year,

            f"large={large_path.stat().st_size:,}",

            f"small={small_path.stat().st_size:,}",

            "bytes",

        )

    return manifest


# =============================================
# 17. KLIMAKARTEN ERZEUGEN
# =============================================

def render_climate_maps(

    data,

    context,

):

    print("\n=== CLIMATE MAPS ===")

    maps = {

        "frequency_1961_1990.webp": (

            frequency_rgba(

                data["frequency_old"]

            )

        ),

        "frequency_1991_2020.webp": (

            frequency_rgba(

                data["frequency_recent"]

            )

        ),

        "change_1991_2020.webp": (

            change_rgba(

                data["change"],

                data["old_snowy"],

                data["recent_snowy"],

            )

        ),

    }

    for filename, colors in maps.items():

        image = render_map(

            colors,

            context,

        )

        path = CLIMATE / filename

        save_webp(

            image,

            path,

        )

        print(

            filename,

            f"{path.stat().st_size:,} bytes",

        )


# =============================================
# 18. RÄUMLICHE VERTEILUNG DES RÜCKGANGS
# =============================================

def summarize_change(data):

    change = data["change"]

    weights = data["weights"]

    valid = (

        np.isfinite(change)

        & (weights > 0)

    )

    values = change[valid]

    areas = weights[valid]

    total = float(
        areas.sum()
    )

    if total <= 0:

        raise RuntimeError(
            "No valid climate change data."
        )

    # Änderungen auf Basis der ganzzahligen
    # Zahl weißer Weihnachtsfeste berechnen.

    difference = (

        data["recent_snowy"].astype(np.int16)

        - data["old_snowy"].astype(np.int16)

    )

    difference = (

        difference[valid]

        / 30

        * 100

    )

    distribution = []

    for direction in [-1, 1]:

        signed = difference * direction

        for index in range(5):

            lower = index * 10

            upper = (index + 1) * 10

            selected = (

                (signed > 0)

                & (signed >= lower)

            )

            if index < 4:

                selected &= (
                    signed < upper
                )

            area = float(

                areas[selected].sum()

            )

            distribution.append({

                "direction": (

                    "decrease"

                    if direction == -1

                    else "increase"

                ),

                "minimum_pp": lower,

                "maximum_pp": (

                    upper

                    if index < 4

                    else None

                ),

                "area_km2": area,

                "area_percentage": (

                    area / total * 100

                ),

            })

    unchanged_area = float(

        areas[difference == 0].sum()

    )

    statistics = {

        "minimum_change_pp": float(

            values.min()

        ),

        "maximum_change_pp": float(

            values.max()

        ),

        "area_weighted_mean_change_pp": float(

            np.average(

                values,

                weights=areas,

            )

        ),

        "unchanged_area_percentage": (

            unchanged_area

            / total

            * 100

        ),

        "distribution": distribution,

    }

    print("\n=== CHANGE DISTRIBUTION ===")

    print(

        json.dumps(

            statistics,

            ensure_ascii=False,

            indent=2,

        )

    )

    return statistics


# =============================================
# 19. KARTENVERZEICHNIS FÜR SHORTHAND
# =============================================

def save_manifest(

    data,

    extent,

    annual_maps,

    large_context,

    small_context,

    change_statistics,

):

    manifest = {

        "source": (

            "GeoSphere Austria, "

            "SNOWGRID Klima v2.1"

        ),

        "boundary_source": (

            "BEV Verwaltungsgrenzen "

            "1:50.000"

        ),

        "boundary_date": "2025-10-01",

        "license": "CC BY 4.0",

        "grid_crs": GRID_CRS,

        "resolution_km": 1,

        "threshold_cm": 1,

        "christmas_days": [24, 25, 26],

        "first_year": 1961,

        "last_year": 2025,

        "year_count": len(YEARS),

        "extent": {

            "west": extent[0],

            "south": extent[1],

            "east": extent[2],

            "north": extent[3],

        },

        "image_dimensions": {

            "large": {

                "width": large_context["width"],

                "height": large_context["height"],

            },

            "thumbnail": {

                "width": small_context["width"],

                "height": small_context["height"],

            },

        },

        "colors": {

            "annual": {

                str(key): color

                for key, color

                in ANNUAL_COLORS.items()

            },

            "frequency": FREQUENCY_COLORS,

            "change_negative": CHANGE_NEGATIVE,

            "change_neutral": CHANGE_NEUTRAL,

            "change_positive": CHANGE_POSITIVE,

            "missing": MISSING_COLOR,

            "border": BORDER_COLOR,

        },

        "annual_maps": annual_maps,

        "climate_maps": {

            "frequency_1961_1990": (

                "climate/"

                "frequency_1961_1990.webp"

            ),

            "frequency_1991_2020": (

                "climate/"

                "frequency_1991_2020.webp"

            ),

            "change": (

                "climate/"

                "change_1991_2020.webp"

            ),

        },

        "frequency_scale": {

            "minimum": 0,

            "maximum": 100,

            "unit": "percent",

        },

        "change_scale": {

            "class_boundaries_pp": [

                0, 10, 20, 30, 40

            ],

            "outer_classes_open_ended": True,

            "unit": "percentage_points",

            "zero_separate": True,

            "negative_means": "less frequent",

            "positive_means": "more frequent",

        },

        "change_statistics": (

            change_statistics

        ),

        "spatial_change": (

            data["periods"]["spatial_change"]

        ),

    }

    path = MAPS / "manifest.json"

    write_json(

        path,

        manifest,

    )

    print("\n=== MANIFEST ===")

    print(

        path.relative_to(ROOT),

        f"{path.stat().st_size:,} bytes",

    )


# =============================================
# 20. AUSGABEDATEIEN VALIDIEREN
# =============================================

def validate_outputs(

    large_context,

    small_context,

):

    expected_large = [

        ANNUAL / f"{year}.webp"

        for year in YEARS

    ]

    expected_small = [

        THUMBNAILS / f"{year}.webp"

        for year in YEARS

    ]

    expected_climate = [

        CLIMATE / "frequency_1961_1990.webp",

        CLIMATE / "frequency_1991_2020.webp",

        CLIMATE / "change_1991_2020.webp",

    ]

    all_images = (

        expected_large

        + expected_small

        + expected_climate

    )

    for path in all_images:

        if not path.exists():

            raise RuntimeError(

                f"Missing map: {path}"

            )

        with Image.open(path) as image:

            image.load()

            context = (

                small_context

                if path.parent == THUMBNAILS

                else large_context

            )

            expected_size = (

                context["width"],

                context["height"],

            )

            if image.size != expected_size:

                raise RuntimeError(

                    f"Wrong image size: {path}"

                )

            if image.mode != "RGBA":

                raise RuntimeError(

                    f"Missing transparency: {path}"

                )

            alpha = np.asarray(

                image.getchannel("A")

            )

            if not np.any(alpha == 0):

                raise RuntimeError(

                    f"No transparent pixels: {path}"

                )

            if not np.any(alpha == 255):

                raise RuntimeError(

                    f"No opaque map pixels: {path}"

                )

    total_bytes = sum(

        path.stat().st_size

        for path in all_images

    )

    thumbnail_bytes = sum(

        path.stat().st_size

        for path in expected_small

    )

    print("\n=== MAP VALIDATION ===")

    print(

        "Annual large maps:",

        len(expected_large),

    )

    print(

        "Annual thumbnails:",

        len(expected_small),

    )

    print(

        "Climate maps:",

        len(expected_climate),

    )

    print(

        "Total images:",

        len(all_images),

    )

    print(

        "Large map dimensions:",

        large_context["width"],

        "x",

        large_context["height"],

    )

    print(

        "Thumbnail dimensions:",

        small_context["width"],

        "x",

        small_context["height"],

    )

    print(

        "All thumbnails combined:",

        round(

            thumbnail_bytes / 1024,

            2,

        ),

        "KiB",

    )

    print(

        "All map images combined:",

        round(

            total_bytes / 1024 / 1024,

            3,

        ),

        "MiB",

    )

    print(

        "All images and transparency verified."

    )


# =============================================
# 21. HAUPTPROGRAMM
# =============================================

def main():

    create_directories()

    data = load_data()

    boundary = load_boundary()

    extent = calculate_extent(

        boundary

    )

    print("\n=== RENDERING ===")

    print("Extent:", extent)

    large_context = create_render_context(

        boundary,

        extent,

        data["x"],

        data["y"],

        LARGE_WIDTH,

    )

    small_context = create_render_context(

        boundary,

        extent,

        data["x"],

        data["y"],

        SMALL_WIDTH,

    )

    annual_maps = render_annual_maps(

        data,

        large_context,

        small_context,

    )

    render_climate_maps(

        data,

        large_context,

    )

    change_statistics = summarize_change(

        data

    )

    save_manifest(

        data,

        extent,

        annual_maps,

        large_context,

        small_context,

        change_statistics,

    )

    validate_outputs(

        large_context,

        small_context,

    )

    print(

        "\nCHRISTMAS MAPS SUCCESSFUL"

    )


if __name__ == "__main__":

    main()
