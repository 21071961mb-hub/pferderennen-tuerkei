// Rechnet bewerte() aus seite/app.js in Node für eine JSON-Datei mit Rennen und gibt die Siegchancen aus.
//   node tests/modell_vergleich.js rennen.json [ids.json] > ergebnis.json
// Der Modell-Teil wird wörtlich aus app.js herausgeschnitten (Index … Plackett-Luce), damit der Vergleich
// mit scripts/modell.py immer gegen den echten Seiten-Code läuft.
"use strict";
var fs = require("fs"), path = require("path");
var app = fs.readFileSync(path.join(__dirname, "..", "seite", "app.js"), "utf8");
var a = app.indexOf("// ------------------------------------------------------------------ Index: Läufe");
var b = app.indexOf("  function klasse(");
if (a < 0 || b < 0) throw new Error("Modell-Teil in app.js nicht gefunden");
var teil = app.slice(a, b);
var R = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
var ids = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3], "utf8")) : null;
var localStorage = { getItem: function () { return null; } };
function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
function mean(a) { return a.length ? a.reduce(function (s, x) { return s + x; }, 0) / a.length : null; }
function bodenBuchst(b) { b = (b || "").toLowerCase(); return b.indexOf("sent") === 0 || b.indexOf("kunst") === 0 || b.indexOf("poly") === 0 ? "S" : b.indexOf("kum") === 0 || b.indexOf("sand") === 0 ? "K" : (b.indexOf("çim") === 0 || b.indexOf("cim") === 0 || b.indexOf("gras") === 0 || b.indexOf("rasen") === 0) ? "Ç" : "?"; }
var alpha = process.env.ALPHA ? +process.env.ALPHA : 100;
var fn = new Function("R", "localStorage", "clamp", "mean", "bodenBuchst", "alpha", "ids",
  teil + "\nCFG.alpha = alpha; var out = {};\n" +
  "R.forEach(function (r) { if (ids && ids.indexOf(r.id) < 0) return; var e = bewerte(r); out[r.id] = e.res.map(function (x) { return [x.p.nr, x.pModell, x.pSieg, x.score]; }); });\nreturn out;");
process.stdout.write(JSON.stringify(fn(R, localStorage, clamp, mean, bodenBuchst, alpha, ids)));
