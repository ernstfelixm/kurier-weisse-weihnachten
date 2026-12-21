import json
from pathlib import Path

import numpy as np
import requests
import xarray as xr


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "grid_test"

API = (
    "https://dataset.api.hub.geosphere.at/v1/"
    "grid/historical/snowgrid_cl-v2-1d-1km"
)


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    # =========================================
    # 1. METADATEN ABRUFEN
    # =========================================

    response = requests.get(
        API + "/metadata",
        timeout=120,
    )

    response.raise_for_status()

    metadata = response.json()

    print("\n=== API METADATA ===")

    print(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        )
    )

    (OUTPUT / "metadata.json").write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # =========================================
    # 2. ÖSTERREICHWEITES RASTER ABRUFEN
    #    Weihnachten 2025
    # =========================================

    params = {
        "parameters": "snow_depth",
        "start": "2025-12-24",
        "end": "2025-12-27",
        "bbox": "46.2,9.4,49.2,17.4",
        "output_format": "netcdf",
    }

    print("\n=== GRID REQUEST ===")

    response = requests.get(
        API,
        params=params,
        timeout=240,
    )

    print("URL:", response.url)
    print("Status:", response.status_code)

    print(
        "Content type:",
        response.headers.get("content-type"),
    )

    print(
        "Datapoint count:",
        response.headers.get("datapoint-count"),
    )

    if not response.ok:

        print(response.text[:10000])

        response.raise_for_status()

    path = OUTPUT / "christmas_2025.nc"

    path.write_bytes(response.content)

    print(
        "Dateigröße:",
        path.stat().st_size,
        "Bytes",
    )

    # =========================================
    # 3. NETCDF-DATEI ANALYSIEREN
    # =========================================

    with xr.open_dataset(path) as dataset:

        print("\n=== DATASET ===")
        print(dataset)

        print("\n=== GLOBAL ATTRIBUTES ===")
        print(dataset.attrs)

        print("\n=== COORDINATES ===")

        for name, coord in dataset.coords.items():

            values = np.asarray(coord.values)

            print("\nName:", name)
            print("Dimensions:", coord.dims)
            print("Shape:", coord.shape)
            print("Data type:", coord.dtype)
            print("Attributes:", coord.attrs)

            if values.size:

                print(
                    "First:",
                    values.flatten()[0],
                )

                print(
                    "Last:",
                    values.flatten()[-1],
                )

                if (
                    values.ndim == 1
                    and values.size > 1
                    and np.issubdtype(
                        values.dtype,
                        np.number,
                    )
                ):

                    print(
                        "Spacing:",
                        np.unique(
                            np.diff(values)
                        )[:10],
                    )

        print("\n=== DATA VARIABLES ===")

        for name, variable in dataset.data_vars.items():

            print("\nName:", name)
            print("Dimensions:", variable.dims)
            print("Shape:", variable.shape)
            print("Attributes:", variable.attrs)

        if "snow_depth" not in dataset:

            raise RuntimeError(
                "Variable snow_depth fehlt."
            )

        snow = dataset["snow_depth"]

        print("\n=== SNOW DEPTH ===")
        print("Units:", snow.attrs.get("units"))
        print("Dimensions:", snow.dims)
        print("Shape:", snow.shape)

        if "time" not in snow.dims:

            raise RuntimeError(
                "Zeitdimension fehlt."
            )

        # =====================================
        # 4. WEIHNACHTSTAGE ÜBERPRÜFEN
        # =====================================

        time_values = [
            str(value)[:10]
            for value in snow.time.values
        ]

        required_dates = [
            "2025-12-24",
            "2025-12-25",
            "2025-12-26",
        ]

        print("\n=== AVAILABLE DATES ===")

        print(time_values)

        for date in required_dates:

            if date not in time_values:

                raise RuntimeError(
                    f"Weihnachtstag fehlt: {date}"
                )

        # =====================================
        # 5. RASTERWERTE ÜBERPRÜFEN
        # =====================================

        for index in range(
            snow.sizes["time"]
        ):

            layer = snow.isel(
                time=index
            )

            values = np.asarray(
                layer.values,
                dtype=float,
            )

            valid = (
                np.isfinite(values)
                & (values >= 0)
            )

            print("\nDate:", layer.time.values)

            print(
                "Total cells:",
                values.size,
            )

            print(
                "Valid cells:",
                int(valid.sum()),
            )

            print(
                "Invalid cells:",
                int((~valid).sum()),
            )

            if valid.any():

                print(
                    "Minimum:",
                    float(values[valid].min()),
                )

                print(
                    "Maximum:",
                    float(values[valid].max()),
                )

                print(
                    "Mean:",
                    float(values[valid].mean()),
                )

        # =====================================
        # 6. GÜLTIGE RASTERZELLEN VERGLEICHEN
        # =====================================

        masks = []

        for date in required_dates:

            index = time_values.index(date)

            values = np.asarray(
                snow.isel(time=index).values,
                dtype=float,
            )

            masks.append(
                np.isfinite(values)
                & (values >= 0)
            )

        common_mask = np.logical_and.reduce(
            masks
        )

        union_mask = np.logical_or.reduce(
            masks
        )

        print("\n=== GRID COVERAGE ===")

        print(
            "Cells valid on all 3 Christmas days:",
            int(common_mask.sum()),
        )

        print(
            "Cells valid on at least 1 Christmas day:",
            int(union_mask.sum()),
        )

        print(
            "Identical coverage on all days:",
            bool(
                all(
                    np.array_equal(
                        masks[0],
                        mask,
                    )
                    for mask in masks[1:]
                )
            ),
        )

        if not common_mask.any():

            raise RuntimeError(
                "Keine gemeinsamen gültigen Rasterzellen."
            )

    print("\nGRID TEST SUCCESSFUL")


if __name__ == "__main__":
    main()
