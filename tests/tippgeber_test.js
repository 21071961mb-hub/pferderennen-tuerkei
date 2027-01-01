// Test der Tipp-Matrix (app.js) und der Tippgeber-Liste (tippgeber.js). Start: node tests/tippgeber_test.js
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
const lies = (f) => fs.readFileSync(path.join(__dirname, "..", "seite", f), "utf8");
const app = lies("app.js"), window = {};
new Function("window", lies("tippgeber.js"))(window);
const a = app.indexOf("  function tippsLesen("), b = app.indexOf("  function tippsSpeichern(");
const c = app.indexOf("  function tippMatrix("), d = app.indexOf("  function tgInit(");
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

// Liste: jeder Eintrag vollständig, Namen je Land eindeutig, nur https
for (const [land, l] of Object.entries(window.TIPPGEBER)) {
  assert(/^[a-z]{2}$/.test(land) && l.length, land);
  assert.strictEqual(new Set(l.map((x) => x.n)).size, l.length, land + ": Name doppelt");
  l.forEach((x) => assert(x.n && x.s && x.o && /^https:\/\//.test(x.u) && ["nein", "privat", "offen"].includes(x.regel), land + ": " + x.n));
}
console.log("Tippgeber-Tests ok:", Object.entries(window.TIPPGEBER).map(([k, l]) => k + " " + l.length).join(", "));
