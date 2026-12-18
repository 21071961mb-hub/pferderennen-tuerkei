/* Bedienungsanleitung in drei Sprachen (wird im Reiter „Anleitung“ angezeigt). */
window.ANLEITUNG = {
de: `
<h2>Bedienungsanleitung – Pferderennen-Statistik Türkei</h2>
<p>Diese Seite sammelt die türkischen Galopprennen (TJK), rechnet für jedes Pferd eine Bewertung nach unserer <b>Gagnant-Matrix</b> und schätzt, mit welcher Chance es 1., 2., 3. … wird. Sprache oben rechts umschalten: <b>DE · TR · EN</b>.</p>
<p class="warn">Alle Zahlen sind Schätzungen aus vergangenen Rennen. Sie sind keine Garantie und keine Wettberatung.</p>

<h3>1. Zugang</h3>
<ul><li>Die Seite ist mit einem Zugangscode geschützt. Code eingeben, „Öffnen“ drücken. Mit „Auf diesem Gerät merken“ musst du ihn nur einmal eingeben.</li>
<li>Den Code bekommst du von Boylu. Bitte nicht öffentlich weitergeben.</li></ul>

<h3>2. Renntage &amp; Prognose</h3>
<ol><li>Oben <b>Stadt</b> und <b>Renntag</b> wählen (z. B. İstanbul, Sa 05.12.2026). „Alle Städte“ zeigt alle Bahnen dieses Tages.</li>
<li>Jedes Rennen ist eine Karte: Nummer, Startzeit, Rennart, Distanz, Boden (Kum = Sand, Sentetik = Kunstbahn, Çim = Gras), Starterzahl und 1. Preis.</li>
<li>Die Zeile <b>Prognose</b> zeigt die wahrscheinlichste Reihenfolge. Ist das Rennen gelaufen, steht daneben der <b>Einlauf</b>.</li></ol>
<table><thead><tr><th>Spalte</th><th>Bedeutung</th></tr></thead><tbody>
<tr><td>Rang</td><td>Platz in unserer Prognose (1 = bester Tipp)</td></tr>
<tr><td>Nr / Box</td><td>Startnummer und Startbox. Kleine Box = innen.</td></tr>
<tr><td>Kg / HP</td><td>Gewicht und Handicap-Punkte</td></tr>
<tr><td>Form</td><td>Letzte Platzierungen, rechts der neueste Start. Farbe = Boden (lila Sentetik, braun Kum, grün Çim). 0 = 10. oder schlechter.</td></tr>
<tr><td>Markt</td><td>AGF-Prozent aus dem TJK-Programm (ohne Programm: aus der Ganyan-Quote)</td></tr>
<tr><td>Matrix / Kl.</td><td>Gagnant-Score 0–100. <b>A</b> ab 78 (Kern-Kandidat), <b>B</b> ab 68, <b>K.O.</b> = auf diesem Boden mehrfach chancenlos. Maus auf den Score zeigt die 6 Teilnoten und fehlende Daten.</td></tr>
<tr><td>Sieg %</td><td>Geschätzte Siegchance (Matrix gemischt mit dem Markt)</td></tr>
<tr><td>P1, P2, P3 …</td><td>Chance, genau diesen Platz zu belegen. Je dunkler, desto wahrscheinlicher.</td></tr>
<tr><td>Ø Platz</td><td>Erwarteter Platz</td></tr>
<tr><td>Ist / Ganyan</td><td>Tatsächlicher Platz und Siegquote (nur bei gelaufenen Rennen)</td></tr></tbody></table>
<p>Auf jede Spaltenüberschrift klicken, um zu sortieren.</p>

<h3>3. Modell einstellen</h3>
<p>Unter „Modell einstellen“ kannst du die sechs Gewichte der Gagnant-Matrix verschieben: Form, Startbox, Speed, Boden &amp; Distanz, Jockey &amp; Trainer, Gewicht &amp; HP. „Modell ↔ Markt“ legt fest, wie stark die AGF-Quote zählt (100 % = nur Matrix). „Streuung“ klein = mutigere Tipps. „Standardwerte“ setzt alles zurück. Die Einstellung gilt nur auf deinem Gerät.</p>

<h3>4. Kupon-Helfer (6'lı Ganyan)</h3>
<ol><li>Stadt, Renntag und erstes Rennen wählen, Anzahl Ayaks (meist 6).</li>
<li>„Abdeckung je Rennen“: Wie viel Siegchance pro Rennen abgedeckt sein soll (z. B. 70 %). „Max. Pferde“ begrenzt die Auswahl.</li>
<li>Die Seite zeigt die Pferde je Ayak, die Zahl der Kombinationen, den Einsatz (Kombinationen × Preis) und die geschätzte Trefferchance. Bei gelaufenen Rennen siehst du ✅ oder ❌.</li></ol>

<h3>5. Pferde, Jockeys, Trainer, Abstammung</h3>
<ul><li><b>Pferde:</b> Namen eintippen. Der Steckbrief zeigt alle Starts, Siege und Platzierungen je Boden und den nächsten Start.</li>
<li><b>Jockeys / Trainer / Abstammung:</b> Ranglisten mit Siegquote, Top-3-Quote und Rendite (was 1 TL Ganyan auf jeden Start gebracht hätte). Filter nach Stadt, Boden und Mindest-Starts.</li></ul>

<h3>6. Bahnen</h3>
<p>Je Bahn: Zahl der Renntage und Rennen, wie oft der Favorit gewinnt und die mittlere Siegquote. Darunter die <b>Startbox-Statistik</b>: Gewinnen innen oder außen mehr Pferde als erwartet?</p>

<h3>7. Rückprüfung</h3>
<p>Für jedes gelaufene Rennen rechnet die Seite die Prognose nur mit dem, was vorher bekannt war, und vergleicht mit dem Ergebnis: Wie oft gewann unser Tipp 1, wie oft der Markt-Favorit, wie oft war der Sieger in unseren Top 3? Mit wenigen Rennen schwanken die Zahlen stark.</p>

<h3>8. Neue Rennen auf die Seite bringen (für Boylu)</h3>
<p>TJK verbietet automatische Abrufe von tjk.org. Deshalb kommen die Daten aus Dateien, die du selbst herunterlädst:</p>
<ol><li><b>Morgens vor dem Renntag:</b> tjk.org → <i>Günlük Yarış Programı</i> → Stadt wählen → <b>CSV</b> herunterladen. Für jede Stadt des Tages.</li>
<li><b>Nach den Rennen:</b> <i>Günlük Yarış Sonuçları</i> → <b>PDF</b> herunterladen.</li>
<li>Am PC <code>hochladen.ps1</code> starten (Rechtsklick → „Mit PowerShell ausführen“). Es holt die Dateien aus dem Download-Ordner, liest sie ein, verschlüsselt die Seite und lädt sie hoch.</li>
<li>Nach 1–2 Minuten ist die neue Seite online. Die TJK-Dateien bleiben auf deinem PC.</li></ol>

<h3>9. Was die Seite (noch) nicht kann</h3>
<ul><li>Laufstil und Tempo (Pace), Sektionalzeiten und Rennberichte (Komiser Raporları) fehlen. Diese Punkte bewertest du weiter selbst in Gagnant.</li>
<li>Jockey-, Trainer- und Box-Statistiken werden mit jeder neuen Datei besser.</li></ul>
`,
tr: `
<h2>Kullanım kılavuzu – Türkiye At Yarışı İstatistikleri</h2>
<p>Bu sayfa Türkiye'deki galop koşularını (TJK) toplar, her at için <b>Gagnant matrisimize</b> göre bir puan hesaplar ve atın 1., 2., 3. … olma şansını tahmin eder. Dil sağ üstten değiştirilir: <b>DE · TR · EN</b>.</p>
<p class="warn">Tüm sayılar geçmiş koşulara dayanan tahminlerdir. Garanti değildir ve bahis tavsiyesi değildir.</p>

<h3>1. Giriş</h3>
<ul><li>Sayfa bir giriş koduyla korunur. Kodu yaz, „Aç“a bas. „Bu cihazda hatırla“ seçiliyse kodu bir kez girmen yeterli.</li>
<li>Kodu Boylu'dan alırsın. Lütfen herkese açık paylaşma.</li></ul>

<h3>2. Yarış günleri ve tahmin</h3>
<ol><li>Üstten <b>Şehir</b> ve <b>Yarış günü</b> seç (örn. İstanbul, Cmt 05.12.2026). „Tüm şehirler“ o günün bütün hipodromlarını gösterir.</li>
<li>Her koşu bir kart: koşu no, saat, koşu türü, mesafe, pist (Kum, Sentetik, Çim), koşucu sayısı ve 1. ikramiye.</li>
<li><b>Tahmin</b> satırı en olası sıralamayı gösterir. Koşu bittiyse yanında <b>varış</b> sırası yazar.</li></ol>
<table><thead><tr><th>Sütun</th><th>Anlamı</th></tr></thead><tbody>
<tr><td>Sıra</td><td>Tahminimizdeki yeri (1 = en iyi tahmin)</td></tr>
<tr><td>No / Start</td><td>At numarası ve start kulvarı. Küçük numara = iç.</td></tr>
<tr><td>Kg / HP</td><td>Kilo ve handikap puanı</td></tr>
<tr><td>Form</td><td>Son dereceler, en sağdaki en yeni koşu. Renk = pist (mor Sentetik, kahverengi Kum, yeşil Çim). 0 = 10. veya daha geri.</td></tr>
<tr><td>Piyasa</td><td>TJK programındaki AGF yüzdesi (program yoksa ganyandan)</td></tr>
<tr><td>Matris / Sınıf</td><td>Gagnant puanı 0–100. <b>A</b> 78 ve üzeri (ana aday), <b>B</b> 68 ve üzeri, <b>K.O.</b> = bu pistte defalarca şansız. Fareyi puanın üzerine getirince 6 alt puan ve eksik veriler görünür.</td></tr>
<tr><td>Kazanma %</td><td>Tahmini kazanma şansı (matris ile piyasa karışımı)</td></tr>
<tr><td>P1, P2, P3 …</td><td>Tam o sırada bitirme şansı. Renk ne kadar koyuysa o kadar olası.</td></tr>
<tr><td>Ort. sıra</td><td>Beklenen sıra</td></tr>
<tr><td>Gerçek / Ganyan</td><td>Gerçek derece ve ganyan (sadece koşulmuş koşularda)</td></tr></tbody></table>
<p>Sıralamak için sütun başlığına tıkla.</p>

<h3>3. Modeli ayarla</h3>
<p>„Modeli ayarla“ bölümünde Gagnant matrisinin altı ağırlığını değiştirebilirsin: form, start kulvarı, hız, pist ve mesafe, jokey ve antrenör, kilo ve HP. „Model ↔ piyasa“ AGF'nin ne kadar sayılacağını belirler (%100 = sadece matris). „Yayılım“ küçükse tahminler daha cesur olur. „Varsayılan değerler“ her şeyi sıfırlar. Ayar sadece senin cihazında geçerlidir.</p>

<h3>4. Kupon yardımcısı (6'lı Ganyan)</h3>
<ol><li>Şehir, yarış günü ve ilk koşuyu seç, ayak sayısını gir (genelde 6).</li>
<li>„Koşu başına kapsama“: her koşuda kazanma şansının ne kadarının kapsanacağı (örn. %70). „En fazla at“ seçimi sınırlar.</li>
<li>Sayfa her ayaktaki atları, kombinasyon sayısını, tutarı (kombinasyon × fiyat) ve tahmini isabet şansını gösterir. Koşulmuş koşularda ✅ veya ❌ görürsün.</li></ol>

<h3>5. Atlar, jokeyler, antrenörler, orijin</h3>
<ul><li><b>Atlar:</b> Adı yaz. Künye tüm koşuları, pist bazında galibiyet ve dereceleri ve sonraki koşuyu gösterir.</li>
<li><b>Jokeyler / Antrenörler / Orijin:</b> Kazanma oranı, ilk 3 oranı ve getiri (her koşuya 1 TL ganyan) ile sıralamalar. Şehir, pist ve en az koşuya göre süzülebilir.</li></ul>

<h3>6. Hipodromlar</h3>
<p>Her hipodrom için yarış günü ve koşu sayısı, favorinin ne sıklıkla kazandığı ve ortalama kazanan ganyanı. Altında <b>start kulvarı istatistiği</b>: İç veya dış kulvardan beklenenden fazla at kazanıyor mu?</p>

<h3>7. Geriye dönük test</h3>
<p>Sayfa her koşulmuş koşu için tahmini sadece önceden bilinenlerle hesaplar ve sonuçla karşılaştırır: 1. tahminimiz ne sıklıkla kazandı, piyasa favorisi ne sıklıkla kazandı, kazanan ilk 3 tahminimizde miydi? Koşu sayısı azken sayılar çok oynar.</p>

<h3>8. Yeni koşuları sayfaya eklemek (Boylu için)</h3>
<p>TJK, tjk.org'dan otomatik veri çekmeyi yasaklıyor. Bu yüzden veriler senin indirdiğin dosyalardan gelir:</p>
<ol><li><b>Sabah, yarıştan önce:</b> tjk.org → <i>Günlük Yarış Programı</i> → şehir seç → <b>CSV</b> indir. O günkü her şehir için.</li>
<li><b>Koşulardan sonra:</b> <i>Günlük Yarış Sonuçları</i> → <b>PDF</b> indir.</li>
<li>Bilgisayarda <code>hochladen.ps1</code> dosyasını başlat (sağ tık → „PowerShell ile çalıştır“). Dosyaları İndirilenler klasöründen alır, okur, sayfayı şifreler ve yükler.</li>
<li>1–2 dakika sonra yeni sayfa yayında. TJK dosyaları senin bilgisayarında kalır.</li></ol>

<h3>9. Sayfanın (henüz) yapamadıkları</h3>
<ul><li>Koşu stili ve tempo, ara dereceler ve komiser raporları yok. Bunları Gagnant'ta kendin değerlendirmeye devam edersin.</li>
<li>Jokey, antrenör ve start istatistikleri her yeni dosyayla daha iyi olur.</li></ul>
`,
en: `
<h2>User guide – Horse Racing Statistics Turkey</h2>
<p>This page collects Turkish flat races (TJK), scores every horse with our <b>Gagnant matrix</b> and estimates its chance of finishing 1st, 2nd, 3rd … Switch the language at the top right: <b>DE · TR · EN</b>.</p>
<p class="warn">All numbers are estimates based on past races. They are no guarantee and not betting advice.</p>

<h3>1. Access</h3>
<ul><li>The page is protected by an access code. Enter the code and press “Open”. With “Remember on this device” you only enter it once.</li>
<li>You get the code from Boylu. Please do not share it publicly.</li></ul>

<h3>2. Race days &amp; forecast</h3>
<ol><li>Choose <b>City</b> and <b>Race day</b> at the top (e.g. İstanbul, Sat 05.12.2026). “All cities” shows every course racing that day.</li>
<li>Each race is a card: number, start time, race type, distance, surface (Kum = dirt/sand, Sentetik = synthetic, Çim = turf), runners and 1st prize.</li>
<li>The <b>Forecast</b> line shows the most likely order. Once the race is run, the <b>result</b> appears next to it.</li></ol>
<table><thead><tr><th>Column</th><th>Meaning</th></tr></thead><tbody>
<tr><td>Rank</td><td>Position in our forecast (1 = best pick)</td></tr>
<tr><td>No / Draw</td><td>Saddle number and starting stall. Low stall = inside.</td></tr>
<tr><td>Kg / HP</td><td>Weight and handicap rating</td></tr>
<tr><td>Form</td><td>Recent placings, newest on the right. Colour = surface (purple synthetic, brown dirt, green turf). 0 = 10th or worse.</td></tr>
<tr><td>Market</td><td>AGF percentage from the TJK programme (without a programme: from the win odds)</td></tr>
<tr><td>Matrix / Class</td><td>Gagnant score 0–100. <b>A</b> from 78 (core pick), <b>B</b> from 68, <b>K.O.</b> = repeatedly hopeless on this surface. Hover the score to see the 6 sub-scores and missing data.</td></tr>
<tr><td>Win %</td><td>Estimated win chance (matrix blended with the market)</td></tr>
<tr><td>P1, P2, P3 …</td><td>Chance of finishing exactly in that place. Darker = more likely.</td></tr>
<tr><td>Avg. place</td><td>Expected finishing place</td></tr>
<tr><td>Actual / Ganyan</td><td>Actual placing and win odds (races already run)</td></tr></tbody></table>
<p>Click any column header to sort.</p>

<h3>3. Adjust the model</h3>
<p>Under “Adjust the model” you can move the six weights of the Gagnant matrix: form, draw, speed, surface &amp; distance, jockey &amp; trainer, weight &amp; rating. “Model ↔ market” sets how much the AGF counts (100 % = matrix only). A small “Spread” gives bolder picks. “Defaults” resets everything. The setting only applies on your device.</p>

<h3>4. Ticket helper (Pick 6 / 6'lı Ganyan)</h3>
<ol><li>Choose city, race day and first race, and the number of legs (usually 6).</li>
<li>“Coverage per race”: how much of the win chance each leg should cover (e.g. 70 %). “Max. horses” limits the selection.</li>
<li>The page shows the horses per leg, the number of combinations, the stake (combinations × price) and the estimated hit chance. For races already run you see ✅ or ❌.</li></ol>

<h3>5. Horses, jockeys, trainers, pedigree</h3>
<ul><li><b>Horses:</b> type a name. The profile shows all starts, wins and placings per surface and the next start.</li>
<li><b>Jockeys / Trainers / Pedigree:</b> rankings with win rate, top-3 rate and return (what a 1 TL win bet on every start would have paid). Filter by city, surface and minimum starts.</li></ul>

<h3>6. Racecourses</h3>
<p>Per course: race days and races, how often the favourite wins and the median winning odds. Below it the <b>draw statistics</b>: do more horses win from inside or outside stalls than expected?</p>

<h3>7. Backtest</h3>
<p>For every race run, the page computes the forecast only from what was known beforehand and compares it with the result: how often did our pick 1 win, how often did the market favourite win, was the winner in our top 3? With few races the numbers vary a lot.</p>

<h3>8. Adding new races (for Boylu)</h3>
<p>TJK forbids automatic downloads from tjk.org. So the data comes from files you download yourself:</p>
<ol><li><b>In the morning before racing:</b> tjk.org → <i>Günlük Yarış Programı</i> → choose city → download <b>CSV</b>. For every city racing that day.</li>
<li><b>After the races:</b> <i>Günlük Yarış Sonuçları</i> → download <b>PDF</b>.</li>
<li>On the PC run <code>hochladen.ps1</code> (right-click → “Run with PowerShell”). It takes the files from the Downloads folder, reads them, encrypts the page and uploads it.</li>
<li>After 1–2 minutes the new page is online. The TJK files stay on your PC.</li></ol>

<h3>9. What the page cannot do (yet)</h3>
<ul><li>Running style and pace, sectional times and stewards' reports are missing. You keep judging these yourself in Gagnant.</li>
<li>Jockey, trainer and draw statistics improve with every new file.</li></ul>
`
};
