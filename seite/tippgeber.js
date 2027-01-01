/* Tippgeber (Yorumcular) je Land für den Reiter "Tipps / Yorumcular". Nur Namen und Links, keine fremden Tipps.
   Neues Land (z. B. fr, gb, es, br): hier eine Liste unter seinem Kürzel ergänzen. Der Reiter zeigt es an, sobald das Land
   in app.js (LAENDER, LINFO) eingetragen ist und Rennen hat. Die Türkei hat ihren eigenen, automatischen Teil (yorum.bin).

   n      Name des Tippgebers       s  Seite/Anbieter      u  Link
   o      wo bzw. wann er tippt (Eigennamen, wird nicht übersetzt)
   art    "mensch" oder "modell" (Computer); weglassen, wenn die Seite es nicht sagt
   geld   1 = kostet Geld
   saison 1 = nur während der Saison dieser Bahn
   regel  Bedingungen der Seite, gelesen am 01.01.2027 (keine Rechtsberatung):
          "nein"   Kopieren oder Speichern ausdrücklich verboten -> nur lesen, nicht in der Auswahl zum Eintragen
          "privat" nur private Nutzung, nichts weitergeben oder veröffentlichen
          "offen"  keine Regel gefunden oder Regeln nicht abrufbar -> wie "privat" behandeln
   Automatisches Abrufen ist bei keiner dieser Seiten erlaubt worden: hier wird deshalb nichts geladen. */
window.TIPPGEBER = {
  us: [
    { n: "Andy Serling", s: "NYRA Talking Horses", u: "https://www.nyra.com/belmont/racing/talking-horses", o: "Belmont Park", art: "mensch", regel: "offen" },
    { n: "Jackson Muniz", s: "NYRA Talking Horses", u: "https://www.nyra.com/belmont/racing/talking-horses", o: "Belmont Park", art: "mensch", regel: "offen" },
    { n: "Racing Dudes", s: "Racing Dudes", u: "https://racingdudes.com/sunland-park", o: "Belmont, Gulfstream, Oaklawn, Tampa Bay, Turfway …", art: "mensch", regel: "offen" },
    { n: "DRF Playbook", s: "Daily Racing Form", u: "https://www.drf.com/picks", o: "USA", art: "mensch", regel: "privat" },
    { n: "Ed Sehon", s: "VSiN", u: "https://vsin.com/horse-racing/", o: "Gulfstream Park", art: "mensch", regel: "offen" },
    { n: "Reggie Garrett", s: "Ultimate Capper", u: "https://ultimatecapper.com/free-horse-picks/", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Turfway", art: "mensch", regel: "offen" },
    { n: "Kenneth Strong", s: "Predictem", u: "https://www.predictem.com/horse-betting/gulfstream-picks/", o: "Gulfstream Park", art: "mensch", regel: "offen" },
    { n: "At The Races", s: "attheraces.com", u: "https://www.attheraces.com/tips/race-by-race-guides/Turfway-Park", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Sam Houston, Tampa Bay, Turfway", art: "mensch", regel: "offen" },
    { n: "Today's Racing Digest", s: "Today's Racing Digest", u: "https://todaysracingdigest.com/oaklawn-park-picks/", o: "Oaklawn, Belmont, Gulfstream, Santa Anita …", art: "mensch", regel: "offen" },
    { n: "The Racing Biz", s: "The Racing Biz", u: "https://theracingbiz.com/category/handicapping", o: "Laurel Park", art: "mensch", regel: "offen" },
    { n: "OffTrackBetting", s: "OffTrackBetting.com", u: "https://www.offtrackbetting.com/free-picks/", o: "Gulfstream, Santa Anita, Belmont …", art: "mensch", regel: "offen" },
    { n: "BettingNews", s: "BettingNews", u: "https://horses.bettingnews.com/", o: "Belmont, Fair Grounds, Gulfstream, Oaklawn, Tampa Bay, Turfway", art: "modell", regel: "offen" },
    { n: "Joe Kristufek", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "Tony Calo", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "Kaitlin (Churchill Downs)", s: "Churchill Downs", u: "https://www.churchilldowns.com/wager/expert-picks", o: "Churchill Downs", art: "mensch", regel: "offen", saison: 1 },
    { n: "HRN Power Picks", s: "Horse Racing Nation", u: "https://picks.horseracingnation.com/", o: "USA", art: "modell", regel: "privat", geld: 1 },
    { n: "Noel Michaels", s: "America's Best Racing", u: "https://www.americasbestracing.net/node/73879", o: "So. / Paz. / Sun.", art: "mensch", regel: "nein" },
    { n: "John Mucciolo", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "J. Keeler Johnson", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "Vance Hanson", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "James Scully", s: "TwinSpires Edge", u: "https://www.twinspires.com/edge/racing/wagering/", o: "USA", art: "mensch", regel: "nein" },
    { n: "Brisnet Spot Plays", s: "Brisnet", u: "https://www.brisnet.com/racing/spot-plays/", o: "USA", art: "mensch", regel: "nein" },
    { n: "John Pinder", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/gulfstream-park/", o: "Gulfstream Park", art: "mensch", regel: "nein" },
    { n: "Eric Solomon", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/oaklawn/", o: "Oaklawn Park", art: "mensch", regel: "nein" },
    { n: "Chris Cupples", s: "In The Money", u: "https://inthemoneypodcast.com/category/blog/turfway-park/", o: "Turfway Park", art: "mensch", regel: "nein" },
    { n: "AI Horse Picks", s: "AI Horse Picks", u: "https://aihorsepicks.com/", o: "USA", art: "modell", regel: "nein" },
    { n: "FanDuel Research", s: "FanDuel", u: "https://fanduel.com/research/horse-racing/picks", o: "USA", regel: "nein" }
  ],
  de: [
    { n: "Michael Hähn", s: "Wettstar Rennvorschau", u: "https://wettstar.de/rennvorschau/", o: "Dortmund …", art: "mensch", regel: "offen" },
    { n: "Emanuel Goldstein", s: "wette.de", u: "https://www.wette.de/news/pferdewetten-dortmund-18-01-2026-alle-7-rennen-wettscheine-galopp-wetten-tipps/", o: "Dortmund (01/2026)", art: "mensch", regel: "offen" },
    { n: "Turfsport Experten", s: "turfsport.de", u: "https://turfsport.de/galopp/experten-tipps.php", o: "Deutschland", art: "mensch", regel: "offen" },
    { n: "Sport-Welt TV Wett-Check", s: "GaloppOnline", u: "https://galopponline.de/kategorie/wetten/", o: "Krefeld, München …", art: "mensch", regel: "offen" }
  ],
  hk: [
    { n: "Jim McGrath", s: "Racing Post", u: "https://www.racingpost.com/horse-racing-tips/free-tips/hong-kong-view/", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Paul Lally", s: "SEN", u: "https://www.sen.com.au/news/2026/12/01/hong-kong-racing-wednesday-selections-at-happy-valley-02-12", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Tom Wood", s: "SEN", u: "https://www.sen.com.au/news/2026/12/01/hong-kong-racing-wednesday-selections-at-happy-valley-02-12", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Mark McNamara", s: "SEN", u: "https://www.sen.com.au/news/2026/12/01/hong-kong-racing-wednesday-selections-at-happy-valley-02-12", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Nicholas Child", s: "SEN", u: "https://www.sen.com.au/news/2026/12/01/hong-kong-racing-wednesday-selections-at-happy-valley-02-12", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "Racing Insider", s: "racinginsider.com", u: "https://www.racinginsider.com/hong-kong/", o: "Sha Tin, Happy Valley", art: "mensch", regel: "offen" },
    { n: "sha-tin.com", s: "sha-tin.com", u: "https://www.sha-tin.com/tipster.html", o: "Sha Tin, Happy Valley", regel: "offen" },
    { n: "Luke Middlebrook", s: "The Standard", u: "https://www.thestandard.com.hk/hong-kong-racing", o: "Sha Tin, Happy Valley", art: "mensch", regel: "nein" }
  ]
};
