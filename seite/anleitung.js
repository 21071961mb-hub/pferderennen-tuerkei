/* Bedienungsanleitung in drei Sprachen (wird im Reiter „Anleitung“ angezeigt). */
window.ANLEITUNG = {
de: `
<h2>Bedienungsanleitung – Pferderennen-Statistik</h2>
<p>Diese Seite sammelt die türkischen Galopprennen (TJK), rechnet für jedes Pferd eine Bewertung nach unserer <b>Gagnant-Matrix</b> und schätzt, mit welcher Chance es 1., 2., 3. … wird. Sprache oben rechts umschalten: <b>DE · TR · EN</b>.</p>
<p class="warn">Alle Zahlen sind Schätzungen aus vergangenen Rennen. Sie sind keine Garantie und keine Wettberatung.</p>

<h3>1. Zugang</h3>
<ul><li>Die Seite ist mit einem Zugangscode geschützt. Code eingeben, „Öffnen“ drücken. Mit „Auf diesem Gerät merken“ musst du ihn nur einmal eingeben.</li>
<li>Den Code bekommst du von Boylu. Bitte nicht öffentlich weitergeben.</li></ul>

<h3>2. Aktuelle Rennen (Türkei und Deutschland)</h3>
<ul><li>Zuerst siehst du eine <b>Übersicht mit Karten</b>: je Land, Stadt und Tag eine Karte (Anzahl Rennen, erste bis letzte Startzeit, „1. Koşu in 25 min“). Land und Stadt oben im Kopf und der Zeitraum (heute, morgen, alle kommenden, Ergebnisse) filtern die Karten.</li>
<li>Ein Tipp auf eine Karte öffnet <b>nur diesen Renntag</b>. Oben stehen Knöpfe für jedes Rennen (Nummer und Uhrzeit, ✓ = gelaufen, orange Rand = nächstes Rennen); angezeigt wird immer ein Rennen, „alle anzeigen“ zeigt alle untereinander. „← Übersicht“ führt zurück. Die Adresse (z. B. …#aktuell/istanbul/2026-12-19/3) kannst du speichern oder teilen.</li>
<li>Für jedes Rennen: Startzeit (heute mit „in 25 min“), Kategorie, Distanz, Boden, die Prognose (wahrscheinlichste Reihenfolge) und eine Tabelle mit Siegchance und Platz 1–3. Nach dem Rennen erscheint der Einlauf.</li>
<li><b>Türkei:</b> kommt automatisch alle 3 Stunden von yenibeygir.com (Programm von heute und den nächsten 2 Tagen, Ergebnisse der letzten Tage). Eingelesene TJK-Dateien (Punkt 9) ergänzen das, z. B. mit AGF und Bestzeit. „Details &amp; alle Plätze“ öffnet das Rennen unter „Renntage &amp; Prognose“ mit der vollen Gagnant-Matrix.</li>
<li><b>Deutschland:</b> kommt automatisch alle 3 Stunden von deutscher-galopp.de (Starterlisten der nächsten 10 Tage und Ergebnisse). Die Einschätzung ist einfacher als in der Türkei: GAG minus Gewicht, Form aus den gesammelten Ergebnissen, Jockey- und Trainerquote, dazu die Quote, wenn es eine gibt. Sie wird mit jeder Woche gesammelter Ergebnisse besser.</li>
<li><b>Uhrzeiten:</b> Alle Startzeiten stehen in <b>Türkei-Zeit</b>. Bei Rennen im Ausland steht die Ortszeit klein daneben, z. B. „12:35 (Ortszeit 10:35)“ für Dortmund; Sommer- und Winterzeit rechnet die Seite selbst. „in 25 min“ stimmt auch, wenn dein Handy in einer anderen Zeitzone ist.</li>
<li><b>Jahres-Archiv Türkei:</b> Die türkischen Ergebnisse des letzten Jahres (yenibeygir.com, einmalig nachgeladen) fließen in Form, Jockey-, Trainer- und Box-Statistik ein. Unter Jockeys steht bei den Top 10, welcher Zeitraum wirklich vorliegt („letzte 365 Tage“ nur, wenn das ganze Jahr da ist).</li>
<li>„Neu laden“ holt den neuesten Stand, ohne die Seite neu zu öffnen. Bleibt die Seite offen, lädt sie alle 15 Minuten selbst nach.</li></ul>

<h3>3. Renntage &amp; Prognose</h3>
<ol><li>Oben <b>Stadt</b> und <b>Renntag</b> wählen (z. B. İstanbul, Sa 05.12.2026). Es wird immer nur <b>eine Stadt an einem Tag</b> gezeigt (Land → Stadt → Tag), damit man Rennen 8 der einen Stadt nie mit Rennen 1 einer anderen verwechselt. Über der Liste stehen Flagge, Stadt und Datum und die Knöpfe 1, 2, 3 … für die einzelnen Rennen („≡ alle anzeigen“ zeigt alle Rennen dieser Stadt). Laufen am selben Tag noch andere Städte, wechselt man über die Knöpfe „Am selben Tag auch“.</li>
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

<h3>4. Modell einstellen</h3>
<p>Unter „Modell einstellen“ kannst du die sechs Gewichte der Gagnant-Matrix verschieben: Form, Startbox, Speed, Boden &amp; Distanz, Jockey &amp; Trainer, Gewicht &amp; HP. „Modell ↔ Markt“ legt fest, wie stark die AGF-Quote zählt (100 % = nur Matrix). „Streuung“ klein = mutigere Tipps. „Standardwerte“ setzt alles zurück. Die Einstellung gilt nur auf deinem Gerät.</p>

<h3>5. Kupon-Helfer (6'lı Ganyan)</h3>
<ol><li>Stadt, Renntag und erstes Rennen wählen, Anzahl Ayaks (meist 6).</li>
<li>„Abdeckung je Rennen“: Wie viel Siegchance pro Rennen abgedeckt sein soll (z. B. 70 %). „Max. Pferde“ begrenzt die Auswahl.</li>
<li>Die Seite zeigt die Pferde je Ayak, die Zahl der Kombinationen, den Einsatz (Kombinationen × Preis) und die geschätzte Trefferchance. Bei gelaufenen Rennen siehst du ✅ oder ❌.</li></ol>

<h3>6. Pferde, Jockeys, Trainer, Abstammung</h3>
<ul><li><b>Pferde:</b> Namen eintippen. Der Steckbrief zeigt alle Starts, Siege und Platzierungen je Boden und den nächsten Start.</li>
<li><b>Jockeys / Trainer / Abstammung:</b> Ranglisten mit Siegquote, Top-3-Quote und Rendite (was 1 TL Ganyan auf jeden Start gebracht hätte). Filter nach Stadt, Boden und Mindest-Starts.</li></ul>

<h3>7. Bahnen</h3>
<p>Je Bahn: Zahl der Renntage und Rennen, wie oft der Favorit gewinnt und die mittlere Siegquote. Darunter die <b>Startbox-Statistik</b>: Gewinnen innen oder außen mehr Pferde als erwartet?</p>

<h3>8. Otoganyan (virtuelle Wetten und Rückrechnung)</h3>
<p>Für jedes gelaufene Rennen rechnet die Seite die Prognose nur mit dem, was vorher bekannt war, und vergleicht mit dem Ergebnis: Wie oft gewann unser Tipp 1, wie oft der Markt-Favorit, wie oft war der Sieger in unseren Top 3? Mit wenigen Rennen schwanken die Zahlen stark.</p>

<p><b>Virtuelle Wetten (nur Spielgeld):</b> oben im Reiter. Türkei: 2 Altılı-Kupons (unter 1.000 / 5.000 TL) und je Koşu 1 İkili zu 100 TL; Deutschland: Zweier- und Dreierwette zu 10 €. „live“ = vor dem Rennen festgeschrieben (seit 19.12.2026, nie geändert), „rückwirkend“ = letztes Jahr nur mit Daten bis zum Vortag. Echte Quoten, Gewinn/Verlust, ROI und „Selbst verbessern“.</p>

<h3>9. Neue Rennen auf die Seite bringen (für Boylu)</h3>
<p>Die türkischen Rennen kommen jetzt <b>automatisch alle 3 Stunden</b> von yenibeygir.com – du musst nichts tun. Die TJK-Dateien sind nur noch zusätzlich (mehr Details wie AGF und Bestzeit). tjk.org selbst wird nie automatisch abgerufen. Wenn du TJK-Dateien einlesen willst:</p>
<ol><li><b>Morgens vor dem Renntag:</b> tjk.org → <i>Günlük Yarış Programı</i> → Stadt wählen → <b>CSV</b> herunterladen. Für jede Stadt des Tages.</li>
<li><b>Nach den Rennen:</b> <i>Günlük Yarış Sonuçları</i> → <b>PDF</b> herunterladen.</li>
<li>Am PC doppelt auf <code>hochladen.cmd</code> klicken. Es holt die Dateien aus dem Download-Ordner, liest sie ein, verschlüsselt die Seite und lädt sie hoch.</li>
<li>Nach 1–2 Minuten ist die neue Seite online. Die TJK-Dateien bleiben auf deinem PC.</li></ol>
<p><b>Deutschland (einmalig einrichten):</b> Bei GitHub im Repository → Settings → Secrets and variables → Actions → „New repository secret“, Name <code>SEITEN_CODE</code>, Wert = derselbe Zugangscode wie in <code>zugangscode.txt</code>. Danach holt GitHub die deutschen Rennen alle 3 Stunden selbst. Wenn du den Zugangscode änderst, auch dieses Secret ändern.</p>

<h3>10. Was die Seite (noch) nicht kann</h3>
<ul><li>Laufstil und Tempo (Pace), Sektionalzeiten und Rennberichte (Komiser Raporları) fehlen. Diese Punkte bewertest du weiter selbst in Gagnant.</li>
<li>Jockey-, Trainer- und Box-Statistiken werden mit jeder neuen Datei besser.</li></ul>
`,
tr: `
<h2>Kullanım kılavuzu – At Yarışı İstatistikleri</h2>
<p>Bu sayfa Türkiye'deki galop koşularını (TJK) toplar, her at için <b>Gagnant matrisimize</b> göre bir puan hesaplar ve atın 1., 2., 3. … olma şansını tahmin eder. Dil sağ üstten değiştirilir: <b>DE · TR · EN</b>.</p>
<p class="warn">Tüm sayılar geçmiş koşulara dayanan tahminlerdir. Garanti değildir ve bahis tavsiyesi değildir.</p>

<h3>1. Giriş</h3>
<ul><li>Sayfa bir giriş koduyla korunur. Kodu yaz, „Aç“a bas. „Bu cihazda hatırla“ seçiliyse kodu bir kez girmen yeterli.</li>
<li>Kodu Boylu'dan alırsın. Lütfen herkese açık paylaşma.</li></ul>

<h3>2. Güncel yarışlar (Türkiye ve Almanya)</h3>
<ul><li>Önce <b>kartlarla bir genel bakış</b> görürsün: her ülke, şehir ve gün için bir kart (koşu sayısı, ilk ve son start saati, „1. koşu 25 dk sonra“). Üstteki ülke ve şehir seçimi ile zaman aralığı (bugün, yarın, tüm gelecek günler, sonuçlar) kartları süzer.</li>
<li>Bir karta dokununca <b>sadece o yarış günü</b> açılır. Üstte her koşu için bir düğme vardır (numara ve saat, ✓ = koşuldu, turuncu çerçeve = sıradaki koşu); her zaman bir koşu gösterilir, „hepsini göster“ hepsini alt alta gösterir. „← Genel bakış“ geri götürür. Adresi (ör. …#aktuell/istanbul/2026-12-19/3) kaydedebilir veya paylaşabilirsin.</li>
<li>Her koşu için: start saati (bugün için „25 dk sonra“), kategori, mesafe, pist, tahmin (en olası sıralama) ve kazanma şansı ile 1–3. sıra olasılıklarını gösteren tablo. Koşudan sonra varış sırası görünür.</li>
<li><b>Türkiye:</b> Her 3 saatte bir otomatik olarak yenibeygir.com'dan gelir (bugünün ve sonraki 2 günün programı, son günlerin sonuçları). Yüklenen TJK dosyaları (madde 9) bunu AGF ve en iyi derece gibi bilgilerle tamamlar. „Detaylar ve tüm sıralar“ koşuyu „Yarış günleri ve tahmin“ sekmesinde tam Gagnant matrisiyle açar.</li>
<li><b>Almanya:</b> Her 3 saatte bir otomatik olarak deutscher-galopp.de'den gelir (önümüzdeki 10 günün koşucu listeleri ve sonuçlar). Değerlendirme Türkiye'dekinden daha basittir: GAG eksi kilo, toplanan sonuçlardan form, jokey ve antrenör galibiyet oranı, varsa oran. Toplanan her haftalık sonuçla daha iyi olur.</li>
<li><b>Saatler:</b> Tüm start saatleri <b>Türkiye saatiyle</b> yazılır. Yurt dışındaki koşularda yerel saat küçük olarak yanında durur, ör. Dortmund için „12:35 (yerel 10:35)“; yaz ve kış saatini sayfa kendisi hesaplar. „25 dk sonra“ telefonun başka bir saat diliminde olsa da doğrudur.</li>
<li><b>Türkiye yıllık arşivi:</b> Son bir yılın Türkiye sonuçları (yenibeygir.com, bir kez yüklendi) form, jokey, antrenör ve kulvar istatistiklerine girer. Jokeyler sekmesinde İlk 10 listesinin üstünde hangi dönemin gerçekten mevcut olduğu yazar („son 365 gün“ sadece tam bir yıl varsa).</li>
<li>„Yenile“ sayfayı yeniden açmadan en son durumu getirir. Sayfa açık kalırsa 15 dakikada bir kendisi yeniler.</li></ul>

<h3>3. Yarış günleri ve tahmin</h3>
<ol><li>Üstten <b>Şehir</b> ve <b>Yarış günü</b> seç (örn. İstanbul, Cmt 05.12.2026). Her zaman sadece <b>bir günde tek bir şehir</b> gösterilir (Ülke → Şehir → Gün); böylece bir şehrin 8. koşusu başka bir şehrin 1. koşusuyla asla karışmaz. Listenin üstünde bayrak, şehir ve tarih ile her koşu için 1, 2, 3 … düğmeleri var („≡ hepsini göster“ bu şehrin bütün koşularını gösterir). Aynı gün başka şehirlerde de yarış varsa „Aynı gün ayrıca“ düğmeleriyle geçilir.</li>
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

<h3>4. Modeli ayarla</h3>
<p>„Modeli ayarla“ bölümünde Gagnant matrisinin altı ağırlığını değiştirebilirsin: form, start kulvarı, hız, pist ve mesafe, jokey ve antrenör, kilo ve HP. „Model ↔ piyasa“ AGF'nin ne kadar sayılacağını belirler (%100 = sadece matris). „Yayılım“ küçükse tahminler daha cesur olur. „Varsayılan değerler“ her şeyi sıfırlar. Ayar sadece senin cihazında geçerlidir.</p>

<h3>5. Kupon yardımcısı (6'lı Ganyan)</h3>
<ol><li>Şehir, yarış günü ve ilk koşuyu seç, ayak sayısını gir (genelde 6).</li>
<li>„Koşu başına kapsama“: her koşuda kazanma şansının ne kadarının kapsanacağı (örn. %70). „En fazla at“ seçimi sınırlar.</li>
<li>Sayfa her ayaktaki atları, kombinasyon sayısını, tutarı (kombinasyon × fiyat) ve tahmini isabet şansını gösterir. Koşulmuş koşularda ✅ veya ❌ görürsün.</li></ol>

<h3>6. Atlar, jokeyler, antrenörler, orijin</h3>
<ul><li><b>Atlar:</b> Adı yaz. Künye tüm koşuları, pist bazında galibiyet ve dereceleri ve sonraki koşuyu gösterir.</li>
<li><b>Jokeyler / Antrenörler / Orijin:</b> Kazanma oranı, ilk 3 oranı ve getiri (her koşuya 1 TL ganyan) ile sıralamalar. Şehir, pist ve en az koşuya göre süzülebilir.</li></ul>

<h3>7. Hipodromlar</h3>
<p>Her hipodrom için yarış günü ve koşu sayısı, favorinin ne sıklıkla kazandığı ve ortalama kazanan ganyanı. Altında <b>start kulvarı istatistiği</b>: İç veya dış kulvardan beklenenden fazla at kazanıyor mu?</p>

<h3>8. Otoganyan (sanal kuponlar ve geçmiş hesap)</h3>
<p>Sayfa her koşulmuş koşu için tahmini sadece önceden bilinenlerle hesaplar ve sonuçla karşılaştırır: 1. tahminimiz ne sıklıkla kazandı, piyasa favorisi ne sıklıkla kazandı, kazanan ilk 3 tahminimizde miydi? Koşu sayısı azken sayılar çok oynar.</p>

<p><b>Sanal bahisler (sadece oyun parası):</b> sekmenin üstünde. Türkiye: 2 altılı kuponu (1.000 / 5.000 TL altı) ve her koşuya 100 TL'lik 1 İkili; Almanya: 10 €'luk Zweier- ve Dreierwette. „canlı“ = yarıştan önce sabitlendi (19.12.2026'dan beri, hiç değişmez), „geriye dönük“ = son bir yıl, sadece bir önceki güne kadarki verilerle. Gerçek oranlar, kâr/zarar, ROI ve „Kendini geliştir“.</p>

<h3>9. Yeni koşuları sayfaya eklemek (Boylu için)</h3>
<p>Türkiye koşuları artık <b>her 3 saatte bir otomatik</b> olarak yenibeygir.com'dan geliyor – bir şey yapman gerekmiyor. TJK dosyaları sadece ek bilgi içindir (AGF, en iyi derece gibi). tjk.org'a asla otomatik bağlanılmaz. TJK dosyalarını yüklemek istersen:</p>
<ol><li><b>Sabah, yarıştan önce:</b> tjk.org → <i>Günlük Yarış Programı</i> → şehir seç → <b>CSV</b> indir. O günkü her şehir için.</li>
<li><b>Koşulardan sonra:</b> <i>Günlük Yarış Sonuçları</i> → <b>PDF</b> indir.</li>
<li>Bilgisayarda <code>hochladen.cmd</code> dosyasına çift tıkla. Dosyaları İndirilenler klasöründen alır, okur, sayfayı şifreler ve yükler.</li>
<li>1–2 dakika sonra yeni sayfa yayında. TJK dosyaları senin bilgisayarında kalır.</li></ol>
<p><b>Almanya (bir kez kurulur):</b> GitHub'da depoda → Settings → Secrets and variables → Actions → „New repository secret“, ad <code>SEITEN_CODE</code>, değer = <code>zugangscode.txt</code> içindeki erişim koduyla aynı. Sonra GitHub Alman yarışlarını her 3 saatte bir kendisi çeker. Erişim kodunu değiştirirsen bu secret'ı da değiştir.</p>

<h3>10. Sayfanın (henüz) yapamadıkları</h3>
<ul><li>Koşu stili ve tempo, ara dereceler ve komiser raporları yok. Bunları Gagnant'ta kendin değerlendirmeye devam edersin.</li>
<li>Jokey, antrenör ve start istatistikleri her yeni dosyayla daha iyi olur.</li></ul>
`,
en: `
<h2>User guide – Horse Racing Statistics</h2>
<p>This page collects Turkish flat races (TJK), scores every horse with our <b>Gagnant matrix</b> and estimates its chance of finishing 1st, 2nd, 3rd … Switch the language at the top right: <b>DE · TR · EN</b>.</p>
<p class="warn">All numbers are estimates based on past races. They are no guarantee and not betting advice.</p>

<h3>1. Access</h3>
<ul><li>The page is protected by an access code. Enter the code and press “Open”. With “Remember on this device” you only enter it once.</li>
<li>You get the code from Boylu. Please do not share it publicly.</li></ul>

<h3>2. Current races (Turkey and Germany)</h3>
<ul><li>First you see an <b>overview with cards</b>: one card per country, city and day (number of races, first to last start time, “Race 1 in 25 min”). Country and city at the top and the period (today, tomorrow, all upcoming, results) filter the cards.</li>
<li>Tapping a card opens <b>only that race day</b>. At the top there is a button for each race (number and time, ✓ = finished, orange border = next race); one race is shown at a time, “show all” lists them all. “← Overview” goes back. You can save or share the address (e.g. …#aktuell/istanbul/2026-12-19/3).</li>
<li>For each race: start time (today with “in 25 min”), category, distance, surface, the forecast (most likely order) and a table with win chance and places 1–3. After the race the result appears.</li>
<li><b>Turkey:</b> comes automatically every 3 hours from yenibeygir.com (programme for today and the next 2 days, results of the last days). TJK files you load (point 9) add details such as AGF and best time. “Details &amp; all places” opens the race under “Race days &amp; forecast” with the full Gagnant matrix.</li>
<li><b>Germany:</b> comes automatically every 3 hours from deutscher-galopp.de (fields for the next 10 days and results). The rating is simpler than in Turkey: GAG minus weight, form from the collected results, jockey and trainer win rates, plus the odds when available. It gets better with every week of collected results.</li>
<li><b>Times:</b> All start times are shown in <b>Turkish time</b>. For races abroad the local time is shown small next to it, e.g. “12:35 (local 10:35)” for Dortmund; summer/winter time is handled by the page. “in 25 min” is correct even if your phone is in another time zone.</li>
<li><b>Turkey yearly archive:</b> Turkish results of the last year (yenibeygir.com, loaded once) feed into form, jockey, trainer and draw statistics. Under Jockeys the Top 10 show which period is really covered (“last 365 days” only if the whole year is there).</li>
<li>“Reload” fetches the latest data without reopening the page. If the page stays open it reloads itself every 15 minutes.</li></ul>

<h3>3. Race days &amp; forecast</h3>
<ol><li>Choose <b>City</b> and <b>Race day</b> at the top (e.g. İstanbul, Sat 05.12.2026). Only <b>one city on one day</b> is ever shown (country → city → day), so race 8 of one city can never be mixed up with race 1 of another. Above the list you see flag, city and date and the buttons 1, 2, 3 … for each race (“≡ show all” shows all races of this city). If other cities race the same day, switch with the “Same day also” buttons.</li>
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

<h3>4. Adjust the model</h3>
<p>Under “Adjust the model” you can move the six weights of the Gagnant matrix: form, draw, speed, surface &amp; distance, jockey &amp; trainer, weight &amp; rating. “Model ↔ market” sets how much the AGF counts (100 % = matrix only). A small “Spread” gives bolder picks. “Defaults” resets everything. The setting only applies on your device.</p>

<h3>5. Ticket helper (Pick 6 / 6'lı Ganyan)</h3>
<ol><li>Choose city, race day and first race, and the number of legs (usually 6).</li>
<li>“Coverage per race”: how much of the win chance each leg should cover (e.g. 70 %). “Max. horses” limits the selection.</li>
<li>The page shows the horses per leg, the number of combinations, the stake (combinations × price) and the estimated hit chance. For races already run you see ✅ or ❌.</li></ol>

<h3>6. Horses, jockeys, trainers, pedigree</h3>
<ul><li><b>Horses:</b> type a name. The profile shows all starts, wins and placings per surface and the next start.</li>
<li><b>Jockeys / Trainers / Pedigree:</b> rankings with win rate, top-3 rate and return (what a 1 TL win bet on every start would have paid). Filter by city, surface and minimum starts.</li></ul>

<h3>7. Racecourses</h3>
<p>Per course: race days and races, how often the favourite wins and the median winning odds. Below it the <b>draw statistics</b>: do more horses win from inside or outside stalls than expected?</p>

<h3>8. Otoganyan (virtual bets and back-calculation)</h3>
<p>For every race run, the page computes the forecast only from what was known beforehand and compares it with the result: how often did our pick 1 win, how often did the market favourite win, was the winner in our top 3? With few races the numbers vary a lot.</p>

<p><b>Virtual bets (play money only):</b> at the top of the tab. Turkey: 2 Altılı tickets (under 1,000 / 5,000 TL) and 1 İkili of 100 TL per race; Germany: exacta and trifecta of 10 €. “live” = fixed before the race (since 19.12.2026, never changed), “backtest” = last year using only data up to the day before. Real payouts, profit/loss, ROI and “self-improvement”.</p>

<h3>9. Adding new races (for Boylu)</h3>
<p>Turkish races now arrive <b>automatically every 3 hours</b> from yenibeygir.com – nothing to do. TJK files are only extra (more details such as AGF and best time). tjk.org itself is never fetched automatically. If you want to load TJK files:</p>
<ol><li><b>In the morning before racing:</b> tjk.org → <i>Günlük Yarış Programı</i> → choose city → download <b>CSV</b>. For every city racing that day.</li>
<li><b>After the races:</b> <i>Günlük Yarış Sonuçları</i> → download <b>PDF</b>.</li>
<li>On the PC double-click <code>hochladen.cmd</code>. It takes the files from the Downloads folder, reads them, encrypts the page and uploads it.</li>
<li>After 1–2 minutes the new page is online. The TJK files stay on your PC.</li></ol>
<p><b>Germany (set up once):</b> on GitHub in the repository → Settings → Secrets and variables → Actions → “New repository secret”, name <code>SEITEN_CODE</code>, value = the same access code as in <code>zugangscode.txt</code>. After that GitHub fetches the German races itself every 3 hours. If you change the access code, change this secret too.</p>

<h3>10. What the page cannot do (yet)</h3>
<ul><li>Running style and pace, sectional times and stewards' reports are missing. You keep judging these yourself in Gagnant.</li>
<li>Jockey, trainer and draw statistics improve with every new file.</li></ul>
`
};
