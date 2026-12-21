import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

YEARS = list(range(1961, 2026))

PERIODS = {
    "period_1961_1990": (1961, 1990),
    "period_1991_2020": (1991, 2020),
}


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def write_json(path, data):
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


def period_statistics(values, start, end):

    selected = [
        values[year - 1961]
        for year in range(start, end + 1)
    ]

    valid = [
        value
        for value in selected
        if value is not None
    ]

    snowy = sum(
        value > 0
        for value in valid
    )

    all_three = sum(
        value == 3
        for value in valid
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


def exact_percentage(period):

    if not period["valid_years"]:
        return None

    return (
        100
        * period["snowy_years"]
        / period["valid_years"]
    )


def calculate_change(old, recent):

    a = exact_percentage(old)
    b = exact_percentage(recent)

    if a is None or b is None:
        return None

    return round(b - a, 1)


def validate_dataset(data):

    if data["years"] != YEARS:
        raise RuntimeError(
            "Unerwarteter Jahreszeitraum."
        )

    if data["threshold_cm"] != 1:
        raise RuntimeError(
            "Unerwarteter Schwellenwert."
        )

    if len(data["municipalities"]) != data["count"]:
        raise RuntimeError(
            "Gemeindeanzahl stimmt nicht."
        )

    ids = set()

    for place in data["municipalities"]:

        municipality_id = str(place["id"])

        if municipality_id in ids:
            raise RuntimeError(
                f"Doppelte Gemeinde-ID: {municipality_id}"
            )

        ids.add(municipality_id)

        values = place["days_with_snow"]

        if len(values) != len(YEARS):
            raise RuntimeError(
                f"Ungültige Zeitreihe: {place['name']}"
            )

        if any(
            value is not None
            and (
                type(value) is not int
                or value not in (0, 1, 2, 3)
            )
            for value in values
        ):
            raise RuntimeError(
                f"Ungültige Schneewerte: {place['name']}"
            )


def national_period_statistics(results, start, end):

    selected = [
        row for row in results
        if start <= row["year"] <= end
    ]

    if len(selected) != end - start + 1:
        raise RuntimeError(
            "Unvollständige österreichweite Jahresreihe."
        )

    percentages = [
        100
        * row["snowy_municipalities"]
        / row["valid_municipalities"]
        for row in selected
        if row["valid_municipalities"] > 0
    ]

    exact = (
        sum(percentages) / len(percentages)
        if percentages else None
    )

    return {
        "start_year": start,
        "end_year": end,
        "valid_years": len(percentages),
        "percentage": (
            round(exact, 1)
            if exact is not None else None
        ),
        "exact_percentage": exact,
    }


def prepare_dataset(folder):

    municipality_path = (
        folder / "municipalities.json"
    )

    national_path = (
        folder / "national.json"
    )

    municipalities = read_json(
        municipality_path
    )

    national = read_json(
        national_path
    )

    validate_dataset(municipalities)

    if national["years"] != YEARS:
        raise RuntimeError(
            "Ungültige nationale Jahresreihe."
        )

    if national["count"] != municipalities["count"]:
        raise RuntimeError(
            "Abweichende Gemeindeanzahl."
        )

    records = municipalities["municipalities"]

    results = national["results"]

    if [row["year"] for row in results] != YEARS:
        raise RuntimeError(
            "Nationale Jahreswerte unvollständig."
        )

    # Nationale Jahresstatistik gegen die
    # Einzelgemeinden überprüfen.

    for index, row in enumerate(results):

        values = [
            place["days_with_snow"][index]
            for place in records
        ]

        valid = [
            value
            for value in values
            if value is not None
        ]

        counts = [
            valid.count(day)
            for day in range(4)
        ]

        expected = {
            "valid_municipalities": len(valid),
            "missing_municipalities": (
                len(values) - len(valid)
            ),
            "days_0": counts[0],
            "days_1": counts[1],
            "days_2": counts[2],
            "days_3": counts[3],
            "snowy_municipalities": sum(counts[1:]),
        }

        for key, value in expected.items():

            if row[key] != value:

                raise RuntimeError(
                    f"Nationale Statistik stimmt nicht: "
                    f"{row['year']}, {key}"
                )

    # Gemeindebezogene Periodenkennzahlen
    # neu berechnen.

    for place in records:

        values = place["days_with_snow"]

        for key, (start, end) in PERIODS.items():

            place[key] = period_statistics(
                values,
                start,
                end,
            )

        place.pop(
            "period_1996_2025",
            None,
        )

        place["change_percentage_points"] = (
            calculate_change(
                place["period_1961_1990"],
                place["period_1991_2020"],
            )
        )

    updated_at = datetime.now(
        timezone.utc
    ).isoformat()

    reference_periods = [
        [1961, 1990],
        [1991, 2020],
    ]

    for data in (municipalities, national):

        data["reference_periods"] = (
            reference_periods
        )

        data["reference_periods_updated_at"] = (
            updated_at
        )

    # Österreichweite Periodenkennzahlen.

    old = national_period_statistics(
        results, 1961, 1990
    )

    recent = national_period_statistics(
        results, 1991, 2020
    )

    a = old.pop("exact_percentage")
    b = recent.pop("exact_percentage")

    national["period_1961_1990"] = old

    national["period_1991_2020"] = recent

    national.pop(
        "period_1996_2025",
        None,
    )

    national["change_percentage_points"] = (
        round(b - a, 1)
        if a is not None and b is not None
        else None
    )

    print(f"\nDatensatz: {folder.name}")
    print(f"Gemeinden: {municipalities['count']}")
    print(f"1961–1990: {old['percentage']} %")
    print(f"1991–2020: {recent['percentage']} %")

    print(
        "Veränderung:",
        national["change_percentage_points"],
        "Prozentpunkte",
    )

    print(
        "Nationale Jahreswerte erfolgreich "
        "gegen Einzelgemeinden geprüft."
    )

    return [
        (municipality_path, municipalities),
        (national_path, national),
    ]


def prepare_build_script():

    path = ROOT / "scripts" / "build_christmas.py"

    source = path.read_text(
        encoding="utf-8"
    )

    replacements = [
        (
            "yearly, 1996, 2025",
            "yearly, 1991, 2020",
        ),
        (
            '"period_1996_2025": recent',
            '"period_1991_2020": recent',
        ),
        (
            'recent["percentage"]\n'
            '                - old["percentage"], 1',
            '100 * recent["snowy_years"]'
            ' / recent["valid_years"]\n'
            '                - 100 * old["snowy_years"]'
            ' / old["valid_years"], 1',
        ),
    ]

    for before, after in replacements:

        if before in source:

            if source.count(before) != 1:
                raise RuntimeError(
                    "Build-Skript nicht eindeutig."
                )

            source = source.replace(
                before,
                after,
                1,
            )

        elif after not in source:

            raise RuntimeError(
                "Build-Skript entspricht nicht "
                "der erwarteten Version: "
                + before
            )

    if '"reference_periods":' not in source:

        before = '"years": YEARS,'

        if source.count(before) != 1:

            raise RuntimeError(
                "Metadaten im Build-Skript "
                "nicht eindeutig."
            )

        source = source.replace(
            before,
            before
            + '\n        "reference_periods": '
            + '[[1961, 1990], [1991, 2020]],',
            1,
        )

    compile(
        source,
        str(path),
        "exec",
    )

    return path, source


def main():

    pending = []

    for folder in [
        DATA / "christmas",
        DATA / "christmas_test",
    ]:

        if folder.exists():

            pending.extend(
                prepare_dataset(folder)
            )

    if not pending:
        raise RuntimeError(
            "Keine Weihnachtsdaten gefunden."
        )

    build_path, build_source = (
        prepare_build_script()
    )

    # Erst schreiben, nachdem alle
    # Validierungen erfolgreich waren.

    for path, data in pending:

        write_json(
            path,
            data,
        )

    build_path.write_text(
        build_source,
        encoding="utf-8",
    )

    print(
        "\nReferenzperioden erfolgreich aktualisiert."
    )

    print(
        "Keine API-Abfragen durchgeführt."
    )


if __name__ == "__main__":
    main()
