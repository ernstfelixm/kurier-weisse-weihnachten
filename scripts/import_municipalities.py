import json
from pathlib import Path
from urllib.request import urlopen

SOURCE = (
    "https://raw.githubusercontent.com/"
    "ernstfelixm/kurier-klimamonitor/main/"
    "docs/data/snow/municipalities.json"
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "data" / "municipalities.json"


def main():
    print("Lade Gemeindedaten aus dem KURIER-Klimamonitor ...")

    with urlopen(SOURCE, timeout=60) as response:
        data = json.load(response)

    columns = data["columns"]
    municipalities = data["municipalities"]

    required = {
        "id", "name", "state", "state_slug",
        "grid_id", "grid_lat", "grid_lon"
    }

    if not required.issubset(columns):
        raise ValueError("Unerwartete Datenstruktur.")

    if len(municipalities) < 2000:
        raise ValueError("Gemeindeliste unvollständig.")

    ids = set()
    grids = set()
    states = set()

    for row in municipalities:
        record = dict(zip(columns, row))

        if record["id"] in ids:
            raise ValueError("Doppelte Gemeindekennzahl.")

        ids.add(record["id"])
        grids.add(record["grid_id"])
        states.add(record["state"])

    if len(states) != 9:
        raise ValueError("Nicht alle Bundesländer vorhanden.")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    data["import_source"] = SOURCE

    OUTPUT.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Gemeindeeinträge: {len(ids)}")
    print(f"Rasterpunkte: {len(grids)}")
    print(f"Bundesländer: {len(states)}")
    print(f"Gespeichert: {OUTPUT}")


if __name__ == "__main__":
    main()
