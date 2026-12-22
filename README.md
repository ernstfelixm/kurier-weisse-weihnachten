# Weiße Weihnachten in Österreich

Ein Datenjournalismus-Projekt des KURIER über die Entwicklung weißer Weihnachten in Österreich von 1961 bis 2025.

![Datenzeitraum](https://img.shields.io/badge/Datenzeitraum-1961%E2%80%932025-38644b)
![Gemeinden](https://img.shields.io/badge/Gemeinden-2.092-38644b)
![Rasterauflösung](https://img.shields.io/badge/Rasteraufl%C3%B6sung-1%20km-38644b)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Datenlizenz](https://img.shields.io/badge/Daten-CC%20BY%204.0-lightgrey)

## Über das Projekt

Weiße Weihnachten gehören für viele Menschen zur Vorstellung eines traditionellen Weihnachtsfestes. Doch wie häufig waren Weihnachten in Österreich tatsächlich weiß? Wie hat sich die Schneehäufigkeit in den vergangenen Jahrzehnten verändert? Und welche regionalen Unterschiede gibt es?

Dieses Projekt untersucht die historische Schneebedeckung an den Weihnachtsfeiertagen in allen 2.092 österreichischen Gemeinden sowie auf der österreichischen Staatsfläche.

Die Ergebnisse bilden die Grundlage einer interaktiven datenjournalistischen Geschichte auf [kurier.at](https://kurier.at/).

Das Repository enthält die Skripte zur Datenbeschaffung, Verarbeitung, geografischen Analyse und Kartenerstellung sowie die daraus entstandenen Datensätze und Visualisierungen.

## Zentrale Ergebnisse

| Kennzahl | Ergebnis |
| --- | ---: |
| Untersuchungszeitraum | 1961–2025 |
| Untersuchte Weihnachtsfeste | 65 |
| Untersuchte Gemeinden | 2.092 |
| Eindeutige Gemeinderasterpunkte | 2.089 |
| Untersuchte Weihnachtstage | 195 |
| Räumliche Rasterauflösung | 1 km |
| Flächenbezogene Datenabdeckung | 99,66 % |

### Weiße Weihnachten werden seltener

Der Vergleich der Klimareferenzperioden 1961–1990 und 1991–2020 zeigt einen deutlichen Rückgang:

| Kennzahl | 1961–1990 | 1991–2020 | Veränderung |
| --- | ---: | ---: | ---: |
| Durchschnittlicher Anteil der Gemeindereferenzpunkte mit Schnee | 74,9 % | 58,4 % | −16,5 Prozentpunkte |
| Durchschnittlicher Anteil der auswertbaren Staatsfläche mit Schnee | 83,9 % | 72,7 % | −11,2 Prozentpunkte |

Auf **90,4 Prozent der auswertbaren österreichischen Staatsfläche** sind weiße Weihnachten zwischen den beiden Klimareferenzperioden seltener geworden.

![Veränderung der Häufigkeit weißer Weihnachten in Österreich](docs/data/snow_grid/maps/climate/change_1991_2020.webp)

*Rottöne zeigen einen Rückgang, Blautöne eine Zunahme der Häufigkeit weißer Weihnachten. Daten: GeoSphere Austria, SNOWGRID Klima v2.1; Staatsgrenze: BEV. Auswertung und Grafik: KURIER.*

### Historische Weihnachtsfeste

Weihnachten 2015 war hinsichtlich der schneebedeckten Fläche das schneeärmste Weihnachtsfest im untersuchten Zeitraum. Nur rund 7,1 Prozent der auswertbaren Staatsfläche und acht der 2.092 Gemeindereferenzpunkte verzeichneten mindestens einen Schneetag.

| Weihnachten 1969 | Weihnachten 2015 | Weihnachten 2025 |
| --- | --- | --- |
| ![1969](docs/data/snow_grid/maps/annual/1969.webp) | ![2015](docs/data/snow_grid/maps/annual/2015.webp) | ![2025](docs/data/snow_grid/maps/annual/2025.webp) |

## Methodik

### Definition weißer Weihnachten

Für diese Auswertung gilt ein Weihnachtsfest als weiß, wenn an mindestens einem der folgenden drei Tage eine Schneehöhe von mindestens einem Zentimeter vorliegt:

- 24. Dezember – Heiligabend
- 25. Dezember – Christtag
- 26. Dezember – Stefanitag

Diese Definition bezieht sich auf die Schneedecke am Boden und nicht auf den Schneefall selbst.

Für jedes Weihnachtsfest wird zusätzlich die Anzahl der Tage mit mindestens einem Zentimeter Schneedecke ermittelt.

| Kategorie | Bedeutung |
| --- | --- |
| 0 | Kein Weihnachtstag mit Schnee |
| 1 | Ein Weihnachtstag mit Schnee |
| 2 | Zwei Weihnachtstage mit Schnee |
| 3 | Alle drei Weihnachtstage mit Schnee |
| Fehlend | Keine vollständige Datengrundlage |

### Untersuchungszeitraum

Die historische Auswertung umfasst sämtliche Weihnachtsfeste von 1961 bis einschließlich 2025.

Für die Untersuchung langfristiger Veränderungen werden zwei 30-jährige Klimareferenzperioden verglichen:

- 1961–1990
- 1991–2020

Die Jahre 2021 bis 2025 sind Teil der historischen Zeitreihe, fließen jedoch nicht in den Vergleich der beiden Klimareferenzperioden ein.

Die Veränderung der Schneehäufigkeit wird in Prozentpunkten angegeben. Sie ergibt sich aus der Differenz zwischen der Häufigkeit in der jüngeren und jener in der älteren Referenzperiode.

### Gemeindeauswertung

Für jede der 2.092 österreichischen Gemeinden wird ein repräsentativer Rasterpunkt verwendet.

Die Zuordnung der Gemeinden zu den Rasterpunkten basiert auf den bereits für den [KURIER-Klimamonitor](https://github.com/ernstfelixm/kurier-klimamonitor) aufbereiteten Gemeindedaten.

Die Referenzpunkte orientieren sich an den Siedlungsschwerpunkten der Gemeinden. Aufgrund der räumlichen Rasterauflösung können mehrere Gemeinden demselben Rasterpunkt zugeordnet sein.

Insgesamt ergeben sich 2.089 eindeutige Rasterpunkte für 2.092 Gemeinden.

Die Auswertung umfasst:

- Historische Schneehöhen an den drei Weihnachtstagen.
- Anzahl der Weihnachtstage mit Schnee pro Jahr.
- Häufigkeit weißer Weihnachten seit 1961.
- Letztes Weihnachtsfest mit Schnee.
- Vergleich der beiden Klimareferenzperioden.
- Veränderung der Schneehäufigkeit in Prozentpunkten.

Bei österreichweiten Auswertungen werden alle Gemeinden gleich gewichtet.

Der Gemeindeanteil ist daher weder ein bevölkerungsgewichteter Anteil noch ein Anteil der österreichischen Staatsfläche.

Die Ergebnisse beziehen sich auf die jeweiligen Gemeindereferenzpunkte und nicht auf das gesamte Gemeindegebiet.

### Flächenbezogene Auswertung

Ergänzend zur Gemeindeauswertung wird die Schneebedeckung auf der gesamten österreichischen Staatsfläche untersucht.

Dafür werden sämtliche verfügbaren Rasterzellen mit einer räumlichen Auflösung von einem Kilometer berücksichtigt.

Die Rasterzellen werden mit der österreichischen Staatsgrenze verschnitten. Bei Zellen an der Staatsgrenze fließt ausschließlich jener Flächenanteil in die Berechnung ein, der innerhalb Österreichs liegt.

Die Flächenberechnung erfolgt in einem flächentreuen Koordinatenreferenzsystem.

| Koordinatenreferenzsystem | Verwendung |
| --- | --- |
| EPSG:3416 – Austria Lambert | Geografisches SNOWGRID-Raster |
| EPSG:3035 – ETRS89 / LAEA Europe | Flächenberechnung |
| EPSG:4326 – WGS 84 | Geografischer Datenaustausch |

Für sämtliche untersuchten Jahre wird dieselbe österreichische Staatsgrenze verwendet. Grundlage sind die generalisierten Verwaltungsgrenzen des Bundesamts für Eich- und Vermessungswesen mit Datenstand 1. Oktober 2025.

Die auswertbare Fläche beträgt rund 83.644 km². Dies entspricht rund 99,66 Prozent der auf Basis der verwendeten Staatsgrenze berechneten Fläche.

Flächen ohne gültige Schneerasterdaten werden aus dem Nenner der Flächenberechnung ausgeschlossen und nicht als schneefreie Flächen gewertet.

### Vergleich der Klimareferenzperioden

Für jede Rasterzelle beziehungsweise jeden Gemeindereferenzpunkt wird berechnet, bei wie vielen der jeweils 30 Weihnachtsfeste die Definition weißer Weihnachten erfüllt war.

Beispiel:

- 1961–1990: 24 von 30 Weihnachtsfesten mit Schnee (80 %)
- 1991–2020: 15 von 30 Weihnachtsfesten mit Schnee (50 %)
- Veränderung: −30 Prozentpunkte

Die räumliche Veränderungskarte zeigt diese Differenz für jede auswertbare Rasterzelle.

Für den rasterbezogenen Klimaperiodenvergleich werden ausschließlich Zellen mit vollständigen Daten in beiden Referenzperioden berücksichtigt.

Die österreichweiten Durchschnittswerte ergeben sich aus dem arithmetischen Mittel der jährlichen Gemeinde- beziehungsweise Flächenanteile.

## Datenquellen

### GeoSphere Austria – SNOWGRID Klima v2.1

Die meteorologische Datengrundlage des Projekts ist der Datensatz SNOWGRID Klima v2.1 von GeoSphere Austria.

| Eigenschaft | Beschreibung |
| --- | --- |
| Datenanbieter | GeoSphere Austria |
| Datensatz | SNOWGRID Klima v2.1 |
| Ressourcen-ID | `snowgrid_cl-v2-1d-1km` |
| Parameter | `snow_depth` |
| Originaleinheit | Meter |
| Zeitliche Auflösung | Täglich |
| Räumliche Auflösung | 1 km |
| Datenlizenz | CC BY 4.0 |

- [Datensatz im GeoSphere Austria Data Hub](https://data.hub.geosphere.at/de/dataset/snowgrid_cl-v2-1d-1km)
- [GeoSphere Austria Data Hub](https://data.hub.geosphere.at/)
- [API für historische Zeitreihen](https://dataset.api.hub.geosphere.at/v1/timeseries/historical/snowgrid_cl-v2-1d-1km)
- [API für historische Rasterdaten](https://dataset.api.hub.geosphere.at/v1/grid/historical/snowgrid_cl-v2-1d-1km)

SNOWGRID liefert räumlich modellierte Schneehöhen. Die Werte sind daher nicht mit direkten Messungen an einzelnen Wetterstationen gleichzusetzen.

### Bundesamt für Eich- und Vermessungswesen (BEV)

Die geografische Abgrenzung der österreichischen Staatsfläche basiert auf den Verwaltungsgrenzendaten des BEV.

- Generalisierte Verwaltungsgrenzen im Maßstab 1:50.000
- Datenstand: 1. Oktober 2025
- Datenlizenz: CC BY 4.0

[BEV Open Data](https://data.bev.gv.at/)

### KURIER-Klimamonitor

Die Zuordnung österreichischer Gemeinden zu den meteorologischen Rasterpunkten wurde aus dem bestehenden KURIER-Klimamonitor übernommen.

[Repository des KURIER-Klimamonitors](https://github.com/ernstfelixm/kurier-klimamonitor)

## Visualisierungen

Die Daten werden in einer interaktiven, mit Shorthand umgesetzten datenjournalistischen Geschichte verwendet.

Die redaktionellen Visualisierungen umfassen:

1. **Gemeindesuche**  
   Auswahl einer der 2.092 österreichischen Gemeinden.

2. **Persönliche Schneestreifen**  
   Interaktive Darstellung der 65 Weihnachtsfeste von 1961 bis 2025 für die ausgewählte Gemeinde.

3. **Persönlicher Klimaperiodenvergleich**  
   Vergleich der Häufigkeit weißer Weihnachten zwischen 1961–1990 und 1991–2020.

4. **65 Weihnachtsfeste auf einen Blick**  
   Ausklappbare historische Österreichkarten mit der räumlichen Verteilung der Schneedecke.

5. **Österreichweiter Gemeindeanteil**  
   Interaktive historische Zeitreihe der Gemeinden mit null, einem, zwei oder drei Schneetagen zu Weihnachten.

6. **Rückgangskarte**  
   Geografische Darstellung der Veränderung der Häufigkeit weißer Weihnachten zwischen den beiden Klimareferenzperioden.

Die Datengrundlagen und Kartenbilder werden über GitHub Pages bereitgestellt. Die HTML-, CSS- und JavaScript-Codes der redaktionellen Visualisierungen sind direkt in Shorthand hinterlegt und nicht Bestandteil dieses Repositorys.

## Repository-Struktur

```text
kurier-weisse-weihnachten/
│
├── .github/
│   └── workflows/
│       ├── import_municipalities.yml
│       ├── build_christmas.yml
│       ├── update_reference_periods.yml
│       ├── test_snow_grid.yml
│       ├── prepare_austria_boundary.yml
│       ├── prepare_grid_weights.yml
│       ├── build_christmas_grid.yml
│       └── render_christmas_maps.yml
│
├── scripts/
│   ├── import_municipalities.py
│   ├── build_christmas.py
│   ├── update_reference_periods.py
│   ├── test_snow_grid.py
│   ├── prepare_austria_boundary.py
│   ├── prepare_grid_weights.py
│   ├── build_christmas_grid.py
│   └── render_christmas_maps.py
│
├── docs/
│   └── data/
│       ├── municipalities.json
│       │
│       ├── christmas/
│       │   ├── municipalities.json
│       │   └── national.json
│       │
│       ├── christmas_test/
│       │   ├── municipalities.json
│       │   └── national.json
│       │
│       └── snow_grid/
│           ├── austria_boundary.geojson
│           ├── austria_boundary.gpkg
│           ├── boundary_metadata.json
│           ├── grid_weights.npz
│           ├── grid_weights_metadata.json
│           ├── christmas_classes.npz
│           ├── christmas_snow_depth.npz
│           ├── christmas_frequency.npz
│           ├── national_area.json
│           ├── reference_periods.json
│           ├── metadata.json
│           │
│           └── maps/
│               ├── manifest.json
│               ├── annual/
│               ├── thumbnails/
│               └── climate/
│                   ├── frequency_1961_1990.webp
│                   ├── frequency_1991_2020.webp
│                   └── change_1991_2020.webp
│
└── README.md
```

## Datenverarbeitung

Die Datenaufbereitung erfolgt mit Python. Die einzelnen Verarbeitungsschritte können über manuell ausführbare GitHub-Actions-Workflows reproduziert werden.

### Gemeindeauswertung

| Skript | Funktion |
| --- | --- |
| `import_municipalities.py` | Import und Validierung der Gemeindereferenzpunkte aus dem KURIER-Klimamonitor |
| `build_christmas.py` | Abruf historischer Schneehöhen und Berechnung der Gemeinde- und Österreichstatistiken |
| `update_reference_periods.py` | Berechnung beziehungsweise Aktualisierung der Kennzahlen für die beiden Klimareferenzperioden |

### Raster- und Flächenauswertung

| Skript | Funktion |
| --- | --- |
| `test_snow_grid.py` | Test der Raster-API und Prüfung der geografischen Datenstruktur |
| `prepare_austria_boundary.py` | Aufbereitung und Zusammenführung der österreichischen Verwaltungsgrenzen |
| `prepare_grid_weights.py` | Berechnung der innerhalb Österreichs liegenden Rasterzellflächen |
| `build_christmas_grid.py` | Abruf historischer Schneeraster und Berechnung der Flächen- und Klimastatistiken |
| `render_christmas_maps.py` | Erstellung der historischen Österreichkarten und Klimavergleichskarten |

## GitHub Actions

Sämtliche Workflows werden manuell über den Bereich [Actions](https://github.com/ernstfelixm/kurier-weisse-weihnachten/actions) gestartet.

### Gemeindeauswertung reproduzieren

Die Workflows werden in folgender Reihenfolge ausgeführt:

1. **Import municipalities**
2. **Build white Christmas data**
3. **Update Christmas reference periods**

Der Workflow zur Erstellung der Gemeindedaten bietet zwei Betriebsmodi:

- `test`: Auswertung einer kleinen Auswahl österreichischer Städte.
- `full`: Vollständige Auswertung aller österreichischen Gemeinden.

Nach einer erneuten vollständigen Datenerstellung sollte auch der Workflow zur Aktualisierung der Klimareferenzperioden ausgeführt werden, um alle abgeleiteten Vergleichskennzahlen bereitzustellen.

### Flächenauswertung und Karten reproduzieren

Die Workflows werden in folgender Reihenfolge ausgeführt:

1. **Test Snowgrid raster data** (optional)
2. **Prepare Austria boundary**
3. **Prepare Austrian snow grid weights**
4. **Build historical Christmas snow grid**
5. **Render Austrian Christmas snow maps**

Die Skripte verwenden bereits heruntergeladene Daten, soweit diese in den vorgesehenen Cache-Verzeichnissen beziehungsweise Workflow-Caches verfügbar sind.

Die erzeugten Ergebnisse werden von den entsprechenden Workflows im Repository gespeichert. Mehrere Workflows erzeugen zusätzlich Zusammenfassungen und herunterladbare Workflow-Artefakte.

## Bereitgestellte Datensätze

Die für die redaktionellen Visualisierungen benötigten Dateien werden über GitHub Pages öffentlich bereitgestellt.

**Basis-URL:**

```text
https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/
```

### Gemeindedaten

| Datei | Inhalt |
| --- | --- |
| [`municipalities.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/municipalities.json) | Gemeindeverzeichnis und Rasterpunktzuordnung |
| [`christmas/municipalities.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/christmas/municipalities.json) | Historische Weihnachtsdaten aller Gemeinden |
| [`christmas/national.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/christmas/national.json) | Österreichweite Gemeindeauswertung |

### Flächendaten

| Datei | Inhalt |
| --- | --- |
| [`snow_grid/national_area.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/national_area.json) | Jährliche flächengewichtete Schneestatistiken |
| [`snow_grid/reference_periods.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/reference_periods.json) | Vergleich der Klimareferenzperioden |
| [`snow_grid/metadata.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/metadata.json) | Metadaten zur Rasterauswertung |
| [`snow_grid/grid_weights_metadata.json`](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/grid_weights_metadata.json) | Informationen zur Flächengewichtung und Datenabdeckung |

### Wissenschaftliche Rasterdaten

Die aufbereiteten Rasterdaten stehen zusätzlich im komprimierten NumPy-Format (`.npz`) zur Verfügung.

| Datei | Inhalt |
| --- | --- |
| `grid_weights.npz` | Rasterkoordinaten, Zellflächen und Referenzmaske |
| `christmas_classes.npz` | Jährliche Klassifizierung nach Anzahl der Schneetage |
| `christmas_snow_depth.npz` | Modellierte tägliche Schneehöhen in Metern |
| `christmas_frequency.npz` | Schneehäufigkeiten und Veränderungen zwischen den Klimareferenzperioden |

Die Daten können beispielsweise mit NumPy geladen und für weiterführende Analysen verwendet werden.

```python
import numpy as np

with np.load(
    "docs/data/snow_grid/christmas_frequency.npz",
    allow_pickle=False
) as data:
    print(data.files)

    old = data["frequency_1961_1990"]
    recent = data["frequency_1991_2020"]
    change = data["change_percentage_points"]
```

## Kartenmaterial

Die Karten werden serverseitig als verlustfreie WebP-Dateien erzeugt. Dadurch können sie ohne zusätzliche Kartenbibliothek in redaktionelle Webseiten eingebunden werden.

Verfügbar sind:

- 65 historische Österreichkarten in hoher Auflösung (1.400 × 730 Pixel).
- 65 optimierte Vorschaubilder (440 × 229 Pixel).
- Zwei Karten der Schneehäufigkeit für die Klimareferenzperioden.
- Eine Karte der Veränderung der Schneehäufigkeit.

Alle Karten verwenden denselben geografischen Ausschnitt.

### Kartenverzeichnis

Das [Kartenmanifest](https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/maps/manifest.json) enthält die verfügbaren Karten, Dateipfade, Jahresstatistiken, Farbskalen und geografischen Metadaten.

Beispiel für eine historische Weihnachtskarte:

```text
https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/maps/annual/2025.webp
```

Beispiel für ein optimiertes Vorschaubild:

```text
https://ernstfelixm.github.io/kurier-weisse-weihnachten/data/snow_grid/maps/thumbnails/2025.webp
```

### Farbkonzept

Historische Weihnachtskarten und Zeitreihen verwenden eine einheitliche Farbskala.

| Schneetage | Farbe |
| --- | --- |
| 0 Tage | `#38644b` |
| 1 Tag | `#8ba9a4` |
| 2 Tage | `#b5d3e2` |
| 3 Tage | `#e9f4fc` |
| Keine Daten | `#d7d7d7` |

Die Veränderungskarte verwendet eine divergierende Farbskala:

- Rottöne: Weiße Weihnachten sind seltener geworden.
- Neutrale Farbe: Keine Veränderung.
- Blautöne: Weiße Weihnachten sind häufiger geworden.
- Grau: Keine auswertbaren Daten.

## Technische Umsetzung

Das Projekt verwendet unter anderem:

- Python
- NumPy
- Requests
- Xarray und NetCDF
- GeoPandas
- Shapely
- PyProj
- Pillow
- Matplotlib
- GitHub Actions
- GitHub Pages
- HTML, CSS und JavaScript
- Shorthand

Die Python-Skripte übernehmen die Datenbeschaffung, Datenvalidierung, geografische Verarbeitung und statistische Auswertung.

Die redaktionellen Visualisierungen verwenden vorberechnete JSON-Datensätze und Kartenbilder. Eine direkte Abfrage der meteorologischen API durch die Leserinnen und Leser ist nicht erforderlich.

## Qualitätssicherung

Während der Datenverarbeitung werden verschiedene Plausibilitäts- und Konsistenzprüfungen durchgeführt.

Dazu zählen insbesondere:

- Vollständigkeit des österreichischen Gemeindeverzeichnisses.
- Eindeutigkeit der Gemeindekennzahlen.
- Vollständigkeit der historischen Jahresreihen.
- Prüfung der drei Weihnachtstage pro Jahr.
- Übereinstimmung der geografischen Rasterkoordinaten.
- Prüfung der Rasterauflösung und Koordinatenreferenzsysteme.
- Validierung der österreichischen Staatsgrenze.
- Berechnung und Überprüfung der Flächenabdeckung.
- Kontrolle der statistischen Schneekategorien.
- Konsistenz zwischen Gemeinde- und nationalen Aggregationen.
- Validierung der erzeugten Kartenbilder.

Die zugrunde liegenden Raster- und Metadaten werden gespeichert, um die Berechnungen nachvollziehbar zu machen.

## Methodische Einschränkungen

Bei der Interpretation der Ergebnisse sind folgende Punkte zu beachten:

- SNOWGRID liefert modellierte und räumlich aufbereitete Schneehöhen, keine flächendeckenden direkten Messungen.
- Kleinräumige Unterschiede innerhalb einer Rasterzelle können bei einer Auflösung von einem Kilometer nicht vollständig abgebildet werden.
- Ein Gemeindereferenzpunkt repräsentiert nicht sämtliche Höhenlagen und Gebiete einer Gemeinde.
- Der Gemeindeanteil ist nicht bevölkerungsgewichtet.
- Flächen ohne gültige Daten werden nicht als schneefrei gewertet.
- Für sämtliche Jahre werden dieselben aufbereiteten Gemeindezuordnungen und dieselbe österreichische Staatsgrenze verwendet.
- Die Definition weißer Weihnachten wurde für dieses Projekt festgelegt. Andere Untersuchungen können abweichende Schneeschwellen oder Zeiträume verwenden.
- Historische Veränderungen beschreiben die Entwicklung im Untersuchungszeitraum und stellen keine Vorhersage zukünftiger Weihnachtsfeste dar.

## Lizenz und Quellenangabe

Die meteorologischen Ausgangsdaten von GeoSphere Austria und die verwendeten Verwaltungsgrenzendaten des BEV stehen unter der Lizenz [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

Bei einer Weiterverwendung sind die jeweiligen Lizenzbedingungen und Quellenangaben zu beachten.

Empfohlene Quellenangabe für die aufbereiteten Ergebnisse:

> Daten: GeoSphere Austria – SNOWGRID Klima v2.1 (CC BY 4.0); Staatsgrenze: BEV. Auswertung und Grafik: KURIER.

Die Lizenz der Ausgangsdaten ist nicht automatisch mit einer Lizenz für sämtliche Projektbestandteile, den Programmcode, redaktionelle Inhalte oder das KURIER-Design gleichzusetzen.

## Projekt

**KURIER – Datenjournalismus**

Konzeption, Datenaufbereitung, Analyse und Visualisierung: Felix Ernst

- [KURIER](https://kurier.at/)
- [GitHub-Repository](https://github.com/ernstfelixm/kurier-weisse-weihnachten)
- [KURIER-Klimamonitor](https://github.com/ernstfelixm/kurier-klimamonitor)

---

Datenzeitraum: 1961–2025  
Klimareferenzperioden: 1961–1990 und 1991–2020  
Projektstand: Dezember 2026
