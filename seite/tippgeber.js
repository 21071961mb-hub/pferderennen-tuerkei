/* Tippgeber (Yorumcular) je Land für den Reiter "Expertentipps". Nur Namen und Links, keine fremden Tipps.
   Neues Land (z. B. fr, gb, es, br): hier eine Liste unter seinem Kürzel ergänzen. Der Reiter zeigt es an, sobald das Land
   in app.js (LAENDER, LINFO) eingetragen ist und Rennen hat. Die Türkei hat ihren eigenen, automatischen Teil (yorum.bin).

   n      Name des Tippgebers       s  Seite/Anbieter      u  Link
   o      wo bzw. wann er tippt (Eigennamen, wird nicht übersetzt)
   art    "mensch" oder "modell" (Computer); weglassen, wenn die Seite es nicht sagt
   geld   1 = kostet Geld
   saison 1 = nur während der Saison dieser Bahn
   regel  Bedingungen der Seite, gelesen am 01.01.2027 (keine Rechtsberatung):
          "nein"   Kopieren oder Speichern ausdrücklich verboten -> nur lesen, nicht in der Auswahl zum Eintragen, nie automatisch
          "privat" nur private Nutzung, nichts weitergeben oder veröffentlichen
          "offen"  keine Regel gefunden oder Regeln nicht abrufbar -> wie "privat" behandeln
   auto   1 = scripts/tipps_aktuell.py holt die Tipps automatisch. Nur bei Seiten, deren robots.txt es zulässt und bei denen wir
          kein Verbot gefunden haben (regel "offen"). "nein" oder "privat" nie automatisch. */
window.TIPPGEBER = {
  us: [
    { n: "TracksideProfits", s: "TracksideProfits", u: "https://picks.tracksideprofits.com/", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Santa Anita, Turfway …", regel: "offen", auto: 1 },
    { n: "E-Ponies (Computer)", s: "E-Ponies", u: "https://e-ponies.com/racing-picks/", o: "täglich wechselnde Gratis-Bahnen", art: "modell", regel: "offen", auto: 1 },
    { n: "Racing Dudes", s: "Racing Dudes", u: "https://racingdudes.com/free-picks/", o: "Belmont, Gulfstream, Oaklawn, Tampa Bay, Turfway …", art: "mensch", regel: "offen", auto: 1 },
    { n: "DRF Playbook", s: "Daily Racing Form", u: "https://www.drf.com/picks", o: "USA", art: "mensch", regel: "nein" },
    { n: "Ed Sehon", s: "VSiN", u: "https://vsin.com/horse-racing/", o: "Gulfstream, Oaklawn, Belmont", art: "mensch", regel: "offen", auto: 1 },
    { n: "Reggie Garrett", s: "Ultimate Capper", u: "https://ultimatecapper.com/free-horse-picks/", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Turfway", art: "mensch", regel: "offen", auto: 1 },
    { n: "Kenneth Strong", s: "Predictem", u: "https://www.predictem.com/horse-betting/gulfstream-picks/", o: "Gulfstream, Belmont, Oaklawn, Santa Anita …", art: "mensch", regel: "offen", auto: 1 },
    { n: "At The Races", s: "attheraces.com", u: "https://www.attheraces.com/tips/race-by-race-guides/Turfway-Park", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Sam Houston, Tampa Bay, Turfway", art: "mensch", regel: "nein" },
    { n: "The Racing Biz", s: "The Racing Biz", u: "https://theracingbiz.com/category/handicapping", o: "Laurel Park", art: "mensch", regel: "offen" },
    { n: "OffTrackBetting", s: "OffTrackBetting.com", u: "https://www.offtrackbetting.com/free-picks/", o: "Gulfstream, Santa Anita, Belmont …", art: "mensch", regel: "offen" },
    { n: "BettingNews", s: "BettingNews", u: "https://horses.bettingnews.com/", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Tampa Bay, Turfway", art: "modell", regel: "nein" },
    { n: "Joe Kristufek", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "Tony Calo", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "Kaitlin (Churchill Downs)", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "HRN Power Picks", s: "Horse Racing Nation", u: "https://entries.horseracingnation.com/", o: "USA, je Bahn nur Rennen 1–3 gratis", art: "modell", regel: "privat" },
    { n: "Noel Michaels", s: "America's Best Racing", u: "https://www.americasbestracing.net/node/73879", o: "So. / Paz. / Sun.", art: "mensch", regel: "nein" },
    { n: "John Mucciolo", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "J. Keeler Johnson", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "Vance Hanson", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "James Scully", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "Brisnet Spot Plays", s: "Brisnet", u: "https://www.brisnet.com/racing/spot-plays/", o: "USA", art: "mensch", regel: "nein" },
    { n: "John Pinder", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/gulfstream-park/", o: "Gulfstream Park", art: "mensch", regel: "nein" },
    { n: "Eric Solomon", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/oaklawn/", o: "Oaklawn Park", art: "mensch", regel: "nein" },
    { n: "Chris Cupples", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/turfway-park/", o: "Turfway Park", art: "mensch", regel: "nein" },
    { n: "13 Tipmeerkat-Experten", s: "Tipmeerkat", u: "https://tipmeerkat.com/horse-racing-tips-picks/belmont-park", o: "Belmont Park …", regel: "nein" },
    { n: "AI Horse Picks", s: "AI Horse Picks", u: "https://aihorsepicks.com/", o: "USA", art: "modell", regel: "nein" }
  ],
  de: [
    { n: "Michael Hähn", s: "Wettstar Rennvorschau", u: "https://wettstar.de/rennvorschau/", o: "Dortmund …", art: "mensch", regel: "nein" },
    { n: "Emanuel Goldstein", s: "wette.de", u: "https://www.wette.de/news/pferdewetten-dortmund-18-01-2026-alle-7-rennen-wettscheine-galopp-wetten-tipps/", o: "Dortmund (01/2026)", art: "mensch", regel: "offen" },
    { n: "Turfsport Experten", s: "turfsport.de", u: "https://turfsport.de/pferderennen/experten-tipps/", o: "Deutschland", art: "mensch", regel: "offen" },
    { n: "Sport-Welt TV Wett-Check", s: "GaloppOnline", u: "https://galopponline.de/kategorie/wetten/", o: "Krefeld, München …", art: "mensch", regel: "offen" }
  ],
  hk: [
    { n: "Tom Wood", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Paul Lally", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Nick Child", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Mark McNamara", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Luke Middlebrook", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Edward", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Big Iron", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Ho Ming", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Yiu", s: "HKDN Racing", u: "https://hkdnform.com/en/tips", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen", auto: 1 },
    { n: "Jim McGrath", s: "Racing Post", u: "https://www.racingpost.com/horse-racing-tips/free-tips/hong-kong-view/", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Racing Insider", s: "racinginsider.com", u: "https://www.racinginsider.com/hong-kong/", o: "Sha Tin, Happy Valley", art: "mensch", regel: "nein" },
    { n: "sha-tin.com", s: "sha-tin.com", u: "https://www.sha-tin.com/tipster.html", o: "Sha Tin, Happy Valley", regel: "offen" }
  ]
};
