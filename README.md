# Pferderennen-Statistik

Unsere gemeinsame, weltweite Pferderennen-Statistik. Erstes Land mit eigener Webseite: **Türkei** (alle TJK-Bahnen). Eigene Notizen pflegen wir in Obsidian (Projekt Gagnant).

## Türkei-Seite (Renntage, Prognose, Statistiken)

Die Seite zeigt je Stadt und Renntag alle Rennen mit der **Gagnant-Matrix** (0–100, A/B/K.O.), der Siegchance und den Chancen für **Platz 1, 2, 3, 4, 5 …** jedes Pferdes. Dazu: Kupon-Helfer (6'lı Ganyan), Pferde-Steckbriefe, Ranglisten für Jockeys, Trainer und Väter, Bahn- und Startbox-Statistik und eine **Rückprüfung** an gelaufenen Rennen. Die Seite ist wie die Fußball-Seite mit einem Zugangscode geschützt.

**Wichtig:** tjk.org verbietet automatische Abrufe (robots.txt, nennt Claude ausdrücklich). Deshalb lädt hier kein Programm etwas von TJK. Die Türkei-Rennen kommen automatisch alle 3 Stunden von yenibeygir.com (siehe „Aktuelle Rennen“); die TJK-Dateien, die wir selbst herunterladen, sind optional und ergänzen Details (AGF, Bestzeit). Weil dieses Repo **öffentlich** ist, bleiben die TJK-Dateien und die Türkei-Tabellen nur auf dem PC. Zu GitHub kommt nur die mit dem Zugangscode **verschlüsselte** Seite (Ordner `online/`).

So kommen neue Rennen auf die Seite:

1. **Vor dem Renntag:** tjk.org → *Günlük Yarış Programı* → Hipodrom → **CSV** herunterladen.
2. **Nach dem Renntag:** *Günlük Yarış Sonuçları* → **PDF** herunterladen.
3. Am PC doppelt auf `hochladen.cmd` klicken (startet `hochladen.ps1`; der Rechtsklick *Mit PowerShell ausführen* wird von Windows oft blockiert). Das Skript holt die TJK-Dateien aus dem Download-Ordner, liest sie ein, prüft sie, verschlüsselt die Seite mit dem Zugangscode und lädt nur `online/` hoch. Beim ersten Mal fragt es nach dem Zugangscode und merkt ihn sich in `zugangscode.txt` (wird nicht hochgeladen).
4. Die Aufgabe **Türkei-Seite veröffentlichen** (`.github/workflows/tuerkei.yml`) stellt die Seite online.

Einmalig bei GitHub: Settings → Pages → Source: **GitHub Actions**.

**Gegenprüfung mit einer 2. Quelle (bayganyan.com):** Doppelklick auf `pruefen_pc.cmd` vergleicht je Koşu Uhrzeit, Distanz, Boden, Pferde, Jockey, Box, Kilo, Nichtstarter und Ergebnis mit yenibeygir.com und ergänzt AGF. Auf der Seite steht dann ✓ 2 Quellen oder ⚠ Abweichung (mit Grund). Das läuft auf dem PC, weil bayganyan.com GitHub sperrt (HTTP 403); geschrieben wird nur `online/inhalt/pruef.bin`.

**Bedienungsanleitung** für Freunde (Deutsch, Türkisch, Englisch): `seite/anleitung.html`, online unter `…/anleitung.html` und im Tab *Anleitung* verlinkt. Die Bilder darin zeigen nur erfundene Namen, keine TJK-Daten.

Ohne Code auf dem PC ansehen: nach `hochladen.cmd` die Datei `_site/index.html` öffnen.

### Was die Prognose rechnet

| Kategorie (Gagnant) | Gewicht | Woraus |
| --- | --- | --- |
| 1. Form & Formkurve | 25 % | „Son 6 Yarış“ aus dem Programm bzw. unsere Ergebnisse, Trend, Pause (KGS) |
| 2. Startbox | 20 % | Box im Verhältnis zur Feldgröße, je nach Distanz |
| 3. Speed | 20 % | Bestzeit auf dieser Distanz (Programm) und eigene Zeiten auf gleichem Boden |
| 4. Boden & Distanz | 15 % | Platzierungen auf diesem Boden (S/K/Ç) und ähnlicher Distanz, K.O. bei 3× chancenlos |
| 5. Jockey & Trainer | 10 % | Siegquote vor dem Renntag (geglättet) |
| 6. Gewicht & HP | 10 % | Kilo im Vergleich zum Feld, HP außerhalb von Handicaps |

Die Siegchance mischt Matrix und Markt (AGF, sonst Ganyan). Daraus werden alle Einläufe 4000-mal durchgespielt (Plackett-Luce) → Chance für jeden Platz. Gewichte und Mischung lassen sich auf der Seite einstellen. Es fehlen noch Pace/Laufstil, Sektionalzeiten und Rennberichte. Keine Wettberatung.

## Europa-Tabellen (pausiert seit 22.12.2026)

Die Aufgabe **Tägliche Aktualisierung** (`.github/workflows/taeglich.yml`) lief jeden Tag grün durch, holte aber nichts: Betfair sperrt GitHub (HTTP 403), und das Projekt rpscrape ist nicht mehr öffentlich. Der Zeitplan ist deshalb aus, von Hand lässt sie sich noch starten und meldet die Sperre jetzt als Fehler. Die Webseite nutzt diese Tabellen nicht.

## Tabellen

| Datei | Inhalt |
| --- | --- |
| `auswertung/uebersicht.md` | Datenbestand je Land |
| `auswertung/favoriten.md` | Wie oft gewinnt der Favorit, und lohnt sich 1 € darauf? |
| `auswertung/quotenbereiche.md` | Trefferquote und Rendite je Quotenbereich |
| `auswertung/jockeys.md` | Jockey-Rangliste |
| `auswertung/trainer.md` | Trainer-Rangliste |

## Ordner

```text
schema/tabellen.json     welche Spalten jede Tabelle hat (Pflichtfelder, erlaubte Werte)
daten/<LAND>/<JAHR>/     rennen.csv · starter.csv · ergebnisse.csv · quoten.csv
stammdaten/              eine Obsidian-Notiz je Land, Rennbahn, Pferd, Person
  rennbahnen/aliase.csv  Kurznamen der Quellen -> unsere Rennbahn-ID
rennen/<LAND>/<JAHR>/    eine Notiz je Renntag (Tipps, Eindrücke)
eingang/tuerkei/         TJK-Dateien (nur auf dem PC, nicht bei GitHub)
online/                  die verschlüsselte Seite (wird veröffentlicht)
seite/                   die Webseite (index.html, app.js, huelle.html = Code-Abfrage)
vorlagen/                Obsidian-Vorlagen für neue Notizen
scripts/                 Importe, Prüfung, Auswertung (nur Python, keine Zusatzpakete)
auswertung/              automatisch erzeugte Tabellen – nicht von Hand ändern
```

## Regeln

- **Einheiten:** Distanz in Metern, Gewicht in kg, Quoten dezimal (5/2 → 3,5).
- **Länder:** ISO-Code (DE, GB, IE, FR, US, AU, HK, JP …).
- **IDs:** klein, mit Bindestrich. Rennbahn `kempton`, Pferd `torquator-tasso`, Rennen `GB-kempton-20261211-1305`.
- **Jede Zeile nennt ihre Quelle** (`quelle`).
- Meldet ein Import „Rennbahnen ohne Alias“, den Kurznamen in `stammdaten/rennbahnen/aliase.csv` eintragen.

## Mitmachen mit Obsidian

1. Repo klonen und den Ordner in Obsidian als Vault öffnen.
2. Plugin **Obsidian Git** installieren (holt und speichert Änderungen).
3. Kern-Plugin **Vorlagen** auf den Ordner `vorlagen/` stellen.
4. Änderungen auf einem eigenen Branch speichern und als Pull Request schicken. Die **Prüfung** läuft automatisch.

## Lokal testen

```bash
python -m unittest discover -s tests -v      # Tests mit erfundenen Testdaten
python scripts/import_betfair.py --datum 2026-12-11
python scripts/pruefen.py
python scripts/auswertung.py
```

## Quellen und Nutzung

| Quelle | Inhalt | Kosten |
| --- | --- | --- |
| [Betfair BSP](https://promo.betfair.com/betfairsp/prices) | Startpreise, Sieger | kostenlos |
| [rpscrape](https://github.com/joenano/rpscrape) | Ergebnisse, Starter, Jockeys, Trainer (GB, IE, FR …) | kostenlos |
| [yenibeygir.com](https://yenibeygir.com), automatisch alle 3 Stunden | Türkei: Programm, Ergebnisse, Form | kostenlos |
| TJK (tjk.org), von Hand (optional) | Türkei: Programme (CSV) und Ergebnisse (PDF) | kostenlos |

Betfair und rpscrape liefern zurzeit nichts (siehe „Europa-Tabellen“). Das Repo ist öffentlich: unverschlüsselt gehören hier keine fremden Renndaten hinein.

## Wer startet was? (seit 22.12.2026)

- **Taktgeber ist der PC:** Die Aufgabe `pruefen_pc.ps1` lädt alle 30 Minuten `pruef.bin` hoch. Dieser Push startet sofort „Aktuelle Rennen“, das dann selbst entscheidet: voll, live, tipps oder nur veröffentlichen. GitHubs eigener Zeitplan bleibt als Reserve, lässt aber viele Läufe aus.
- **Renntag-Wächter:** Startet von selbst ab 2,5 Stunden vor dem ersten Rennen (Türkei, Deutschland, Hongkong) und sieht alle 10 Minuten nach Ergebnissen und fälligen Tipps. Nach 5 h 45 min startet er seinen Nachfolger.
- **Seite neu bauen** (`seite_neu.yml`): Änderungen in `seite/` gehen ohne PC online. Die Türkei-Tabellen kommen aus der schon veröffentlichten, verschlüsselten Seite.
- **Veröffentlichen** wird bei einer Störung einmal wiederholt.

## Expertentipps für alle Länder

Türkei: automatisch (`scripts/yorum_aktuell.py`). USA und Hongkong: `scripts/tipps_aktuell.py` holt im vollen Lauf (alle ~3 Stunden) die Tipps von Ultimate Capper, Racing Dudes, VSiN, Predictem, TracksideProfits und E-Ponies (USA) und der Expertenrunde von HKDN Racing (Hongkong) → verschlüsselt `online/inhalt/tipps.bin`. Auf diesen Seiten haben wir am 01.01.2027 kein Verbot gefunden (robots.txt und Nutzungsregeln gelesen); eine ausdrückliche Erlaubnis ist das nicht. Die Webseite ordnet die Tipps über den Pferdenamen der Startkarte zu; fehlt die Karte noch, zeigt sie nur die genannten Pferde. Alle anderen Tippgeber stehen mit Link und gelesener Nutzungsregel in `seite/tippgeber.js` und werden nicht geladen. Für Deutschland gibt es noch keine automatische Quelle. Geprüft am 01.01.2027: wettstar.de, geny.com, coin-turf.fr, pronostics-courses.fr, tirage-gagnant.com, ruedesjoueurs.com, canalturf.com und turf.bzh verbieten oder beschränken das Übernehmen; everytip.co.uk verbietet es nicht, zeigt aber alte Tipps mit neuem Datum; turfsport.de (Experten-Tipps) war leer; GaloppOnline hat nur Videos und Fließtext. Neue Quelle: Funktion in `tipps_aktuell.py` und `auto: 1` in `tippgeber.js`. Neues Land: dazu das Land in `seite/app.js` (`LAENDER`, `LINFO`) eintragen.

## Schnelles Laden

`scripts/stand_schreiben.py` schreibt beim Veröffentlichen `inhalt/stand.json` (Fingerabdruck je Datei). Unveränderte Dateien nimmt der Browser aus seinem Speicher. Zuerst erscheinen die aktuellen Rennen, das Jahres-Archiv folgt danach. Alle Dateien haben denselben Salt, der Schlüssel wird nur einmal berechnet.

## Zugangscode ändern

Doppelklick auf `code_aendern.cmd`. Der neue Code (mindestens 12 Zeichen) wird auf dem PC eingegeben, alle Dateien werden neu verschlüsselt, das GitHub-Secret wird mitgeändert. Danach geben alle einmal den neuen Code ein. Ältere Fassungen in der Git-Geschichte bleiben mit dem alten Code lesbar.

## Aktuelle Rennen (Türkei + Deutschland)

Reiter **„Aktuelle Rennen“**: alle Rennen von heute, morgen oder den nächsten Tagen nach Stadt, mit Prognose (Reihenfolge, Siegchance, Platz 1–3) und nach dem Rennen dem Einlauf.

- **Türkei:** `scripts/tr_aktuell.py` holt alle 3 Stunden (gleicher Workflow) das Programm von heute und den nächsten 2 Tagen und die Ergebnisse der letzten Tage von yenibeygir.com (robots.txt sperrt nur Offline-Downloader; eine Seite alle 3 Sekunden, höchstens 60 Seiten je Lauf). Verschlüsselt in `online/inhalt/tr.bin`. Die Seite führt sie mit den TJK-Dateien zusammen; gibt es ein Rennen in beiden, haben die TJK-Dateien Vorrang. tjk.org wird nie automatisch abgerufen. Lokal: `python scripts/tr_aktuell.py` schreibt `daten/TR_AKTUELL/aktuell.json` (bleibt auf dem PC).
- **Türkei, Jahres-Archiv:** `scripts/tr_archiv.py laden` hat einmalig die Ergebnisse eines Jahres (19.12.2025–02.12.2026, 5961 Rennen, inkl. Ausschüttungen Ganyan/İkili/6'lı) von yenibeygir.com geholt (nur Ergebnisseiten, eine Seite alle 3,5 s). `tr_archiv.py bauen` schreibt daraus kompakt und verschlüsselt `online/inhalt/tr_archiv.bin` (~2 MB). Die Seite legt es unter tr.bin. Stichprobe gegen die Jockey-Seiten von yenibeygir („Son 1 Yıl“): Vedat Abiş 1249/277, Ayhan Kurşun 1137/213, Halis Karataş 478/106 – stimmt genau.
- **Uhrzeiten:** überall Türkei-Zeit (Europe/Istanbul), bei Auslandsrennen die Ortszeit klein daneben; der Countdown rechnet mit dem echten Zeitpunkt, egal welche Zeitzone das Gerät hat (`node tests/zeit_test.js`).
- **Deutschland:** `scripts/de_aktuell.py` holt alle 3 Stunden über GitHub Actions (`.github/workflows/aktuell.yml`) die Starterlisten der nächsten 10 Tage und die Ergebnisse von deutscher-galopp.de (laut robots.txt erlaubt, eine Seite alle 3 Sekunden). Die Daten werden mit dem Zugangscode verschlüsselt in `online/inhalt/de.bin` gespeichert. Dafür einmalig im Repo unter *Settings → Secrets and variables → Actions* das Secret `SEITEN_CODE` anlegen (gleicher Code wie in `zugangscode.txt`).
- **Hongkong (seit 19.12.2026):** `scripts/hk_aktuell.py` holt im vollen Lauf (alle ~3 Stunden) Rennprogramm, Ergebnisse und Toto-Dividenden vom Hong Kong Jockey Club (racing.hkjc.com) → `online/inhalt/hk.bin`. Geprüft am 19.12.2026: keine robots.txt (= keine Sperre), der HKJC-Disclaimer verbietet keine automatischen Abrufe; eine Seite alle 3 Sekunden, kein Login. Zeiten = Hongkong-Ortszeit (UTC+8, Anzeige in Türkei-Zeit mit Ortszeit daneben), Gewichte in lb → kg umgerechnet, Beträge in HK$ (nie mit TL/€ gemischt). Dividenden gelten beim HKJC je HK$10 und werden je HK$1 gespeichert; Gegencheck: Siegquote × 10 = WIN-Dividende. Virtuelle Wetten: je Rennen 1 Win und 1 Quinella zu HK$10. Echte HKJC-Testseiten liegen nur auf dem PC (`tests/fixtures/hk/`, nicht im öffentlichen Repo). Archiv einmalig: `python scripts/hk_aktuell.py --bin online/inhalt/hk.bin --zurueck 60`.
- **USA (Testphase, gratis):** Heutige Rennen und Starter von [SportStatsAPI](https://sportstatsapi.com) (Free-Zugang, nur privat und nicht kommerziell), `scripts/us_aktuell.py`. Die Daten liegen auf Wunsch des Anbieters nur im privaten Projekt `pferderennen-usa` (`webseite/us.bin`) und nie in diesem öffentlichen, auch nicht verschlüsselt. Beim Veröffentlichen kommt die verschlüsselte Datei direkt auf die Webseite. Läuft nur mit der Repository-Variable `USA_AKTIV` = `1` und zwei Secrets: `SPORTSTATS_KEY` (Schlüssel des Anbieters, angelegt als `SPORTSTATY_KEY`) und `USA_DEPLOY_KEY` (Schreibschlüssel nur für `pferderennen-usa`). Der sichtbare Link „Data: SportStatsAPI“ ist Bedingung des Anbieters. Ergebnisse kosten Geld und werden nicht abgefragt, deshalb gibt es für die USA keine virtuellen Wetten; mit bezahltem Zugang: Variable `US_ERGEBNISSE` = `1`.
- **Andere Länder (Prüfung 19.12.2026):** Frankreich, die USA (Equibase), Australien und VAE verbieten das automatische Sammeln in ihren Nutzungsbedingungen; für Großbritannien/Irland sperren die guten Quellen Bots. Deshalb nicht eingebaut. Japan (JRA) folgt.
- **Ergebnisse am Renntag (seit 19.12.2026):** Tagsüber (09–21 Uhr UTC) startet der Workflow alle 15 Minuten. `scripts/live.py` entscheidet: *voll* (großer Lauf wie oben, höchstens alle ~3 Stunden), *live* (ein heutiges Rennen ist seit ≥ 20 Minuten gestartet und hat noch kein Ergebnis → nur diese Ergebnisseite laden, Wetten abrechnen, veröffentlichen) oder *nichts* (sofort fertig, kein Commit). Übernommen werden nur **endgültige** Ergebnisse: Türkei erst, wenn die Ganyan-Ausschüttung dasteht (TJK zahlt erst auf das bestätigte Ergebnis aus; yenibeygir zeigt keinen eigenen Status), Deutschland nur mit „Status: Ergebnis“. Erwartete Verzögerung: etwa 20–40 Minuten nach dem Start. Alle Läufe stehen in derselben Warteschlange (`concurrency: pages`), festgeschriebene Tipps werden nie geändert. `online/inhalt/lauf.json` enthält nur die Zeitpunkte des letzten vollen und des letzten Live-Laufs.
- Lokal testen: `python scripts/de_aktuell.py` schreibt `daten/DE/aktuell.json` (bleibt auf dem PC); `python scripts/seite_bauen.py` nimmt sie in die Vorschau `_site/` auf.

## Virtuelle Wetten (nur Spielgeld) – Reiter „Rückprüfung“

`scripts/wetten.py` testet das Modell mit Spielgeld. Kein echtes Geld, keine Wettberatung.

- **Regeln:** je Land die beliebtesten Wettarten, höchstens 2 Wettarten je Renntag und Stadt. Türkei: 2 Kupons auf die 1. Altılı (Einsatz unter 1.000 TL und unter 5.000 TL, Birim 1,25 TL, in Diyarbakır/Elazığ/Şanlıurfa 1 TL, mindestens 20 TL) und je Koşu 1 İkili (sırasız, eine Kombination) zu 100 TL. Deutschland: je Rennen 1 Zweierwette und 1 Dreierwette (genaue Reihenfolge) zu je 10 €. Eine offizielle Umsatzaufteilung nach Wettart haben wir für Deutschland nicht gefunden; Zweier- und Dreierwette sind die Kombiwetten, deren Quoten deutscher-galopp.de bei jedem Ergebnis nennt.
- **Tipps:** nur das Modell (`scripts/modell.py`, genaue Kopie von `bewerte()` aus `seite/app.js`, geprüft mit `tests/modell_vergleich.js`), ohne AGF/Quoten, nur mit Läufen vor dem Renntag. Altılı-Kupon: Favorit je Ayak, dann immer das Pferd dazu, das die Trefferchance je Einsatz am meisten erhöht (klare Favoriten bleiben Banko). İkili/Zweier/Dreier: die wahrscheinlichste Kombination (Plackett-Luce).
- **Welche Koşular sind die 1. Altılı?** Aus 1.305 Altılı des Jahresarchivs: ab 8 Koşular Koşu 1–6, sonst die letzten 6.
- **Auszahlungen:** TR 6'lı = Betrag je Kolon (Tevzi ÷ bilen; in allen 1.305 Altılı ist „bilen“ eine ganze Zahl, also zählt es Kolonlar, nicht TL), İkili je 1 TL (kleinste İkili-Quote 1,05 wie bei Ganyan). DE „Quoten zu 1 €“ von der Ergebnisseite (`de_aktuell.py` liest sie seit 19.12.2026 mit und holt sie für ältere Ergebnisse nach). Fehlt eine Quote: nur Treffer, kein Betrag. Nichtstarter und Eküri zählen wie in der offiziellen Altılı-Kombination.
- **Modell-Versionen:** `scripts/modell.py` MODELL_VERSIONEN (gleich in `seite/app.js` STANDARD). v1 bis 18.12.2026 (tau 6, Jockey & Trainer 10); v2 ab 19.12.2026 (tau 10, Jockey & Trainer 20) – in 4 getrennten Zeitabschnitten jeweils besser (Log-Loss des Siegers). Jede Wette trägt `mv`; die Rückprüfung zeigt Versionen getrennt. Live-Tipps werden nie nachgerechnet.
- **Rückwirkend:** `python scripts/wetten.py rueck` (PC, braucht das Archiv) → `online/inhalt/wetten_rueck.bin`, mit „Selbst verbessern“ (Einstellungen im Vergleich, Training vor 01.09.2026 / Test danach).
- **Live seit 19.12.2026:** Der Workflow „Aktuelle Rennen“ ruft alle 3 Stunden `python scripts/wetten.py live --bin` auf: Renntage werden einmal festgeschrieben und nie geändert – seit 22.12.2026 je Stadt frühestens 2 Stunden und spätestens 20 Minuten vor ihrem 1. Rennen (alle Länder, alle Wettarten; Türkei: bis 90 Minuten vorher wird auf die AGF gewartet). Dafür startet der Workflow zwischen 01 und 21 Uhr UTC alle 15 Minuten, und der Renntag-Wächter stößt ihn im Modus *tipps* an, sobald ein Renntag fällig ist; danach wird ausgewertet. Der SHA-256 der Tipps steht öffentlich mit Zeitstempel in `tipps/siegel.csv` (die Tipps selbst nur verschlüsselt in `online/inhalt/wetten_live.bin`).
