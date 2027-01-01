/* Pferderennen-Statistik Türkei – alles wird im Browser aus window.DATEN berechnet.
   Türkei kommt aus zwei Quellen: TJK-Dateien (window.DATEN, von Hand) und yenibeygir.com (automatisch alle 3 Stunden,
   window.TR_AKTUELL bzw. inhalt/tr.bin). Beim Start werden beide zusammengeführt; TJK hat Vorrang. */
(function () {
  "use strict";
  // Schlüssel je Salt nur einmal berechnen (die Hülle hat ihn meist schon: huelle.html PR_KEY)
  var SCHL = {};
  function schluessel(salt, code) {
    if (window.PR_KEY) return window.PR_KEY(salt, code);
    var k = code + "|" + Array.prototype.join.call(salt, ",");
    return SCHL[k] = SCHL[k] || crypto.subtle.importKey("raw", new TextEncoder().encode(code), "PBKDF2", false, ["deriveKey"]).then(function (x) {
      return crypto.subtle.deriveKey({ name: "PBKDF2", salt: salt, iterations: 600000, hash: "SHA-256" }, x, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
    });
  }
  function entschl(b, code) {
    if (b[0] !== 70 || b[1] !== 66 || b[2] !== 49) return Promise.reject(new Error("format"));
    var salt = b.slice(3, 19), iv = b.slice(19, 31), ct = b.slice(31);
    return schluessel(salt, code).then(function (key) { return crypto.subtle.decrypt({ name: "AES-GCM", iv: iv }, key, ct); }).then(function (plain) {
      return new Response(new Blob([plain]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    });
  }
  function zugangscode() { try { return sessionStorage.getItem("pr-z") || localStorage.getItem("pr-zugang"); } catch (e) { return null; } }

  // yenibeygir-Rennen in window.DATEN einfügen. Gleiches Rennen = gleiche Bahn + Datum + Nr (oder gleiche id).
  // Gibt es das Rennen schon aus den TJK-Dateien, bleibt es; fehlen dort die Ergebnisse, werden sie ergänzt.
  function trMischen(T) {
    var D0 = window.DATEN;
    if (!T || !T.rennen || !T.rennen.length || !D0) return;
    var da = {};
    D0.rennen.forEach(function (r) { if (!r.yb) { da[r.id] = r; da[r.b + "|" + r.d + "|" + r.nr] = r; } });
    D0.rennen = D0.rennen.filter(function (r) { return !r.yb; });
    T.rennen.forEach(function (r) {
      var tjk = da[r.id] || da[r.b + "|" + r.d + "|" + r.nr];
      if (!tjk) { r.yb = 1; D0.rennen.push(r); return; }
      // TJK kürzt manchmal mehrdeutig ("S.ÇELİK" für Salih und Serhat Çelik): vollen Namen von yenibeygir übernehmen
      var yp = {}, ynr = {}; r.p.forEach(function (p) { yp[p.id] = p; if (p.nr) ynr[p.nr] = p; });
      tjk.p.forEach(function (p) {
        var q = yp[p.id] || (p.nr && ynr[p.nr]); if (!q) return;  // Pferde-id kann abweichen (ü/ue), dann Startnummer
        ["j", "t"].forEach(function (f) { if (q[f] && p[f] && q[f] !== p[f] && personPasst(p[f], q[f])) p[f] = q[f]; });
        if (q.o && !p.o) p.o = q.o; // Besitzer (für Ranglisten) nur bei yenibeygir
      });
      if (!tjk.erg && !r.erg && r.vorl) tjk.vorl = r.vorl; // ⏳ vorläufiger Einlauf, nur Anzeige
      if (!tjk.erg && r.erg) {
        var ip = {}; r.p.forEach(function (p) { ip[p.id] = p; });
        tjk.p.forEach(function (p) { var q = ip[p.id]; if (!q) return; ["pl", "st", "ab", "zs", "gy"].forEach(function (k) { if (q[k] != null && p[k] == null) p[k] = q[k]; }); });
        tjk.erg = tjk.p.some(function (p) { return p.pl != null; }) ? 1 : 0;
      }
    });
    D0.rennen.sort(function (a, b) { return (a.d + a.b + (a.z || "")).localeCompare(b.d + b.b + (b.z || "")); });
    D0.namen = D0.namen || {};
    Object.keys(T.namen || {}).forEach(function (k) { if (!D0.namen[k]) D0.namen[k] = T.namen[k]; });
    D0.trStand = T.stand;
    D0.trLive = T.live_stand;
    D0.pruefung = T.pruefung || {};
  }
  // Jahres-Archiv (inhalt/tr_archiv.bin, einmalig nachgeladen, ändert sich nicht) unter die aktuellen Rennen legen.
  // Gleiche Rennen-ID: der aktuelle Stand gewinnt.
  // wie pferd_id in tr_aktuell.py: "ŞAHİN BEY (USA)" -> "sahin-bey"
  var TR_ASCII = { "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "Ç": "C", "Ğ": "G", "İ": "I", "Ö": "O", "Ş": "S", "Ü": "U", "â": "a", "î": "i", "û": "u", "Â": "A", "Î": "I", "Û": "U" };
  function pferdId(n) {
    var s = String(n || "").trim().replace(/\s*\([A-Z]{2,3}\)\s*$/, "").replace(/[çğıöşüÇĞİÖŞÜâîûÂÎÛ]/g, function (c) { return TR_ASCII[c]; }).toLowerCase();
    s = s.normalize("NFKD").replace(/[^\x00-\x7f]/g, "");
    return s.replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }
  window.PR_PFERD_ID = pferdId; // für Tests
  // Archiv-Format 2: Pferde als Listen (Reihenfolge in A.pf) -> wieder Objekte wie in tr.bin
  function archivAuspacken(A) {
    if (A.archiv !== 2 || !A.pf) return A;
    var F = A.pf;
    A.rennen.forEach(function (r) {
      r.p = r.p.map(function (z) { var p = {}; for (var i = 0; i < z.length; i++) if (z[i] != null) p[F[i]] = z[i]; p.id = pferdId(p.n); return p; });
    });
    A.archiv = 1;
    return A;
  }
  window.PR_ARCHIV_AUSPACKEN = archivAuspacken; // für Tests
  function archivMischen(T, A) {
    if (!A || !A.rennen || !A.rennen.length) return T;
    archivAuspacken(A);
    T = T || { rennen: [], namen: {} };
    var da = {}; T.rennen.forEach(function (r) { da[r.id] = 1; });
    var neu = A.rennen.filter(function (r) { return !da[r.id]; });
    T.rennen = neu.concat(T.rennen);
    T.namen = T.namen || {};
    Object.keys(A.namen || {}).forEach(function (k) { if (!T.namen[k]) T.namen[k] = A.namen[k]; });
    T.archiv = { von: A.von, bis: A.bis, n: neu.length };
    return T;
  }
  function binLaden(datei, code) { // PR_HOLEN (huelle.html) nimmt unveränderte Dateien aus dem Speicher des Browsers
    var roh = window.PR_HOLEN ? window.PR_HOLEN(datei) : fetch("inhalt/" + datei, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error("http"); return r.arrayBuffer(); });
    return roh.then(function (x) { return entschl(new Uint8Array(x), code); }).then(function (t) { return JSON.parse(t); });
  }
  // Gegenprüfung aus pruef.bin (tr_check.py --pc): ✓/⚠ je Rennen und AGF der 2. Quelle, nur wo noch keine AGF da ist
  function pruefMischen(P) {
    var D0 = window.DATEN;
    if (!P || !D0) return;
    D0.pruefung = Object.assign({}, D0.pruefung || {}, P.pruefung || {});
    D0.pruefStand = P.stand;
    var ag = P.agf || {};
    D0.rennen.forEach(function (r) {
      var x = ag[r.id]; if (!x || r.erg) return;
      r.p.forEach(function (p) { if (p.agf == null && p.nr != null && x[p.nr] != null) p.agf = x[p.nr]; });
    });
  }
  // Laden in zwei Schritten: 1. aktuelle Rennen aller Länder -> Seite zeigen. 2. Jahres-Archiv (groß) -> neu rechnen.
  // Ohne Internet/Code (lokale Vorschau) stecken alle Daten schon in der Seite.
  var ARCHIV_LAEDT = false, FEHLT = [];
  function allesLaden() {
    var T = window.TR_AKTUELL || null, code = zugangscode();
    if (location.protocol === "file:" || !window.fetch || !code || !window.crypto || !crypto.subtle || !window.DecompressionStream) {
      trMischen(archivMischen(T, window.TR_ARCHIV || null)); deMischen(window.DE_AKTUELL || null); deMischen(window.HK_AKTUELL || null, "hk"); deMischen(window.US_AKTUELL || null, "us"); haupt(); return;
    }
    function hol(datei, name) { return binLaden(datei, code).catch(function () { if (name) FEHLT.push(name); return null; }); }
    Promise.all([hol("tr.bin", "Türkei"), hol("de.bin", "Deutschland"), hol("hk.bin", "Hongkong"), hol("pruef.bin"), hol("us.bin")]).then(function (x) {
      T = x[0] || T;
      deMischen(x[1] || window.DE_AKTUELL || null); deMischen(x[2] || window.HK_AKTUELL || null, "hk"); deMischen(x[4] || window.US_AKTUELL || null, "us");
      trMischen(T); pruefMischen(x[3]);
      ARCHIV_LAEDT = true; haupt(); ladeHinweis();
      // erst zeichnen lassen, dann das Archiv holen
      setTimeout(function () {
        hol("tr_archiv.bin", "Jahres-Archiv").then(function (A) {
          ARCHIV_LAEDT = false;
          if (A) { trMischen(archivMischen(T, A)); pruefMischen(x[3]); neustart(); }
          ladeHinweis();
        });
      }, 30);
    });
  }
  function ladeHinweis() {
    var e = document.getElementById("ladeInfo"); if (!e) return;
    var s = ARCHIV_LAEDT ? ["⏳ Das Jahres-Archiv lädt noch. Prognosen und Statistiken sind bis dahin vorläufig."] : FEHLT.length ? ["⚠ Nicht geladen:", " " + FEHLT.join(", ") + ". ", "Bitte Internet prüfen und Seite neu laden."] : [];
    e.innerHTML = s.map(function (x) { return "<span>" + x + "</span>"; }).join(""); e.style.display = s.length ? "" : "none";
  }
  // Seite mit neuen Daten (Archiv) oder anderem Land neu aufbauen, ohne sie neu zu laden. Reiter und Renntag stehen im Hash,
  // die Eingaben im offenen Reiter werden übernommen.
  function neustart() {
    var y = window.scrollY, werte = {}, fokus = document.activeElement && document.activeElement.id;
    document.querySelectorAll("main > section:not(.sec-hidden) select[id], main > section:not(.sec-hidden) input[id]").forEach(function (e) { if (e.type !== "range") werte[e.id] = e.value; });
    document.querySelectorAll("main *").forEach(function (e) { e.onchange = e.onclick = e.oninput = null; }); // alte Rechnung nicht mehr aufrufen
    haupt();
    Object.keys(werte).forEach(function (id) {
      var e = document.getElementById(id); if (!e || e.value === werte[id]) return;
      if (e.tagName === "SELECT" && !Array.prototype.some.call(e.options, function (o) { return o.value === werte[id]; })) return;
      e.value = werte[id]; if (e.onchange) e.onchange(); else if (e.oninput) e.oninput();
    });
    if (fokus && document.getElementById(fokus)) document.getElementById(fokus).focus({ preventScroll: true });
    window.scrollTo(0, y);
  }

  // Personen-Schlüssel wie in seite_bauen.py: erster Buchstabe + "." + Nachname (groß)
  function pkey(n) {
    n = String(n || "").replace(/^Am\.\s*/i, "").replace(/\s+(Jr\.?|AP|APR)$/i, "").trim().toLocaleUpperCase("tr");
    if (!n) return "";
    var t = n.split(/[.\s]+/).filter(Boolean); return n[0] + "." + t[t.length - 1];
  }
  // USA: Namen kommen als Anfangsbuchstaben + Nachname ("K A Demasi"). Ganzer Name als Schlüssel, sonst würden verschiedene
  // Personen mit gleichem Nachnamen eine
  function pkeyUs(n) { return String(n || "").replace(/[.,]/g, " ").replace(/\s+/g, " ").trim().toUpperCase(); }
  function slugDe(s) { return String(s || "").toLowerCase().replace(/\s*\([a-z]{2,3}\)\s*$/, "").replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  // Länder: Flagge, Name, Währung, Zeitzone, Quelle. Neues Land = hier eintragen + inhalt/<land>.bin
  var LAENDER = ["tr", "de", "hk", "us"];
  var LINFO = {
    tr: { f: "🇹🇷", n: { de: "Türkei", tr: "Türkiye", en: "Turkey" }, w: "TL", zone: "Europe/Istanbul" },
    de: { f: "🇩🇪", n: { de: "Deutschland", tr: "Almanya", en: "Germany" }, w: "€", zone: "Europe/Berlin", quelle: "deutscher-galopp.de" },
    hk: { f: "🇭🇰", n: { de: "Hongkong", tr: "Hong Kong", en: "Hong Kong" }, w: "HK$", zone: "Asia/Hong_Kong", quelle: "racing.hkjc.com" },
    us: { f: "🇺🇸", n: { de: "USA", tr: "ABD", en: "USA" }, w: "$", zone: "America/New_York", quelle: "SportStatsAPI" } // Zone je Bahn: r.tz
  };
  function lFlagge(l) { return (LINFO[l] || {}).f || ""; }
  function lName(l) { var x = LINFO[l]; return x ? x.f + " " + (x.n[window.SPRACHE] || x.n.de) : l; }
  function lWaehr(l) { return (LINFO[l] || LINFO.tr).w; }
  function rennLabel(r) { return !r.land || r.land === "tr" ? (r.nr || "") + ". Koşu" : ({ en: "Race ", tr: "Koşu " }[window.SPRACHE] || "Rennen ") + (r.nr || ""); }
  // Auslandsrennen (deutscher-galopp.de, racing.hkjc.com) in das Format von window.DATEN bringen, damit alle Reiter sie kennen
  function deMischen(E, land) {
    land = land || "de";
    var D0 = window.DATEN;
    if (!E || !E.rennen || !D0) return;
    D0.namen = D0.namen || {};
    D0.rennen = D0.rennen.filter(function (r) { return r.land !== land; });
    E.rennen.forEach(function (r) {
      var feld = r.p.slice().sort(function (a, b) { return (a.pl || 99) - (b.pl || 99); }), kum = 0;
      var pf = r.p.map(function (p) {
        var j = land === "us" ? pkeyUs(p.j) : pkey(p.j), t = land === "us" ? pkeyUs(p.t) : pkey(p.t);
        if (j && !D0.namen[j]) D0.namen[j] = String(p.j).replace(/^Am\.\s*/i, "");
        if (t && !D0.namen[t]) D0.namen[t] = p.t;
        var o = { id: land + "-" + slugDe(p.n), n: p.n, nr: p.nr, box: p.box, a: p.a, kg: p.kg, j: j, t: t, o: p.o, hp: p.gag || p.rtg, gy: p.q, pl: p.pl, ausr: p.ausr, erl: p.erl, gw: p.gw, zs: land === "de" ? undefined : p.zs, ml: p.ml, v: land === "us" ? p.v : undefined };
        if ((land === "hk" || land === "us") && p.ab != null && p.pl) o.ab = p.ab; // HKJC: LBW ist schon der Abstand zum Sieger; USA: in us_aktuell.py summiert
        if (p.st && !p.pl) o.st = "nichtstarter";
        Object.keys(o).forEach(function (k) { if (o[k] == null || o[k] === "") delete o[k]; });
        return o;
      });
      // Abstand: auf deutscher-galopp.de zum Vordermann -> kumuliert wie bei TJK
      if (land === "de") feld.forEach(function (p) { if (p.pl > 1 && p.ab != null) { kum += p.ab; var q = pf[r.p.indexOf(p)]; q.ab = Math.round(kum * 100) / 100; } });
      D0.rennen.push({ id: r.id, land: land, d: r.d, b: land + "-" + (r.b || slugDe(r.bahn)), bn: r.bahn, z: r.z, nr: r.nr, tz: r.tz, name: r.name, kat: r.kat, dist: r.dist, boden: r.boden,
        preis: r.preis, zs: r.zeit_s, src: r.src, prog: r.p.some(function (p) { return p.box; }) ? 1 : 0, erg: r.erg ? 1 : 0, vorl: r.erg ? undefined : r.vorl, p: pf });
    });
    D0.rennen.sort(function (a, b) { return (a.d + a.b + (a.z || "")).localeCompare(b.d + b.b + (b.z || "")); });
    D0[land + "Stand"] = E.stand;
    D0[land + "Live"] = E.live_stand;
    if (land === "us") { D0.usPlan = E.plan || []; D0.usErg = E.ergebnisse; }
  }
  // Personen-Schlüssel vereinheitlichen. TJK liefert Kürzel ("M.S.ÇELİK", "MÜS.ÇELİK", "E.CANKILIÇ"),
  // yenibeygir volle Namen ("MEHMET SALİH ÇELİK"). Ein Kürzel wird nur dann einem Namen zugeordnet, wenn genau
  // ein passender Kandidat existiert (gleicher Nachname, gleich viele Vornamen, jeder Vorname beginnt mit dem Kürzel).
  // Früher galt "erster Buchstabe + Nachname" – dabei wurden z. B. Mehmet, Müslüm und Mehmet Salih Çelik eine Person.
  function personTeile(k) {
    k = k.replace(/\([^)]*\)/g, " ").replace(/\s+/g, " ").trim(); // Zusatz in Klammern ("ONUR (FİLİTOĞLU) YILDIZ") ist kein Vorname
    if (k.indexOf(".") >= 0) { var a = k.split(".").map(function (x) { return x.trim(); }).filter(Boolean); return { voll: false, nach: a[a.length - 1], vor: a.slice(0, -1) }; }
    var w = k.split(/\s+/).filter(Boolean); return { voll: true, nach: w[w.length - 1], vor: w.slice(0, -1) };
  }
  // passt das Kürzel a ("M.S.ÇELİK") zum Namen b ("MEHMET SALİH ÇELİK")?
  function personPasst(a, b) {
    var x = personTeile(a), y = personTeile(b);
    if (x.nach !== y.nach || x.vor.length !== y.vor.length || x.voll) return false;
    for (var i = 0; i < x.vor.length; i++) if (y.vor[i].indexOf(x.vor[i]) !== 0) return false;
    return true;
  }
  function personZuordnung(keys) {
    var info = {}, proNach = {};
    keys.forEach(function (k) { var t = personTeile(k); info[k] = t; (proNach[t.nach] = proNach[t.nach] || []).push(k); });
    var map = {};
    keys.forEach(function (k) {
      var a = info[k]; if (a.voll || !a.vor.length) return;
      var kand = proNach[a.nach].filter(function (c) {
        var b = info[c]; if (c === k || b.vor.length !== a.vor.length) return false;
        for (var i = 0; i < a.vor.length; i++) if (b.vor[i].indexOf(a.vor[i]) !== 0) return false;
        return b.voll || b.vor.join("").length > a.vor.join("").length;
      });
      var voll = kand.filter(function (c) { return info[c].voll; });
      if (voll.length === 1) map[k] = voll[0];
      else if (!voll.length && kand.length === 1) map[k] = kand[0];
    });
    Object.keys(map).forEach(function (k) { var z = map[k], n = 0; while (map[z] && n++ < 5) z = map[z]; map[k] = z; });
    return map;
  }
  function personenVereinheitlichen(D) {
    ["j", "t"].forEach(function (f) {
      var ks = {}, alt = "_" + f; // Zuordnung immer vom gelieferten Namen aus: mit dem Archiv kann ein Kürzel mehrdeutig werden
      D.rennen.forEach(function (r) { if (r.land && r.land !== "tr") return; r.p.forEach(function (p) { if (p[alt]) { p[f] = p[alt]; delete p[alt]; } if (p[f]) ks[p[f]] = 1; }); });
      var map = personZuordnung(Object.keys(ks));
      D.rennen.forEach(function (r) { if (r.land && r.land !== "tr") return; r.p.forEach(function (p) { if (map[p[f]]) { p[alt] = p[f]; p[f] = map[p[f]]; } }); });
    });
  }
  window.PR_PERSON_ZUORDNUNG = personZuordnung; // für Tests

  var RK_LAUF = 0; // laufende Rückrechnung (eine neue bricht die alte ab)
  function haupt() {
  RK_LAUF++;
  personenVereinheitlichen(window.DATEN);
  var D = window.DATEN, ALLE = D.rennen, NAMEN = D.namen || {};
  ALLE.forEach(function (r) { if (!r.land) r.land = "tr"; });
  var LAND = ""; try { LAND = localStorage.getItem("pr-land") || ""; } catch (e) {}
  if (LAND && !ALLE.some(function (r) { return r.land === LAND; })) LAND = "";
  var R = LAND ? ALLE.filter(function (r) { return r.land === LAND; }) : ALLE;
  var FLAGGE = {}; LAENDER.forEach(function (l) { FLAGGE[l] = lFlagge(l); });
  var $ = function (id) { return document.getElementById(id); };
  var BAHNEN = [["istanbul", "İstanbul (Veliefendi)"], ["ankara", "Ankara"], ["izmir", "İzmir"], ["adana", "Adana"],
    ["bursa", "Bursa"], ["kocaeli", "Kocaeli"], ["antalya", "Antalya"], ["elazig", "Elazığ"],
    ["diyarbakir", "Diyarbakır"], ["sanliurfa", "Şanlıurfa"]];
  var BAHN_NAME = {}, BAHN_LAND = {}; BAHNEN.forEach(function (b) { BAHN_NAME[b[0]] = b[1]; BAHN_LAND[b[0]] = "tr"; });
  ALLE.forEach(function (r) { if (!BAHN_NAME[r.b]) { BAHN_NAME[r.b] = r.bn; BAHNEN.push([r.b, r.bn]); } BAHN_LAND[r.b] = r.land; });
  if (LAND) BAHNEN = BAHNEN.filter(function (b) { return BAHN_LAND[b[0]] === LAND; });

  // ------------------------------------------------------------------ Hilfen
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pct(x, d) { return x == null || isNaN(x) ? "–" : (100 * x).toFixed(d == null ? 1 : d) + " %"; }
  function fmtD(d) { var p = d.split("-"); return p[2] + "." + p[1] + "." + p[0]; }
  var WT = window.WOCHENTAGE || ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];
  function wtag(d) { return WT[new Date(d + "T12:00:00").getDay()]; }
  function name(k) { return NAMEN[k] || k || "–"; }
  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
  function mean(a) { return a.length ? a.reduce(function (s, x) { return s + x; }, 0) / a.length : null; }
  function zeitTxt(s) { if (!s) return "–"; var m = Math.floor(s / 60), r = (s - 60 * m).toFixed(2); return m + ":" + (r < 10 ? "0" : "") + r; }
  function bodenBuchst(b) { b = (b || "").toLowerCase(); return b.indexOf("sent") === 0 || b.indexOf("kunst") === 0 || b.indexOf("poly") === 0 ? "S" : b.indexOf("kum") === 0 || b.indexOf("sand") === 0 ? "K" : (b.indexOf("çim") === 0 || b.indexOf("cim") === 0 || b.indexOf("gras") === 0 || b.indexOf("rasen") === 0) ? "Ç" : "?"; }
  function opt(sel, liste, wert) {
    sel.innerHTML = liste.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (o[2] ? " disabled" : "") + ">" + esc(o[1]) + "</option>"; }).join("");
    if (wert != null && liste.some(function (o) { return o[0] === wert && !o[2]; })) sel.value = wert;
  }
  function sortierbar(tab) {
    var ths = tab.querySelectorAll("th");
    ths.forEach(function (th, i) {
      th.addEventListener("click", function () {
        var tb = tab.tBodies[0], rows = Array.prototype.slice.call(tb.rows);
        var auf = th.dataset.s !== "auf"; ths.forEach(function (x) { delete x.dataset.s; }); th.dataset.s = auf ? "auf" : "ab";
        rows.sort(function (a, b) {
          var x = a.cells[i].dataset.v != null ? a.cells[i].dataset.v : a.cells[i].textContent;
          var y = b.cells[i].dataset.v != null ? b.cells[i].dataset.v : b.cells[i].textContent;
          var nx = parseFloat(x), ny = parseFloat(y);
          var c = (!isNaN(nx) && !isNaN(ny)) ? nx - ny : String(x).localeCompare(String(y), "tr");
          return auf ? c : -c;
        });
        rows.forEach(function (r) { tb.appendChild(r); });
      });
    });
  }
  function tabelle(kopf, zeilen) {
    return '<table><thead><tr>' + kopf.map(function (k) { return '<th class="' + (k[1] || "") + '">' + k[0] + "</th>"; }).join("") +
      "</tr></thead><tbody>" + zeilen.join("") + "</tbody></table>";
  }
  function td(v, sortWert, cls) { return '<td' + (cls ? ' class="' + cls + '"' : "") + (sortWert != null ? ' data-v="' + sortWert + '"' : "") + ">" + v + "</td>"; }

  // ------------------------------------------------------------------ Index: Läufe je Pferd und Person
  var LAEUFE = {}, PERS = {};
  R.forEach(function (r) {
    if (!r.erg) return;
    var n = r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length;
    r.p.forEach(function (p) {
      if (p.st === "nichtstarter" || p.pl == null) return;
      var l = { d: r.d, b: r.b, boden: r.boden, dist: r.dist, pl: p.pl, n: n, zs: p.zs, gy: p.gy, j: p.j, t: p.t, nr: p.nr, kg: p.kg, rid: r.id };
      (LAEUFE[p.id] = LAEUFE[p.id] || []).push(l);
      [p.j, p.t].forEach(function (k) { if (k) (PERS[k] = PERS[k] || []).push(l); });
    });
  });
  Object.keys(LAEUFE).forEach(function (k) { LAEUFE[k].sort(function (a, b) { return a.d < b.d ? -1 : 1; }); });
  var BASIS_SIEG = (function () { var s = 0, n = 0; R.forEach(function (r) { if (r.erg) { n += r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length; s += 1; } }); return n ? s / n : 0.1; })();

  // Listen sind nach Datum sortiert -> Grenze per Halbierung suchen statt jedes Mal alles zu filtern
  Object.keys(PERS).forEach(function (k) { PERS[k].sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : 0; }); });
  function anzahlVor(liste, d) { var a = 0, b = liste.length; while (a < b) { var m = (a + b) >> 1; if (liste[m].d < d) a = m + 1; else b = m; } return a; }
  function vorher(liste, d) { return liste ? liste.slice(0, anzahlVor(liste, d)) : []; }
  function quoteVor(liste, d) { // geglättete Siegquote vor diesem Tag (wenig Daten -> nahe am Durchschnitt)
    if (!liste) return BASIS_SIEG;
    if (!liste.siege) { var s = [0]; liste.forEach(function (l, i) { s.push(s[i] + (l.pl === 1 ? 1 : 0)); }); liste.siege = s; }
    var n = anzahlVor(liste, d);
    return (liste.siege[n] + BASIS_SIEG * 8) / (n + 8);
  }

  // ------------------------------------------------------------------ Modell (Gagnant-Matrix + Markt)
  var STANDARD = { wForm: 25, wBox: 20, wSpeed: 20, wBoden: 15, wPers: 20, wGew: 10, alpha: 50, tau: 10 }; // Modell v2 ab 19.12.2026 (scripts/modell.py MODELL_VERSIONEN)
  var CFG = Object.assign({}, STANDARD);
  try { Object.assign(CFG, JSON.parse(localStorage.getItem("pr-modell2") || "{}")); } catch (e) {}
  // Modell ↔ Markt: ein gekoppelter Regler, zeigt beide Anteile (z. B. „70 ↔ 30“ = 70 % Modell, 30 % AGF/Quote)
  function reglerText(k, v) { return k === "alpha" ? (+v) + " ↔ " + (100 - v) : String(v); }
  var REGLER = [["wForm", "1. Form & Formkurve", 0, 40], ["wBox", "2. Startbox (Draw)", 0, 40], ["wSpeed", "3. Speed (Bestzeit)", 0, 40],
    ["wBoden", "4. Boden & Distanz", 0, 40], ["wPers", "5. Jockey & Trainer", 0, 40], ["wGew", "6. Gewicht & HP", 0, 40],
    ["alpha", "Modell ↔ Markt (%)", 0, 100], ["tau", "Streuung (klein = mutiger)", 2, 15]];

  function formListe(p, r) {
    // Formzeile TJK „Son 6 Yarış“: Buchstabe = Bahn (S/K/Ç), Ziffer = Platz (0 = 10. oder schlechter), rechts = jüngster Start
    var out = [];
    if (p.form) {
      var re = /([SKÇ])(\d)/g, m;
      while ((m = re.exec(p.form))) out.push({ b: m[1], pl: m[2] === "0" ? 10 : +m[2], quelle: "f" });
    } else {
      vorher(LAEUFE[p.id], r.d).forEach(function (l) { out.push({ b: bodenBuchst(l.boden), pl: l.pl, n: l.n, dist: l.dist, quelle: "h" }); });
    }
    return out; // alt -> neu
  }
  function platzPunkte(pl) { return clamp(11 - pl, 1, 10); }

  function bewerte(r, nurRang) { // nurRang: ohne die Platz-Simulation (Rückprüfung braucht nur Reihenfolge und Siegchance)
    var n = r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length;
    var feld = r.p.filter(function (p) { return p.st !== "nichtstarter"; });
    var bb = bodenBuchst(r.boden);
    var kgs = feld.map(function (p) { return p.kg; }).filter(Boolean), kgM = mean(kgs);
    var hps = feld.map(function (p) { return p.hp; }).filter(Boolean), hpM = mean(hps);
    // Speed: beste Zeit auf dieser Distanz (Programm) oder aus unseren Daten (gleiche Distanz, gleicher Boden)
    feld.forEach(function (p) {
      var z = p.bz || null;
      vorher(LAEUFE[p.id], r.d).forEach(function (l) { if (l.dist === r.dist && bodenBuchst(l.boden) === bb && l.zs && (!z || l.zs < z)) z = l.zs; });
      p._z = z;
    });
    var zeiten = feld.map(function (p) { return p._z; }).filter(Boolean).sort(function (a, b) { return a - b; });
    var handikap = /handikap|ausgleich|handicap/i.test((r.kat || "") + " " + (r.land === "hk" || r.land === "us" ? r.name || "" : ""));
    var markt = feld.map(function (p) { return p.agf != null ? p.agf / 100 : null; });
    var marktArt = "AGF";
    if (markt.every(function (x) { return x == null; })) {
      markt = feld.map(function (p) { return p.gy ? 1 / p.gy : null; }); marktArt = r.land === "hk" ? "Win-Quote (HKJC)" : r.land === "de" || r.land === "us" ? "Siegquote" : "Ganyan";
      // USA: vor dem Rennen gibt es keine Quoten, aber oft die Morning Line (Quotenschätzung der Bahn)
      if (r.land === "us" && markt.every(function (x) { return x == null; })) { markt = feld.map(function (p) { return p.ml ? 1 / p.ml : null; }); marktArt = "Morning Line"; }
      if (markt.every(function (x) { return x == null; })) { markt = feld.map(function () { return null; }); marktArt = null; }
    }
    var ms = markt.reduce(function (s, x) { return s + (x || 0); }, 0);
    var res = feld.map(function (p, i) {
      var f = formListe(p, r), neu = f.slice(-3).reverse(), fehlt = [];
      // 1 Form
      var sForm;
      if (!neu.length) { sForm = 5; fehlt.push("keine Form (Debüt?)"); }
      else {
        var w = [0.5, 0.3, 0.2], sw = 0, sv = 0;
        neu.forEach(function (x, k) { sw += w[k]; sv += w[k] * platzPunkte(x.pl); });
        sForm = sv / sw;
        if (neu.length >= 3 && neu[0].pl < neu[1].pl && neu[1].pl < neu[2].pl) sForm += 0.7; // Trend nach oben
        if (neu.length >= 2 && neu[0].pl > neu[1].pl + 3) sForm -= 0.5; // Abbau
      }
      if (p.kgs != null) { if (p.kgs > 90) sForm -= 1.5; else if (p.kgs > 60) sForm -= 0.8; }
      sForm = clamp(sForm, 1, 10);
      // 2 Box
      var sBox = 6;
      if (p.box && n > 1) {
        var rel = (p.box - 1) / (n - 1);
        sBox = r.dist <= 1400 ? 9.5 - 5 * rel : r.dist <= 1900 ? 8.5 - 3 * rel : 7.5 - 1.5 * rel;
      } else fehlt.push("keine Box");
      // 3 Speed
      var sSpeed = 5;
      if (p._z && zeiten.length > 1) {
        var rang = zeiten.indexOf(p._z);
        sSpeed = 10 - 5 * rang / (zeiten.length - 1);
        var abst = p._z - zeiten[0]; if (abst > 3) sSpeed -= 1;
      } else if (p._z) sSpeed = 8; else fehlt.push("keine Bestzeit");
      // 4 Boden & Distanz (K.O.-Filter)
      var aufB = f.filter(function (x) { return x.b === bb; }), sBoden = 5, ko = false;
      if (aufB.length) {
        sBoden = mean(aufB.map(function (x) { return platzPunkte(x.pl); }));
        if (aufB.length >= 2) sBoden += 0.5;
        if (aufB.length >= 3 && aufB.every(function (x) { return x.pl >= 8; })) ko = true;
      } else fehlt.push("keine Starts auf " + (r.boden || "diesem Boden"));
      var aufD = vorher(LAEUFE[p.id], r.d).filter(function (l) { return Math.abs(l.dist - r.dist) <= 200; });
      if (aufD.length) sBoden = (sBoden * 2 + mean(aufD.map(function (l) { return platzPunkte(l.pl); }))) / 3;
      sBoden = clamp(sBoden, 1, 10);
      // 5 Jockey & Trainer (Siegquote vor diesem Tag, geglättet)
      var qj = quoteVor(PERS[p.j], r.d), qt = quoteVor(PERS[p.t], r.d);
      var sPers = clamp(3 + 3.5 * ((qj + qt) / 2) / BASIS_SIEG, 1, 10);
      // 6 Gewicht & HP
      var sGew = 6;
      if (p.kg && kgM) sGew += (kgM - p.kg) * 0.6;
      if (!handikap && p.hp && hpM) sGew += (p.hp - hpM) / 6;
      sGew = clamp(sGew, 1, 10);
      var kat = [sForm, sBox, sSpeed, sBoden, sPers, sGew];
      var gw = [CFG.wForm, CFG.wBox, CFG.wSpeed, CFG.wBoden, CFG.wPers, CFG.wGew], sg = gw.reduce(function (s, x) { return s + x; }, 0) || 1;
      var score = ko ? 0 : kat.reduce(function (s, x, k) { return s + x * gw[k]; }, 0) * 10 / sg;
      return { p: p, kat: kat, score: score, ko: ko, fehlt: fehlt, markt: ms ? (markt[i] || 0.002) / ms : null };
    });
    // Wahrscheinlichkeiten: Matrix (Softmax) mit Markt mischen
    var ex = res.map(function (x) { return x.ko ? 1e-4 : Math.exp(x.score / CFG.tau); }), se = ex.reduce(function (s, x) { return s + x; }, 0);
    var a = marktArt ? CFG.alpha / 100 : 1;
    var pm = res.map(function (x, i) { return ex[i] / se; });
    var mix = res.map(function (x, i) { return Math.pow(pm[i], a) * Math.pow(x.markt || 1 / res.length, 1 - a); });
    var sm = mix.reduce(function (s, x) { return s + x; }, 0);
    res.forEach(function (x, i) { x.pModell = pm[i]; x.pSieg = mix[i] / sm; });
    erwarteterPlatz(res); if (!nurRang) platzWkt(res);
    var ord = res.slice().sort(function (x, y) { return x.erw - y.erw; });
    ord.forEach(function (x, i) { x.rang = i + 1; });
    return { r: r, res: res, ord: ord, marktArt: marktArt, n: n };
  }

  // Ø Platz im Plackett-Luce-Modell, genau statt simuliert: Pferd j ist mit w_j / (w_i + w_j) vor Pferd i
  function erwarteterPlatz(res) {
    var w = res.map(function (x) { return Math.max(x.pSieg, 1e-6); });
    res.forEach(function (x, i) { x.erw = 1; for (var j = 0; j < w.length; j++) if (j !== i) x.erw += w[j] / (w[i] + w[j]); });
  }

  // Plackett-Luce: Platzwahrscheinlichkeiten durch Simulation (fester Zufall -> gleiche Zahlen bei jedem Aufruf)
  function platzWkt(res) {
    var n = res.length, SIM = 4000, cnt = res.map(function () { return new Float64Array(n); });
    var seed = 12345; function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
    var w0 = res.map(function (x) { return Math.max(x.pSieg, 1e-6); });
    for (var s = 0; s < SIM; s++) {
      var w = w0.slice(), rest = w.reduce(function (a, b) { return a + b; }, 0);
      for (var pos = 0; pos < n; pos++) {
        var u = rnd() * rest, k = 0;
        while (k < n - 1 && (w[k] === 0 || (u -= w[k]) > 0)) k++;
        if (w[k] === 0) { k = w.findIndex(function (x) { return x > 0; }); }
        cnt[k][pos]++; rest -= w[k]; w[k] = 0;
      }
    }
    res.forEach(function (x, i) {
      x.pPos = Array.prototype.map.call(cnt[i], function (c) { return c / SIM; });
      x.pTop3 = x.pPos.slice(0, 3).reduce(function (s, q) { return s + q; }, 0);
    });
  }

  function klasse(x) { return x.ko ? '<span class="pill pKO">K.O.</span>' : x.score >= 78 ? '<span class="pill pA">A</span>' : x.score >= 68 ? '<span class="pill pB">B</span>' : '<span class="pill pX">–</span>'; }
  function formHtml(p, r) {
    if (p.form) return '<span class="form">' + (p.form.match(/[SKÇ]\d/g) || []).map(function (x) { return '<span class="f' + x[0] + '" title="' + ({ S: "Sentetik", K: "Kum", "Ç": "Çim" }[x[0]]) + '">' + (x[1] === "0" ? "0" : x[1]) + "</span>"; }).join("") + "</span>";
    var h = vorher(LAEUFE[p.id], r.d).slice(-6);
    if (!h.length) return '<span class="muted">–</span>';
    return '<span class="form">' + h.map(function (l) { var b = bodenBuchst(l.boden); return '<span class="f' + (b === "?" ? "X" : b) + '" title="' + fmtD(l.d) + " " + esc(BAHN_NAME[l.b]) + '">' + (l.pl >= 10 ? 0 : l.pl) + "</span>"; }).join("") + "</span>";
  }

  // ------------------------------------------------------------------ Tab: Renntage
  function tageFuer(b) {
    var s = {}; R.forEach(function (r) { if (!b || r.b === b) s[r.d] = true; }); return Object.keys(s).sort().reverse();
  }
  function stadtOptionen(sel, mitAlle, wert) {
    var cnt = {}; R.forEach(function (r) { cnt[r.b] = (cnt[r.b] || 0) + 1; });
    var l = BAHNEN.map(function (b) { return [b[0], b[1] + (cnt[b[0]] ? " (" + cnt[b[0]] + " Rennen)" : " – noch keine Daten"), !cnt[b[0]]]; });
    if (mitAlle) l.unshift(["", "Alle Städte"]);
    opt(sel, l, wert);
  }
  // Stadt-Auswahl ohne „Alle Städte“, nach Land gruppiert (Land → Stadt), damit nie zwei Städte gemischt erscheinen
  var LAND_NAME = {}; LAENDER.forEach(function (l) { LAND_NAME[l] = lName(l); });
  function stadtOptionenNachLand(sel, wert) {
    var cnt = {}; R.forEach(function (r) { cnt[r.b] = (cnt[r.b] || 0) + 1; });
    var html = "";
    LAENDER.forEach(function (ld) {
      var bs = BAHNEN.filter(function (b) { return BAHN_LAND[b[0]] === ld && cnt[b[0]]; });
      if (!bs.length) return;
      html += '<optgroup label="' + esc(LAND_NAME[ld]) + '">' + bs.map(function (b) {
        return '<option value="' + esc(b[0]) + '">' + (FLAGGE[ld] || "") + " " + esc(b[1]) + " (" + cnt[b[0]] + " Rennen)</option>";
      }).join("") + "</optgroup>";
    });
    sel.innerHTML = html;
    if (wert && Array.prototype.some.call(sel.options, function (o) { return o.value === wert; })) sel.value = wert;
  }
  // Kopf „Flagge Stadt · Wochentag Datum“ – steht über jedem Renntag und in jedem Rennkopf
  function ortDatum(r) { return (FLAGGE[r.land] || "") + " " + esc(BAHN_NAME[r.b] || r.bn) + " · " + wtag(r.d) + " " + fmtD(r.d); }
  // Rennknöpfe 1..N eines Renntags (eine Stadt) – gleiche Komponente in „Aktuelle Rennen“ und „Renntage & Prognose“
  function rennKnoepfe(tag, wahl, alle, naechst) {
    return '<div class="akKnoepfe">' + tag.map(function (r) {
      var cls = (r === wahl && !alle ? "on " : "") + (r.erg ? "fertig " : r.vorl && r.vorl.length ? "vorlK " : "") + (r === naechst ? "naechst" : "");
      return '<button class="akK ' + cls + '" data-nr="' + r.nr + '"><b>' + (r.nr || "?") + "</b><small>" + (r.erg ? "✓ " : r.vorl && r.vorl.length ? "⏳ " : "") + esc(zeitTR(r)) + "</small></button>";
    }).join("") + '<button class="akK akAlle' + (alle ? " on" : "") + '" data-nr="alle"><b>≡</b><small>alle anzeigen</small></button></div>';
  }
  function naechstesRennen(tag, puffer) { return tag.filter(function (r) { return !r.erg && (minBis(r) == null || minBis(r) > puffer); })[0]; }
  // Renntage & Prognose: immer genau EINE Stadt an EINEM Tag (Land → Stadt → Tag), Rennen über Knöpfe 1..N
  var RT = { nr: null, alle: false };
  // Filterleiste (wie deutscher-galopp.de): Monat, Rennart, Distanz – wirkt auf die Renntag-Kacheln und dimmt Rennknöpfe
  var RF = { monat: "", art: "", dist: "" };
  function rennArten(r) {
    var s = ((r.kat || "") + " " + (r.name || "")).toLowerCase(), a = [];
    if (/hürden|hurden|hurdle/.test(s)) a.push("huerde");
    if (/jagd|steeple|chase/.test(s)) a.push("jagd");
    if (!a.length) a.push("flach");
    if (/gruppe|listen|listed|\bgrup ?[1-3]\b|(^|[\s(\/,])g ?[1-3]([\s)\/,]|$)/.test(s)) a.push("gruppe");
    if (/ausgleich|handikap|handicap/.test(s)) a.push("ausgleich");
    if (/maiden|sieglos/.test(s)) a.push("maiden");
    return a;
  }
  function rfOk(r) {
    if (RF.monat && r.d.slice(0, 7) !== RF.monat) return false;
    if (RF.art && rennArten(r).indexOf(RF.art) < 0) return false;
    if (RF.dist) { var m = +r.dist || 0; if (!m) return false; if (RF.dist === "kurz" ? m >= 1400 : RF.dist === "mittel" ? (m < 1400 || m >= 2000) : m < 2000) return false; }
    return true;
  }
  function rfAktiv() { return !!(RF.monat || RF.art || RF.dist); }
  function tageGefiltert(b) {
    if (!rfAktiv()) return tageFuer(b);
    var s = {}; R.forEach(function (r) { if ((!b || r.b === b) && rfOk(r)) s[r.d] = true; }); return Object.keys(s).sort().reverse();
  }
  function monatName(m) {
    var l = { tr: "tr-TR", en: "en-GB" }[window.SPRACHE] || "de-DE";
    try { return new Date(+m.slice(0, 4), +m.slice(5, 7) - 1, 1).toLocaleDateString(l, { month: "long", year: "numeric" }); } catch (e) { return m; }
  }
  function rtMonatOptionen() {
    var ms = {}; tageFuer($("rStadt").value).forEach(function (d) { ms[d.slice(0, 7)] = true; });
    var l = Object.keys(ms).sort().reverse();
    if (RF.monat && l.indexOf(RF.monat) < 0) RF.monat = "";
    opt($("rMonat"), [["", "Alle Monate"]].concat(l.map(function (m) { return [m, monatName(m)]; })), RF.monat);
  }
  // Renntag-Kacheln der gewählten Stadt (gefiltert), mit Pfeilen für vorherigen/nächsten Renntag
  function rtKacheln() {
    var b = $("rStadt").value, d = $("rTag").value, tage = tageGefiltert(b).slice().reverse(), i = tage.indexOf(d);
    if (!tage.length) { $("rTage").innerHTML = '<span class="hint">Kein Renntag passt zu diesem Filter.</span>'; return; }
    var von = Math.max(0, Math.min((i < 0 ? tage.length - 1 : i) - 3, tage.length - 7)), teil = tage.slice(von, von + 7);
    var html = '<button class="sec rtPfeil" data-d="' + (i > 0 ? tage[i - 1] : "") + '"' + (i > 0 ? "" : " disabled") + ' title="Vorheriger Renntag">‹</button>';
    teil.forEach(function (t) {
      var rr = R.filter(function (r) { return r.b === b && r.d === t; }), n = rfAktiv() ? rr.filter(rfOk).length : rr.length;
      var fertig = rr.length && rr.every(function (r) { return r.erg; });
      html += '<button class="rtTag' + (t === d ? " on" : "") + (fertig ? " fertig" : "") + '" data-d="' + t + '"><b>' + wtag(t) + " " + fmtD(t) + "</b><small>" + n + " Rennen" + (fertig ? " · ✓" : "") + "</small></button>";
    });
    html += '<button class="sec rtPfeil" data-d="' + (i >= 0 && i < tage.length - 1 ? tage[i + 1] : "") + '"' + (i >= 0 && i < tage.length - 1 ? "" : " disabled") + ' title="Nächster Renntag">›</button>';
    $("rTage").innerHTML = html;
    $("rTage").querySelectorAll("button[data-d]").forEach(function (k) {
      k.onclick = function () { if (!k.dataset.d) return; rtTagOptionen(k.dataset.d); RT = { nr: null, alle: false }; zeigeRenntag(); };
    });
    var on = $("rTage").querySelector(".rtTag.on"); if (on && on.scrollIntoView) try { on.scrollIntoView({ block: "nearest", inline: "center" }); } catch (e) {}
  }
  function rtTagOptionen(wunsch) {
    var tage = tageGefiltert($("rStadt").value), h = heuteISO(), w = wunsch;
    if (!w || tage.indexOf(w) < 0) w = tage.filter(function (d) { return d >= h; }).pop() || tage[0]; // nächster Renntag, sonst der letzte
    opt($("rTag"), tage.map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), w);
  }
  function rtStandardStadt() { // heute (sonst nächster, sonst letzter Renntag): die Stadt, deren nächstes Rennen am frühesten ist
    var h = heuteISO(), tage = tageFuer(""), d = tage.filter(function (x) { return x >= h; }).pop() || tage[0];
    if (!d) return { b: "", d: "" };
    var proB = {}; R.forEach(function (r) { if (r.d === d) (proB[r.b] = proB[r.b] || []).push(r); });
    var bs = Object.keys(proB).sort(function (a, b) {
      function k(l) { var o = l.filter(function (r) { return !r.erg; }); return (o.length ? "0" : "1") + ((o.length ? o : l).map(zeitTR).filter(Boolean).sort()[0] || "99:99"); }
      return k(proB[a]).localeCompare(k(proB[b]));
    });
    return { b: bs[0] || "", d: d };
  }
  function rtWaehle(b, d, nr, alle) { // von außen (Aktuelle Rennen, Stadt-Knöpfe, Link) einen Renntag öffnen
    if (b && b !== $("rStadt").value) { stadtOptionenNachLand($("rStadt"), b); rtMonatOptionen(); }
    rtTagOptionen(d);
    RT = { nr: nr || null, alle: !!alle };
    zeigeRenntag();
  }
  function renntageInit() {
    var s0 = rtStandardStadt();
    stadtOptionenNachLand($("rStadt"), s0.b);
    $("rStadt").onchange = function () { rtMonatOptionen(); rtTagOptionen($("rTag").value); RT = { nr: null, alle: false }; zeigeRenntag(); };
    [["rMonat", "monat"], ["rArt", "art"], ["rDist", "dist"]].forEach(function (f) {
      $(f[0]).onchange = function () { RF[f[1]] = this.value; rtTagOptionen($("rTag").value); RT = { nr: null, alle: false }; zeigeRenntag(); };
    });
    $("rFilterWeg").onclick = function () { RF = { monat: "", art: "", dist: "" }; $("rArt").value = ""; $("rDist").value = ""; rtMonatOptionen(); rtTagOptionen($("rTag").value); zeigeRenntag(); };
    $("rTag").onchange = function () { RT = { nr: null, alle: false }; zeigeRenntag(); };
    $("rPlaetze").onchange = zeigeRenntag;
    var qs = new URLSearchParams(location.search), ht = (location.hash || "").slice(1).split("/");
    if (ht[0] === "renntage" && ht[1]) { stadtOptionenNachLand($("rStadt"), ht[1]); rtTagOptionen(ht[2]); RT = { nr: ht[3] && ht[3] !== "alle" ? +ht[3] : null, alle: ht.indexOf("alle") > 2 }; }
    else if (qs.get("stadt")) { stadtOptionenNachLand($("rStadt"), qs.get("stadt")); rtTagOptionen(qs.get("tag")); }
    else rtTagOptionen(s0.d);
    rtMonatOptionen();
    // Regler
    $("regler").innerHTML = REGLER.map(function (g) {
      return '<label>' + g[1] + ' <span><input type="range" min="' + g[2] + '" max="' + g[3] + '" id="c_' + g[0] + '" value="' + CFG[g[0]] + '"> <b id="v_' + g[0] + '">' + reglerText(g[0], CFG[g[0]]) + "</b></span></label>";
    }).join("");
    REGLER.forEach(function (g) {
      $("c_" + g[0]).oninput = function () { CFG[g[0]] = +this.value; $("v_" + g[0]).textContent = reglerText(g[0], this.value); speichern(); };
    });
    $("reset").onclick = function () { CFG = Object.assign({}, STANDARD); REGLER.forEach(function (g) { $("c_" + g[0]).value = CFG[g[0]]; $("v_" + g[0]).textContent = reglerText(g[0], CFG[g[0]]); }); speichern(); };
    var t; function speichern() { try { localStorage.setItem("pr-modell2", JSON.stringify(CFG)); } catch (e) {} clearTimeout(t); t = setTimeout(allesNeu, 150); }
  }
  function rtHash() { var b = $("rStadt") && $("rStadt").value, d = $("rTag") && $("rTag").value; return b && d ? "/" + b + "/" + d + (RT.nr ? "/" + RT.nr : "") + (RT.alle ? "/alle" : "") : ""; }
  function zeigeRenntag() {
    var b = $("rStadt").value, d = $("rTag").value, np = +$("rPlaetze").value;
    // nie mehrere Städte mischen: ohne Stadt keine Rennen
    var tag = b ? R.filter(function (r) { return r.d === d && r.b === b; }).sort(function (x, y) { return (x.nr || 0) - (y.nr || 0); }) : [];
    rtKacheln();
    if (!tag.length) { $("rListe").innerHTML = '<div class="card">Für diese Auswahl gibt es noch keine Rennen. Türkische Rennen kommen automatisch alle 3 Stunden.</div>'; return; }
    var r0 = tag[0], naechst = d === heuteISO() ? naechstesRennen(tag, -3) : null;
    var wahl = RT.nr && tag.filter(function (r) { return r.nr === RT.nr; })[0] || (rfAktiv() && tag.filter(rfOk)[0]) || naechst || tag[0];
    // andere Städte am selben Tag: nur als Knöpfe zum Wechseln, nie darunter gemischt
    var andere = {}; R.forEach(function (r) { if (r.d === d && r.b !== b) andere[r.b] = r; });
    var aKeys = Object.keys(andere).sort(function (x, y) { return andere[x].land === andere[y].land ? String(BAHN_NAME[x]).localeCompare(String(BAHN_NAME[y]), "tr") : LAENDER.indexOf(andere[x].land) - LAENDER.indexOf(andere[y].land); });
    var html = '<div class="card akKopf"><div class="ortKopf">' + ortDatum(r0) + '</div><div class="hint"><span>' + tag.length + ' Rennen</span> · <span>Nur Rennen dieser einen Stadt. Rennen-Nummer antippen.</span></div>' +
      rennKnoepfe(tag, wahl, RT.alle, naechst).replace(/class="akK ([^"]*)" data-nr="(\d+)"/g, function (m, c, nr) {
        var r = tag.filter(function (x) { return String(x.nr) === nr; })[0];
        return rfAktiv() && r && !rfOk(r) ? 'class="akK aus ' + c + '" title="passt nicht zum Filter" data-nr="' + nr + '"' : m;
      }) +
      (aKeys.length ? '<div class="auchHeute"><span>Am selben Tag auch:</span> ' + aKeys.map(function (k) { return '<button class="sec rtOrt" data-b="' + esc(k) + '">' + (FLAGGE[andere[k].land] || "") + " " + esc(BAHN_NAME[k] || andere[k].bn) + "</button>"; }).join("") + "</div>" : "") +
      "</div>";
    (RT.alle ? tag : [wahl]).forEach(function (r) {
      if (ohnePrognose(r)) { html += starterKarte(r); return; }
      var e = bewerte(r);
      var kopfP = []; for (var k = 1; k <= Math.min(np, e.n); k++) kopfP.push(["P" + k]);
      var zeilen = e.res.slice().sort(function (x, y) { return (x.p.pl || 99) - (y.p.pl || 99) || x.rang - y.rang; });
      if (!r.erg) zeilen = e.ord;
      var tipp = e.ord.slice(0, Math.min(5, e.n)).map(function (x) { return '<b class="nr">' + (x.p.nr || "?") + "</b>" + esc(x.p.n); }).join(" · ");
      var sieger = r.p.find(function (p) { return p.pl === 1; });
      html += '<div class="race"><div class="rh"><span class="ortTitel">' + ortDatum(r) + "</span><b>" + rennLabel(r) + (r.z ? " · " + zeitHtml(r) : "") + "</b>" + pruefIcon(r) + vorlHtml(r) + "<span>" + esc(r.kat || "") + "</span><span>" + (r.dist || "?") + " m · " + esc(r.boden || "?") +
        "</span><span>" + e.n + " Starter</span>" + (r.preis ? "<span>" + (r.land === "us" ? "Preisgeld gesamt " : "1. Preis ") + r.preis.toLocaleString("de-DE") + " " + lWaehr(r.land) + "</span>" : "") +
        '<span class="muted small">' + (r.land === "de" ? "Quelle: " + (/turfsport\.de/.test(r.src || "") ? "turfsport.de" : "deutscher-galopp.de") : r.land && r.land !== "tr" ? (r.land === "us" ? US_LINK : "Quelle: " + (LINFO[r.land] || {}).quelle) : r.yb ? "Quelle: yenibeygir.com" : r.prog ? "mit TJK-Programm" : "nur Ergebnisdaten") + (e.marktArt ? " · Markt: " + e.marktArt : "") + "</span></div>" +
        '<div class="tip">Prognose (wahrscheinlichste Reihenfolge): ' + tipp + (sieger ? ' &nbsp;|&nbsp; <b>Einlauf:</b> ' + r.p.filter(function (p) { return p.pl && p.pl <= 5; }).sort(function (a, c) { return a.pl - c.pl; }).map(function (p) { return '<b class="nr">' + p.nr + "</b>"; }).join("") : "") + "</div>" +
        '<div class="tablewrap">' + tabelle([["Rang"], ["Nr"], ["Pferd", "l"], ["Box"], ["Kg"], ["HP"], ["Jockey", "l"], ["Trainer", "l"], ["Form", "l"], ["Markt"], ["Matrix"], ["Kl."], ["Sieg %"]].concat(kopfP).concat([["Ø Platz"]]).concat(r.erg ? [["Ist"], ["Ganyan"]] : []),
          zeilen.map(function (x) {
            var p = x.p, titel = "Form " + x.kat[0].toFixed(1) + " · Box " + x.kat[1].toFixed(1) + " · Speed " + x.kat[2].toFixed(1) + " · Boden/Dist " + x.kat[3].toFixed(1) + " · Jockey/Trainer " + x.kat[4].toFixed(1) + " · Gewicht " + x.kat[5].toFixed(1) + (x.fehlt.length ? " | fehlt: " + x.fehlt.join(", ") : "");
            var pp = []; for (var k = 0; k < Math.min(np, e.n); k++) pp.push(td(heat(x.pPos[k]), x.pPos[k].toFixed(4), "heat"));
            return '<tr class="' + (p.pl === 1 ? "win" : "") + '">' + td(x.rang) + td("<b>" + (p.nr || "") + "</b>", p.nr) +
              td(esc(p.n) + (p.ausr ? ' <span class="muted small">' + esc(p.ausr) + "</span>" : "") + (p.ds ? ' <span class="muted small" title="Tercihli start">DS</span>' : ""), null, "l") +
              td(p.box || "–", p.box || 99) + td(p.kg || "–") + td(p.hp || "–") + td(jName(p.j, r.land), null, "l") + td(esc(name(p.t)), null, "l") + td(formHtml(p, r), null, "l") +
              td(x.markt != null ? pct(x.markt, 0) : "–", x.markt || 0) + '<td title="' + esc(titel) + '" data-v="' + x.score.toFixed(1) + '">' + x.score.toFixed(1) + "</td>" + td(klasse(x)) +
              td('<span class="bar"><span style="width:' + Math.round(Math.min(1, x.pSieg * 2) * 100) + '%"></span></span>' + pct(x.pSieg), x.pSieg.toFixed(4)) +
              pp.join("") + td(x.erw.toFixed(1)) + (r.erg ? td(p.pl ? "<b>" + p.pl + "</b>" : (p.st === "nichtstarter" ? "NS" : "–"), p.pl || 99) + td(p.gy ? p.gy.toFixed(2) : "–", p.gy || 999) : "") + "</tr>";
          })) + "</div></div>";
    });
    if (!RT.alle) { // Vorheriges / Nächstes Rennen (am Tagesende: Renntag davor / danach in derselben Stadt)
      var iw = tag.indexOf(wahl), tg = tageGefiltert(b), it = tg.indexOf(d); // tg ist absteigend sortiert
      var vor = iw > 0 ? ["nr", tag[iw - 1].nr, "‹ Vorheriges Rennen"] : it >= 0 && it < tg.length - 1 ? ["tag", tg[it + 1], "‹ Vorheriger Renntag"] : null;
      var nach = iw < tag.length - 1 ? ["nr", tag[iw + 1].nr, "Nächstes Rennen ›"] : it > 0 ? ["tag", tg[it - 1], "Nächster Renntag ›"] : null;
      function nk(x, fallback) { return x ? '<button class="sec rtSchritt" data-art="' + x[0] + '" data-w="' + esc(String(x[1])) + '">' + x[2] + "</button>" : '<button class="sec" disabled>' + fallback + "</button>"; }
      html += '<div class="rtNav">' + nk(vor, "‹ Vorheriges Rennen") + nk(nach, "Nächstes Rennen ›") + "</div>";
    }
    html += '<p class="hint">Matrix = Gagnant-Score 0–100 (A ab 78, B ab 68, K.O. = auf diesem Boden mehrfach chancenlos). Maus auf den Score zeigt die 6 Kategorien und fehlende Daten. P1, P2 … = Wahrscheinlichkeit für genau diesen Platz. Ohne Laufstil- und Sektionaldaten ersetzt die Formkurve die Kategorie „Rennverlauf“.</p>';
    $("rListe").innerHTML = html;
    $("rListe").querySelectorAll("table").forEach(sortierbar);
    $("rListe").querySelectorAll("button.akK").forEach(function (k) {
      k.onclick = function () { RT = k.dataset.nr === "alle" ? { nr: null, alle: !RT.alle } : { nr: +k.dataset.nr, alle: false }; zeigeRenntag(); rtHashSetzen(); };
    });
    $("rListe").querySelectorAll("button.rtSchritt").forEach(function (k) {
      k.onclick = function () {
        if (k.dataset.art === "nr") RT = { nr: +k.dataset.w, alle: false };
        else { rtTagOptionen(k.dataset.w); RT = { nr: null, alle: false }; }
        zeigeRenntag(); rtHashSetzen(); var c = document.querySelector("#rListe .race"); if (c && c.scrollIntoView) c.scrollIntoView({ block: "start" });
      };
    });
    $("rListe").querySelectorAll("button.rtOrt").forEach(function (k) {
      k.onclick = function () { rtWaehle(k.dataset.b, d, null, false); rtHashSetzen(); window.scrollTo(0, 0); };
    });
    rtHashSetzen();
  }
  function rtHashSetzen() { if (aktiv !== "renntage") return; try { history.replaceState(null, "", "#renntage" + rtHash()); } catch (e) {} }
  function heat(q) { var a = Math.min(1, q * 2.2); return '<span style="display:inline-block;min-width:44px;border-radius:4px;padding:1px 3px;background:rgba(31,111,209,' + a.toFixed(2) + ');color:' + (a > 0.55 ? "#fff" : "#1d2330") + '">' + (100 * q).toFixed(0) + "</span>"; }

  // ------------------------------------------------------------------ Tab: Kupon
  function kuponInit() {
    stadtOptionenNachLand($("kStadt"), ($("rStadt") && $("rStadt").value) || rtStandardStadt().b);
    function tage() { opt($("kTag"), tageFuer($("kStadt").value).map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), $("kTag").value || ($("rTag") && $("rTag").value)); starts(); }
    function starts() {
      var l = R.filter(function (r) { return r.b === $("kStadt").value && r.d === $("kTag").value; });
      opt($("kStart"), l.map(function (r) { return [r.id, (r.nr || "") + ". Koşu " + (r.z || "")]; }), l.length > 6 ? l[l.length - 6].id : null);
      zeigeKupon();
    }
    $("kStadt").onchange = tage; $("kTag").onchange = starts;
    ["kStart", "kAyak", "kZiel", "kMax", "kPreis"].forEach(function (id) { $(id).onchange = zeigeKupon; $(id).oninput = zeigeKupon; });
    tage();
  }
  function zeigeKupon() {
    var l = R.filter(function (r) { return r.b === $("kStadt").value && r.d === $("kTag").value; });
    var i0 = l.findIndex(function (r) { return r.id === $("kStart").value; });
    if (i0 < 0) { $("kOut").innerHTML = '<p class="muted">Keine Rennen für diese Auswahl.</p>'; return; }
    var ay = +$("kAyak").value || 6, ziel = (+$("kZiel").value || 70) / 100, max = +$("kMax").value || 5, preis = +$("kPreis").value || 1.25;
    var legs = l.slice(i0, i0 + ay), kombis = 1, chance = 1, treffer = 0, gelaufen = 0, zeilen = [];
    if (legs.some(ohnePrognose)) { $("kOut").innerHTML = '<p class="muted">' + ohnePrognoseText() + "</p>"; return; }
    legs.forEach(function (r, k) {
      var e = bewerte(r), sel = [], abd = 0;
      e.res.slice().sort(function (a, b) { return b.pSieg - a.pSieg; }).some(function (x) { if (abd >= ziel || sel.length >= max) return true; sel.push(x); abd += x.pSieg; return false; });
      kombis *= sel.length; chance *= abd;
      var s = r.p.find(function (p) { return p.pl === 1; }), ok = s ? sel.some(function (x) { return x.p.id === s.id; }) : null;
      if (s) { gelaufen++; if (ok) treffer++; }
      zeilen.push("<tr>" + td(k + 1) + td((r.nr || "") + ". Koşu " + (r.z || "")) + td(sel.map(function (x) { return "<b>" + x.p.nr + "</b> " + esc(x.p.n) + ' <span class="muted small">' + pct(x.pSieg, 0) + "</span>"; }).join("<br>"), null, "l") +
        td(sel.length) + td(pct(abd, 0)) + td(s ? "<b>" + s.nr + "</b> " + esc(s.n) + (s.gy ? " (" + s.gy.toFixed(2) + ")" : "") : "noch nicht gelaufen", null, "l") + td(ok == null ? "" : ok ? '<span class="ok">✅</span>' : '<span class="bad">❌</span>') + "</tr>");
    });
    $("kOut").innerHTML = '<h3 class="ortKopf">' + ortDatum(l[0]) + "</h3>" + '<div class="tiles"><div class="tile"><div class="v">' + kombis.toLocaleString("de-DE") + '</div><div class="l">Kombinationen</div></div><div class="tile"><div class="v">' +
      (kombis * preis).toLocaleString("de-DE", { maximumFractionDigits: 2 }) + ' TL</div><div class="l">rechnerischer Einsatz</div></div><div class="tile"><div class="v">' + pct(chance) + '</div><div class="l">geschätzte Trefferchance</div></div>' +
      (gelaufen ? '<div class="tile"><div class="v">' + treffer + "/" + gelaufen + '</div><div class="l">Ayaks richtig (gelaufen)</div></div>' : "") + "</div>" +
      '<div class="tablewrap">' + tabelle([["Ayak"], ["Rennen"], ["Pferde", "l"], ["Anz."], ["Abdeckung"], ["Sieger", "l"], [""]], zeilen) + "</div>" +
      (legs.length < ay ? '<p class="warn">Nur ' + legs.length + " Rennen ab dem gewählten Start vorhanden.</p>" : "");
  }

  // ------------------------------------------------------------------ Tab: Pferde
  function pferdeInit() {
    var namen = {}; R.forEach(function (r) { r.p.forEach(function (p) { namen[p.n] = p.id; }); });
    $("pListe").innerHTML = Object.keys(namen).sort().map(function (n) { return '<option value="' + esc(n) + '">'; }).join("");
    stadtOptionen($("pStadt"), true, "");
    $("pSuche").oninput = zeigePferde; $("pStadt").onchange = zeigePferde;
    zeigePferde();
  }
  function zeigePferde() {
    var q = $("pSuche").value.trim().toLocaleUpperCase("tr"), b = $("pStadt").value;
    var map = {};
    R.forEach(function (r) {
      if (b && r.b !== b) return;
      r.p.forEach(function (p) {
        if (q && p.n.toLocaleUpperCase("tr").indexOf(q) < 0) return;
        var m = map[p.id] = map[p.id] || { n: p.n, v: p.v, mu: p.m, a: p.a, laeufe: [], naechste: [] };
        if (p.pl != null) m.laeufe.push({ r: r, p: p }); else if (p.st !== "nichtstarter" && !r.erg) m.naechste.push({ r: r, p: p });
      });
    });
    var ids = Object.keys(map);
    if (!q) {
      // Übersicht: beste Pferde nach Siegen/Top3
      var z = ids.map(function (id) { var m = map[id], l = m.laeufe; return { id: id, m: m, s: l.filter(function (x) { return x.p.pl === 1; }).length, t3: l.filter(function (x) { return x.p.pl <= 3; }).length, n: l.length }; })
        .filter(function (x) { return x.n > 0; }).sort(function (a, b) { return b.s - a.s || b.t3 - a.t3; }).slice(0, 150);
      $("pOut").innerHTML = '<div class="card"><h2>Pferde mit den meisten Siegen</h2><p class="hint">Name eintippen für den Steckbrief.</p><div class="tablewrap">' +
        tabelle([["Pferd", "l"], ["Abstammung", "l"], ["Starts"], ["Siege"], ["Top 3"], ["Sieg %"], ["Letzter Start", "l"]], z.map(function (x) {
          var last = x.m.laeufe[x.m.laeufe.length - 1];
          return "<tr>" + td('<a href="#" data-p="' + esc(x.m.n) + '">' + esc(x.m.n) + "</a>", null, "l") + td(esc((x.m.v || "") + " – " + (x.m.mu || "")), null, "l") + td(x.n) + td(x.s) + td(x.t3) + td(pct(x.s / x.n, 0), x.s / x.n) +
            td(fmtD(last.r.d) + " " + esc(BAHN_NAME[last.r.b]) + " · " + last.p.pl + ".", last.r.d, "l") + "</tr>";
        })) + "</div></div>";
    } else {
      $("pOut").innerHTML = ids.slice(0, 20).map(function (id) {
        var m = map[id], l = m.laeufe.sort(function (a, b) { return a.r.d < b.r.d ? 1 : -1; });
        var s = l.filter(function (x) { return x.p.pl === 1; }).length, t3 = l.filter(function (x) { return x.p.pl <= 3; }).length;
        var proBoden = {}; l.forEach(function (x) { var k = x.r.boden || "?"; var o = proBoden[k] = proBoden[k] || { n: 0, s: 0, t3: 0 }; o.n++; if (x.p.pl === 1) o.s++; if (x.p.pl <= 3) o.t3++; });
        return '<div class="card"><h2>' + esc(m.n) + ' <span class="muted small">' + esc((m.v || "") + " – " + (m.mu || "")) + "</span></h2>" +
          '<div class="tiles"><div class="tile"><div class="v">' + l.length + '</div><div class="l">Starts (in unseren Daten)</div></div><div class="tile"><div class="v">' + s + '</div><div class="l">Siege</div></div><div class="tile"><div class="v">' + t3 + '</div><div class="l">Top 3</div></div>' +
          Object.keys(proBoden).map(function (k) { var o = proBoden[k]; return '<div class="tile"><div class="v">' + o.s + "/" + o.t3 + "/" + o.n + '</div><div class="l">' + esc(k) + ": Siege/Top3/Starts</div></div>"; }).join("") + "</div>" +
          (m.naechste.length ? '<p class="warn">Nächster Start: ' + m.naechste.map(function (x) { return fmtD(x.r.d) + " " + esc(BAHN_NAME[x.r.b]) + " " + x.r.nr + ". Koşu (" + (zeitText(x.r) || "–") + "), Box " + (x.p.box || "?"); }).join("; ") + "</p>" : "") +
          '<div class="tablewrap">' + tabelle([["Datum"], ["Bahn", "l"], ["Rennen", "l"], ["Distanz"], ["Boden"], ["Platz"], ["Starter"], ["Abstand (L)"], ["Zeit"], ["Kg"], ["Jockey", "l"], ["Ganyan"]], l.map(function (x) {
            var n = x.r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length;
            return "<tr>" + td(fmtD(x.r.d), x.r.d) + td(esc(BAHN_NAME[x.r.b]), null, "l") + td(esc((x.r.nr || "") + ". " + (x.r.kat || "")), null, "l") + td(x.r.dist || "–") + td(esc(x.r.boden || "–")) +
              td("<b>" + x.p.pl + "</b>", x.p.pl) + td(n) + td(x.p.ab != null ? x.p.ab : "–") + td(zeitTxt(x.p.zs), x.p.zs || 9999) + td(x.p.kg || "–") + td(jName(x.p.j, x.r.land), null, "l") + td(x.p.gy ? x.p.gy.toFixed(2) : "–", x.p.gy || 999) + "</tr>";
          })) + "</div></div>";
      }).join("") || '<div class="card">Kein Pferd gefunden.</div>';
    }
    $("pOut").querySelectorAll("table").forEach(sortierbar);
    $("pOut").querySelectorAll("a[data-p]").forEach(function (a) { a.onclick = function (ev) { ev.preventDefault(); $("pSuche").value = a.dataset.p; zeigePferde(); window.scrollTo(0, 0); }; });
  }

  // ------------------------------------------------------------------ Gewinnsummen
  // Deutschland: echte Beträge je Pferd von deutscher-galopp.de (Spalte „Gewinn“).
  // Türkei: 1. Preis (İkramiye) aus dem Rennkopf von yenibeygir.com, ohne Primien (z. B. „+ ₺98.000“ Sahip primi);
  // Platz 2–5 BERECHNET nach TJK-Yönetmelik Madde 58(2): 40 / 20 / 10 / 5 % des 1. Preises.
  var TR_ANTEIL = { 1: 1, 2: 0.4, 3: 0.2, 4: 0.1, 5: 0.05 }; // geprüft an TJK-Programmdateien: 1.)490.000 2.)196.000 3.)98.000 4.)49.000 5.)24.500
  // USA: der Anbieter nennt nur das Preisgeld des ganzen Rennens. GESCHÄTZT mit seiner eigenen Aufteilung 60/20/11/6/3 % (Platz 1–5).
  var US_ANTEIL = { 1: 0.6, 2: 0.2, 3: 0.11, 4: 0.06, 5: 0.03 };
  function preisgeld(r, p) {
    if (p.st === "nichtstarter" || p.pl == null) return null;
    if (r.land === "us") return r.preis && US_ANTEIL[p.pl] ? { v: Math.round(r.preis * US_ANTEIL[p.pl]), ber: 1, w: "$" } : null;
    if (r.land && r.land !== "tr") return p.gw ? { v: p.gw, ber: 0, w: lWaehr(r.land) } : null; // Ausland: nur echte Beträge (HK: keine je Pferd)
    if (!r.preis || !TR_ANTEIL[p.pl]) return null;
    return { v: Math.round(r.preis * TR_ANTEIL[p.pl]), ber: p.pl > 1 ? 1 : 0, w: "TL" };
  }
  function geldTxt(x, w) { return x ? Math.round(x).toLocaleString(window.SPRACHE === "en" ? "en-US" : "de-DE") + " " + w : "–"; }
  var GEWINN_HINWEIS = "Gewinnsumme = Rennpreise der Pferde (nicht der Anteil von Jockey oder Trainer). Türkei: 1. Preis aus dem Programm (ohne Primien), Platz 2–5 berechnet nach TJK-Yönetmelik Madde 58(2) (40 / 20 / 10 / 5 % des 1. Preises, so auch in den TJK-Programmdateien; mit * markiert). Deutschland: echte Beträge von deutscher-galopp.de. TL und € werden nie zusammengezählt.";
  var GEWINN_HINWEIS_US = { de: "USA: geschätzt (*). Bekannt ist nur das Preisgeld des ganzen Rennens; aufgeteilt mit 60 / 20 / 11 / 6 / 3 % für Platz 1–5.", tr: "ABD: tahmini (*). Yalnızca koşunun toplam ikramiyesi bilinir; 1–5. sıraya %60 / 20 / 11 / 6 / 3 olarak dağıtıldı.", en: "USA: estimated (*). Only the purse of the whole race is known; split 60 / 20 / 11 / 6 / 3 % for places 1–5." };
  function gewinnHinweis(us) { return '<p class="hint">' + GEWINN_HINWEIS + "</p>" + (us ? '<p class="hint">' + (GEWINN_HINWEIS_US[window.SPRACHE] || GEWINN_HINWEIS_US.de) + "</p>" : ""); }

  // ------------------------------------------------------------------ Tabs: Jockeys / Trainer / Abstammung (gleiche Logik)
  function ranglisteInit(prefix, schluessel, titel) {
    var f = $(prefix + "Filter");
    // Jockeys: schlichte Länderauswahl statt Stadt (gleich wie Land oben, Statistik je Land)
    var ortWahl = prefix === "j" ? '<label class="f">Land<select id="jLand"><option value="">Alle Länder</option><option value="tr">🇹🇷 Türkei</option><option value="de">🇩🇪 Deutschland</option><option value="hk">🇭🇰 Hongkong</option><option value="us">🇺🇸 USA</option></select></label>'
      : '<label class="f">Stadt<select id="' + prefix + 'Stadt"></select></label>';
    f.innerHTML = ortWahl + '<label class="f">Boden<select id="' + prefix + 'Boden"><option value="">alle</option><option>Kum</option><option>Sentetik</option><option>Çim</option></select></label>' +
      '<label class="f">Mindestens Starts<input type="number" id="' + prefix + 'Min" value="3" min="1" style="width:70px"></label><label class="f">Suche<input type="text" id="' + prefix + 'Such"></label>';
    if (prefix === "j") {
      var jl = $("jLand"); jl.value = LAND;
      jl.onchange = function () { try { localStorage.setItem("pr-land", jl.value); localStorage.removeItem("pr-stadt"); history.replaceState(null, "", "#jockeys"); } catch (e) {} neustart(); };
    } else stadtOptionen($(prefix + "Stadt"), true, "");
    function zeige() {
      var b = $(prefix + "Stadt") ? $(prefix + "Stadt").value : "", bo = $(prefix + "Boden").value, min = +$(prefix + "Min").value || 1, q = $(prefix + "Such").value.trim().toLocaleUpperCase("tr");
      var st = {};
      R.forEach(function (r) {
        if (!r.erg || (b && r.b !== b) || (bo && r.boden !== bo)) return;
        var fav = r.p.filter(function (p) { return p.gy && p.st !== "nichtstarter"; }).sort(function (x, y) { return x.gy - y.gy; })[0];
        r.p.forEach(function (p) {
          if (p.st === "nichtstarter" || p.pl == null) return;
          var k = schluessel(p); if (!k) return;
          var o = st[k] = st[k] || { n: 0, s: 0, t3: 0, ein: 0, aus: 0, bahnen: {}, fav: 0, TL: 0, EU: 0, US: 0, ber: 0 };
          o.n++; if (p.pl === 1) { o.s++; o.aus += p.gy || 0; } if (p.pl <= 3) o.t3++; o.ein += 1; o.bahnen[r.b] = 1;
          if (fav && fav === p) o.fav++;
          var g = preisgeld(r, p); if (g) { if (g.w === "€") o.EU += g.v; else if (g.w === "$") o.US += g.v; else if (g.w === "TL") { o.TL += g.v; if (g.ber) o.ber += g.v; } }
        });
      });
      var mitTL = Object.keys(st).some(function (k) { return st[k].TL; }), mitEU = Object.keys(st).some(function (k) { return st[k].EU; }), mitUS = Object.keys(st).some(function (k) { return st[k].US; });
      var z = Object.keys(st).filter(function (k) { return st[k].n >= min && (!q || (prefix === "v" ? k : name(k)).toLocaleUpperCase("tr").indexOf(q) >= 0); })
        .sort(function (a, c) { return st[c].s - st[a].s || st[c].t3 - st[a].t3; });
      var kopf = [["#"], [prefix === "v" ? "Vater" : "Name", "l"], ["Starts"], ["Siege"], ["Sieg %"], ["Top 3"], ["Top-3 %"], ["Rendite Ganyan"], ["als Favorit"], ["Bahnen"]];
      if (mitTL) kopf.push(["Gewinnsumme TL"]);
      if (mitEU) kopf.push(["Gewinnsumme €"]);
      if (mitUS) kopf.push(["Gewinnsumme $"]);
      $(prefix + "Out").innerHTML = "<h2>" + titel + '</h2><p class="hint">Aus allen Ergebnissen in unseren Daten. Rendite = was 1 TL Ganyan auf jeden Start zurückgebracht hätte (100 % = plus minus null).</p>' +
        gewinnHinweis(mitUS) +
        tabelle(kopf, z.map(function (k, i) {
          var o = st[k];
          return "<tr>" + td(i + 1) + td(prefix === "v" ? esc(k) : prefix === "j" ? jName(k, LAND || null) : esc(name(k)), null, "l") + td(o.n) + td(o.s) + td(pct(o.s / o.n), o.s / o.n) + td(o.t3) + td(pct(o.t3 / o.n), o.t3 / o.n) +
            td('<span class="' + (o.aus / o.ein >= 1 ? "ok" : "") + '">' + pct(o.aus / o.ein, 0) + "</span>", o.aus / o.ein) + td(o.fav) + td(Object.keys(o.bahnen).length) +
            (mitTL ? td(geldTxt(o.TL, "TL") + (o.ber ? "*" : ""), o.TL) : "") + (mitEU ? td(geldTxt(o.EU, "€"), o.EU) : "") + (mitUS ? td(geldTxt(o.US, "$") + (o.US ? "*" : ""), o.US) : "") + "</tr>";
        }));
      sortierbar($(prefix + "Out").querySelector("table"));
    }
    ["Stadt", "Boden", "Min", "Such"].forEach(function (s) { if (!$(prefix + s)) return; $(prefix + s).oninput = zeige; $(prefix + s).onchange = zeige; });
    zeige();
  }

  // ------------------------------------------------------------------ Tab: Ranglisten nach Gewinnsumme (je Land und Jahr)
  // Pferde, Besitzer, Jockeys, Trainer. Immer nur EIN Land (TL und € nie mischen). Nutzt alle Rennen (nicht den Land-Filter oben).
  function ranglistenInit() {
    var laender = LAENDER.filter(function (l) { return ALLE.some(function (r) { return r.land === l && r.erg; }); });
    var NAMEN_L = LAND_NAME;
    $("rgFilter").innerHTML = '<label class="f">Land<select id="rgLand">' + laender.map(function (l) { return '<option value="' + l + '">' + NAMEN_L[l] + "</option>"; }).join("") + "</select></label>" +
      '<label class="f">Jahr<select id="rgJahr"></select></label>' +
      '<label class="f">Liste<select id="rgArt"><option value="pferd">Pferde</option><option value="besitzer">Besitzer</option><option value="jockey">Jockeys</option><option value="trainer">Trainer</option></select></label>' +
      '<label class="f">Suche<input type="text" id="rgSuch"></label>';
    if (LAND && laender.indexOf(LAND) >= 0) $("rgLand").value = LAND;
    function jahre() {
      var j = {}; ALLE.forEach(function (r) { if (r.erg && r.land === $("rgLand").value) j[r.d.slice(0, 4)] = 1; });
      var l = Object.keys(j).sort().reverse(), alt = $("rgJahr").value;
      $("rgJahr").innerHTML = l.map(function (x) { return '<option value="' + x + '">' + x + "</option>"; }).join("") + '<option value="">alle Jahre</option>';
      if (alt != null && (alt === "" || l.indexOf(alt) >= 0)) $("rgJahr").value = alt;
    }
    jahre();
    $("rgLand").onchange = function () { jahre(); ranglistenZeigen(); };
    ["rgJahr", "rgArt"].forEach(function (id) { $(id).onchange = ranglistenZeigen; });
    $("rgSuch").oninput = ranglistenZeigen;
    ranglistenZeigen();
  }
  function ranglistenZeigen() {
    var land = $("rgLand").value, jahr = $("rgJahr").value, art = $("rgArt").value, q = $("rgSuch").value.trim().toLocaleUpperCase("tr");
    var st = {}, nR = 0, nOhne = 0, von = "", bis = "", w = lWaehr(land);
    ALLE.forEach(function (r) {
      if (r.land !== land || !r.erg || (jahr && r.d.slice(0, 4) !== jahr)) return;
      nR++; if (!von || r.d < von) von = r.d; if (r.d > bis) bis = r.d;
      r.p.forEach(function (p) {
        if (p.st === "nichtstarter" || p.pl == null) return;
        var k = art === "pferd" ? p.id : art === "besitzer" ? p.o : art === "jockey" ? p.j : p.t;
        if (!k) { if (art === "besitzer") nOhne++; return; }
        var o = st[k] = st[k] || { n: 0, s: 0, p25: 0, g: 0, ber: 0, nm: null, letzt: "" };
        o.n++; if (p.pl === 1) o.s++; else if (p.pl <= 5) o.p25++;
        var g = preisgeld(r, p); if (g) { o.g += g.v; if (g.ber) o.ber += g.v; }
        if (r.d >= o.letzt) { o.letzt = r.d; if (art === "pferd") o.nm = p.n; }
      });
    });
    function anzeige(k) { var o = st[k]; return art === "pferd" ? o.nm : art === "besitzer" ? k : art === "jockey" ? name(k) : name(k); }
    var z = Object.keys(st).filter(function (k) { return st[k].g > 0 && (!q || String(anzeige(k)).toLocaleUpperCase("tr").indexOf(q) >= 0); })
      .sort(function (a, b) { return st[b].g - st[a].g || st[b].s - st[a].s; });
    var titel = { pferd: "Pferde", besitzer: "Besitzer", jockey: "Jockeys", trainer: "Trainer" }[art];
    var hinweis = gewinnHinweis(land === "us") +
      '<p class="hint">Datenbasis: ' + nR + " Rennen" + (von ? " vom " + fmtD(von) + " bis " + fmtD(bis) : "") + (art === "besitzer" && nOhne ? " · " + nOhne + " Starts ohne Besitzerangabe nicht gezählt" : "") +
      ". Jockeys und Trainer: Summe der Preise der Pferde, die sie geritten bzw. trainiert haben.</p>";
    var kopf = [["#"], [art === "pferd" ? "Pferd" : "Name", "l"], ["Starts"], ["Siege"], ["Platz 2–5"], ["Gewinnsumme " + w]];
    if (land === "tr") kopf.push(["davon berechnet"]);
    kopf.push(["Ø je Start"], ["zuletzt"]);
    $("rgOut").innerHTML = "<h2><span>" + titel + "</span> <span>nach Gewinnsumme</span> · " + lFlagge(land) + " <span>" + (jahr || "alle Jahre") + "</span></h2>" + hinweis +
      tabelle(kopf, z.slice(0, 500).map(function (k, i) {
        var o = st[k], nm = art === "jockey" ? jName(k, land) : esc(anzeige(k));
        if (art === "pferd") nm = '<a href="#" class="rgPferd" data-n="' + esc(o.nm) + '">' + nm + "</a>";
        return "<tr>" + td(i + 1) + td(nm, null, "l") + td(o.n) + td(o.s) + td(o.p25) + td(geldTxt(o.g, w) + (o.ber ? "*" : ""), o.g) +
          (land === "tr" ? td(geldTxt(o.ber, w), o.ber) : "") + td(geldTxt(o.g / o.n, w), o.g / o.n) + td(fmtD(o.letzt), o.letzt) + "</tr>";
      })) + (z.length > 500 ? '<p class="muted">Nur die ersten 500 von ' + z.length + ".</p>" : "");
    sortierbar($("rgOut").querySelector("table"));
    $("rgOut").querySelectorAll(".rgPferd").forEach(function (a) { a.onclick = function (ev) { ev.preventDefault(); zeigeTab("pferde"); $("pSuche").value = a.dataset.n; zeigePferde(); window.scrollTo(0, 0); }; });
  }

  // ------------------------------------------------------------------ Tab: Bahnen
  function bahnenZeigen() {
    var html = '<div class="card"><h2>Bahnen im Überblick</h2><p class="hint">Favorit = Pferd mit der niedrigsten Ganyan-Quote. Box-Statistik nur für Rennen mit TJK-Programm.</p><div class="tablewrap">';
    var z = BAHNEN.map(function (b) {
      var l = R.filter(function (r) { return r.b === b[0] && r.erg; });
      var tage = {}; l.forEach(function (r) { tage[r.d] = 1; });
      var fav = 0, favN = 0, gy = [], boeden = {};
      l.forEach(function (r) {
        var f = r.p.filter(function (p) { return p.gy && p.st !== "nichtstarter"; }).sort(function (x, y) { return x.gy - y.gy; })[0];
        var s = r.p.find(function (p) { return p.pl === 1; });
        if (f) { favN++; if (f.pl === 1) fav++; }
        if (s && s.gy) gy.push(s.gy);
        boeden[r.boden || "?"] = (boeden[r.boden || "?"] || 0) + 1;
      });
      gy.sort(function (a, c) { return a - c; });
      return "<tr>" + td(esc(b[1]), null, "l") + td(Object.keys(tage).length) + td(l.length) + td(Object.keys(boeden).map(function (k) { return esc(k) + " " + boeden[k]; }).join(", ") || "–", null, "l") +
        td(favN ? pct(fav / favN, 0) : "–", favN ? fav / favN : -1) + td(gy.length ? gy[Math.floor(gy.length / 2)].toFixed(2) : "–", gy.length ? gy[Math.floor(gy.length / 2)] : 0) + "</tr>";
    });
    html += tabelle([["Bahn", "l"], ["Renntage"], ["Rennen"], ["Boden", "l"], ["Favorit gewinnt"], ["Median Sieger-Ganyan"]], z) + "</div></div>";
    // Box- und Startnummer-Statistik
    var boxSt = {}, nB = 0;
    R.forEach(function (r) {
      if (!r.erg || !r.prog) return;
      var n = r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length;
      r.p.forEach(function (p) {
        if (!p.box || p.pl == null) return;
        var grp = p.box <= 3 ? "1–3 (innen)" : p.box <= 6 ? "4–6" : p.box <= 9 ? "7–9" : "10+ (außen)";
        var dg = r.dist <= 1400 ? "bis 1400 m" : r.dist <= 1900 ? "1500–1900 m" : "ab 2000 m";
        var k = dg + "|" + grp, o = boxSt[k] = boxSt[k] || { n: 0, s: 0, t3: 0, erw: 0 };
        o.n++; nB++; if (p.pl === 1) o.s++; if (p.pl <= 3) o.t3++; o.erw += 1 / n;
      });
    });
    html += '<div class="card"><h2>Startbox (Draw Bias)</h2><p class="hint">Erwartet = Siege bei reinem Zufall. Mehr Siege als erwartet = Vorteil. Wenig Daten bedeutet: noch vorsichtig lesen.</p>';
    html += nB ? '<div class="tablewrap">' + tabelle([["Distanz", "l"], ["Box", "l"], ["Starts"], ["Siege"], ["erwartet"], ["Top 3"], ["Sieg %"]], Object.keys(boxSt).sort().map(function (k) {
      var o = boxSt[k], t = k.split("|");
      return "<tr>" + td(t[0], null, "l") + td(t[1], null, "l") + td(o.n) + td(o.s) + td(o.erw.toFixed(1)) + td(o.t3) + td(pct(o.s / o.n, 0), o.s / o.n) + "</tr>";
    })) + "</div>" : '<p class="muted">Noch keine Rennen mit Programm und Ergebnis.</p>';
    html += "</div>";
    $("bOut").innerHTML = html;
    $("bOut").querySelectorAll("table").forEach(sortierbar);
  }

  // ------------------------------------------------------------------ Tab: Rückprüfung
  function rueckInit() {
    stadtOptionen($("rkStadt"), true, "");
    $("rkArt").onchange = rueckZeigen; $("rkStadt").onchange = rueckZeigen;
    wettenLaden(wettenInit);
  }
  // rechnet in kurzen Häppchen, damit die Seite dabei bedienbar bleibt; Tabelle zeigt zuerst die neuesten Rennen
  var RK_ZEILEN = 300;
  function rueckZeigen() {
    var lauf = ++RK_LAUF;
    var art = $("rkArt").value, b = $("rkStadt").value;
    var l = R.filter(function (r) { return r.erg && (art === "alle" || r.prog) && (!b || r.b === b); });
    if (!l.length) { $("rkOut").innerHTML = '<p class="warn">Noch keine passenden gelaufenen Rennen. Sobald zu einem Tagesprogramm (CSV) auch das Ergebnis (PDF) importiert ist, erscheint es hier.</p>'; return; }
    var m = { n: 0, sieg: 0, top3: 0, fav: 0, zufall: 0, ll: 0, llM: 0, roi: 0, roiN: 0, ueber: 0, rangS: 0 }, zeilen = [];
    function rechne(r) {
      var e = bewerte(r, true), s = e.res.find(function (x) { return x.p.pl === 1; });
      if (!s) return;
      var top = e.ord[0], fav = e.res.slice().sort(function (a, c) { return (c.markt || 0) - (a.markt || 0); })[0];
      var ist3 = e.res.filter(function (x) { return x.p.pl && x.p.pl <= 3; }).map(function (x) { return x.p.id; });
      var tip3 = e.ord.slice(0, 3).map(function (x) { return x.p.id; });
      var ueber = tip3.filter(function (id) { return ist3.indexOf(id) >= 0; }).length;
      m.n++; if (top === s) m.sieg++; if (tip3.indexOf(s.p.id) >= 0) m.top3++; if (fav && fav.markt != null && fav === s) m.fav++;
      m.zufall += 1 / e.n; m.ll += -Math.log(Math.max(s.pSieg, 1e-4)); if (s.markt != null) m.llM += -Math.log(Math.max(s.markt, 1e-4));
      if (top.p.gy || top === s) { m.roiN++; if (top === s && s.p.gy) m.roi += s.p.gy; }
      m.ueber += ueber; m.rangS += s.rang;
      zeilen.push("<tr>" + td(fmtD(r.d), r.d) + td((FLAGGE[r.land] || "") + " " + esc(BAHN_NAME[r.b]), null, "l") + td((r.nr || "") + ". " + r.z) + td(e.n) +
        td(e.ord.slice(0, 3).map(function (x) { return x.p.nr; }).join(" – ")) + td(r.p.filter(function (p) { return p.pl && p.pl <= 3; }).sort(function (a, c) { return a.pl - c.pl; }).map(function (p) { return p.nr; }).join(" – ")) +
        td(top === s ? '<span class="ok">✅</span>' : '<span class="bad">❌</span>', top === s ? 1 : 0) + td(s.rang, s.rang) + td(pct(s.pSieg, 0), s.pSieg) + td(ueber + "/3", ueber) + "</tr>");
    }
    var i = 0;
    (function stueck() {
      if (lauf !== RK_LAUF) return; // inzwischen andere Auswahl
      var t0 = performance.now();
      while (i < l.length && performance.now() - t0 < 30) rechne(l[i++]);
      if (i < l.length) { $("rkOut").innerHTML = '<p class="muted">Rechne ' + i + " / " + l.length + " Rennen</p>"; setTimeout(stueck, 0); return; }
      zeilen.reverse(); rueckAusgabe(m, zeilen, RK_ZEILEN);
    })();
  }
  function rueckAusgabe(m, zeilen, max) {
    if (!m.n) { $("rkOut").innerHTML = '<p class="muted">Keine Rennen für diese Auswahl.</p>'; return; }
    $("rkOut").innerHTML = '<div class="tiles">' +
      kachel(m.n, "Rennen geprüft") + kachel(pct(m.sieg / m.n, 0), "Unser Tipp 1 hat gewonnen") + kachel(pct(m.fav / m.n, 0), "Markt-Favorit hat gewonnen") +
      kachel(pct(m.zufall / m.n, 0), "reiner Zufall") + kachel(pct(m.top3 / m.n, 0), "Sieger in unseren Top 3") + kachel((m.ueber / m.n).toFixed(2) + " / 3", "richtige Pferde in den Top 3") +
      kachel((m.rangS / m.n).toFixed(1), "Ø Prognose-Rang des Siegers") + kachel(m.roiN ? pct(m.roi / m.roiN, 0) : "–", "Rendite: 1 TL Ganyan auf Tipp 1") +
      kachel((m.ll / m.n).toFixed(2) + (m.llM ? " / " + (m.llM / m.n).toFixed(2) : ""), "Log-Loss Modell / Markt (kleiner = besser)") + "</div>" +
      (m.n < 100 ? '<p class="warn">Erst ' + m.n + " Rennen: Die Zahlen schwanken noch stark. Aussagekräftig wird es ab etwa 200–300 Rennen.</p>" : "") +
      '<div class="tablewrap">' + tabelle([["Datum"], ["Bahn", "l"], ["Rennen"], ["Starter"], ["Tipp 1–2–3"], ["Einlauf 1–2–3"], ["Tipp 1 ok"], ["Rang Sieger"], ["Sieg % Sieger"], ["Top 3"]], zeilen.slice(0, max)) + "</div>" +
      (zeilen.length > max ? '<p class="hint"><span>Neueste ' + max + " von " + zeilen.length + ' Rennen</span> · <a href="#" id="rkAlle">alle anzeigen</a></p>' : "");
    sortierbar($("rkOut").querySelector("table"));
    if ($("rkAlle")) $("rkAlle").onclick = function (ev) { ev.preventDefault(); rueckAusgabe(m, zeilen, Infinity); };
  }
  function kachel(v, l) { return '<div class="tile"><div class="v">' + v + '</div><div class="l">' + l + "</div></div>"; }

  // ------------------------------------------------------------------ Rückprüfung: Virtuelle Wetten (Spielgeld)
  // Daten: inhalt/wetten_rueck.bin (rückwirkend, einmal gerechnet) und inhalt/wetten_live.bin (GitHub schreibt Tipps
  // vor dem Rennen fest und wertet aus, scripts/wetten.py). Die Seite rechnet hier nur Summen.
  var WET = { r: window.WETTEN_RUECK || null, l: window.WETTEN_LIVE || null, geladen: false };
  var WART = { altili1000: "Altılı (unter 1.000 TL)", altili5000: "Altılı (unter 5.000 TL)", altili7500: "7500", ikili: "İkili (100 TL)", zweier: "Zweierwette (10 €)", dreier: "Dreierwette (10 €)", sieg: "Win / Sieg (HK$10)", quinella: "Quinella (HK$10)" };
  function wArt(w) { return w.t === "altili" ? "altili" + w.budget : w.t; }
  function wettenLaden(fertig) {
    if (WET.geladen) { fertig(); return; }
    var code = zugangscode();
    if (location.protocol === "file:" || !window.fetch || !code || !window.crypto || !crypto.subtle || !window.DecompressionStream) { WET.geladen = true; fertig(); return; }
    Promise.all([
      binLaden("wetten_rueck.bin", code).then(function (d) { WET.r = d; }).catch(function () {}),
      binLaden("wetten_live.bin", code).then(function (d) { WET.l = d; }).catch(function () {})
    ]).then(function () { WET.geladen = true; fertig(); });
  }
  function geld(x, land) {
    if (x == null || isNaN(x)) return "–";
    var s = Math.round(x).toLocaleString(window.SPRACHE === "en" ? "en-US" : "de-DE");
    return s + " " + lWaehr(land);
  }
  function wettenListe() {
    if ($("wkQuelle").value === "rueck") return (WET.r && WET.r.wetten) || [];
    var out = [];
    if (WET.l && WET.l.tage) Object.keys(WET.l.tage).forEach(function (k) { var t = WET.l.tage[k]; t.wetten.forEach(function (w) { w._fest = t.fest; out.push(w); }); });
    return out;
  }
  function wSumme(l) {
    var m = { n: l.length, gew: 0, e: 0, a: 0, t: 0, tq: 0, offen: 0, ung: 0, b6: 0, b5: 0, alt: 0 };
    l.forEach(function (w) {
      if (w.st === "offen") { m.offen++; return; }
      if (w.st === "ungueltig") { m.ung++; return; }
      if (w.t === "altili") { m.alt++; if (w.beine === 6) m.b6++; if (w.beine === 5) m.b5++; }
      if (w.st === "treffer_ohne_quote") { m.tq++; return; }
      if (w.aus == null) return;
      m.gew++; m.e += w.e; m.a += w.aus; if (w.st === "gewonnen") m.t++;
    });
    m.g = m.a - m.e; m.roi = m.e ? m.g / m.e : null; m.quote = (m.gew + m.tq) ? (m.t + m.tq) / (m.gew + m.tq) : null;
    return m;
  }
  function roiHtml(x) { return x == null ? "–" : '<span class="' + (x >= 0 ? "ok" : "bad") + '">' + (x >= 0 ? "+" : "") + (100 * x).toFixed(1) + " %</span>"; }
  function wettenInit() {
    var st = {}; ((WET.r && WET.r.wetten) || []).concat(wettenListe()).forEach(function (w) { st[w.b] = 1; });
    $("wkStadt").innerHTML = '<option value="">alle</option>' + Object.keys(st).sort().map(function (b) { return '<option value="' + esc(b) + '">' + esc(BAHN_NAME[b] || b) + "</option>"; }).join("");
    ["wkQuelle", "wkLand", "wkArt", "wkStadt", "wkAnsicht"].forEach(function (id) { $(id).onchange = wettenZeigen; });
    if (!(WET.l && WET.l.tage && Object.keys(WET.l.tage).length)) $("wkQuelle").value = "rueck"; // noch keine Live-Tipps
    wettenZeigen();
  }
  function wettenZeigen() {
    var quelle = $("wkQuelle").value, land = $("wkLand").value, art = $("wkArt").value, stadt = $("wkStadt").value;
    var alle = wettenListe();
    var l = alle.filter(function (w) { return (!land || w.l === land) && (!art || wArt(w) === art) && (!stadt || w.b === stadt); });
    var html = "";
    if (!alle.length) {
      $("wkOut").innerHTML = '<p class="warn">' + (quelle === "live" ? "Noch keine festgeschriebenen Live-Tipps. GitHub schreibt sie alle 3 Stunden für heute und morgen fest, spätestens 20 Minuten vor dem 1. Rennen." : "Keine rückwirkenden Wetten geladen.") + "</p>";
      return;
    }
    // Kacheln je Land (TL und € nicht mischen)
    LAENDER.forEach(function (ld) {
      var x = l.filter(function (w) { return w.l === ld; }); if (!x.length) return;
      var m = wSumme(x);
      html += "<h3>" + lName(ld) + "</h3>" + '<div class="tiles">' +
        kachel(m.n, "Wetten") + kachel(geld(m.e, ld), "Einsatz") + kachel(geld(m.a, ld), "Auszahlung") +
        kachel('<span class="' + (m.g >= 0 ? "ok" : "bad") + '">' + (m.g >= 0 ? "+" : "") + geld(m.g, ld) + "</span>", "Gewinn / Verlust") + kachel(roiHtml(m.roi), "ROI") +
        kachel(m.t + m.tq, "Treffer") + kachel(m.quote == null ? "–" : pct(m.quote, 1), "Trefferquote") +
        (m.alt ? kachel(m.b6 + " / " + m.b5, "Altılı 6/6 · 5/6") : "") + (m.offen ? kachel(m.offen, "noch offen") : "") + "</div>";
    });
    // Übersicht je Land und Wettart
    var gr = {}; l.forEach(function (w) { var k = w.l + "|" + wArt(w) + "|" + (w.mv || "1"); (gr[k] = gr[k] || []).push(w); });
    html += "<h3>Je Wettart</h3>" + '<div class="tablewrap">' + tabelle([["Land", "l"], ["Wettart", "l"], ["Modell"], ["Wetten"], ["gewertet"], ["Treffer"], ["Trefferquote"], ["Einsatz"], ["Auszahlung"], ["Gewinn / Verlust"], ["ROI"], ["6/6"], ["5/6"], ["ohne Quote / nicht angeboten"]],
      Object.keys(gr).sort().map(function (k) {
        var x = gr[k], m = wSumme(x), ld = x[0].l, istA = x[0].t === "altili";
        return "<tr>" + td(lFlagge(ld)) + td(WART[wArt(x[0])] || wArt(x[0]), null, "l") + td("v" + (x[0].mv || "1")) + td(m.n) + td(m.gew) + td(m.t + m.tq, m.t + m.tq) + td(m.quote == null ? "–" : pct(m.quote, 1), m.quote) +
          td(geld(m.e, ld), m.e) + td(geld(m.a, ld), m.a) + td(geld(m.g, ld), m.g) + td(roiHtml(m.roi), m.roi) + td(istA ? m.b6 : "–") + td(istA ? m.b5 : "–") + td(m.ung + m.tq) + "</tr>";
      })) + "</div>";
    // Verlauf je Monat / Tag
    var tag = $("wkAnsicht").value === "tag", ver = {};
    l.forEach(function (w) { var k = (tag ? w.d : w.d.slice(0, 7)) + "|" + w.l; (ver[k] = ver[k] || []).push(w); });
    var kum = {}; LAENDER.forEach(function (x) { kum[x] = 0; });
    var vz = Object.keys(ver).sort().map(function (k) {
      var x = ver[k], m = wSumme(x), ld = x[0].l, p = k.split("|")[0]; kum[ld] += m.g;
      return "<tr>" + td(tag ? fmtD(p) : p.slice(5) + "/" + p.slice(0, 4), p) + td(lFlagge(ld)) + td(m.n) + td(m.t + m.tq) + td(geld(m.e, ld), m.e) + td(geld(m.a, ld), m.a) + td(geld(m.g, ld), m.g) + td(roiHtml(m.roi), m.roi) + td(geld(kum[ld], ld), kum[ld]) + "</tr>";
    }).reverse();
    html += "<h3>" + (tag ? "Verlauf je Tag" : "Verlauf je Monat") + "</h3>" + '<div class="tablewrap" style="max-height:420px;overflow:auto">' + tabelle([["Zeitraum"], ["Land"], ["Wetten"], ["Treffer"], ["Einsatz"], ["Auszahlung"], ["Gewinn / Verlust"], ["ROI"], ["Summe bis dahin"]], vz) + "</div>";
    html += modellProtokoll(l);
    html += wettenVerbessern(l, quelle);
    html += wettenEinzeln(l);
    if (quelle === "live") html += wettenSiegel();
    $("wkOut").innerHTML = html;
    $("wkOut").querySelectorAll("table").forEach(sortierbar);
  }
  function modellProtokoll(l) {
    var M = (WET.l && WET.l.modelle) || (WET.r && WET.r.modelle) || [], da = {};
    l.forEach(function (w) { da[w.mv || "1"] = (da[w.mv || "1"] || 0) + 1; });
    if (!M.length) return "";
    return "<h3>Modell-Änderungen (Protokoll)</h3>" + '<p class="hint">Jede Wette ist mit der Modell-Version gerechnet, die beim Festschreiben galt; „Je Wettart“ zeigt die Versionen getrennt. Rückwirkende Wetten werden immer mit dem aktuellen Modell neu gerechnet (ein Test, keine echte Vorhersage). Live-Wetten werden nie nachträglich geändert.</p>' +
      '<div class="tablewrap">' + tabelle([["Version"], ["gilt ab"], ["Einstellungen", "l"], ["Grund", "l"], ["Wetten in dieser Auswahl"]], M.map(function (v) {
        var c = v.cfg, e = "Form " + c.wForm + " · Box " + c.wBox + " · Speed " + c.wSpeed + " · Boden " + c.wBoden + " · Jockey/Trainer " + c.wPers + " · Gewicht " + c.wGew + " · tau " + c.tau;
        return "<tr>" + td("v" + v.v) + td(fmtD(v.ab), v.ab) + td(esc(e), null, "l") + td(esc(v.grund), null, "l") + td(da[v.v] || 0) + "</tr>";
      })) + "</div>";
  }
  function wettenVerbessern(l, quelle) {
    var einzel = l.filter(function (w) { return w.t !== "altili"; });
    function distK(d) { return d == null ? "?" : d <= 1300 ? "bis 1300 m" : d <= 1700 ? "1301–1700 m" : d <= 2100 ? "1701–2100 m" : "über 2100 m"; }
    function feldK(n) { return n <= 7 ? "bis 7 Starter" : n <= 10 ? "8–10 Starter" : n <= 13 ? "11–13 Starter" : "14+ Starter"; }
    var dims = [["Stadt", function (w) { return BAHN_NAME[w.b] || w.b; }], ["Boden", function (w) { return w.boden || "?"; }], ["Distanz", function (w) { return distK(w.dist); }],
      ["Feldgröße", function (w) { return feldK(w.n || 0); }], ["Kategorie", function (w) { return w.kat || "?"; }]];
    var html = "<h3>Selbst verbessern: Wo liegt das Modell besser oder schlechter?</h3>" +
      '<p class="hint">Einzelwetten (İkili, Zweier-, Dreierwette) nach Merkmal des Rennens. Unter 30 gewerteten Wetten ist der Unterschied meist Zufall (grau).</p>';
    if (!einzel.length) return html + '<p class="muted">Noch keine Einzelwetten.</p>';
    html += '<div class="row" style="align-items:flex-start">';
    dims.forEach(function (dm) {
      var g = {}; einzel.forEach(function (w) { var k = w.l + "|" + dm[1](w); (g[k] = g[k] || []).push(w); });
      var z = Object.keys(g).map(function (k) { return { k: k, m: wSumme(g[k]), ld: g[k][0].l }; }).filter(function (x) { return x.m.gew + x.m.tq > 0; })
        .sort(function (a, b) { return (b.m.roi == null ? -9 : b.m.roi) - (a.m.roi == null ? -9 : a.m.roi); });
      html += '<div class="tablewrap" style="flex:1 1 300px;max-height:320px;overflow:auto">' + tabelle([[dm[0], "l"], ["gewertet"], ["Trefferquote"], ["ROI"]], z.map(function (x) {
        var wenig = x.m.gew + x.m.tq < 30;
        return '<tr' + (wenig ? ' class="muted"' : "") + ">" + td(lFlagge(x.ld) + " <span>" + esc(x.k.split("|")[1]) + "</span>", null, "l") + td(x.m.gew + x.m.tq) + td(x.m.quote == null ? "–" : pct(x.m.quote, 1), x.m.quote) + td(roiHtml(x.m.roi), x.m.roi) + "</tr>";
      })) + "</div>";
    });
    html += "</div>";
    var V = WET.r && WET.r.verbessern;
    if (V && quelle === "rueck") {
      var std = V.varianten[0];
      html += "<h3>Welche Einstellungen wären rückblickend besser gewesen?</h3>" +
        '<p class="hint">Log-Loss des Siegers (kleiner = besser) und wie oft unser Tipp 1 gewonnen hat. Training: Rennen vor ' + fmtD(V.grenze) + ", Test: ab " + fmtD(V.grenze) +
        ". Nur eine Änderung, die im Training UND im Test besser ist (grün), ist ein echter Hinweis – alles andere ist wahrscheinlich Überanpassung (das Modell lernt den Zufall der Vergangenheit). Zum Vergleich der Markt (Ganyan-Schlussquote, vor dem Rennen nicht bekannt): Training " +
        V.markt.train.ll.toFixed(3) + " / " + pct(V.markt.train.top, 1) + ", Test " + V.markt.test.ll.toFixed(3) + " / " + pct(V.markt.test.top, 1) + ".</p>" +
        '<div class="tablewrap">' + tabelle([["Einstellung", "l"], ["Log-Loss Training"], ["Tipp 1 gewinnt (Training)"], ["Log-Loss Test"], ["Tipp 1 gewinnt (Test)"], ["Urteil", "l"]], V.varianten.map(function (v) {
          var besser = v.name !== "Standard" && v.train_ll < std.train_ll && v.test_ll < std.test_ll;
          var schlechter = v.train_ll > std.train_ll && v.test_ll > std.test_ll;
          return "<tr" + (besser ? ' style="background:#e9f7ee"' : "") + ">" + td(esc(v.name), null, "l") + td(v.train_ll.toFixed(3), v.train_ll) + td(pct(v.train_top, 1), v.train_top) + td(v.test_ll.toFixed(3), v.test_ll) + td(pct(v.test_top, 1), v.test_top) +
            td(v.name === "Standard" ? "Ausgangspunkt" : besser ? "besser in beiden Zeiträumen" : schlechter ? "schlechter" : "unklar", null, "l") + "</tr>";
        })) + "</div>";
    }
    return html;
  }
  function wettenEinzeln(l) {
    var x = l.slice().sort(function (a, b) { return (b.d + (b.z || "") + b.b).localeCompare(a.d + (a.z || "") + a.b); }).slice(0, 300);
    var ST = { gewonnen: '<span class="ok">✅ gewonnen</span>', verloren: '<span class="bad">❌ verloren</span>', offen: "⏳ offen", ungueltig: "– nicht angeboten", treffer_ohne_quote: "✅ Treffer (Quote fehlt)" };
    return "<h3>Einzelne Wetten (neueste 300)</h3>" + '<div class="tablewrap" style="max-height:520px;overflow:auto">' + tabelle([["Datum"], ["Stadt", "l"], ["Koşu / Rennen"], ["Wettart", "l"], ["Tipp", "l"], ["Einlauf", "l"], ["Einsatz"], ["Auszahlung"], ["Status", "l"]],
      x.map(function (w) {
        var tipp, einl, ko;
        if (w.t === "altili") {
          tipp = w.sel.map(function (s) { return s.join(","); }).join(" / ") + ' <span class="muted small">(' + w.kolon + " Kolon × " + String(w.birim).replace(".", ",") + " TL" + (w.misli > 1 ? " × " + w.misli : "") + ")</span>";
          einl = w.beine != null ? w.beine + "/6" : "–"; ko = w.nrs[0] + "–" + w.nrs[5] + ". Koşu";
        } else {
          tipp = w.tip.join(w.t === "ikili" ? " + " : " – ");
          einl = w.einl ? w.einl.map(function (n) { return n == null ? "?" : n; }).join(" – ") : "–"; ko = (w.nr || "") + ". " + (w.z || "");
        }
        return "<tr>" + td(fmtD(w.d), w.d) + td(esc(BAHN_NAME[w.b] || w.b), null, "l") + td(ko) + td(WART[wArt(w)] || w.t, null, "l") + td(tipp, null, "l") + td(einl, null, "l") +
          td(geld(w.e, w.l), w.e) + td(w.aus == null ? "–" : geld(w.aus, w.l), w.aus) + td(ST[w.st] || w.st || "", null, "l") + "</tr>";
      })) + "</div>";
  }
  function wettenSiegel() {
    var t = (WET.l && WET.l.tage) || {};
    var z = Object.keys(t).sort().reverse().map(function (k) {
      var v = t[k], p = k.split("|");
      return "<tr>" + td(fmtD(p[1]), p[1]) + td(lFlagge(p[0])) + td(esc(BAHN_NAME[p[2]] || p[2]), null, "l") + td(esc(v.fest)) + td(esc(v.erstes.slice(11)) + ' <span class="muted small">' + esc(v.zone) + "</span>") + td(v.wetten.length) + td('<code class="small">' + esc(v.hash.slice(0, 16)) + "…</code>", null, "l") + "</tr>";
    });
    return "<h3>Siegel: wann wurden die Tipps festgeschrieben?</h3>" +
      '<p class="hint">Jeder Renntag wird genau einmal vor dem 1. Rennen festgeschrieben und danach nie geändert. Der Fingerabdruck (SHA-256) der Tipps steht mit Datum öffentlich bei GitHub in tipps/siegel.csv – so kann jeder nachprüfen, dass nichts nachträglich verändert wurde.</p>' +
      '<div class="tablewrap">' + tabelle([["Renntag"], ["Land"], ["Stadt", "l"], ["festgeschrieben (UTC)"], ["1. Rennen"], ["Wetten"], ["Fingerabdruck", "l"]], z) + "</div>";
  }

  // ------------------------------------------------------------------ Tab: Expertentipps
  // Daten: inhalt/yorum.bin (scripts/yorum_aktuell.py, alle 3 Stunden) bzw. lokal window.YORUM_AKTUELL.
  // Unabhängige Quellen für den Konsens (je gleiches Gewicht): İstinye (alle Rubriken zusammen = EINE Quelle),
  // BANKOCU (Modell) und yenibeygir (beste Kuponcus + Masse aller Kupons zusammen = EINE Quelle).
  var YO = { d: window.YORUM_AKTUELL || null, geladen: false, nr: null, alle: false };
  function yorumLaden(fertig) {
    if (YO.geladen) { fertig(); return; }
    var code = zugangscode();
    if (location.protocol === "file:" || !window.fetch || !code || !window.crypto || !crypto.subtle || !window.DecompressionStream) { YO.geladen = true; fertig(); return; }
    binLaden("yorum.bin", code).then(function (d) { YO.d = d; }).catch(function () {}).then(function () { YO.geladen = true; fertig(); });
  }
  function eigeneTipps() { try { return JSON.parse(localStorage.getItem("pr-tahmin") || "[]"); } catch (e) { return []; } }
  function alleTipps() { return ((YO.d && YO.d.tipps) || []).concat(eigeneTipps()); }
  function quelleVon(t) { return t.q === "istinyeganyan.com" ? "ist" : t.q === "bankocu.net" ? "bk" : t.q === "yenibeygir.com" ? "kup" : t.q === "ganyantime2.com" ? "gt" : "eigen"; }
  // Land des Reiters: das oben gewählte, bei "Alle Länder" das hier gewählte
  function yorumInit() {
    var laender = LAENDER.filter(function (l) { return l === "tr" || (window.TIPPGEBER || {})[l]; }), yl = $("yLand");
    var wunsch = ""; try { wunsch = localStorage.getItem("pr-land") || ""; } catch (e) {} // oben gewählt, aber noch ohne Rennen
    opt(yl, (LAND ? [LAND] : laender).map(function (l) { return [l, lName(l)]; }), LAND || (laender.indexOf(wunsch) >= 0 ? wunsch : "tr"));
    yl.closest("label").style.display = LAND ? "none" : "";
    yl.onchange = function () { YO.nr = null; YO.alle = false; yorumLand(); };
    yorumLand();
  }
  function yorumLand() {
    var l = $("yLand").value;
    if (l !== "tr") { tgInit(l); return; }
    yorumLaden(function () {
      if ($("yLand").value !== "tr") return; // inzwischen anderes Land gewählt
      var tage = {}; alleTipps().forEach(function (t) { (tage[t.b] = tage[t.b] || {})[t.d] = 1; });
      var sel = $("yStadt"), bs = BAHNEN.filter(function (b) { return tage[b[0]] && BAHN_LAND[b[0]] === "tr"; });
      sel.innerHTML = '<optgroup label="' + esc(LAND_NAME.tr) + '">' + bs.map(function (b) { return '<option value="' + esc(b[0]) + '">🇹🇷 ' + esc(b[1]) + "</option>"; }).join("") + "</optgroup>";
      var w = $("rStadt") && $("rStadt").value; if (w && tage[w]) sel.value = w;
      function tagOpt() { var l = Object.keys(tage[sel.value] || {}).sort().reverse(), h = heuteISO(); opt($("yTag"), l.map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), l.filter(function (d) { return d >= h; }).pop() || l[0]); }
      sel.onchange = function () { tagOpt(); YO.nr = null; yorumZeigen(); };
      $("yTag").onchange = function () { YO.nr = null; yorumZeigen(); };
      tagOpt(); yorumZeigen();
    });
  }
  function yorumZeigen() {
    var b = $("yStadt").value, d = $("yTag").value, Y = YO.d;
    $("yInfo").innerHTML = Y ? "<span>Stand " + esc(Y.stand) + "</span> · <span>Quellen: istinyeganyan.com (alle Rubriken = 1 Quelle), bankocu.net (Modell), ganyantime2.com (4 Autoren = 1 Quelle), yenibeygir.com (Kupons)</span>" : "";
    if (!b || !d) { $("yOut").innerHTML = '<div class="card">Noch keine Tipps geladen. Sie kommen automatisch, sobald die Quellen sie veröffentlichen (meist am Vormittag des Renntags).</div>'; return; }
    var tag = R.filter(function (r) { return r.b === b && r.d === d; }).sort(function (x, y) { return (x.nr || 0) - (y.nr || 0); });
    var tipps = alleTipps().filter(function (t) { return t.b === b && t.d === d; });
    var nrs = {}; tipps.forEach(function (t) { nrs[t.nr] = 1; });
    tag = tag.filter(function (r) { return nrs[r.nr]; });
    if (!tag.length) { $("yOut").innerHTML = '<div class="card">Für diesen Renntag gibt es keine Tipps.</div>'; return; }
    var naechst = d === heuteISO() ? naechstesRennen(tag, -3) : null;
    var wahl = YO.nr && tag.filter(function (r) { return r.nr === YO.nr; })[0] || naechst || tag[0];
    var html = '<div class="card akKopf"><div class="ortKopf">' + ortDatum(tag[0]) + '</div><div class="hint"><span>Nur Rennen dieser einen Stadt. Rennen-Nummer antippen.</span></div>' + rennKnoepfe(tag, wahl, YO.alle, naechst) + "</div>";
    (YO.alle ? tag : [wahl]).forEach(function (r) { html += yorumRennen(r, tipps.filter(function (t) { return t.nr === r.nr; })); });
    html += yorumRangliste("tr") + tahminEkleHtml();
    $("yOut").innerHTML = html;
    $("yOut").querySelectorAll("table").forEach(sortierbar);
    $("yOut").querySelectorAll("button.akK").forEach(function (k) { k.onclick = function () { if (k.dataset.nr === "alle") { YO.alle = !YO.alle; YO.nr = null; } else { YO.nr = +k.dataset.nr; YO.alle = false; } yorumZeigen(); }; });
    tahminEkleBinden(b, d);
  }
  function yorumRennen(r, tipps) {
    var Y = YO.d || {}, M = ((Y.masse || {})[r.d + "|" + r.b] || {})[String(r.nr)] || null;
    var ist = tipps.filter(function (t) { return quelleVon(t) === "ist"; }), bk = tipps.filter(function (t) { return quelleVon(t) === "bk"; });
    var kup = tipps.filter(function (t) { return quelleVon(t) === "kup"; }), eig = tipps.filter(function (t) { return quelleVon(t) === "eigen"; });
    var gt = tipps.filter(function (t) { return quelleVon(t) === "gt"; });
    var e = bewerte(r), proNr = {}; e.res.forEach(function (x) { proNr[x.p.nr] = x; });
    var agfSum = 0; r.p.forEach(function (p) { if (p.agf != null) agfSum += p.agf; });
    function anteil(liste, nr) { return liste.length ? liste.filter(function (t) { return t.p.indexOf(nr) >= 0; }).length / liste.length : null; }
    var zeilen = r.p.filter(function (p) { return p.nr && p.st !== "nichtstarter"; }).map(function (p) {
      var nr = p.nr, x = proNr[nr];
      var aI = anteil(ist, nr), aB = anteil(bk, nr), aK = anteil(kup, nr), aG = anteil(gt, nr);
      var aM = M && M.n ? (M.c[String(nr)] || 0) / M.n : null, aW = M && M.wn ? (M.w[String(nr)] || 0) / M.wn : null;
      var aY = aK != null && aM != null ? (aK + aM) / 2 : aK != null ? aK : aM; // yenibeygir (Top-Kuponcus + Masse) = EINE Quelle
      var q = [aI, aB, aG, aY].filter(function (v) { return v != null; }), kons = q.length ? q.reduce(function (s, v) { return s + v; }, 0) / q.length : null;
      var agf = p.agf != null && agfSum ? p.agf / agfSum : null, pm = x ? x.pSieg : null;
      var sMarke = tipps.some(function (t) { return t.s && t.s.indexOf(nr) >= 0; });
      var blitz = (aM != null && aM < 0.15 && aW != null && aW >= 2 * Math.max(aM, 0.02)) || (pm != null && agf != null && pm >= 0.1 && pm >= 2 * agf) || sMarke;
      var banko = tipps.filter(function (t) { return t.banko && t.banko.indexOf(nr) >= 0; }).length;
      return { p: p, kons: kons, html: "<tr>" + td("<b>" + nr + "</b>", nr) + td(esc(p.n) + (blitz ? ' <span title="Sürpriz-Kandidat">⚡</span>' : "") + (banko ? ' <span class="pill pA" title="Banko bei ' + banko + '">B×' + banko + "</span>" : ""), null, "l") +
        td(aI == null ? "–" : Math.round(aI * ist.length) + "/" + ist.length, aI == null ? -1 : aI) + td(aB == null ? "–" : aB ? "✓" : "", aB == null ? -1 : aB) +
        td(aG == null ? "–" : Math.round(aG * gt.length) + "/" + gt.length, aG == null ? -1 : aG) +
        td(aK == null ? "–" : Math.round(aK * kup.length) + "/" + kup.length, aK == null ? -1 : aK) + td(aM == null ? "–" : pct(aM, 0), aM == null ? -1 : aM) + td(aW == null ? "–" : pct(aW, 0), aW == null ? -1 : aW) +
        (eig.length ? td(anteil(eig, nr) ? "✓" : "") : "") +
        td(kons == null ? "–" : "<b>" + pct(kons, 0) + "</b>", kons == null ? -1 : kons) + td(agf == null ? "–" : pct(agf, 0), agf == null ? -1 : agf) + td(pm == null ? "–" : pct(pm, 0), pm == null ? -1 : pm) +
        (r.erg ? td(p.pl ? "<b>" + p.pl + "</b>" : "–", p.pl || 99) : "") + "</tr>" };
    }).sort(function (a, b2) { return (b2.kons || 0) - (a.kons || 0); });
    var kopf = [["Nr"], ["Pferd", "l"], ["İstinye"], ["BANKOCU"], ["GanyanTime"], ["Top-Kuponcus"], ["Masse"], ["Masse (gute Kuponcus)"]].concat(eig.length ? [["eigene"]] : []).concat([["Konsens"], ["AGF"], ["Modell"]]).concat(r.erg ? [["Ist"]] : []);
    var nQ = [ist.length, bk.length, gt.length, kup.length || (M && M.n)].filter(Boolean).length; // İstinye, BANKOCU, GanyanTime, yenibeygir
    var detail = tipps.map(function (t) { return "<tr>" + td(esc(t.y), null, "l") + td(esc(t.p.join(" – ")), null, "l") + td(esc((t.banko || []).join(", ")) || "–") + td(esc((t.s || []).join(", ")) || "–") + td(esc(t.q || "eigene"), null, "l") + "</tr>"; });
    return '<div class="race"><div class="rh"><span class="ortTitel">' + ortDatum(r) + "</span><b>" + (r.nr || "") + ". Koşu" + (r.z ? " · " + zeitHtml(r) : "") + "</b><span>" + nQ + " unabhängige Quellen</span>" + (M ? "<span>" + M.n + " Kupons (Masse)</span>" : "") + "</div>" +
      '<div class="tablewrap">' + tabelle(kopf, zeilen.map(function (z) { return z.html; })) + "</div>" +
      '<details style="margin:8px 12px"><summary>Alle Tipps einzeln (' + tipps.length + ")</summary>" + '<div class="tablewrap">' + tabelle([["Experte", "l"], ["Pferde", "l"], ["Banko"], ["Sürpriz"], ["Quelle", "l"]], detail) + "</div></details></div>";
  }
  // Rangliste: wie oft stand der Sieger im Tipp? (aus dem Archiv, nur gelaufene Rennen)
  function yorumRangliste(land) {
    var sieg = {}; R.forEach(function (r) { if (!r.erg) return; var s = r.p.filter(function (p) { return p.pl === 1; })[0]; if (s) sieg[r.d + "|" + r.b + "|" + r.nr] = s.nr; });
    var st = {};
    (land === "tr" ? alleTipps() : eigeneTipps().concat(tgAuto(land).tipps)).forEach(function (t) {
      if (!t.auto && (BAHN_LAND[t.b] || "tr") !== land) return;
      var s = sieg[t.d + "|" + t.b + "|" + t.nr]; if (s == null) return;
      var o = st[t.y] = st[t.y] || { n: 0, h: 0, pf: 0, bn: 0, bh: 0, q: t.q };
      o.n++; o.pf += t.p.length; if (t.p.indexOf(s) >= 0) o.h++;
      if (t.banko && t.banko.length) { o.bn++; if (t.banko.indexOf(s) >= 0) o.bh++; }
    });
    var ks = Object.keys(st).sort(function (a, b) { return st[b].h / st[b].n - st[a].h / st[a].n || st[b].n - st[a].n; });
    var html = '<div class="card"><h2>Rangliste der Experten</h2><p class="hint">Gezählt werden nur gelaufene Rennen mit Ergebnis. Treffer = Sieger stand im Tipp. Wer viele Pferde nennt, trifft leichter: darum „Ø Pferde“ mitlesen. Unter 20 Rennen ist die Quote noch Zufall.</p>';
    html += ks.length ? '<div class="tablewrap">' + tabelle([["#"], ["Experte", "l"], ["Rennen"], ["Treffer"], ["Trefferquote"], ["Ø Pferde"], ["Banko"], ["Banko-Treffer"]], ks.map(function (k, i) {
      var o = st[k]; return "<tr" + (o.n < 20 ? ' class="muted"' : "") + ">" + td(i + 1) + td(esc(k), null, "l") + td(o.n) + td(o.h) + td(pct(o.h / o.n, 0), o.h / o.n) + td((o.pf / o.n).toFixed(1), o.pf / o.n) + td(o.bn) + td(o.bn ? pct(o.bh / o.bn, 0) : "–", o.bn ? o.bh / o.bn : -1) + "</tr>";
    })) + "</div>" : '<p class="muted">Noch keine gelaufenen Rennen mit Tipps im Archiv.</p>';
    var B = (land === "tr" && YO.d && YO.d.besten) || [];
    if (B.length) html += '<h3>Beste yenibeygir-Kuponcus (Bilanz)</h3><p class="hint">Ayaks = ausgewertete Rennen aus ihren Kupons, Treffer = Sieger dabei, erwartet = Treffer bei reinem Zufall (je nach Breite des Kupons). Wert 2,0 = doppelt so oft wie Zufall. Die Bilanz beginnt mit wenigen Renntagen und wächst täglich.</p><div class="tablewrap">' +
      tabelle([["#"], ["Kuponcu", "l"], ["Ayaks"], ["Treffer"], ["erwartet"], ["Wert"], ["Kupons"], ["6/6"]], B.map(function (x, i) { return "<tr>" + td(i + 1) + td("@" + esc(x.u), null, "l") + td(x.a) + td(x.h) + td(x.e.toFixed(1), x.e) + td(x.wert.toFixed(2), x.wert) + td(x.k) + td(x.t) + "</tr>"; })) + "</div>";
    return html + "</div>";
  }
  // Eigene Tipps (nur auf diesem Gerät gespeichert)
  function tahminEkleHtml() {
    var n = eigeneTipps().length;
    return '<div class="card"><h2>Tahmin ekle (eigener Tipp)</h2><p class="hint">Je Zeile ein Rennen: „Koşu: Pferde“, z. B. „3: 8-2-1“. Ein einzelnes Pferd zählt als Banko. Bleibt nur auf diesem Gerät gespeichert und erscheint in der Tabelle als „eigene“ und in der Rangliste.</p>' +
      '<div class="row"><label class="f">Name<input type="text" id="taName" placeholder="z. B. Ben"></label></div>' +
      '<textarea id="taText" rows="5" style="width:100%;max-width:420px;margin-top:8px;font-size:14px" placeholder="3: 8-2-1"></textarea><div class="row" style="margin-top:8px"><button id="taOk">Speichern</button>' +
      (n ? ' <button class="sec" id="taWeg">Eigene Tipps dieses Renntags löschen</button>' : "") + '</div><p class="hint" id="taMeld"></p></div>';
  }
  function tahminEkleBinden(b, d) {
    $("taOk").onclick = function () {
      var name = ($("taName").value || "").trim() || "Ich", neu = tippsLesen($("taText").value, b, d, "Eigener Tipp · " + name);
      if (!neu.length) { $("taMeld").textContent = "Nichts erkannt. Beispiel: 3: 8-2-1"; return; }
      tippsSpeichern(neu);
      yorumZeigen();
    };
    if ($("taWeg")) $("taWeg").onclick = function () {
      try { localStorage.setItem("pr-tahmin", JSON.stringify(eigeneTipps().filter(function (t) { return !(t.d === d && t.b === b); }))); } catch (e) {}
      yorumZeigen();
    };
  }

  // ------------------------------------------------------------------ Expertentipps: alle Länder außer Türkei
  // Die Tippgeber stehen in tippgeber.js (Namen + Links). Mit auto: 1 kommen ihre Tipps automatisch aus inhalt/tipps.bin, die
  // übrigen Seiten verbieten das Kopieren oder die Regel ist unklar: nur Link. Eigene Tipps bleiben auf dem Gerät ("pr-tahmin").
  function tx(de, tr, en) { return { tr: tr, en: en }[window.SPRACHE] || de; }
  // "3: 8-2-1" je Zeile -> Tipps; die Reihenfolge der Pferde bleibt erhalten
  function tippsLesen(text, b, d, wer) {
    var neu = [];
    String(text || "").split(/\n/).forEach(function (z) {
      var m = z.match(/^\s*(\d{1,2})\s*[:.)]\s*(.+)$/); if (!m) return;
      var p = (m[2].match(/\d{1,2}/g) || []).map(Number).filter(function (x, i, a) { return x > 0 && a.indexOf(x) === i; });
      if (p.length) neu.push({ d: d, b: b, nr: +m[1], y: wer, q: "eigene", p: p, banko: p.length === 1 ? p : [], s: [] });
    });
    return neu;
  }
  function tippsSpeichern(neu) {
    var alt = eigeneTipps().filter(function (t) { return !neu.some(function (x) { return x.d === t.d && x.b === t.b && x.nr === t.nr && x.y === t.y; }); });
    try { localStorage.setItem("pr-tahmin", JSON.stringify(alt.concat(neu))); return true; } catch (e) { return false; }
  }
  // Matrix eines Rennens: je Pferd, auf welchem Platz jeder Tippgeber es nennt, wie oft es genannt und wie oft es Erster ist
  function tippMatrix(pferde, tipps) {
    var wer = []; tipps.forEach(function (t) { if (wer.indexOf(t.y) < 0) wer.push(t.y); });
    return { wer: wer, zeilen: pferde.map(function (p) {
      var platz = wer.map(function (y) { var t = tipps.filter(function (x) { return x.y === y; })[0], i = t.p.map(String).indexOf(String(p.nr != null ? p.nr : p.n)); return i < 0 ? null : i + 1; });
      return { p: p, platz: platz, n: platz.filter(Boolean).length, erster: platz.filter(function (x) { return x === 1; }).length };
    }).sort(function (a, b) { return b.n - a.n || b.erster - a.erster || (parseInt(a.p.nr, 10) || 99) - (parseInt(b.p.nr, 10) || 99); }) };
  }
  // ---- automatische Tipps: inhalt/tipps.bin (scripts/tipps_aktuell.py, alle 3 Stunden) bzw. lokal window.TIPPS_AKTUELL
  var TP = { d: window.TIPPS_AKTUELL || null, geladen: false };
  function tgLaden(fertig) {
    var code = zugangscode();
    if (TP.geladen || location.protocol === "file:" || !window.fetch || !code || !window.crypto || !crypto.subtle || !window.DecompressionStream) { TP.geladen = true; fertig(); return; }
    binLaden("tipps.bin", code).then(function (d) { TP.d = d; }).catch(function () {}).then(function () { TP.geladen = true; fertig(); });
  }
  // "Belmont Park" und "Belmont" -> "belmont". Gleiche Regel wie bahn_kern() in tipps_aktuell.py
  function bahnKern(s) {
    var l = slugDe(s).split("-"), k = l.filter(function (w) { return !/^(park|downs|racetrack|race|course|racecourse|racing|raceway|at|the|big|a|track)$/.test(w); });
    return (k.length ? k : l).join("-");
  }
  function pferdKern(n) { return String(n || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s*\([a-z]{2,3}\)\s*$/, "").replace(/[^a-z0-9]/g, ""); }
  // Tipps eines Rennens den Pferden zuordnen. Mit Startkarte zählt der Name; steht das Pferd nicht (mehr) auf der Karte, fällt es weg.
  // Ohne Karte entsteht das Feld aus den Tipps selbst: nur die genannten Pferde.
  function tgZuordnen(roh, karte) {
    var feld = [], je = {};
    function suche(nr, n) {
      var k = pferdKern(n);
      return k ? feld.filter(function (p) { return pferdKern(p.n) === k; })[0] || (!karte && nr != null && feld.filter(function (p) { return !p.n && String(p.nr) === String(nr); })[0]) || null
        : feld.filter(function (p) { return String(p.nr) === String(nr); })[0] || null;
    }
    if (karte) feld = karte.p;
    else roh.forEach(function (t) { t.p.forEach(function (x) { // erst alle mit Namen, dann Nummern ohne Namen (sonst doppelt)
      if (x[1]) { var p = suche(x[0], x[1]); if (!p) feld.push({ nr: x[0], n: x[1] }); else if (p.nr == null) p.nr = x[0]; }
    }); });
    if (!karte) roh.forEach(function (t) { t.p.forEach(function (x) { if (!x[1] && !suche(x[0], "")) feld.push({ nr: x[0], n: "" }); }); });
    je.feld = feld;
    je.tipps = roh.map(function (t) {
      var p = []; t.p.forEach(function (x) { var q = suche(x[0], x[1]); if (q && q.st !== "nichtstarter" && p.indexOf(tgNr(q)) < 0) p.push(tgNr(q)); });
      return { d: t.d, b: t.b, bn: t.bn, nr: t.nr, y: t.y, q: t.q, p: p, banko: [], s: [], auto: 1 };
    }).filter(function (t) { return t.p.length; });
    return je;
  }
  function tgNr(p) { return p.nr != null ? p.nr : p.n; }
  // Alle automatischen Tipps eines Landes, mit dem Bahn-Kürzel der Rennkarten. ohne[d|b|nr] = Ersatzrennen, wenn die Karte noch fehlt
  function tgAuto(land) {
    var kern = {}, karten = {}, plan = {}, gruppen = {}, aus = { tipps: [], ohne: {}, bahnen: {} };
    BAHNEN.forEach(function (b) { if (BAHN_LAND[b[0]] === land) kern[bahnKern(b[1])] = b[0]; });
    R.forEach(function (r) { if (r.land === land) karten[r.d + "|" + r.b + "|" + r.nr] = r; });
    (land === "us" && D.usPlan || []).forEach(function (r) { plan[r.d + "|" + bahnKern(r.bahn) + "|" + r.nr] = r; });
    ((TP.d && TP.d.tipps) || []).forEach(function (t) {
      if (t.l !== land) return;
      var b = kern[t.b] || land + "-" + t.b, k = t.d + "|" + b + "|" + t.nr;
      aus.bahnen[b] = BAHN_NAME[b] || t.bn;
      (gruppen[k] = gruppen[k] || []).push(Object.assign({}, t, { b: b, kern: t.b }));
    });
    Object.keys(gruppen).forEach(function (k) {
      var g = gruppen[k], z = tgZuordnen(g, karten[k]), pl = plan[g[0].d + "|" + g[0].kern + "|" + g[0].nr];
      aus.tipps = aus.tipps.concat(z.tipps);
      if (!karten[k]) aus.ohne[k] = { ohneKarte: 1, land: land, d: g[0].d, b: g[0].b, bn: aus.bahnen[g[0].b], nr: g[0].nr, z: pl && pl.z, tz: pl && pl.tz, erg: 0, p: z.feld };
    });
    return aus;
  }
  function heuteLand(land) { return new Intl.DateTimeFormat("en-CA", { timeZone: ZONE[land] || ZONE.tr, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date()); }
  function tgInit(land) { tgLaden(function () { if ($("yLand").value === land) tgStart(land); }); }
  function tgStart(land) {
    var h = heuteISO(-1), tage = {}, A = tgAuto(land), heute = heuteLand(land);
    R.forEach(function (r) { if (r.land === land && r.nr && r.d >= h) (tage[r.b] = tage[r.b] || {})[r.d] = 1; });
    eigeneTipps().forEach(function (t) { if (BAHN_LAND[t.b] === land) (tage[t.b] = tage[t.b] || {})[t.d] = 1; });
    A.tipps.forEach(function (t) { (tage[t.b] = tage[t.b] || {})[t.d] = 1; });
    var namen = Object.assign({}, A.bahnen); BAHNEN.forEach(function (b) { if (tage[b[0]]) namen[b[0]] = b[1]; });
    var bs = Object.keys(tage).sort(function (x, y) { return (tage[y][heute] || 0) - (tage[x][heute] || 0) || String(namen[x]).localeCompare(String(namen[y])); });
    opt($("yStadt"), bs.map(function (b) { return [b, lFlagge(land) + " " + namen[b]]; }), $("rStadt") && tage[$("rStadt").value] ? $("rStadt").value : bs[0]);
    function tagOpt() { var l = Object.keys(tage[$("yStadt").value] || {}).sort().reverse(); opt($("yTag"), l.map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), l.filter(function (d) { return d >= heute; }).pop() || l[0]); }
    $("yStadt").onchange = function () { tagOpt(); YO.nr = null; tgZeigen(land); };
    $("yTag").onchange = function () { YO.nr = null; tgZeigen(land); };
    tagOpt(); tgZeigen(land);
  }
  function tgZeigen(land) {
    var b = $("yStadt").value, d = $("yTag").value, html = "", A = tgAuto(land);
    var auto = (window.TIPPGEBER[land] || []).filter(function (t) { return t.auto; });
    $("yInfo").textContent = !auto.length ? tx("Für dieses Land gibt es noch keine Quelle, die wir automatisch laden.", "Bu ülke için henüz otomatik yüklediğimiz kaynak yok.", "There is no source yet that we load automatically for this country.")
      : TP.d ? tx("Automatisch geladen, Stand ", "Otomatik yüklendi, durum ", "Loaded automatically, as of ") + TP.d.stand + " · " + auto.map(function (t) { return t.s; }).filter(function (x, i, a) { return a.indexOf(x) === i; }).join(", ")
        : tx("Die automatischen Tipps sind noch nicht geladen.", "Otomatik tahminler henüz yüklenmedi.", "The automatic tips are not loaded yet.");
    var tag = R.filter(function (r) { return r.b === b && r.d === d && r.nr; });
    Object.keys(A.ohne).forEach(function (k) { var r = A.ohne[k]; if (r.b === b && r.d === d) tag.push(r); });
    tag.sort(function (x, y) { return x.nr - y.nr; });
    var eigene = eigeneTipps().filter(function (t) { return t.b === b && t.d === d; }), tipps = A.tipps.filter(function (t) { return t.b === b && t.d === d; }).concat(eigene);
    if (tag.length) {
      var naechst = d === heuteLand(land) ? naechstesRennen(tag, -3) : null;
      var wahl = YO.nr && tag.filter(function (r) { return r.nr === YO.nr; })[0] || naechst || tag[0];
      html += '<div class="card akKopf"><div class="ortKopf">' + ortDatum(tag[0]) + "</div>" + rennKnoepfe(tag, wahl, YO.alle, naechst) + "</div>";
      (YO.alle ? tag : [wahl]).forEach(function (r) { html += tgRennen(r, tipps.filter(function (t) { return t.nr === r.nr; })); });
    } else html += '<div class="card">' + tx("Für dieses Land gibt es gerade keine Tipps und keine Rennkarte. Die Experten findest du unten.",
      "Bu ülke için şu anda tahmin ve koşu programı yok. Uzmanlar aşağıda.", "There are no tips and no race card for this country right now. The experts are listed below.") + "</div>";
    html += tgListe(land) + (land === "us" && !D.usErg ? "" : yorumRangliste(land));
    if (R.some(function (r) { return r.b === b && r.d === d && r.nr; })) html += tgEintragen(land, eigene);
    $("yOut").innerHTML = html;
    $("yOut").querySelectorAll("table").forEach(sortierbar);
    $("yOut").querySelectorAll("button.akK").forEach(function (k) { k.onclick = function () { if (k.dataset.nr === "alle") { YO.alle = !YO.alle; YO.nr = null; } else { YO.nr = +k.dataset.nr; YO.alle = false; } tgZeigen(land); }; });
    if ($("tgOk")) tgBinden(land, b, d);
  }
  function tgRennen(r, tipps) {
    var M = tippMatrix(r.p.filter(function (p) { return (p.nr || r.ohneKarte) && p.st !== "nichtstarter"; }), tipps), n = M.wer.length;
    var chance = {}; if (!r.ohneKarte && !ohnePrognose(r)) bewerte(r).res.forEach(function (x) { chance[x.p.nr] = x.pSieg; });
    var kopf = [["Nr"], ["Pferd", "l"], [tx("Genannt", "Kaç kez", "Named")], [tx("als Erster", "1. sırada", "as first")]].concat(M.wer.map(function (y) { return [esc(y.replace("Eigener Tipp · ", ""))]; }))
      .concat(r.ohneKarte ? [] : [["Modell"]]).concat(r.erg ? [["Ist"]] : []);
    var zeilen = M.zeilen.map(function (z) {
      var c = chance[z.p.nr];
      return "<tr>" + td("<b>" + esc(z.p.nr == null ? "?" : z.p.nr) + "</b>", parseInt(z.p.nr, 10) || 99) + td(esc(z.p.n || "–"), null, "l") + td(n ? "<b>" + z.n + "/" + n + "</b>" : "–", z.n) + td(z.erster || "–", z.erster) +
        z.platz.map(function (x) { return td(x ? (x === 1 ? '<span class="pill pA">1.</span>' : x + ".") : "", x || 99); }).join("") +
        (r.ohneKarte ? "" : td(c == null ? "–" : pct(c, 0), c == null ? -1 : c)) + (r.erg ? td(z.p.pl ? "<b>" + z.p.pl + "</b>" : "–", z.p.pl || 99) : "") + "</tr>";
    });
    return '<div class="race"><div class="rh"><span class="ortTitel">' + ortDatum(r) + "</span><b>" + rennLabel(r) + (r.z ? " · " + zeitHtml(r) : "") + "</b><span>" + n + " " + tx("Experten", "uzman", "experts") + "</span>" +
      (r.land === "us" && (!r.ohneKarte || r.z) ? '<span class="small">' + US_LINK + "</span>" : "") + "</div>" + (r.ohneKarte ? '<p class="hint" style="margin:8px 12px">' + tx("Die Startkarte fehlt noch. Gezeigt werden nur die genannten Pferde; Nichtstarter sind noch nicht geprüft.", "Koşu programı henüz yok. Yalnızca adı geçen atlar gösteriliyor; koşmayan atlar henüz kontrol edilmedi.", "The race card is not here yet. Only the named horses are shown; non-runners are not checked yet.") + "</p>" : "") +
      '<div class="tablewrap">' + tabelle(kopf, zeilen) + "</div></div>";
  }
  function tgEintragen(land, tipps) {
    var frei = (window.TIPPGEBER[land] || []).filter(function (t) { return t.regel !== "nein" && !t.auto; });
    return '<div class="card"><details' + (tipps.length ? " open" : "") + '><summary>' + tx("Zusätzlich von Hand eintragen (nicht nötig)", "Ayrıca elle gir (gerekli değil)", "Also enter by hand (not needed)") + '</summary><p class="hint">' +
      tx("Seite des Experten öffnen, Experten wählen und je Rennen eine Zeile schreiben: Rennen, Doppelpunkt, Startnummern in seiner Reihenfolge, z. B. „1: 4-3-6-7“. Alles bleibt nur auf diesem Gerät.",
        "Uzmanın sayfasını aç, uzmanı seç ve her koşu için bir satır yaz: koşu, iki nokta, onun sırasıyla at numaraları, örn. „1: 4-3-6-7“. Her şey yalnızca bu cihazda kalır.",
        "Open the expert's page, choose the expert and write one line per race: race, colon, horse numbers in their order, e.g. “1: 4-3-6-7”. Everything stays on this device only.") + "</p>" +
      '<div class="row"><label class="f">' + tx("Experte", "Uzman", "Expert") + '<select id="tgWer">' + frei.map(function (t) { return '<option value="' + esc(t.n) + '">' + esc(t.n) + "</option>"; }).join("") +
      '<option value="">' + tx("Mein eigener Tipp", "Kendi tahminim", "My own tip") + "</option></select></label></div>" +
      '<textarea id="tgText" rows="5" style="width:100%;max-width:420px;margin-top:8px;font-size:14px" placeholder="1: 4-3-6-7"></textarea><div class="row" style="margin-top:8px"><button id="tgOk">Speichern</button>' +
      (tipps.length ? ' <button class="sec" id="tgWeg">' + tx("Eingetragene Tipps dieses Renntags löschen", "Bu yarış gününün girilen tahminlerini sil", "Delete the entered tips of this race day") + "</button>" : "") + '</div><p class="hint" id="tgMeld"></p></details></div>';
  }
  function tgBinden(land, b, d) {
    function meld(s) { $("tgMeld").textContent = s; }
    $("tgOk").onclick = function () {
      var wer = $("tgWer").value || "Eigener Tipp · Ich", neu = tippsLesen($("tgText").value, b, d, wer);
      if (!neu.length) { meld(tx("Nichts erkannt. Beispiel: 1: 4-3-6-7", "Anlaşılamadı. Örnek: 1: 4-3-6-7", "Nothing recognised. Example: 1: 4-3-6-7")); return; }
      // Tippfehler sofort melden statt still falsch zu zählen
      var falsch = []; neu.forEach(function (t) {
        var r = R.filter(function (x) { return x.b === b && x.d === d && x.nr === t.nr; })[0];
        t.p.forEach(function (nr) { if (!r || !r.p.some(function (p) { return parseInt(p.nr, 10) === nr; })) falsch.push(t.nr + ": " + nr); });
      });
      if (falsch.length) { meld(tx("Nicht gespeichert. Diese Nummern gibt es nicht (Rennen: Pferd): ", "Kaydedilmedi. Bu numaralar yok (koşu: at): ", "Not saved. These numbers do not exist (race: horse): ") + falsch.join(", ")); return; }
      if (!tippsSpeichern(neu)) { meld(tx("Speichern auf diesem Gerät nicht möglich.", "Bu cihazda kaydedilemedi.", "Could not save on this device.")); return; }
      var merk = $("tgWer").value; tgZeigen(land); $("tgWer").value = merk;
    };
    if ($("tgWeg")) $("tgWeg").onclick = function () {
      try { localStorage.setItem("pr-tahmin", JSON.stringify(eigeneTipps().filter(function (t) { return !(t.d === d && t.b === b); }))); } catch (e) {}
      tgZeigen(land);
    };
  }
  function tgListe(land) {
    var l = window.TIPPGEBER[land] || [], auto = l.filter(function (t) { return t.auto; }), rest = l.filter(function (t) { return !t.auto; });
    function tab(x) {
      return '<div class="tablewrap">' + tabelle([["#"], [tx("Experte", "Uzman", "Expert"), "l"], [tx("Wo", "Nerede", "Where"), "l"], [tx("Seite", "Site", "Site"), "l"], [tx("Kosten", "Ücret", "Cost")], [tx("Kopieren", "Kopyalama", "Copying")], [tx("Art", "Tür", "Type")]], x.map(function (t, i) {
        return "<tr>" + td(i + 1) + td('<a href="' + esc(t.u) + '" target="_blank" rel="noopener"><b>' + esc(t.n) + "</b></a>", null, "l") + td(esc(t.o) + (t.saison ? ' <span class="muted">(' + tx("nur in der Saison", "yalnızca sezonda", "in season only") + ")</span>" : ""), null, "l") + td(esc(t.s), null, "l") +
          td(t.geld ? tx("bezahlt", "ücretli", "paid") : tx("gratis", "ücretsiz", "free")) + td(t.regel === "nein" ? tx("verboten", "yasak", "forbidden") : t.regel === "privat" ? tx("nur privat", "yalnızca özel", "private only") : tx("nicht geklärt", "net değil", "not clear")) +
          td(t.art === "modell" ? tx("Computer", "Bilgisayar", "Computer") : t.art ? tx("Mensch", "İnsan", "Human") : "–") + "</tr>";
      })) + "</div>";
    }
    return '<div class="card"><h2>' + tx("Experten", "Uzmanlar", "Experts") + " · " + esc(lName(land)) + "</h2>" +
      (auto.length ? "<h3>" + tx("Kommen automatisch", "Otomatik gelenler", "Loaded automatically") + " (" + auto.length + ")</h3>" + tab(auto) : "") +
      (rest.length ? '<details style="margin-top:10px"><summary>' + tx("Nur zum Selberlesen", "Yalnızca okumak için", "Read only, on their own site") + " (" + rest.length + ')</summary><p class="hint">' +
        tx("Diese Tipps laden wir nicht: Die Seite verbietet das Kopieren, oder wir konnten die Regel nicht klären. Name antippen, um die Seite zu öffnen.",
          "Bu tahminleri yüklemiyoruz: Site kopyalamayı yasaklıyor ya da kuralı netleştiremedik. Sayfayı açmak için isme dokun.",
          "We do not load these tips: the site forbids copying, or we could not clarify the rule. Tap a name to open the page.") + "</p>" + tab(rest) + "</details>" : "") + "</div>";
  }

  // ------------------------------------------------------------------ Tab: Aktuelle Rennen (alle Länder)
  function heuteISO(plus) { var t = new Date(); t.setDate(t.getDate() + (plus || 0)); t.setMinutes(t.getMinutes() - t.getTimezoneOffset()); return t.toISOString().slice(0, 10); }
  function nrB(nr) { return '<b class="nr">' + (nr || "?") + "</b>"; }
  // Uhrzeiten: r.z ist die Ortszeit der Bahn. Angezeigt wird immer Türkei-Zeit (Europe/Istanbul), bei Rennen
  // im Ausland die Ortszeit klein dahinter, z. B. "12:35 (yerel 10:35)". Sommerzeit rechnet der Browser (Intl).
  var ZONE = { tr: "Europe/Istanbul", de: "Europe/Berlin", hk: "Asia/Hong_Kong", us: "America/New_York" }; // wie LINFO[..].zone (für tests/zeit_test.js hier ausgeschrieben)
  function zonenVersatz(tz, ms) { // Minuten, die die Zone zum Zeitpunkt ms vor UTC liegt
    var p = {};
    new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })
      .formatToParts(new Date(ms)).forEach(function (x) { p[x.type] = x.value; });
    return Math.round((Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute) - ms) / 60000);
  }
  function startMs(r) { // echter Startzeitpunkt (ms seit 1970, UTC) – unabhängig von der Uhr/Zone des Geräts
    if (!r.d || !r.z || !/^\d{1,2}:\d\d$/.test(r.z)) return null;
    var t = r.z.split(":"), d = r.d.split("-"), tz = r.tz || ZONE[r.land] || ZONE.tr; // USA: jede Bahn hat ihre Zone (r.tz)
    var naiv = Date.UTC(+d[0], +d[1] - 1, +d[2], +t[0], +t[1]);
    var ms = naiv - zonenVersatz(tz, naiv) * 60000;
    return naiv - zonenVersatz(tz, ms) * 60000; // 2. Schritt: richtig auch am Tag der Zeitumstellung
  }
  function hhmm(ms, tz) { return new Intl.DateTimeFormat("de-DE", { timeZone: tz, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date(ms)); }
  function zeitTR(r) { // nur Türkei-Zeit (für Sortierung und Zeitspannen)
    if (!r.z) return "";
    if (!r.land || r.land === "tr") return r.z;
    var ms = startMs(r); return ms == null ? r.z : hhmm(ms, ZONE.tr);
  }
  function zeitHtml(r) { // Türkei-Zeit, bei Auslandsrennen Ortszeit klein dahinter
    if (!r.z) return "";
    var tr = zeitTR(r);
    if (!r.land || r.land === "tr" || tr === r.z) return esc(tr);
    return esc(tr) + ' <small class="ortszeit">(' + ({ tr: "yerel", en: "local" }[window.SPRACHE] || "Ortszeit") + " " + esc(r.z) + ")</small>";
  }
  // ⏳ vorläufiger Einlauf: Reihenfolge steht, aber noch nicht offiziell (Türkei: Ganyan-Ausschüttung fehlt noch).
  // Nur Anzeige – Statistik, Modell, Rückprüfung und virtuelle Wetten rechnen weiter nur mit endgültigen Ergebnissen (r.erg).
  function vorlHtml(r) {
    if (r.erg || !r.vorl || !r.vorl.length) return "";
    var sp = window.SPRACHE || "de";
    var wort = { tr: "geçici sonuç", en: "provisional" }[sp] || "vorläufig";
    var titel = { tr: "Sıralama kaynakta görünüyor ama henüz resmî değil (Ganyan ödemesi / kesin sonuç bekleniyor). İstatistik ve bahislere ancak kesinleşince girer.",
      en: "Order shown by the source but not official yet (waiting for the payout / final result). Counts in statistics and bets only once final." }[sp] ||
      "Reihenfolge steht bei der Quelle, ist aber noch nicht offiziell (Ganyan-Ausschüttung bzw. „Ergebnis“ fehlt noch). Zählt erst in Statistik und Wetten, wenn endgültig.";
    return ' <span class="pill vorl" title="' + esc(titel) + '">⏳ ' + wort + ": " + r.vorl.slice(0, 5).map(function (n) { return '<b class="nr">' + esc(n) + "</b>"; }).join("") + "</span>";
  }
  function zeitText(r) { var h = zeitHtml(r); return h.replace(/<[^>]+>/g, ""); }
  // Läuft dieser Renntag gerade? USA: abends dort ist es bei uns schon der nächste Tag – dann zählt das Datum an der Bahn.
  function istHeute(r) {
    if (r.d === heuteISO()) return true;
    if (r.land !== "us" || r.d !== heuteISO(-1)) return false;
    return new Intl.DateTimeFormat("en-CA", { timeZone: r.tz || ZONE.us, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date()) === r.d;
  }
  function bisStart(r) {
    if (!istHeute(r) || !r.z || r.erg) return "";
    var st = startMs(r); if (st == null) return "";
    var min = Math.round((st - Date.now()) / 60000);
    return min > 0 ? ' <span class="pill pA">in ' + (min >= 60 ? Math.floor(min / 60) + " h " + (min % 60) + " min" : min + " min") + "</span>" : ' <span class="pill pX">läuft / gelaufen</span>';
  }
  function aktuellInit() {
    $("aStadt").onchange = function () { aktuellZeigen(); };
    $("aNeu").onclick = function () { location.reload(); };
    stadtOptionen($("aStadt"), true, "");
  }
  // Ansicht: Übersicht (Kacheln je Land · Stadt · Tag) oder ein Renntag mit Knöpfen je Rennen
  var AK = { b: "", d: "", nr: null, alle: false };
  function akHash() { return AK.b && AK.d ? "/" + AK.b + "/" + AK.d + (AK.nr ? "/" + AK.nr : "") + (AK.alle ? "/alle" : "") : ""; }
  function akSetzen(b, d, nr, alle) {
    AK = { b: b || "", d: d || "", nr: nr || null, alle: !!alle };
    try { history.replaceState(null, "", "#aktuell" + akHash()); } catch (e) {}
    aktuellZeigen(); window.scrollTo(0, 0);
  }
  function minBis(r) {
    if (!istHeute(r) || !r.z) return null;
    var st = startMs(r); if (st == null) return null;
    return Math.round((st - Date.now()) / 60000);
  }
  function minTxt(min) { return min >= 60 ? Math.floor(min / 60) + " h " + (min % 60) + " min" : min + " min"; }
  // USA: Testphase, Quellenangabe (vom Anbieter verlangt: sichtbarer Link "Data: SportStatsAPI") und ehrlicher Stand der Ergebnisse
  var US_LINK = '<a href="https://sportstatsapi.com" target="_blank" rel="noopener">Data: SportStatsAPI</a>';
  function usInfo() {
    var sp = window.SPRACHE;
    var pl = (D.usPlan || []).filter(function (r) { return istHeute({ land: "us", d: r.d, tz: r.tz }); }), o = {}, heuteUs = { de: "", tr: "", en: "" };
    if (pl.length) { // Karten noch nicht da: wenigstens sagen, was heute kommt
      pl.forEach(function (r) { o[r.bahn] = 1; });
      var n = pl.length, b = Object.keys(o).length, z0 = zeitTR(pl.map(function (r) { return { land: "us", d: r.d, z: r.z, tz: r.tz }; }).sort(function (x, y) { return startMs(x) - startMs(y); })[0]);
      heuteUs = { de: " · heute noch " + n + " Rennen auf " + b + " Bahnen ohne Karte, erster Start " + z0, tr: " · bugün programı beklenen " + n + " koşu, " + b + " hipodrom, ilk start " + z0, en: " · today " + n + " races at " + b + " tracks still without a card, first start " + z0 };
    }
    var t = { de: "USA (Testphase): Stand " + esc(D.usStand) + heuteUs.de + " · Karten etwa 1 bis 1½ Stunden vor dem ersten US-Rennen",
      tr: "ABD (deneme aşaması): güncelleme " + esc(D.usStand) + heuteUs.tr + " · Programlar ilk ABD koşusundan yaklaşık 1–1,5 saat önce",
      en: "USA (test phase): updated " + esc(D.usStand) + heuteUs.en + " · Cards about 1 to 1½ hours before the first US race" };
    // Gratis-Zugang: keine Ergebnisse, also auch keine Form und keine Prüfung der Prognose
    var f = { de: " · Ergebnisse sind im Gratis-Zugang nicht dabei. Eine Prognose gibt es nur, wenn Quoten vorliegen, sonst nur die Starterliste.",
      tr: " · Ücretsiz erişimde sonuçlar yok. Tahmin yalnızca oranlar varsa gösterilir, yoksa sadece at listesi.",
      en: " · Results are not part of the free access. A forecast is shown only when odds are available, otherwise just the list of runners." };
    return (t[sp] || t.de) + (D.usErg ? "" : f[sp] || f.de) + " · " + US_LINK;
  }
  function aktuellInfo() {
    var info = [];
    if (D.deStand && (!LAND || LAND === "de")) info.push("Deutschland: Stand " + esc(D.deStand) + " (deutscher-galopp.de, automatisch alle 3 Stunden)");
    if (!LAND || LAND === "tr") { if (D.trStand) info.push("Türkei: Stand " + esc(D.trStand) + " (yenibeygir.com, automatisch alle 3 Stunden)"); info.push("Türkei: Stand " + esc(D.stand) + " (TJK-Dateien, mit hochladen.ps1)"); }
    // Ergebnisse am Renntag: GitHub sieht tagsüber etwa alle 15 Minuten nach (scripts/live.py), nur endgültige Ergebnisse
    if (D.hkStand && (!LAND || LAND === "hk")) info.push("Hongkong: Stand " + esc(D.hkStand) + " (racing.hkjc.com, automatisch alle 3 Stunden; Ergebnisse mit Toto-Dividenden in HK$)");
    if (D.usStand && (!LAND || LAND === "us")) info.push(usInfo());
    if (D.pruefStand && (!LAND || LAND === "tr")) info.push("Gegenprüfung mit 2. Quelle (bayganyan.com): Stand " + esc(D.pruefStand) + " (vom PC)");
    var live = [D.trLive, D.deLive].filter(Boolean).sort().pop();
    info.push("Ergebnisse am Renntag: etwa 20–40 Minuten nach dem Start, nur endgültige" + (live ? " (zuletzt " + esc(live) + ")" : ""));
    $("aInfo").innerHTML = info.map(function (t) { return "<span>" + t + "</span>"; }).join("<br>");
  }
  function aktuellZeigen() {
    aktuellInfo();
    var st = $("aStadt").value;
    if (AK.b && AK.d) { var tag = R.filter(function (r) { return r.b === AK.b && r.d === AK.d; }); if (tag.length) return renntagAnsicht(tag); AK = { b: "", d: "", nr: null, alle: false }; }
    $("aFilter").style.display = "";
    // Übersicht (vereinbart): Heute / Morgen / Nächste Tage, darin je Land → Stadt. Ältere Ergebnisse stehen unter „Renntage & Prognose“.
    var h = heuteISO(), m = heuteISO(1);
    var liste = R.filter(function (r) { return (r.d >= h || istHeute(r)) && (!st || r.b === st); });
    var gruppen = {};
    liste.forEach(function (r) { var k = r.d + "|" + r.b; (gruppen[k] = gruppen[k] || []).push(r); });
    var keys = Object.keys(gruppen).sort(function (a, b) {
      var x = a.split("|"), y = b.split("|");
      if (x[0] !== y[0]) return x[0].localeCompare(y[0]);
      var lx = gruppen[a][0].land, ly = gruppen[b][0].land; if (lx !== ly) return LAENDER.indexOf(lx) - LAENDER.indexOf(ly);
      if (lx === "us") return (startMs(gruppen[a][0]) || 0) - (startMs(gruppen[b][0]) || 0); // Abendrennen liegen bei uns nach Mitternacht
      return zeitTR(gruppen[a][0]).localeCompare(zeitTR(gruppen[b][0]));
    });
    var aelter = '<p class="hint"><a href="#" id="akAelter">Ältere Ergebnisse → Renntage &amp; Prognose</a></p>';
    function abschnitt(titel, inhalt) { return '<h2 class="akAbschnitt">' + titel + "</h2>" + (inhalt || '<p class="muted">Keine Rennen.</p>'); }
    function tagKarten(tagKeys) {
      var out = "", letztesLand = null;
      tagKeys.forEach(function (k) {
        var rs = gruppen[k].slice().sort(function (a, b) { return (a.nr || 0) - (b.nr || 0); }), r0 = rs[0];
        if (r0.land !== letztesLand) { out += (letztesLand ? "</div>" : "") + '<h4 class="akLand">' + (LAND_NAME[r0.land] || r0.land) + '</h4><div class="akKacheln">'; letztesLand = r0.land; }
        var fertig = rs.filter(function (r) { return r.erg; }).length, naechst = rs.filter(function (r) { return !r.erg && (minBis(r) == null || minBis(r) > -5); })[0];
        var zeiten = r0.land === "us" ? rs.filter(function (r) { return r.z; }).sort(function (a, b) { return startMs(a) - startMs(b); }).map(zeitTR) : rs.map(zeitTR).filter(Boolean).sort(), orts = rs.map(function (r) { return r.z; }).filter(Boolean).sort();
        var ortsSpanne = r0.land !== "tr" && orts.length && orts[0] !== zeiten[0] ? ' <small class="ortszeit">(' + ({ tr: "yerel", en: "local" }[window.SPRACHE] || "Ortszeit") + " " + orts[0] + "–" + orts[orts.length - 1] + ")</small>" : "";
        var status = fertig === rs.length ? '<span class="pill pX">✓ alle gelaufen</span>' : naechst && minBis(naechst) != null && minBis(naechst) > 0 ? '<span class="pill pA">' + rennLabel(naechst) + " in " + minTxt(minBis(naechst)) + "</span>" : fertig ? '<span class="pill pB">' + fertig + "/" + rs.length + " gelaufen</span>" : "";
        out += '<a href="#aktuell/' + esc(r0.b) + "/" + r0.d + '" class="akKachel" data-b="' + esc(r0.b) + '" data-d="' + r0.d + '"><div class="akOrt">' + (FLAGGE[r0.land] || "") + " " + esc(BAHN_NAME[r0.b] || r0.bn) + (r0.d < h ? ' <small class="ortszeit">' + fmtD(r0.d) + "</small>" : "") + "</div>" +
          '<div class="akZeile">' + rs.length + " Rennen" + (zeiten.length ? " · " + zeiten[0] + "–" + zeiten[zeiten.length - 1] : "") + "</div>" + (ortsSpanne ? '<div class="akZeile">' + ortsSpanne + "</div>" : "") +
          '<div class="akZeile">' + status + "</div></a>";
      });
      return out + (letztesLand ? "</div>" : "");
    }
    var kH = keys.filter(function (k) { return k.split("|")[0] <= h; }), kM = keys.filter(function (k) { return k.split("|")[0] === m; });
    var kS = keys.filter(function (k) { return k.split("|")[0] > m; });
    var html = abschnitt(wtag(h) + " " + fmtD(h) + " · Heute", tagKarten(kH)) + abschnitt(wtag(m) + " " + fmtD(m) + " · Morgen", tagKarten(kM));
    var spaeter = "", tage = [];
    kS.forEach(function (k) { var d = k.split("|")[0]; if (tage.indexOf(d) < 0) tage.push(d); });
    tage.forEach(function (d) { spaeter += '<h3 class="akTag">' + wtag(d) + " " + fmtD(d) + "</h3>" + tagKarten(kS.filter(function (k) { return k.split("|")[0] === d; })); });
    html += abschnitt("Nächste Tage", spaeter);
    if (!keys.length) html += '<div class="card"><p>Die Daten kommen automatisch, sobald das Programm veröffentlicht ist.</p></div>';
    html += '<p class="hint">Tippe auf eine Karte, um nur diesen Renntag zu öffnen.</p>' + aelter;
    $("aOut").innerHTML = html;
    $("aOut").querySelectorAll("a.akKachel").forEach(function (a) { a.onclick = function (ev) { ev.preventDefault(); akSetzen(a.dataset.b, a.dataset.d); }; });
    $("akAelter").onclick = function (ev) { ev.preventDefault(); zeigeTab("renntage"); };
  }
  function renntagAnsicht(tag) {
    $("aFilter").style.display = "none";
    tag = tag.slice().sort(function (a, b) { return (a.nr || 0) - (b.nr || 0); });
    var r0 = tag[0], naechst = naechstesRennen(tag, -3);
    var wahl = AK.nr && tag.filter(function (r) { return r.nr === AK.nr; })[0] || naechst || tag[0];
    var html = '<div class="card akKopf"><button class="sec" id="akZurueck">← Übersicht</button> <b>' + ortDatum(r0) + "</b>" +
      rennKnoepfe(tag, wahl, AK.alle, naechst) + "</div>";
    (AK.alle ? tag : [wahl]).forEach(function (r) { html += rennenKarte(r); });
    html += legende();
    $("aOut").innerHTML = html;
    $("aOut").querySelectorAll("table").forEach(sortierbar);
    $("akZurueck").onclick = function () { akSetzen("", ""); };
    $("aOut").querySelectorAll("button.akK").forEach(function (b) {
      b.onclick = function () { if (b.dataset.nr === "alle") akSetzen(AK.b, AK.d, null, !AK.alle); else akSetzen(AK.b, AK.d, +b.dataset.nr, false); };
    });
    $("aOut").querySelectorAll("a[data-b]").forEach(function (a) {
      a.onclick = function (ev) {
        ev.preventDefault();
        rtWaehle(a.dataset.b, a.dataset.d, a.dataset.nr ? +a.dataset.nr : null, false); zeigeTab("renntage");
      };
    });
  }
  // Gegenprüfung mit zweiter Quelle (tr_check.py): ✓ stimmt überein / ⚠ Abweichung
  // Abweichungs-Texte aus tr_check.py (deutsch) für TR/EN übersetzen
  var PW = { tr: { Uhrzeit: "Saat", Distanz: "Mesafe", Boden: "Pist", Pferde: "Atlar", Pferd: "At", Jockey: "Jokey", Box: "Start", Kilo: "Kilo", Nichtstarter: "Koşmaz", Platz: "Derece", Ergebnis: "Sonuç", ja: "evet", nein: "hayır", fehlt: "yok", bei: "–" },
    en: { Uhrzeit: "Time", Distanz: "Distance", Boden: "Surface", Pferde: "Horses", Pferd: "Horse", Jockey: "Jockey", Box: "Draw", Kilo: "Weight", Nichtstarter: "Non-runner", Platz: "Place", Ergebnis: "Result", ja: "yes", nein: "no", fehlt: "missing", bei: "at" } };
  function pwTxt(s) { var m = PW[window.SPRACHE]; return m ? String(s).replace(/\b(Uhrzeit|Distanz|Boden|Pferde|Pferd|Jockey|Box|Kilo|Nichtstarter|Platz|Ergebnis|ja|nein|fehlt|bei)\b/g, function (w) { return m[w]; }) : String(s); }
  function pruefIcon(r) {
    var q = (D.pruefung || {})[r.id];
    if (!q) return "";
    var sp = window.SPRACHE || "de", f = (q.f || []).map(pwTxt).join(", ");
    var gepr = f ? { de: " · geprüft: ", tr: " · kontrol: ", en: " · checked: " }[sp] + f : "";
    if (q.ok) return ' <span class="pill pA" title="' + esc({ de: "2 Quellen stimmen überein (yenibeygir.com + " + q.q + ")" + (q.erg ? ", auch das Ergebnis" : ""),
      tr: "2 kaynak aynı (yenibeygir.com + " + q.q + ")" + (q.erg ? ", sonuç da" : ""), en: "2 sources agree (yenibeygir.com + " + q.q + ")" + (q.erg ? ", result too" : "") }[sp] + gepr + " · " + q.t) + '">✓ 2 Quellen</span>';
    // Abweichung sichtbar (auch am Handy, wo es keinen Maus-Hinweis gibt)
    return ' <span class="pill pB">⚠ Abweichung</span><span class="small" style="flex-basis:100%;color:#a3560a">' + esc("yenibeygir.com / " + q.q + ": " + q.abw.map(pwTxt).join("; ")) + "</span>";
  }
  // USA gratis: ohne Quote, Morning Line und frühere Läufe bliebe nur Box und Gewicht. Das ist keine Prognose -> nur Starterliste.
  function ohnePrognose(r) {
    return r.land === "us" && !r.erg && r.p.every(function (p) { return p.gy == null && p.ml == null && !vorher(LAEUFE[p.id], r.d).length; });
  }
  function ohnePrognoseText() {
    return { tr: "Tahmin yok: Ücretsiz verilerde oranlar ve önceki koşular eksik.", en: "No forecast: the free data has no odds and no earlier runs." }[window.SPRACHE] || "Keine Prognose: In den Gratis-Daten fehlen Quoten und frühere Läufe.";
  }
  function starterKarte(r) {
    var feld = r.p.filter(function (p) { return p.st !== "nichtstarter"; });
    return '<div class="race"><div class="rh"><span class="ortTitel">' + ortDatum(r) + "</span><b>" + zeitHtml(r) + " · " + rennLabel(r) + "</b>" + bisStart(r) + (r.name ? "<span>" + esc(r.name) + "</span>" : "") +
      "<span>" + esc(r.kat || "") + "</span><span>" + (r.dist || "?") + " m" + (r.boden ? " · " + esc(r.boden) : "") + "</span><span>" + feld.length + " Starter</span>" +
      (r.preis ? "<span>Preisgeld gesamt " + r.preis.toLocaleString("de-DE") + " " + lWaehr(r.land) + "</span>" : "") + '<span class="small">' + US_LINK + '</span></div><div class="tip">' + ohnePrognoseText() + '</div><div class="tablewrap">' +
      tabelle([["Nr"], ["Pferd", "l"], ["Box"], ["Kg"], ["Jockey", "l"], ["Trainer", "l"]], r.p.map(function (p) {
        return "<tr>" + td("<b>" + esc(p.nr || "") + "</b>", parseInt(p.nr, 10) || 99) + td(esc(p.n) + (p.st === "nichtstarter" ? ' <span class="pill pX">NS</span>' : ""), null, "l") + td(p.box || "–", p.box || 99) + td(p.kg || "–") + td(jName(p.j, r.land), null, "l") + td(esc(name(p.t)), null, "l") + "</tr>";
      })) + "</div></div>";
  }
  function rennenKarte(r) {
    if (ohnePrognose(r)) return starterKarte(r);
    var de = r.land === "de", e = bewerte(r), n = Math.min(5, e.n), html = "";
    var tipp = e.ord.slice(0, n).map(function (y) { return nrB(y.p.nr) + esc(y.p.n); }).join(" · ");
    var erg = r.erg ? r.p.filter(function (p) { return p.pl && p.pl <= 5; }).sort(function (a, b) { return a.pl - b.pl; }) : [];
    html += '<div class="race"><div class="rh"><span class="ortTitel">' + ortDatum(r) + "</span><b>" + zeitHtml(r) + " · " + rennLabel(r) + "</b>" + bisStart(r) + pruefIcon(r) + vorlHtml(r) + (r.name ? "<span>" + esc(r.name) + "</span>" : "") +
      "<span>" + esc(r.kat || "") + "</span><span>" + (r.dist || "?") + " m" + (r.boden ? " · " + esc(r.boden) : "") + "</span><span>" + e.n + " Starter</span>" +
      '<a href="#" data-b="' + esc(r.b) + '" data-d="' + r.d + '" data-nr="' + (r.nr || "") + '" class="small">Details &amp; alle Plätze</a>' + (r.src ? ' <a href="' + esc(r.src) + '" target="_blank" rel="noopener" class="small">Quelle</a>' : "") +
      '</div><div class="tip">Prognose (wahrscheinlichste Reihenfolge): ' + tipp + (erg.length ? ' &nbsp;|&nbsp; <b>Einlauf:</b> ' + erg.map(function (p) { return nrB(p.nr); }).join("") : "") + "</div>";
    var kopfZ = [["Rang"], ["Nr"], ["Pferd", "l"], ["Box"], [de ? "GAG" : r.land === "hk" ? "Rating" : "HP"], ["Kg"], ["Jockey", "l"], ["Trainer", "l"], ["Form", "l"], ["Markt"], ["Sieg %"], ["P1"], ["P2"], ["P3"], ["Ø Platz"]].concat(r.erg ? [["Ist"]] : []);
    var zeilen = (r.erg ? e.res.slice().sort(function (a, b) { return (a.p.pl || 99) - (b.p.pl || 99); }) : e.ord).map(function (y) {
      var p = y.p;
      var pp = [0, 1, 2].map(function (k) { return td(y.pPos[k] != null ? heat(y.pPos[k]) : "–", (y.pPos[k] || 0).toFixed(4), "heat"); }).join("");
      return '<tr class="' + (p.pl === 1 ? "win" : "") + '">' + td(y.rang) + td("<b>" + (p.nr || "") + "</b>", p.nr) +
        td(esc(p.n) + (p.ausr ? ' <span class="muted small">' + esc(p.ausr) + "</span>" : ""), null, "l") + td(p.box || "–", p.box || 99) +
        td(p.hp || "–") + td((p.kg || "–") + (p.erl ? ' <span class="muted small">(Erl. ' + p.erl + ")</span>" : "")) +
        td(jName(p.j, r.land), null, "l") + td(esc(name(p.t)), null, "l") + td(formHtml(p, r), null, "l") +
        td(y.markt != null ? pct(y.markt, 0) : "–", y.markt || 0) +
        td('<span class="bar"><span style="width:' + Math.round(Math.min(1, y.pSieg * 2) * 100) + '%"></span></span>' + pct(y.pSieg), y.pSieg.toFixed(4)) + pp + td(y.erw.toFixed(1)) +
        (r.erg ? td(p.pl ? "<b>" + p.pl + "</b>" : (p.st ? "NS" : "–"), p.pl || 99) : "") + "</tr>";
    });
    return html + '<div class="tablewrap">' + tabelle(kopfZ, zeilen) + "</div></div>";
  }

  // ------------------------------------------------------------------ Star-Jockeys und Top-Jockeys je Land
  // Internationale Stars (fliegen von Land zu Land). Liste kann erweitert werden: Schlüssel = erster Buchstabe + "." + Nachname.
  var STARS = {
    "R.MOORE": ["Ryan Moore", "🇬🇧"], "W.BUICK": ["William Buick", "🇬🇧"], "O.MURPHY": ["Oisin Murphy", "🇬🇧"], "T.MARQUAND": ["Tom Marquand", "🇬🇧"],
    "L.DETTORI": ["Frankie Dettori", "🇮🇹"], "F.DETTORI": ["Frankie Dettori", "🇮🇹"], "C.KEANE": ["Colin Keane", "🇮🇪"],
    "C.SOUMILLON": ["Christophe Soumillon", "🇧🇪"], "M.BARZALONA": ["Mickael Barzalona", "🇫🇷"], "M.GUYON": ["Maxime Guyon", "🇫🇷"],
    "J.MCDONALD": ["James McDonald", "🇳🇿"], "H.BOWMAN": ["Hugh Bowman", "🇦🇺"], "Z.PURTON": ["Zac Purton", "🇦🇺"], "J.MOREIRA": ["João Moreira", "🇧🇷"],
    "C.LEMAIRE": ["Christophe Lemaire", "🇫🇷"], "Y.TAKE": ["Yutaka Take", "🇯🇵"], "I.ORTIZ": ["Irad Ortiz Jr.", "🇵🇷"], "F.PRAT": ["Flavien Prat", "🇫🇷"],
    "B.MURZABAYEV": ["Bauyrzhan Murzabayev", "🇰🇿"], "A.STARKE": ["Andrasch Starke", "🇩🇪"]
  };
  // US-Schlüssel ("I ORTIZ JR") haben nur Anfangsbuchstaben: Stern nur für diese eindeutigen Namen, sonst träfe es Namensvettern
  var US_STARS = { "I ORTIZ": 1, "F PRAT": 1, "L DETTORI": 1 };
  function kurz(k) { k = String(k || ""); if (/^[A-Z] /.test(k)) { k = k.replace(/ (JR|SR|I+)$/, ""); if (!US_STARS[k]) return ""; } var t = k.split(/[.\s]+/).filter(Boolean); return t.length ? k[0] + "." + t[t.length - 1] : ""; }
  function falte(k) { return String(k || "").toLocaleUpperCase("tr").replace(/İ/g, "I").replace(/Ş/g, "S").replace(/Ğ/g, "G").replace(/Ü/g, "U").replace(/Ö/g, "O").replace(/Ç/g, "C").replace(/Ä/g, "A").replace(/[^A-Z.]/g, ""); }
  var STAR_F = {}; Object.keys(STARS).forEach(function (k) { STAR_F[falte(k)] = STARS[k]; });
  // Top 10 je Land: Siege der letzten 365 Tage (bei Gleichstand Top-3-Plätze)
  var TOPJ = {};
  (function () {
    var grenze = heuteISO(-365), st = {}, zr = {};
    ALLE.forEach(function (r) {
      if (!r.erg || r.d < grenze) return;
      var L = st[r.land] = st[r.land] || {};
      var z = zr[r.land] = zr[r.land] || { von: r.d, bis: r.d, tage: {} };
      if (r.d < z.von) z.von = r.d; if (r.d > z.bis) z.bis = r.d; z.tage[r.d] = 1;
      r.p.forEach(function (p) { if (!p.j || p.pl == null) return; var o = L[p.j] = L[p.j] || { s: 0, t3: 0, n: 0 }; o.n++; if (p.pl === 1) o.s++; if (p.pl <= 3) o.t3++; });
    });
    Object.keys(st).forEach(function (land) {
      var L = st[land], ks = Object.keys(L).filter(function (k) { return L[k].s > 0; }).sort(function (a, b) { return L[b].s - L[a].s || L[b].t3 - L[a].t3; });
      var z = zr[land];
      // "letzte 365 Tage" nur, wenn die Daten wirklich so weit zurückreichen (erster Renntag höchstens 7 Tage nach der Grenze)
      // … und ohne Lücke von mehr als 21 Tagen dazwischen (sonst ist das Jahr nicht vollständig geladen)
      var tg = Object.keys(z.tage).sort(), luecke = 0;
      for (var i = 1; i < tg.length; i++) luecke = Math.max(luecke, (Date.parse(tg[i]) - Date.parse(tg[i - 1])) / 864e5);
      var voll = (Date.parse(z.von) - Date.parse(grenze)) / 864e5 <= 7 && luecke <= 21;
      if (!voll && luecke > 21) { // Zeitraum ab dem letzten lückenlosen Abschnitt angeben
        for (var j = tg.length - 1; j > 0; j--) if ((Date.parse(tg[j]) - Date.parse(tg[j - 1])) / 864e5 > 21) { z.von = tg[j]; break; }
      }
      TOPJ[land] = { rang: {}, liste: ks.slice(0, 10).map(function (k) { return [k, L[k]]; }), von: z.von, bis: z.bis, tage: Object.keys(z.tage).length, voll: voll };
      ks.slice(0, 10).forEach(function (k, i) { TOPJ[land].rang[k] = i + 1; });
    });
  })();
  function jName(k, land) {
    if (!k) return "–";
    var s = STAR_F[falte(kurz(k))], rang = null;
    if (land && TOPJ[land]) rang = TOPJ[land].rang[k];
    else Object.keys(TOPJ).forEach(function (l) { var x = TOPJ[l].rang[k]; if (x && (!rang || x < rang)) rang = x; });
    var cls = s ? "jStar" : rang && rang <= 5 ? "jT5" : rang ? "jT10" : "";
    var tip = s ? "Internationaler Star-Jockey" : rang ? "Top " + (rang <= 5 ? 5 : 10) + " des Landes (Platz " + rang + ")" : "";
    return cls ? '<span class="' + cls + '" title="' + tip + '">' + (s ? "★ " : "") + esc(name(k)) + "</span>" : esc(name(k));
  }
  // Zeitraum der Top-10-Wertung ehrlich angeben: "letzte 365 Tage" nur bei vollem Jahr, sonst echte Daten von–bis
  function topZeitraum(land) {
    var t = TOPJ[land]; if (!t) return "";
    return t.voll ? "Siege der letzten 365 Tage (" + t.tage + " Renntage)" : "Siege " + fmtD(t.von) + " – " + fmtD(t.bis) + " (" + t.tage + " Renntage, noch kein volles Jahr)";
  }
  function legende() {
    var z = Object.keys(TOPJ).filter(function (l) { return !LAND || l === LAND; }).map(function (l) { return "<span>" + (FLAGGE[l] || l) + "</span><span> " + topZeitraum(l) + "</span>"; }).join("<span> · </span>");
    return '<p class="hint"><span class="jStar">★ Star</span> = internationaler Star-Jockey · <span class="jT5">Top 5</span> / <span class="jT10">Top 6–10</span> = beste Jockeys des Landes</p>' +
      (z ? '<p class="hint small">' + z + "</p>" : "");
  }
  function starsZeigen() {
    var h = heuteISO(), html = '<div class="card"><h2>★ Internationale Star-Jockeys</h2><p class="hint">Jockeys, die weltweit die großen Rennen reiten. Wenn einer von ihnen in unseren Rennen sitzt, siehst du es hier und überall auf der Seite am ★.</p><div class="tablewrap">';
    var ritte = {};
    ALLE.forEach(function (r) { r.p.forEach(function (p) { var s = STAR_F[falte(kurz(p.j))]; if (s) (ritte[s[0]] = ritte[s[0]] || []).push({ r: r, p: p }); }); });
    var gesehen = {};
    html += tabelle([["Jockey", "l"], ["Herkunft"], ["Ritte bei uns"], ["Siege"], ["Nächste Ritte", "l"]], Object.keys(STARS).filter(function (k) { if (gesehen[STARS[k][0]]) return false; gesehen[STARS[k][0]] = 1; return true; }).map(function (k) {
      var s = STARS[k], l = ritte[s[0]] || [], next = l.filter(function (x) { return x.r.d >= h && !x.r.erg; });
      return "<tr>" + td('<span class="jStar">★ ' + esc(s[0]) + "</span>", null, "l") + td(s[1]) + td(l.filter(function (x) { return x.p.pl != null; }).length) + td(l.filter(function (x) { return x.p.pl === 1; }).length) +
        td(next.map(function (x) { return fmtD(x.r.d) + " " + esc(BAHN_NAME[x.r.b] || x.r.bn) + " R" + (x.r.nr || "") + " · " + esc(x.p.n); }).join("<br>") || '<span class="muted">–</span>', null, "l") + "</tr>";
    })) + "</div></div>";
    Object.keys(TOPJ).filter(function (land) { return !LAND || land === LAND; }).forEach(function (land) {
      html += '<div class="card"><h2>' + (FLAGGE[land] || "") + " Top 10 Jockeys · <span>" + (LINFO[land] ? LINFO[land].n.de : land) + '</span></h2><p class="hint">' + topZeitraum(land) + '</p><div class="tablewrap">' +
        tabelle([["#"], ["Jockey", "l"], ["Starts"], ["Siege"], ["Sieg %"], ["Top 3"]], TOPJ[land].liste.map(function (x, i) {
          return "<tr>" + td(i + 1) + td(jName(x[0], land), null, "l") + td(x[1].n) + td(x[1].s) + td(pct(x[1].s / x[1].n, 0), x[1].s / x[1].n) + td(x[1].t3) + "</tr>";
        })) + "</div></div>";
    });
    $("sOut").innerHTML = html + legende();
    $("sOut").querySelectorAll("table").forEach(sortierbar);
  }

  // ------------------------------------------------------------------ Land und Stadt oben (gelten für alle Reiter)
  function globalInit() {
    var g = $("gLand"); g.value = LAND;
    g.onchange = function () { try { localStorage.setItem("pr-land", g.value); localStorage.removeItem("pr-stadt"); } catch (e) {} neustart(); };
    var gs = $("gStadt"), alt = ""; try { alt = localStorage.getItem("pr-stadt") || ""; } catch (e) {}
    stadtOptionen(gs, true, alt);
    gs.onchange = function () { try { localStorage.setItem("pr-stadt", gs.value); } catch (e) {} stadtSync(true); };
  }
  function stadtSync(feuern) {
    var w = $("gStadt").value;
    ["rStadt", "pStadt", "jStadt", "tStadt", "vStadt", "aStadt", "rkStadt", "kStadt"].forEach(function (id) {
      var el = $(id); if (!el) return;
      var lab = el.closest("label");
      if (id === "kStadt" || id === "rStadt") { if (lab) lab.style.display = w ? "none" : ""; if (!w) return; } // Renntag/Kupon: immer genau eine Stadt
      else if (lab) lab.style.display = "none";
      if (el.value === w) return;
      if (!Array.prototype.some.call(el.options, function (o) { return o.value === w; })) return;
      el.value = w; if (feuern) el.dispatchEvent(new Event("change"));
    });
  }

  // ------------------------------------------------------------------ Anleitung
  function hilfe() {
    var A = window.ANLEITUNG || {};
    $("hilfe").innerHTML = '<p><a class="btn" href="anleitung.html" target="_blank" rel="noopener" style="display:inline-block;background:#ffd166;color:#14213d;font-weight:700;border-radius:6px;padding:8px 14px;text-decoration:none">📖 Bedienungsanleitung · Kullanım Kılavuzu · User Guide (DE · TR · EN)</a></p>' +
      (A[window.SPRACHE] || A.de || "");
  }

  // ------------------------------------------------------------------ Start
  var aktiv = "renntage";
  var init = {};
  function zeigeTab(t) {
    aktiv = t;
    document.querySelectorAll("#nav button").forEach(function (b) { b.classList.toggle("on", b.dataset.t === t); });
    document.querySelectorAll("main > section").forEach(function (s) { s.classList.toggle("sec-hidden", s.id !== "t-" + t); });
    var gsl = $("gStadt") && $("gStadt").closest("label"); if (gsl) gsl.style.display = t === "jockeys" ? "none" : ""; // Jockeys: nur Land, keine Stadt
    if (!init[t]) {
      init[t] = true;
      if (t === "kupon") kuponInit();
      if (t === "yorum") yorumInit();
      if (t === "pferde") pferdeInit();
      if (t === "jockeys") { ranglisteInit("j", function (p) { return p.j; }, "Jockeys"); starsZeigen(); }
      if (t === "trainer") ranglisteInit("t", function (p) { return p.t; }, "Trainer");
      if (t === "vater") ranglisteInit("v", function (p) { return p.v; }, "Väter (Abstammung)");
      if (t === "bahnen") bahnenZeigen();
      if (t === "rang") ranglistenInit();
      if (t === "rueck") rueckInit();
      if (t === "hilfe") hilfe();
      if (t === "aktuell") aktuellInit();
      stadtSync(true);
    }
    if (t === "aktuell") aktuellZeigen();
    if (t === "rueck") rueckZeigen();
    if (t === "kupon") zeigeKupon();
    try { history.replaceState(null, "", "#" + t + (t === "aktuell" ? akHash() : t === "renntage" ? rtHash() : "")); } catch (e) {}
  }
  function allesNeu() { zeigeRenntag(); if (init.kupon) zeigeKupon(); if (aktiv === "rueck") rueckZeigen(); if (init.aktuell) aktuellZeigen(); }
  document.querySelectorAll("#nav button").forEach(function (b) { b.onclick = function () { zeigeTab(b.dataset.t); }; });
  var tageAlle = tageFuer(""), mitProg = R.filter(function (r) { return r.prog && !r.yb && r.land === "tr"; }).length, nYb = R.filter(function (r) { return r.yb; }).length;
  $("stand").textContent = ({
    de: "Stand " + (D.trStand || D.stand) + " · " + R.length + " Rennen an " + tageAlle.length + " Renntagen · " + mitProg + " mit TJK-Programm · " + nYb + " automatisch von yenibeygir.com",
    tr: "Güncelleme " + (D.trStand || D.stand) + " · " + tageAlle.length + " yarış gününde " + R.length + " koşu · " + mitProg + " koşu TJK programlı · " + nYb + " koşu otomatik (yenibeygir.com)",
    en: "Updated " + (D.trStand || D.stand) + " · " + R.length + " races on " + tageAlle.length + " race days · " + mitProg + " with TJK programme · " + nYb + " automatically from yenibeygir.com"
  })[window.SPRACHE || "de"];
  if (LAND && LAND !== "tr") { // Ausland: eigener Stand und Quelle statt TJK/yenibeygir
    var lq = (LINFO[LAND] || {}).quelle || "", ls = D[LAND + "Stand"] || "";
    $("stand").textContent = ({
      de: "Stand " + ls + " · " + R.length + " Rennen an " + tageAlle.length + " Renntagen · Quelle " + lq,
      tr: "Güncelleme " + ls + " · " + tageAlle.length + " yarış gününde " + R.length + " koşu · Kaynak " + lq,
      en: "Updated " + ls + " · " + R.length + " races on " + tageAlle.length + " race days · Source " + lq
    })[window.SPRACHE || "de"];
  }
  // Quellenangabe USA auf jedem Reiter, sobald US-Daten angezeigt werden
  if (D.usStand && R.some(function (r) { return r.land === "us"; })) $("stand").insertAdjacentHTML("beforeend", ' <span class="usQuelle">· 🇺🇸 ' + ({ tr: "ABD: deneme aşaması, az veri", en: "USA: test phase, little data" }[window.SPRACHE] || "USA: Testphase, wenig Daten") + " · " + US_LINK.replace("<a ", '<a style="color:inherit" ') + "</span>");
  var startHash = (location.hash || "").slice(1); // vor zeigeRenntag merken (das schreibt #renntage/...)
  globalInit();
  renntageInit();
  stadtSync(false);
  zeigeRenntag();
  var h = startHash, ht = h.split("/");
  if (ht[0] === "aktuell" && ht[1] && ht[2]) AK = { b: ht[1], d: ht[2], nr: ht[3] && ht[3] !== "alle" ? +ht[3] : null, alle: ht.indexOf("alle") > 2 };
  if (ht[0] === "otoganyan" || ht[0] === "backtest") ht[0] = "rueck"; // neuer Name des Reiters, Hash bleibt #rueck
  if (ht[0] === "stars") ht[0] = "jockeys"; // alter Reiter, jetzt unten auf der Jockeys-Seite
  if (ht[0] && document.getElementById("t-" + ht[0])) zeigeTab(ht[0]);
  }
  allesLaden();
})();
