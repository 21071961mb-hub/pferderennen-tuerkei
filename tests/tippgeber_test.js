// Test der Tipp-Matrix (app.js) und der Tippgeber-Liste (tippgeber.js). Start: node tests/tippgeber_test.js
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
const lies = (f) => fs.readFileSync(path.join(__dirname, "..", "seite", f), "utf8");
const app = lies("app.js"), window = {};
new Function("window", lies("tippgeber.js"))(window);
const a = app.indexOf("  function tippsLesen("), b = app.indexOf("  function tippsSpeichern(");
const c = app.indexOf("  function tippMatrix("), d = app.indexOf("  // ---- automatische Tipps");
assert(a > 0 && b > a && c > b && d > c, "Funktionen in app.js nicht gefunden");
const f = new Function(app.slice(a, b) + app.slice(c, d) + "; return { tippsLesen, tippMatrix };")();

// Eingabe: Reihenfolge bleibt, doppelte Nummern und unlesbare Zeilen fallen weg, ein einzelnes Pferd ist Banko
const t = f.tippsLesen("1: 4-3-6-4\nquatsch\n 2) 7", "us-belmont", "2027-01-01", "A");
assert.deepStrictEqual(t.map((x) => [x.nr, x.p, x.banko]), [[1, [4, 3, 6], []], [2, [7], [7]]]);

// Matrix: Platz je Tippgeber, Anzahl Nennungen, wie oft als Erster; Sortierung nach Nennungen
const tipps = f.tippsLesen("1: 4-3", "b", "d", "A").concat(f.tippsLesen("1: 3-1", "b", "d", "B"), f.tippsLesen("1: 3-4", "b", "d", "C"));
const m = f.tippMatrix([{ nr: 1 }, { nr: 3 }, { nr: 4 }, { nr: "1A" }], tipps);
assert.deepStrictEqual(m.wer, ["A", "B", "C"]);
assert.deepStrictEqual(m.zeilen.map((z) => [z.p.nr, z.platz, z.n, z.erster]),
  [[3, [2, 1, 1], 3, 2], [4, [1, null, 2], 2, 1], [1, [null, 2, null], 1, 0], ["1A", [null, null, null], 0, 0]]);

// Automatische Tipps den Pferden zuordnen: mit Karte zählt der Name (Nummer der Karte), Nichtstarter und Unbekannte fallen weg
const e = app.indexOf("  function pferdKern("), g = app.indexOf("  // Alle automatischen Tipps eines Landes");
assert(e > 0 && g > e, "tgZuordnen nicht gefunden");
const z = new Function(app.slice(e, g) + "; return tgZuordnen;")();
const roh = [{ y: "A", nr: 1, p: [[2, "Waya\u2019s Probe"]] }, { y: "B", nr: 1, p: [[null, "Eins"], [null, "Wayas Probe (IRE)"], [null, "Nur Hier"]] }, { y: "C", nr: 1, p: [[2, ""], [5, ""]] }];
const karte = { p: [{ nr: 1, n: "Eins", st: "nichtstarter" }, { nr: 3, n: "Waya's Probe" }, { nr: 5, n: "F\u00fcnf" }] };
assert.deepStrictEqual(z(roh, karte).tipps.map((x) => [x.y, x.p]), [["A", [3]], ["B", [3]], ["C", [5]]]);
const o = z(roh, null);
assert.deepStrictEqual(o.feld.map((x) => [x.nr, x.n]), [[2, "Waya\u2019s Probe"], [null, "Eins"], [null, "Nur Hier"], [5, ""]]);
assert.deepStrictEqual(o.tipps.map((x) => x.p), [[2], ["Eins", 2, "Nur Hier"], [2, 5]]);

// Liste: jeder Eintrag vollständig, Namen je Land eindeutig, nur https
for (const [land, l] of Object.entries(window.TIPPGEBER)) {
  assert(/^[a-z]{2}$/.test(land) && l.length, land);
  assert.strictEqual(new Set(l.map((x) => x.n)).size, l.length, land + ": Name doppelt");
  l.forEach((x) => assert(x.n && x.s && x.o && /^https:\/\//.test(x.u) && ["nein", "privat", "offen"].includes(x.regel), land + ": " + x.n));
  l.filter((x) => x.auto).forEach((x) => assert.strictEqual(x.regel, "offen", x.n + ": automatisch trotz Verbot")); // nie eine Seite, die es verbietet
}
console.log("Tippgeber-Tests ok:", Object.entries(window.TIPPGEBER).map(([k, l]) => k + " " + l.length).join(", "));
