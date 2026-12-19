// Test der Uhrzeit-Umrechnung aus seite/app.js (node tests/zeit_test.js). Kopiert die Funktionen aus app.js heraus.
"use strict";
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "..", "seite", "app.js"), "utf8");
const a = src.indexOf("  var ZONE = "), b = src.indexOf("  function bisStart(r)");
if (a < 0 || b < 0) throw new Error("Zeit-Funktionen in app.js nicht gefunden");
const esc = (s) => String(s);
const window = { SPRACHE: "tr" };
const f = new Function("esc", "window", src.slice(a, b) + "; return { startMs, zeitTR, zeitHtml, zeitText };")(esc, window);
let fehler = 0;
function gleich(ist, soll, was) { if (ist !== soll) { fehler++; console.log("FEHLER", was, "ist", ist, "soll", soll); } else console.log("ok  ", was, "=", ist); }
// Winter: Berlin UTC+1, Istanbul UTC+3 -> +2 h
gleich(f.zeitTR({ land: "de", d: "2026-12-20", z: "12:00" }), "14:00", "DE Winter 12:00");
gleich(f.zeitText({ land: "de", d: "2026-12-20", z: "10:35" }), "12:35 (yerel 10:35)", "Anzeige DE Winter");
// Sommer: Berlin UTC+2 -> +1 h
gleich(f.zeitTR({ land: "de", d: "2026-07-05", z: "15:10" }), "16:10", "DE Sommer 15:10");
// Tag der Umstellung (29.03.2026, 2:00 -> 3:00): nachmittags schon Sommerzeit
gleich(f.zeitTR({ land: "de", d: "2026-03-29", z: "14:00" }), "15:00", "DE Umstellungstag 14:00");
gleich(f.zeitTR({ land: "de", d: "2026-10-25", z: "14:00" }), "16:00", "DE Rückstellung 14:00");
// Türkei: nur eine Zeit
gleich(f.zeitText({ land: "tr", d: "2026-12-20", z: "17:45" }), "17:45", "TR nur eine Zeit");
gleich(f.zeitText({ d: "2026-12-20", z: "17:45" }), "17:45", "TR ohne land");
// echter Zeitpunkt: 20.12.2026 14:00 İstanbul = 11:00 UTC
gleich(new Date(f.startMs({ land: "tr", d: "2026-12-20", z: "14:00" })).toISOString(), "2026-12-20T11:00:00.000Z", "startMs TR");
gleich(new Date(f.startMs({ land: "de", d: "2026-12-20", z: "12:00" })).toISOString(), "2026-12-20T11:00:00.000Z", "startMs DE");
gleich(f.startMs({ land: "de", d: "2026-12-20", z: "" }), null, "ohne Zeit");
// Hongkong: ganzjährig UTC+8 -> 5 h vor der Türkei
gleich(f.zeitTR({ land: "hk", d: "2026-12-20", z: "12:30" }), "07:30", "HK 12:30");
gleich(f.zeitText({ land: "hk", d: "2026-12-16", z: "19:15" }), "14:15 (yerel 19:15)", "Anzeige HK Abend");
gleich(new Date(f.startMs({ land: "hk", d: "2026-12-20", z: "12:30" })).toISOString(), "2026-12-20T04:30:00.000Z", "startMs HK");
console.log(fehler ? fehler + " Fehler" : "Alle Zeit-Tests ok");
process.exit(fehler ? 1 : 0);
