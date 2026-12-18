/* Pferderennen-Statistik Türkei – alles wird im Browser aus window.DATEN berechnet.
   Türkei kommt aus zwei Quellen: TJK-Dateien (window.DATEN, von Hand) und yenibeygir.com (automatisch alle 3 Stunden,
   window.TR_AKTUELL bzw. inhalt/tr.bin). Beim Start werden beide zusammengeführt; TJK hat Vorrang. */
(function () {
  "use strict";
  function entschl(b, code) {
    if (b[0] !== 70 || b[1] !== 66 || b[2] !== 49) return Promise.reject(new Error("format"));
    var salt = b.slice(3, 19), iv = b.slice(19, 31), ct = b.slice(31);
    return crypto.subtle.importKey("raw", new TextEncoder().encode(code), "PBKDF2", false, ["deriveKey"]).then(function (k) {
      return crypto.subtle.deriveKey({ name: "PBKDF2", salt: salt, iterations: 600000, hash: "SHA-256" }, k, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
    }).then(function (key) { return crypto.subtle.decrypt({ name: "AES-GCM", iv: iv }, key, ct); }).then(function (plain) {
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
  }
  // Startwert aus der Seite (lokaler Stand), online neuer Stand aus inhalt/tr.bin
  function trLaden(fertig) {
    var T = window.TR_AKTUELL || null, code = zugangscode();
    if (location.protocol === "file:" || !window.fetch || !code || !window.crypto || !crypto.subtle || !window.DecompressionStream) { trMischen(T); fertig(); return; }
    fetch("inhalt/tr.bin?t=" + Date.now(), { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error("http"); return r.arrayBuffer(); })
      .then(function (x) { return entschl(new Uint8Array(x), code); })
      .then(function (t) { var d = JSON.parse(t); if (!T || d.stand >= T.stand) T = d; })
      .catch(function () {}).then(function () { trMischen(T); fertig(); });
  }

  function haupt() {
  var D = window.DATEN, R = D.rennen, NAMEN = D.namen || {};
  var $ = function (id) { return document.getElementById(id); };
  var BAHNEN = [["istanbul", "İstanbul (Veliefendi)"], ["ankara", "Ankara"], ["izmir", "İzmir"], ["adana", "Adana"],
    ["bursa", "Bursa"], ["kocaeli", "Kocaeli"], ["antalya", "Antalya"], ["elazig", "Elazığ"],
    ["diyarbakir", "Diyarbakır"], ["sanliurfa", "Şanlıurfa"]];
  var BAHN_NAME = {}; BAHNEN.forEach(function (b) { BAHN_NAME[b[0]] = b[1]; });
  R.forEach(function (r) { if (!BAHN_NAME[r.b]) { BAHN_NAME[r.b] = r.bn; BAHNEN.push([r.b, r.bn]); } });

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
  function bodenBuchst(b) { b = (b || "").toLowerCase(); return b.indexOf("sent") === 0 ? "S" : b.indexOf("kum") === 0 ? "K" : (b.indexOf("çim") === 0 || b.indexOf("cim") === 0) ? "Ç" : "?"; }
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

  function vorher(liste, d) { return (liste || []).filter(function (l) { return l.d < d; }); }
  function quote(liste) { // geglättete Siegquote (wenig Daten -> nahe am Durchschnitt)
    var s = liste.filter(function (l) { return l.pl === 1; }).length;
    return (s + BASIS_SIEG * 8) / (liste.length + 8);
  }

  // ------------------------------------------------------------------ Modell (Gagnant-Matrix + Markt)
  var STANDARD = { wForm: 25, wBox: 20, wSpeed: 20, wBoden: 15, wPers: 10, wGew: 10, alpha: 50, tau: 6 };
  var CFG = Object.assign({}, STANDARD);
  try { Object.assign(CFG, JSON.parse(localStorage.getItem("pr-modell") || "{}")); } catch (e) {}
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

  function bewerte(r) {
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
    var handikap = /handikap/i.test(r.kat || "");
    var markt = feld.map(function (p) { return p.agf != null ? p.agf / 100 : null; });
    var marktArt = "AGF";
    if (markt.every(function (x) { return x == null; })) {
      markt = feld.map(function (p) { return p.gy ? 1 / p.gy : null; }); marktArt = "Ganyan";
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
      var qj = quote(vorher(PERS[p.j], r.d)), qt = quote(vorher(PERS[p.t], r.d));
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
    platzWkt(res);
    var ord = res.slice().sort(function (x, y) { return x.erw - y.erw; });
    ord.forEach(function (x, i) { x.rang = i + 1; });
    return { r: r, res: res, ord: ord, marktArt: marktArt, n: n };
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
      x.erw = x.pPos.reduce(function (s, q, k) { return s + q * (k + 1); }, 0);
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
  function renntageInit() {
    stadtOptionen($("rStadt"), true, "");
    var neu = R.length ? R[R.length - 1] : null;
    $("rStadt").onchange = function () { tagOptionen(); zeigeRenntag(); };
    $("rTag").onchange = zeigeRenntag; $("rPlaetze").onchange = zeigeRenntag;
    function tagOptionen() {
      var b = $("rStadt").value, tage = tageFuer(b);
      opt($("rTag"), tage.map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }));
    }
    var qs = new URLSearchParams(location.search);
    if (qs.get("stadt")) opt($("rStadt"), [["", ""]].concat(BAHNEN.map(function (b) { return [b[0], ""]; })), qs.get("stadt")), stadtOptionen($("rStadt"), true, qs.get("stadt"));
    tagOptionen();
    if (qs.get("tag")) opt($("rTag"), tageFuer($("rStadt").value).map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), qs.get("tag"));
    // Regler
    $("regler").innerHTML = REGLER.map(function (g) {
      return '<label>' + g[1] + ' <span><input type="range" min="' + g[2] + '" max="' + g[3] + '" id="c_' + g[0] + '" value="' + CFG[g[0]] + '"> <b id="v_' + g[0] + '">' + CFG[g[0]] + "</b></span></label>";
    }).join("");
    REGLER.forEach(function (g) {
      $("c_" + g[0]).oninput = function () { CFG[g[0]] = +this.value; $("v_" + g[0]).textContent = this.value; speichern(); };
    });
    $("reset").onclick = function () { CFG = Object.assign({}, STANDARD); REGLER.forEach(function (g) { $("c_" + g[0]).value = CFG[g[0]]; $("v_" + g[0]).textContent = CFG[g[0]]; }); speichern(); };
    var t; function speichern() { try { localStorage.setItem("pr-modell", JSON.stringify(CFG)); } catch (e) {} clearTimeout(t); t = setTimeout(allesNeu, 150); }
  }
  function zeigeRenntag() {
    var b = $("rStadt").value, d = $("rTag").value, np = +$("rPlaetze").value;
    var liste = R.filter(function (r) { return r.d === d && (!b || r.b === b); });
    if (!liste.length) { $("rListe").innerHTML = '<div class="card">Für diese Auswahl gibt es noch keine Rennen. Türkische Rennen kommen automatisch alle 3 Stunden.</div>'; return; }
    var html = "", letzteBahn = null;
    liste.forEach(function (r) {
      if (r.b !== letzteBahn) { html += "<h2>" + esc(BAHN_NAME[r.b]) + " · " + wtag(r.d) + " " + fmtD(r.d) + "</h2>"; letzteBahn = r.b; }
      var e = bewerte(r);
      var kopfP = []; for (var k = 1; k <= Math.min(np, e.n); k++) kopfP.push(["P" + k]);
      var zeilen = e.res.slice().sort(function (x, y) { return (x.p.pl || 99) - (y.p.pl || 99) || x.rang - y.rang; });
      if (!r.erg) zeilen = e.ord;
      var tipp = e.ord.slice(0, Math.min(5, e.n)).map(function (x) { return '<b class="nr">' + (x.p.nr || "?") + "</b>" + esc(x.p.n); }).join(" · ");
      var sieger = r.p.find(function (p) { return p.pl === 1; });
      html += '<div class="race"><div class="rh"><b>' + (r.nr || "") + ". Koşu · " + esc(r.z) + "</b><span>" + esc(r.kat || "") + "</span><span>" + (r.dist || "?") + " m · " + esc(r.boden || "?") +
        "</span><span>" + e.n + " Starter</span>" + (r.preis ? "<span>1. Preis " + r.preis.toLocaleString("de-DE") + " TL</span>" : "") +
        '<span class="muted small">' + (r.yb ? "Quelle: yenibeygir.com" : r.prog ? "mit TJK-Programm" : "nur Ergebnisdaten") + (e.marktArt ? " · Markt: " + e.marktArt : "") + "</span></div>" +
        '<div class="tip">Prognose (wahrscheinlichste Reihenfolge): ' + tipp + (sieger ? ' &nbsp;|&nbsp; <b>Einlauf:</b> ' + r.p.filter(function (p) { return p.pl && p.pl <= 5; }).sort(function (a, c) { return a.pl - c.pl; }).map(function (p) { return '<b class="nr">' + p.nr + "</b>"; }).join("") : "") + "</div>" +
        '<div class="tablewrap">' + tabelle([["Rang"], ["Nr"], ["Pferd", "l"], ["Box"], ["Kg"], ["HP"], ["Jockey", "l"], ["Trainer", "l"], ["Form", "l"], ["Markt"], ["Matrix"], ["Kl."], ["Sieg %"]].concat(kopfP).concat([["Ø Platz"]]).concat(r.erg ? [["Ist"], ["Ganyan"]] : []),
          zeilen.map(function (x) {
            var p = x.p, titel = "Form " + x.kat[0].toFixed(1) + " · Box " + x.kat[1].toFixed(1) + " · Speed " + x.kat[2].toFixed(1) + " · Boden/Dist " + x.kat[3].toFixed(1) + " · Jockey/Trainer " + x.kat[4].toFixed(1) + " · Gewicht " + x.kat[5].toFixed(1) + (x.fehlt.length ? " | fehlt: " + x.fehlt.join(", ") : "");
            var pp = []; for (var k = 0; k < Math.min(np, e.n); k++) pp.push(td(heat(x.pPos[k]), x.pPos[k].toFixed(4), "heat"));
            return '<tr class="' + (p.pl === 1 ? "win" : "") + '">' + td(x.rang) + td("<b>" + (p.nr || "") + "</b>", p.nr) +
              td(esc(p.n) + (p.ausr ? ' <span class="muted small">' + esc(p.ausr) + "</span>" : "") + (p.ds ? ' <span class="muted small" title="Tercihli start">DS</span>' : ""), null, "l") +
              td(p.box || "–", p.box || 99) + td(p.kg || "–") + td(p.hp || "–") + td(esc(name(p.j)), null, "l") + td(esc(name(p.t)), null, "l") + td(formHtml(p, r), null, "l") +
              td(x.markt != null ? pct(x.markt, 0) : "–", x.markt || 0) + '<td title="' + esc(titel) + '" data-v="' + x.score.toFixed(1) + '">' + x.score.toFixed(1) + "</td>" + td(klasse(x)) +
              td('<span class="bar"><span style="width:' + Math.round(Math.min(1, x.pSieg * 2) * 100) + '%"></span></span>' + pct(x.pSieg), x.pSieg.toFixed(4)) +
              pp.join("") + td(x.erw.toFixed(1)) + (r.erg ? td(p.pl ? "<b>" + p.pl + "</b>" : (p.st === "nichtstarter" ? "NS" : "–"), p.pl || 99) + td(p.gy ? p.gy.toFixed(2) : "–", p.gy || 999) : "") + "</tr>";
          })) + "</div></div>";
    });
    html += '<p class="hint">Matrix = Gagnant-Score 0–100 (A ab 78, B ab 68, K.O. = auf diesem Boden mehrfach chancenlos). Maus auf den Score zeigt die 6 Kategorien und fehlende Daten. P1, P2 … = Wahrscheinlichkeit für genau diesen Platz. Ohne Laufstil- und Sektionaldaten ersetzt die Formkurve die Kategorie „Rennverlauf“.</p>';
    $("rListe").innerHTML = html;
    $("rListe").querySelectorAll("table").forEach(sortierbar);
  }
  function heat(q) { var a = Math.min(1, q * 2.2); return '<span style="display:inline-block;min-width:44px;border-radius:4px;padding:1px 3px;background:rgba(31,111,209,' + a.toFixed(2) + ');color:' + (a > 0.55 ? "#fff" : "#1d2330") + '">' + (100 * q).toFixed(0) + "</span>"; }

  // ------------------------------------------------------------------ Tab: Kupon
  function kuponInit() {
    stadtOptionen($("kStadt"), false, R.length ? R[R.length - 1].b : null);
    function tage() { opt($("kTag"), tageFuer($("kStadt").value).map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; })); starts(); }
    function starts() {
      var l = R.filter(function (r) { return r.b === $("kStadt").value && r.d === $("kTag").value; });
      opt($("kStart"), l.map(function (r) { return [r.id, (r.nr || "") + ". Koşu " + r.z]; }), l.length > 6 ? l[l.length - 6].id : null);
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
    legs.forEach(function (r, k) {
      var e = bewerte(r), sel = [], abd = 0;
      e.res.slice().sort(function (a, b) { return b.pSieg - a.pSieg; }).some(function (x) { if (abd >= ziel || sel.length >= max) return true; sel.push(x); abd += x.pSieg; return false; });
      kombis *= sel.length; chance *= abd;
      var s = r.p.find(function (p) { return p.pl === 1; }), ok = s ? sel.some(function (x) { return x.p.id === s.id; }) : null;
      if (s) { gelaufen++; if (ok) treffer++; }
      zeilen.push("<tr>" + td(k + 1) + td((r.nr || "") + ". Koşu " + r.z) + td(sel.map(function (x) { return "<b>" + x.p.nr + "</b> " + esc(x.p.n) + ' <span class="muted small">' + pct(x.pSieg, 0) + "</span>"; }).join("<br>"), null, "l") +
        td(sel.length) + td(pct(abd, 0)) + td(s ? "<b>" + s.nr + "</b> " + esc(s.n) + (s.gy ? " (" + s.gy.toFixed(2) + ")" : "") : "noch nicht gelaufen", null, "l") + td(ok == null ? "" : ok ? '<span class="ok">✅</span>' : '<span class="bad">❌</span>') + "</tr>");
    });
    $("kOut").innerHTML = '<div class="tiles"><div class="tile"><div class="v">' + kombis.toLocaleString("de-DE") + '</div><div class="l">Kombinationen</div></div><div class="tile"><div class="v">' +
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
          (m.naechste.length ? '<p class="warn">Nächster Start: ' + m.naechste.map(function (x) { return fmtD(x.r.d) + " " + esc(BAHN_NAME[x.r.b]) + " " + x.r.nr + ". Koşu (" + x.r.z + "), Box " + (x.p.box || "?"); }).join("; ") + "</p>" : "") +
          '<div class="tablewrap">' + tabelle([["Datum"], ["Bahn", "l"], ["Rennen", "l"], ["Distanz"], ["Boden"], ["Platz"], ["Starter"], ["Abstand (L)"], ["Zeit"], ["Kg"], ["Jockey", "l"], ["Ganyan"]], l.map(function (x) {
            var n = x.r.p.filter(function (p) { return p.st !== "nichtstarter"; }).length;
            return "<tr>" + td(fmtD(x.r.d), x.r.d) + td(esc(BAHN_NAME[x.r.b]), null, "l") + td(esc((x.r.nr || "") + ". " + (x.r.kat || "")), null, "l") + td(x.r.dist || "–") + td(esc(x.r.boden || "–")) +
              td("<b>" + x.p.pl + "</b>", x.p.pl) + td(n) + td(x.p.ab != null ? x.p.ab : "–") + td(zeitTxt(x.p.zs), x.p.zs || 9999) + td(x.p.kg || "–") + td(esc(name(x.p.j)), null, "l") + td(x.p.gy ? x.p.gy.toFixed(2) : "–", x.p.gy || 999) + "</tr>";
          })) + "</div></div>";
      }).join("") || '<div class="card">Kein Pferd gefunden.</div>';
    }
    $("pOut").querySelectorAll("table").forEach(sortierbar);
    $("pOut").querySelectorAll("a[data-p]").forEach(function (a) { a.onclick = function (ev) { ev.preventDefault(); $("pSuche").value = a.dataset.p; zeigePferde(); window.scrollTo(0, 0); }; });
  }

  // ------------------------------------------------------------------ Tabs: Jockeys / Trainer / Abstammung (gleiche Logik)
  function ranglisteInit(prefix, schluessel, titel) {
    var f = $(prefix + "Filter");
    f.innerHTML = '<label class="f">Stadt<select id="' + prefix + 'Stadt"></select></label><label class="f">Boden<select id="' + prefix + 'Boden"><option value="">alle</option><option>Kum</option><option>Sentetik</option><option>Çim</option></select></label>' +
      '<label class="f">Mindestens Starts<input type="number" id="' + prefix + 'Min" value="3" min="1" style="width:70px"></label><label class="f">Suche<input type="text" id="' + prefix + 'Such"></label>';
    stadtOptionen($(prefix + "Stadt"), true, "");
    function zeige() {
      var b = $(prefix + "Stadt").value, bo = $(prefix + "Boden").value, min = +$(prefix + "Min").value || 1, q = $(prefix + "Such").value.trim().toLocaleUpperCase("tr");
      var st = {};
      R.forEach(function (r) {
        if (!r.erg || (b && r.b !== b) || (bo && r.boden !== bo)) return;
        var fav = r.p.filter(function (p) { return p.gy && p.st !== "nichtstarter"; }).sort(function (x, y) { return x.gy - y.gy; })[0];
        r.p.forEach(function (p) {
          if (p.st === "nichtstarter" || p.pl == null) return;
          var k = schluessel(p); if (!k) return;
          var o = st[k] = st[k] || { n: 0, s: 0, t3: 0, ein: 0, aus: 0, bahnen: {}, fav: 0 };
          o.n++; if (p.pl === 1) { o.s++; o.aus += p.gy || 0; } if (p.pl <= 3) o.t3++; o.ein += 1; o.bahnen[r.b] = 1;
          if (fav && fav === p) o.fav++;
        });
      });
      var z = Object.keys(st).filter(function (k) { return st[k].n >= min && (!q || (prefix === "v" ? k : name(k)).toLocaleUpperCase("tr").indexOf(q) >= 0); })
        .sort(function (a, c) { return st[c].s - st[a].s || st[c].t3 - st[a].t3; });
      $(prefix + "Out").innerHTML = "<h2>" + titel + '</h2><p class="hint">Aus allen Ergebnissen in unseren Daten. Rendite = was 1 TL Ganyan auf jeden Start zurückgebracht hätte (100 % = plus minus null).</p>' +
        tabelle([["#"], [prefix === "v" ? "Vater" : "Name", "l"], ["Starts"], ["Siege"], ["Sieg %"], ["Top 3"], ["Top-3 %"], ["Rendite Ganyan"], ["als Favorit"], ["Bahnen"]], z.map(function (k, i) {
          var o = st[k];
          return "<tr>" + td(i + 1) + td(esc(prefix === "v" ? k : name(k)), null, "l") + td(o.n) + td(o.s) + td(pct(o.s / o.n), o.s / o.n) + td(o.t3) + td(pct(o.t3 / o.n), o.t3 / o.n) +
            td('<span class="' + (o.aus / o.ein >= 1 ? "ok" : "") + '">' + pct(o.aus / o.ein, 0) + "</span>", o.aus / o.ein) + td(o.fav) + td(Object.keys(o.bahnen).length) + "</tr>";
        }));
      sortierbar($(prefix + "Out").querySelector("table"));
    }
    ["Stadt", "Boden", "Min", "Such"].forEach(function (s) { $(prefix + s).oninput = zeige; $(prefix + s).onchange = zeige; });
    zeige();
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
  }
  function rueckZeigen() {
    var art = $("rkArt").value, b = $("rkStadt").value;
    var l = R.filter(function (r) { return r.erg && (art === "alle" || r.prog) && (!b || r.b === b); });
    if (!l.length) { $("rkOut").innerHTML = '<p class="warn">Noch keine passenden gelaufenen Rennen. Sobald zu einem Tagesprogramm (CSV) auch das Ergebnis (PDF) importiert ist, erscheint es hier.</p>'; return; }
    var m = { n: 0, sieg: 0, top3: 0, fav: 0, zufall: 0, ll: 0, llM: 0, roi: 0, roiN: 0, ueber: 0, rangS: 0 }, zeilen = [];
    l.forEach(function (r) {
      var e = bewerte(r), s = e.res.find(function (x) { return x.p.pl === 1; });
      if (!s) return;
      var top = e.ord[0], fav = e.res.slice().sort(function (a, c) { return (c.markt || 0) - (a.markt || 0); })[0];
      var ist3 = e.res.filter(function (x) { return x.p.pl && x.p.pl <= 3; }).map(function (x) { return x.p.id; });
      var tip3 = e.ord.slice(0, 3).map(function (x) { return x.p.id; });
      var ueber = tip3.filter(function (id) { return ist3.indexOf(id) >= 0; }).length;
      m.n++; if (top === s) m.sieg++; if (tip3.indexOf(s.p.id) >= 0) m.top3++; if (fav && fav.markt != null && fav === s) m.fav++;
      m.zufall += 1 / e.n; m.ll += -Math.log(Math.max(s.pSieg, 1e-4)); if (s.markt != null) m.llM += -Math.log(Math.max(s.markt, 1e-4));
      if (top.p.gy || top === s) { m.roiN++; if (top === s && s.p.gy) m.roi += s.p.gy; }
      m.ueber += ueber; m.rangS += s.rang;
      zeilen.push("<tr>" + td(fmtD(r.d), r.d) + td(esc(BAHN_NAME[r.b]), null, "l") + td((r.nr || "") + ". " + r.z) + td(e.n) +
        td(e.ord.slice(0, 3).map(function (x) { return x.p.nr; }).join(" – ")) + td(r.p.filter(function (p) { return p.pl && p.pl <= 3; }).sort(function (a, c) { return a.pl - c.pl; }).map(function (p) { return p.nr; }).join(" – ")) +
        td(top === s ? '<span class="ok">✅</span>' : '<span class="bad">❌</span>', top === s ? 1 : 0) + td(s.rang, s.rang) + td(pct(s.pSieg, 0), s.pSieg) + td(ueber + "/3", ueber) + "</tr>");
    });
    $("rkOut").innerHTML = '<div class="tiles">' +
      kachel(m.n, "Rennen geprüft") + kachel(pct(m.sieg / m.n, 0), "Unser Tipp 1 hat gewonnen") + kachel(pct(m.fav / m.n, 0), "Markt-Favorit hat gewonnen") +
      kachel(pct(m.zufall / m.n, 0), "reiner Zufall") + kachel(pct(m.top3 / m.n, 0), "Sieger in unseren Top 3") + kachel((m.ueber / m.n).toFixed(2) + " / 3", "richtige Pferde in den Top 3") +
      kachel((m.rangS / m.n).toFixed(1), "Ø Prognose-Rang des Siegers") + kachel(m.roiN ? pct(m.roi / m.roiN, 0) : "–", "Rendite: 1 TL Ganyan auf Tipp 1") +
      kachel((m.ll / m.n).toFixed(2) + (m.llM ? " / " + (m.llM / m.n).toFixed(2) : ""), "Log-Loss Modell / Markt (kleiner = besser)") + "</div>" +
      (m.n < 100 ? '<p class="warn">Erst ' + m.n + " Rennen: Die Zahlen schwanken noch stark. Aussagekräftig wird es ab etwa 200–300 Rennen.</p>" : "") +
      '<div class="tablewrap">' + tabelle([["Datum"], ["Bahn", "l"], ["Rennen"], ["Starter"], ["Tipp 1–2–3"], ["Einlauf 1–2–3"], ["Tipp 1 ok"], ["Rang Sieger"], ["Sieg % Sieger"], ["Top 3"]], zeilen) + "</div>";
    sortierbar($("rkOut").querySelector("table"));
  }
  function kachel(v, l) { return '<div class="tile"><div class="v">' + v + '</div><div class="l">' + l + "</div></div>"; }

  // ------------------------------------------------------------------ Tab: Aktuelle Rennen (Türkei + Deutschland)
  var DE = window.DE_AKTUELL || null, DLAEUFE = {}, DPERS = {}, DBASIS = 0.1;
  function heuteISO(plus) { var t = new Date(); t.setDate(t.getDate() + (plus || 0)); t.setMinutes(t.getMinutes() - t.getTimezoneOffset()); return t.toISOString().slice(0, 10); }
  function dKey(n) { return String(n || "").toLowerCase().replace(/\s*\([a-z]{2,3}\)\s*$/, "").trim(); }
  function deIndex() {
    DLAEUFE = {}; DPERS = {}; var s = 0, n = 0;
    if (!DE) return;
    DE.rennen.forEach(function (r) {
      if (!r.erg) return;
      var feld = r.p.filter(function (p) { return p.pl; }); n += feld.length; s += 1;
      feld.forEach(function (p) {
        var l = { d: r.d, b: r.b, boden: r.boden, dist: r.dist, pl: p.pl, n: feld.length, q: p.q, kg: p.kg };
        (DLAEUFE[dKey(p.n)] = DLAEUFE[dKey(p.n)] || []).push(l);
        [p.j, p.t].forEach(function (k) { if (k) (DPERS[k] = DPERS[k] || []).push(l); });
      });
    });
    DBASIS = n ? s / n : 0.1;
    Object.keys(DLAEUFE).forEach(function (k) { DLAEUFE[k].sort(function (a, b) { return a.d < b.d ? -1 : 1; }); });
  }
  function dQuote(l) { var s = l.filter(function (x) { return x.pl === 1; }).length; return (s + DBASIS * 8) / (l.length + 8); }
  function deLaden(fertig) {
    if (location.protocol === "file:" || !window.fetch) { deIndex(); fertig(); return; }
    var code = null; try { code = sessionStorage.getItem("pr-z") || localStorage.getItem("pr-zugang"); } catch (e) {}
    fetch((code ? "inhalt/de.bin" : "inhalt/de.json") + "?t=" + Date.now(), { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error("http"); return code ? r.arrayBuffer() : r.text(); })
      .then(function (x) { return code ? entschl(new Uint8Array(x), code) : x; })
      .then(function (t) { var d = JSON.parse(t); if (!DE || d.stand >= DE.stand) DE = d; })
      .catch(function () {}).then(function () { deIndex(); fertig(); });
  }
  function deBewerte(r) {
    var feld = r.p.filter(function (p) { return !p.st; });
    // "Gew." auf deutscher-galopp.de ist das Endgewicht, die Erlaubnis (erl) ist darin schon abgezogen.
    // GAG ist in kg angegeben: Leistungsreserve = GAG − getragenes Gewicht.
    var eff = feld.map(function (p) { return p.gag != null && p.kg ? p.gag - p.kg : null; });
    var da = eff.filter(function (x) { return x != null; }).sort(function (a, b) { return a - b; });
    var med = da.length ? da[Math.floor(da.length / 2)] : 0;
    var markt = feld.map(function (p) { return p.q ? 1 / p.q : null; }), da_ = markt.filter(function (x) { return x; });
    var hatMarkt = da_.length >= Math.max(2, feld.length / 2); // nur wenn genug Quoten da sind
    var mMin = da_.length ? Math.min.apply(null, da_) * 0.8 : 0;
    markt = markt.map(function (x) { return x || mMin; });
    var ms = markt.reduce(function (s, x) { return s + x; }, 0);
    var res = feld.map(function (p, i) {
      var h = vorher(DLAEUFE[dKey(p.n)], r.d), neu = h.slice(-3).reverse();
      var sForm = 5;
      if (neu.length) { var w = [0.5, 0.3, 0.2], sw = 0, sv = 0; neu.forEach(function (x, k) { sw += w[k]; sv += w[k] * platzPunkte(x.pl); }); sForm = sv / sw; }
      var qj = dQuote(vorher(DPERS[p.j], r.d)), qt = dQuote(vorher(DPERS[p.t], r.d));
      var e = eff[i] != null ? eff[i] : med - 2;
      // 6 kg Vorteil ≈ Faktor e (2,7) in der Siegchance; vor dem Renntag gibt es keine Quoten zum Ausgleich
      var s = (e - med) / 6 + (sForm - 5) * 0.35 + ((qj + qt) / 2 / DBASIS - 1) * 0.8;
      return { p: p, s: s, form: h.slice(-6), eff: eff[i], markt: hatMarkt ? (markt[i] || 0.002) / ms : null };
    });
    var ex = res.map(function (x) { return Math.exp(x.s); }), se = ex.reduce(function (a, b) { return a + b; }, 0);
    var a = hatMarkt ? CFG.alpha / 100 : 1;
    var mix = res.map(function (x, i) { x.pModell = ex[i] / se; return Math.pow(x.pModell, a) * Math.pow(x.markt || 1 / res.length, 1 - a); });
    var sm = mix.reduce(function (s, x) { return s + x; }, 0);
    res.forEach(function (x, i) { x.pSieg = mix[i] / sm; });
    platzWkt(res);
    var ord = res.slice().sort(function (x, y) { return x.erw - y.erw; });
    ord.forEach(function (x, i) { x.rang = i + 1; });
    return { res: res, ord: ord, n: res.length, marktArt: hatMarkt ? "Quote" : null };
  }
  function nrB(nr) { return '<b class="nr">' + (nr || "?") + "</b>"; }
  function bisStart(r) {
    if (r.d !== heuteISO() || !r.z || r.erg) return "";
    var t = r.z.split(":"), jetzt = new Date(), st = new Date(); st.setHours(+t[0], +t[1], 0, 0);
    var min = Math.round((st - jetzt) / 60000);
    return min > 0 ? ' <span class="pill pA">in ' + (min >= 60 ? Math.floor(min / 60) + " h " + (min % 60) + " min" : min + " min") + "</span>" : ' <span class="pill pX">läuft / gelaufen</span>';
  }
  function aktuellListe() {
    var land = $("aLand").value, zr = $("aZeit").value, st = $("aStadt").value, h = heuteISO(), m = heuteISO(1);
    function passt(r) {
      if (zr === "heute") return r.d === h;
      if (zr === "morgen") return r.d === m;
      if (zr === "kommend") return r.d >= h;
      return r.d < h && r.d >= heuteISO(-7);
    }
    var tr = land === "de" ? [] : R.filter(function (r) { return passt(r) && (!st || "tr:" + r.b === st); }).map(function (r) { return { land: "tr", r: r, b: BAHN_NAME[r.b] || r.bn, k: "tr:" + r.b }; });
    var de = land === "tr" || !DE ? [] : DE.rennen.filter(function (r) { return passt(r) && (!st || "de:" + r.b === st); }).map(function (r) { return { land: "de", r: r, b: r.bahn, k: "de:" + r.b }; });
    return tr.concat(de).sort(function (x, y) { return (x.r.d + (x.r.z || "")).localeCompare(y.r.d + (y.r.z || "")) || x.b.localeCompare(y.b); });
  }
  function aktuellInit() {
    $("aLand").onchange = $("aZeit").onchange = $("aStadt").onchange = function () { aktuellZeigen(); };
    $("aNeu").onclick = function () { $("aOut").innerHTML = '<div class="card muted">Lade …</div>'; deLaden(aktuellZeigen); };
    var h = heuteISO();
    function gibt(f) { return R.some(f) || (DE && DE.rennen.some(f)); }
    $("aZeit").value = gibt(function (r) { return r.d === h; }) ? "heute" : gibt(function (r) { return r.d >= h; }) ? "kommend" : "zuletzt";
    setInterval(function () { if (aktiv === "aktuell") deLaden(aktuellZeigen); }, 15 * 60000);
    deLaden(aktuellZeigen);
  }
  function aktuellZeigen() {
    // Städte-Auswahl passend zu Land und Zeitraum
    var alt = $("aStadt").value, land = $("aLand").value; $("aStadt").value = "";
    var alle = aktuellListe(), cnt = {}, namen = {};
    alle.forEach(function (x) { cnt[x.k] = (cnt[x.k] || 0) + 1; namen[x.k] = (x.land === "tr" ? "🇹🇷 " : "🇩🇪 ") + x.b; });
    opt($("aStadt"), [["", "Alle Städte"]].concat(Object.keys(cnt).sort().map(function (k) { return [k, namen[k] + " (" + cnt[k] + ")"]; })), cnt[alt] ? alt : "");
    var liste = aktuellListe(), html = "";
    $("aInfo").innerHTML = "<span>" + (DE ? "Deutschland: Stand " + esc(DE.stand) + " (deutscher-galopp.de, automatisch alle 3 Stunden)" : "Deutschland: noch keine Daten geladen") +
      "</span><br><span>" + (D.trStand ? "Türkei: Stand " + esc(D.trStand) + " (yenibeygir.com, automatisch alle 3 Stunden)</span><br><span>" : "") + "Türkei: Stand " + esc(D.stand) + " (TJK-Dateien, mit hochladen.ps1)</span>";
    if (!liste.length) {
      html = '<div class="card"><p>Für diese Auswahl gibt es keine Rennen.</p>' + (land !== "de" ? "<p>Türkei: Die Daten kommen automatisch, sobald das Programm veröffentlicht ist.</p>" : "") +
        (land !== "tr" ? "<p>Deutschland: Die Daten kommen automatisch, sobald Starterlisten veröffentlicht sind.</p>" : "") + "</div>";
    }
    var letzte = null;
    liste.forEach(function (x) {
      var r = x.r, kopf = x.k + r.d;
      if (kopf !== letzte) { html += "<h2>" + (x.land === "tr" ? "🇹🇷 " : "🇩🇪 ") + esc(x.b) + " · " + wtag(r.d) + " " + fmtD(r.d) + "</h2>"; letzte = kopf; }
      var e = x.land === "tr" ? bewerte(r) : deBewerte(r), n = Math.min(5, e.n);
      var tipp = e.ord.slice(0, n).map(function (y) { return nrB(y.p.nr) + esc(y.p.n); }).join(" · ");
      var erg = r.erg ? r.p.filter(function (p) { return p.pl && p.pl <= 5; }).sort(function (a, b) { return a.pl - b.pl; }) : [];
      var titel = x.land === "tr" ? (r.nr || "") + ". Koşu" : "Rennen " + (r.nr || "");
      html += '<div class="race"><div class="rh"><b>' + esc(r.z || "") + " · " + titel + "</b>" + bisStart(r) + (x.land === "de" && r.name ? "<span>" + esc(r.name) + "</span>" : "") +
        "<span>" + esc(r.kat || "") + "</span><span>" + (r.dist || "?") + " m" + (r.boden ? " · " + esc(r.boden) : "") + "</span><span>" + e.n + " Starter</span>" +
        (x.land === "tr" ? '<a href="#" data-b="' + esc(r.b) + '" data-d="' + r.d + '" class="small">Details &amp; alle Plätze</a>' : (r.src ? '<a href="' + esc(r.src) + '" target="_blank" rel="noopener" class="small">Quelle</a>' : "")) +
        '</div><div class="tip">Prognose (wahrscheinlichste Reihenfolge): ' + tipp + (erg.length ? ' &nbsp;|&nbsp; <b>Einlauf:</b> ' + erg.map(function (p) { return nrB(p.nr); }).join("") : "") + "</div>";
      var kopfZ = [["Rang"], ["Nr"], ["Pferd", "l"], ["Box"], [x.land === "tr" ? "HP" : "GAG"], ["Kg"], ["Jockey", "l"], ["Trainer", "l"], ["Form", "l"], [x.land === "tr" ? "Markt" : "Quote"], ["Sieg %"], ["P1"], ["P2"], ["P3"], ["Ø Platz"]].concat(r.erg ? [["Ist"]] : []);
      var zeilen = (r.erg ? e.res.slice().sort(function (a, b) { return (a.p.pl || 99) - (b.p.pl || 99); }) : e.ord).map(function (y) {
        var p = y.p, form;
        if (x.land === "tr") form = formHtml(p, r);
        else form = y.form.length ? '<span class="form">' + y.form.map(function (l) { return '<span class="fX" title="' + fmtD(l.d) + " " + esc(l.b) + '">' + (l.pl >= 10 ? 0 : l.pl) + "</span>"; }).join("") + "</span>" : '<span class="muted">–</span>';
        var pp = [0, 1, 2].map(function (k) { return td(y.pPos[k] != null ? heat(y.pPos[k]) : "–", (y.pPos[k] || 0).toFixed(4), "heat"); }).join("");
        return '<tr class="' + (p.pl === 1 ? "win" : "") + '">' + td(y.rang) + td("<b>" + (p.nr || "") + "</b>", p.nr) +
          td(esc(p.n) + (p.ausr ? ' <span class="muted small">' + esc(p.ausr) + "</span>" : ""), null, "l") + td(p.box || "–", p.box || 99) +
          td(x.land === "tr" ? (p.hp || "–") : (p.gag || "–")) + td((p.kg || "–") + (p.erl ? ' <span class="muted small">(−' + p.erl + ")</span>" : "")) +
          td(esc(x.land === "tr" ? name(p.j) : (p.j || "–")), null, "l") + td(esc(x.land === "tr" ? name(p.t) : (p.t || "–")), null, "l") + td(form, null, "l") +
          td(x.land === "tr" ? (y.markt != null ? pct(y.markt, 0) : "–") : (p.q ? String(p.q).replace(".", ",") : "–"), x.land === "tr" ? (y.markt || 0) : (p.q || 999)) +
          td('<span class="bar"><span style="width:' + Math.round(Math.min(1, y.pSieg * 2) * 100) + '%"></span></span>' + pct(y.pSieg), y.pSieg.toFixed(4)) + pp + td(y.erw.toFixed(1)) +
          (r.erg ? td(p.pl ? "<b>" + p.pl + "</b>" : (p.st ? "NS" : "–"), p.pl || 99) : "") + "</tr>";
      });
      html += '<div class="tablewrap">' + tabelle(kopfZ, zeilen) + "</div></div>";
    });
    if (liste.some(function (x) { return x.land === "de"; }))
      html += '<p class="hint">Deutschland: einfache Einschätzung aus GAG minus Gewicht (in kg), Form aus unseren gesammelten deutschen Ergebnissen sowie Jockey- und Trainerquote; wenn Quoten da sind, werden sie wie in der Türkei mit dem Modell gemischt (Regler „Modell ↔ Markt“). Je länger die Seite Ergebnisse sammelt, desto besser wird die Form-Bewertung.</p>';
    $("aOut").innerHTML = html;
    $("aOut").querySelectorAll("table").forEach(sortierbar);
    $("aOut").querySelectorAll("a[data-b]").forEach(function (a) {
      a.onclick = function (ev) {
        ev.preventDefault();
        stadtOptionen($("rStadt"), true, a.dataset.b);
        opt($("rTag"), tageFuer(a.dataset.b).map(function (d) { return [d, wtag(d) + " " + fmtD(d)]; }), a.dataset.d);
        zeigeRenntag(); zeigeTab("renntage");
      };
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
    if (!init[t]) {
      init[t] = true;
      if (t === "kupon") kuponInit();
      if (t === "pferde") pferdeInit();
      if (t === "jockeys") ranglisteInit("j", function (p) { return p.j; }, "Jockeys");
      if (t === "trainer") ranglisteInit("t", function (p) { return p.t; }, "Trainer");
      if (t === "vater") ranglisteInit("v", function (p) { return p.v; }, "Väter (Abstammung)");
      if (t === "bahnen") bahnenZeigen();
      if (t === "rueck") rueckInit();
      if (t === "hilfe") hilfe();
      if (t === "aktuell") aktuellInit();
    }
    if (t === "rueck") rueckZeigen();
    if (t === "kupon") zeigeKupon();
    try { history.replaceState(null, "", "#" + t); } catch (e) {}
  }
  function allesNeu() { zeigeRenntag(); if (init.kupon) zeigeKupon(); if (aktiv === "rueck") rueckZeigen(); if (init.aktuell) aktuellZeigen(); }
  document.querySelectorAll("#nav button").forEach(function (b) { b.onclick = function () { zeigeTab(b.dataset.t); }; });
  var tageAlle = tageFuer(""), mitProg = R.filter(function (r) { return r.prog && !r.yb; }).length, nYb = R.filter(function (r) { return r.yb; }).length;
  $("stand").textContent = ({
    de: "Stand " + (D.trStand || D.stand) + " · " + R.length + " Rennen an " + tageAlle.length + " Renntagen · " + mitProg + " mit TJK-Programm · " + nYb + " automatisch von yenibeygir.com",
    tr: "Güncelleme " + (D.trStand || D.stand) + " · " + tageAlle.length + " yarış gününde " + R.length + " koşu · " + mitProg + " koşu TJK programlı · " + nYb + " koşu otomatik (yenibeygir.com)",
    en: "Updated " + (D.trStand || D.stand) + " · " + R.length + " races on " + tageAlle.length + " race days · " + mitProg + " with TJK programme · " + nYb + " automatically from yenibeygir.com"
  })[window.SPRACHE || "de"];
  renntageInit();
  zeigeRenntag();
  var h = (location.hash || "").slice(1);
  if (h && document.getElementById("t-" + h)) zeigeTab(h);
  }
  trLaden(haupt);
})();
