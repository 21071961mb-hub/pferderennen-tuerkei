// Prüft an erfundenen Rennen, dass die schnelle Rechnung (Halbierungssuche, genauer Ø Platz) dasselbe liefert wie die einfache.
"use strict";
const fs = require("fs"), path = require("path"), assert = require("assert");
const app = fs.readFileSync(path.join(__dirname, "..", "seite", "app.js"), "utf8");
const teil = app.slice(app.indexOf("// ------------------------------------------------------------------ Index: Läufe"), app.indexOf("  function klasse("));
let s = 7; const z = (n) => (s = (s * 16807) % 2147483647) % n;
const R = [];
for (let t = 0; t < 60; t++) for (let k = 0; k < 4; k++) {
  const n = 5 + z(8), d = new Date(Date.UTC(2026, 0, 1 + t)).toISOString().slice(0, 10), pl = [...Array(n).keys()].sort(() => z(3) - 1);
  R.push({ id: t + "-" + k, d, b: "x", boden: ["Kum", "Çim"][z(2)], dist: 1200 + 200 * z(4), erg: 1,
    p: pl.map((x, i) => ({ id: "p" + z(150), nr: i + 1, box: i + 1, kg: 50 + z(10), j: "J" + z(20), t: "T" + z(25), pl: x + 1, zs: 70 + z(900) / 10, gy: 1 + z(300) / 10 })) });
}
const hilfen = `function clamp(x,a,b){return Math.max(a,Math.min(b,x));} function mean(a){return a.length?a.reduce((s,x)=>s+x,0)/a.length:null;} function bodenBuchst(b){return b==="Kum"?"K":"Ç";}`;
const aus = new Function("R", "localStorage", hilfen + teil + `
  var fehler = 0, tiefe = 0;
  R.forEach(function (r) {
    r.p.forEach(function (p) {
      [LAEUFE[p.id], PERS[p.j], PERS[p.t]].forEach(function (l) {
        if (JSON.stringify(vorher(l, r.d)) !== JSON.stringify((l || []).filter(function (x) { return x.d < r.d; }))) fehler++;
      });
      var h = (PERS[p.j] || []).filter(function (x) { return x.d < r.d; }), soll = (h.filter(function (x) { return x.pl === 1; }).length + BASIS_SIEG * 8) / (h.length + 8);
      if (Math.abs(quoteVor(PERS[p.j], r.d) - soll) > 1e-12) fehler++;
    });
    var a = bewerte(r), b = bewerte(r, true);
    a.res.forEach(function (x, i) {
      if (x.pSieg !== b.res[i].pSieg || x.rang !== b.res[i].rang) fehler++;
      var sim = x.pPos.reduce(function (s, q, k) { return s + q * (k + 1); }, 0);
      tiefe = Math.max(tiefe, Math.abs(sim - x.erw));
    });
  });
  return [fehler, tiefe];`)(R, { getItem: () => null });
assert.strictEqual(aus[0], 0, aus[0] + " Abweichungen");
assert(aus[1] < 0.35, "Ø Platz weicht zu stark von der Simulation ab: " + aus[1]);
console.log("Schnelle Rechnung ok (" + R.length + " Rennen, größter Unterschied Ø Platz zur Simulation " + aus[1].toFixed(3) + ")");
