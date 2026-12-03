# Streaming-Dashboard (Netflix, Disney+, Prime Video)

Filme und Serien mit aktuellem IMDb-Rating und Metascore. Aktualisiert sich täglich selbst und läuft als Webseite auch am Handy.

## Einrichten (ca. 15 Minuten, alles kostenlos)

1. **TMDB-Key:** Konto auf themoviedb.org → Einstellungen → API → „API Key (v3)“ beantragen.
2. **OMDb-Key:** omdbapi.com/apikey.aspx → Free (1.000 Abfragen/Tag), Key per Mail bestätigen.
3. **GitHub-Repo:** Neues Repository erstellen und alle Dateien dieses Ordners hochladen (inkl. `.github/workflows/update.yml`).
4. **Secrets:** Repo → Settings → Secrets and variables → Actions → New repository secret:
   `TMDB_API_KEY` und `OMDB_API_KEY`.
5. **Pages:** Repo → Settings → Pages → „Deploy from a branch“ → Branch `main`, Ordner `/ (root)`.
6. **Erster Lauf:** Tab Actions → „Update ratings“ → Run workflow. Danach läuft es täglich um 04:00 UTC.
7. **Handy:** Die Seite unter `https://<dein-name>.github.io/<repo>/` öffnen und zum Startbildschirm hinzufügen.

Tipp: Repo als **Private** geht nur mit bezahltem Pages-Plan. Im öffentlichen Repo sind nur Titeldaten sichtbar, die Keys bleiben in den Secrets.

## Lokal testen (Windows)

```
set TMDB_API_KEY=dein_key
set OMDB_API_KEY=dein_key
python update.py
python -m http.server 8000
```
Dann `http://localhost:8000` öffnen.

## Anpassen (oben in `update.py`)

- `REGION`: Ländercode der Verfügbarkeit (Standard `AT`).
- `PAGES`: Seiten pro Anbieter und Typ (je 20 Titel). Standard 500 = kompletter Katalog (TMDB-Maximum).
- `OMDB_PER_RUN`: Bewertungs-Abfragen pro Lauf (Standard 900, Limit von OMDb Free ist 1.000/Tag).

## Wichtig beim ersten Start

Der komplette Katalog hat mehrere tausend Titel. Alle erscheinen sofort mit Titelbild, aber die Bewertungen füllen sich über mehrere Tage (ca. 900 pro Tag, beliebteste zuerst). Danach werden sie alle 14 Tage aufgefrischt. Zum schnelleren Füllen kannst du die Action am selben Tag nicht mehr sinnvoll wiederholen (Tageslimit), ein bezahlter OMDb-Key hebt das Limit auf.

## Grenzen

- Metascore gibt es fast nur für Filme, bei Serien oft „–“.
- „Neuerscheinung“ = Erscheinungsdatum, nicht Datum der Aufnahme beim Anbieter.
- Verfügbarkeitsdaten stammen von JustWatch (via TMDB), Namensnennung steht im Seitenfuß.
