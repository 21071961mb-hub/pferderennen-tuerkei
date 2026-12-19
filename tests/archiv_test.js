// Prüft, dass das kompakte Archiv (tr_archiv.py kompakt) in app.js wieder genau die Pferde-Daten ergibt.
// node tests/archiv_test.js <kompakt.json> <archiv_roh.json>   (beide bleiben auf dem PC)
"use strict";
const fs = require("fs"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "..", "seite", "app.js"), "utf8");
const a = src.indexOf("  var TR_ASCII"), b = src.indexOf("  function archivMischen");
const window = {};
new Function("window", src.slice(a, b))(window);
const K = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const ROH = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const FELDER = K.pf.concat(["id"]);
window.PR_ARCHIV_AUSPACKEN(K);
let n = 0, fehler = 0;
for (const r of K.rennen) {
  const o = ROH.rennen[r.id];
  if (!o) { fehler++; console.log("fehlt im Rohstand", r.id); continue; }
  if (o.p.length !== r.p.length) { fehler++; console.log("Pferdezahl", r.id); continue; }
  r.p.forEach((p, i) => {
    n++;
    for (const f of FELDER) {
      const soll = o.p[i][f] === "" ? undefined : o.p[i][f];
      if (JSON.stringify(p[f]) !== JSON.stringify(soll)) { if (fehler++ < 15) console.log("Abweichung", r.id, i, f, p[f], soll); }
    }
  });
}
console.log(n + " Pferde geprüft, " + fehler + " Abweichungen");
process.exit(fehler ? 1 : 0);
