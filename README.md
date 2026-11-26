# Inoffizieller RSS-Feed für Alemannia Aachen

Dieses Repository erzeugt aus der Nachrichtenübersicht von Alemannia Aachen einen RSS-2.0-Feed und veröffentlicht ihn über GitHub Pages.

## Einrichtung

1. Auf GitHub ein **neues öffentliches Repository** anlegen, zum Beispiel `alemannia-rss`.
2. Den Inhalt dieses ZIP-Archivs vollständig in das Repository hochladen.
3. Unter **Settings → Pages → Build and deployment → Source** die Option **GitHub Actions** wählen.
4. Unter **Actions** den Workflow **RSS-Feed aktualisieren** öffnen und einmal über **Run workflow** starten.
5. Nach erfolgreichem Lauf ist der Feed normalerweise erreichbar unter:
   `https://DEIN-GITHUB-NAME.github.io/alemannia-rss/rss.xml`

Wenn das Repository anders heißt, muss der Repositoryname in der URL entsprechend ersetzt werden.

## Aktualisierung

Der Workflow läuft zweimal pro Stunde, jeweils ungefähr zur Minute 7 und 37. GitHub kann geplante Läufe verzögert starten. Zusätzlich läuft er nach Änderungen am `main`-Branch und lässt sich manuell starten.

## Lokal testen

```bash
python -m pip install -r requirements.txt
python generate_feed.py
```

Danach liegt der Feed unter `public/rss.xml`.

## Anpassungen

- Anzahl der Meldungen: `MAX_ITEMS` in `generate_feed.py`
- Aktualisierungsrhythmus: `cron` in `.github/workflows/update-rss.yml`
- Quelle: `SOURCE_URL` in `generate_feed.py`

## Hinweis

Dies ist ein inoffizieller, automatisch erzeugter Feed. Er verlinkt auf die Originalbeiträge und übernimmt nur die Inhalte der öffentlich zugänglichen Übersicht. Wenn Alemannia Aachen das HTML der Seite ändert, muss der Parser gegebenenfalls angepasst werden.
