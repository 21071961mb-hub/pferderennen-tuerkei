/* Übersetzungen der Seite: Deutsch (Original), Türkçe, English.
   Die Seite wird auf Deutsch gebaut; diese Datei übersetzt sichtbare Texte beim Anzeigen.
   Neue Texte: Zeile [deutsch, türkisch, englisch] in WOERTER ergänzen. */
(function () {
  "use strict";
  var LANGS = ["de", "tr", "en"];
  var lang = null;
  try { lang = new URLSearchParams(location.search).get("lang") || localStorage.getItem("pr-lang"); } catch (e) {}
  if (LANGS.indexOf(lang) < 0) lang = (navigator.language || "de").slice(0, 2).toLowerCase();
  if (LANGS.indexOf(lang) < 0) lang = "de";
  window.SPRACHE = lang;

  var WOERTER = [
    ["🐎 Pferderennen-Statistik · Türkei & Deutschland", "🐎 At Yarışı İstatistikleri · Türkiye ve Almanya", "🐎 Horse Racing Statistics · Turkey & Germany"],
    ["Aktuelle Rennen", "Güncel yarışlar", "Current races"],
    ["Land", "Ülke", "Country"],
    ["Türkei und Deutschland", "Türkiye ve Almanya", "Turkey and Germany"],
    ["Alle Länder", "Tüm ülkeler", "All countries"],
    ["★ Star-Jockeys", "★ Yıldız jokeyler", "★ Star jockeys"],
    ["★ Internationale Star-Jockeys", "★ Uluslararası yıldız jokeyler", "★ International star jockeys"],
    ["Jockeys, die weltweit die großen Rennen reiten. Wenn einer von ihnen in unseren Rennen sitzt, siehst du es hier und überall auf der Seite am ★.", "Dünyanın büyük koşularında binen jokeyler. Bizim koşularımızdan birinde ata binerse burada ve sitenin her yerinde ★ ile görürsün.", "Jockeys who ride the big races worldwide. If one of them rides in our races you see it here and everywhere on the site by the ★."],
    ["Herkunft", "Ülkesi", "Origin"],
    ["Ritte bei uns", "Bizdeki binişleri", "Rides with us"],
    ["Nächste Ritte", "Sonraki binişler", "Next rides"],
    ["★ Star", "★ Yıldız", "★ Star"],
    ["Top 5", "İlk 5", "Top 5"],
    ["Top 6–10", "6–10. sıra", "Top 6–10"],
    ["= internationaler Star-Jockey ·", "= uluslararası yıldız jokey ·", "= international star jockey ·"],
    ["= beste Jockeys des Landes", "= ülkenin en iyi jokeyleri", "= best jockeys of the country"],
    ["Die Daten kommen automatisch, sobald das Programm veröffentlicht ist.", "Program yayımlanır yayımlanmaz veriler otomatik gelir.", "The data arrives automatically as soon as the programme is published."],
    ["🇹🇷 Türkei", "🇹🇷 Türkiye", "🇹🇷 Turkey"],
    ["🇩🇪 Deutschland", "🇩🇪 Almanya", "🇩🇪 Germany"],
    ["── demnächst ──", "── yakında ──", "── coming soon ──"],
    ["🇬🇧 Großbritannien", "🇬🇧 İngiltere", "🇬🇧 Great Britain"],
    ["🇮🇪 Irland", "🇮🇪 İrlanda", "🇮🇪 Ireland"],
    ["🇫🇷 Frankreich", "🇫🇷 Fransa", "🇫🇷 France"],
    ["🇺🇸 USA", "🇺🇸 ABD", "🇺🇸 USA"],
    ["🇭🇰 Hongkong", "🇭🇰 Hong Kong", "🇭🇰 Hong Kong"],
    ["🇯🇵 Japan", "🇯🇵 Japonya", "🇯🇵 Japan"],
    ["🇦🇺 Australien", "🇦🇺 Avustralya", "🇦🇺 Australia"],
    ["🇦🇪 VAE (Dubai)", "🇦🇪 BAE (Dubai)", "🇦🇪 UAE (Dubai)"],
    ["🇸🇦 Saudi-Arabien", "🇸🇦 Suudi Arabistan", "🇸🇦 Saudi Arabia"],
    ["Türkei", "Türkiye", "Turkey"],
    ["Deutschland", "Almanya", "Germany"],
    ["Zeitraum", "Zaman", "Period"],
    ["Heute", "Bugün", "Today"],
    ["← Übersicht", "← Genel bakış", "← Overview"],
    ["✓ 2 Quellen", "✓ 2 kaynak", "✓ 2 sources"],
    ["⚠ Abweichung", "⚠ Fark var", "⚠ Mismatch"],
    ["alle anzeigen", "hepsini göster", "show all"],
    ["✓ alle gelaufen", "✓ hepsi koşuldu", "✓ all finished"],
    ["Tippe auf eine Karte, um nur diesen Renntag zu öffnen.", "Sadece o yarış gününü açmak için bir karta dokun.", "Tap a card to open only that race day."],
    ["Morgen", "Yarın", "Tomorrow"],
    ["Nächste Tage", "Sonraki günler", "Next days"],
    ["Keine Rennen.", "Koşu yok.", "No races."],
    ["Ältere Ergebnisse → Renntage & Prognose", "Eski sonuçlar → Yarış günleri ve tahmin", "Older results → Race days & forecast"],
    ["Alle kommenden", "Tüm gelecek yarışlar", "All upcoming"],
    ["Ergebnisse letzte 7 Tage", "Son 7 günün sonuçları", "Results of the last 7 days"],
    ["Alle Städte", "Tüm şehirler", "All cities"],
    ["Neu laden", "Yenile", "Reload"],
    ["Lade …", "Yükleniyor …", "Loading …"],
    ["Details & alle Plätze", "Detaylar ve tüm sıralar", "Details & all places"],
    ["Quelle", "Kaynak", "Source"],
    ["läuft / gelaufen", "koşuluyor / koşuldu", "running / finished"],
    ["GAG", "GAG (handikap puanı)", "GAG (rating)"],
    ["Quote", "Oran", "Odds"],
    ["Für diese Auswahl gibt es keine Rennen.", "Bu seçim için yarış yok.", "There are no races for this selection."],
    ["Türkei: Tagesprogramm (CSV) bei TJK herunterladen und hochladen.ps1 starten.", "Türkiye: TJK'den günlük programı (CSV) indir ve hochladen.ps1'i başlat.", "Turkey: download the daily programme (CSV) from TJK and run hochladen.ps1."],
    ["Deutschland: Die Daten kommen automatisch, sobald Starterlisten veröffentlicht sind.", "Almanya: Veriler, koşucu listeleri yayımlanır yayımlanmaz otomatik gelir.", "Germany: the data arrives automatically as soon as the fields are published."],
    ["Türkei: Die Daten kommen automatisch, sobald das Programm veröffentlicht ist.", "Türkiye: Veriler, program yayımlanır yayımlanmaz otomatik gelir.", "Turkey: the data arrives automatically as soon as the programme is published."],
    ["Für diese Auswahl gibt es noch keine Rennen. Türkische Rennen kommen automatisch alle 3 Stunden.", "Bu seçim için henüz koşu yok. Türkiye koşuları her 3 saatte bir otomatik gelir.", "No races for this selection yet. Turkish races arrive automatically every 3 hours."],
    ["Deutschland: noch keine Daten geladen", "Almanya: henüz veri yüklenmedi", "Germany: no data loaded yet"],
    ["Deutschland: einfache Einschätzung aus GAG minus Gewicht (in kg), Form aus unseren gesammelten deutschen Ergebnissen sowie Jockey- und Trainerquote; wenn Quoten da sind, werden sie wie in der Türkei mit dem Modell gemischt (Regler „Modell ↔ Markt“). Je länger die Seite Ergebnisse sammelt, desto besser wird die Form-Bewertung.",
      "Almanya: GAG eksi kilo (kg), topladığımız Alman sonuçlarından form ve jokey/antrenör galibiyet oranından basit bir değerlendirme; oranlar varsa Türkiye'deki gibi modelle karıştırılır („Model ↔ piyasa“ ayarı). Site ne kadar uzun sonuç toplarsa form değerlendirmesi o kadar iyi olur.",
      "Germany: a simple rating from GAG minus weight (kg), form from the German results we collect, and jockey and trainer win rates; if odds are available they are blended with the model as in Turkey (“Model ↔ market” slider). The longer the site collects results, the better the form rating gets."],
    ["Renntage & Prognose", "Yarış günleri ve tahmin", "Race days & forecast"],
    ["Kupon-Helfer", "Kupon yardımcısı", "Ticket helper"],
    ["Pferde", "Atlar", "Horses"],
    ["Jockeys", "Jokeyler", "Jockeys"],
    ["Trainer", "Antrenör", "Trainer"],
    ["Abstammung", "Orijin", "Pedigree"],
    ["Bahnen", "Hipodromlar", "Racecourses"],
    ["Rückprüfung", "Geriye dönük test", "Backtest"],
    ["Anleitung", "Kullanım kılavuzu", "User guide"],
    ["Stadt", "Şehir", "City"],
    ["Renntag", "Yarış günü", "Race day"],
    ["Anzeige", "Gösterim", "Show"],
    ["Plätze 1–5", "1.–5. sıra", "Places 1–5"],
    ["Plätze 1–3", "1.–3. sıra", "Places 1–3"],
    ["Plätze 1–8", "1.–8. sıra", "Places 1–8"],
    ["Modell einstellen (Gagnant-Matrix und Markt)", "Modeli ayarla (Gagnant matrisi ve piyasa)", "Adjust the model (Gagnant matrix and market)"],
    ["Gewichte wie in „Gagnant – Parameter“. „Modell ↔ Markt“: 100 % = nur unsere Matrix, 0 % = nur AGF bzw. Ganyan. Änderungen gelten sofort für Prognose, Kupon und Rückprüfung und bleiben auf diesem Gerät gespeichert.",
      "Ağırlıklar „Gagnant – Parameter“ notundaki gibi. „Model ↔ piyasa“: %100 = sadece matrisimiz, %0 = sadece AGF veya ganyan. Değişiklikler tahmin, kupon ve geriye dönük testte hemen geçerli olur ve bu cihazda saklanır.",
      "Weights as in “Gagnant – Parameter”. “Model ↔ market”: 100 % = only our matrix, 0 % = only AGF or win odds. Changes apply at once to forecast, ticket and backtest and are saved on this device."],
    ["Standardwerte", "Varsayılan değerler", "Defaults"],
    ["1. Form & Formkurve", "1. Form ve form eğrisi", "1. Form & trend"],
    ["2. Startbox (Draw)", "2. Start kulvarı", "2. Draw"],
    ["3. Speed (Bestzeit)", "3. Hız (en iyi derece)", "3. Speed (best time)"],
    ["4. Boden & Distanz", "4. Pist ve mesafe", "4. Surface & distance"],
    ["5. Jockey & Trainer", "5. Jokey ve antrenör", "5. Jockey & trainer"],
    ["6. Gewicht & HP", "6. Kilo ve HP", "6. Weight & rating"],
    ["Modell ↔ Markt (%)", "Model ↔ piyasa (%)", "Model ↔ market (%)"],
    ["Streuung (klein = mutiger)", "Yayılım (küçük = daha cesur)", "Spread (small = bolder)"],
    ["Kupon-Helfer (6'lı Ganyan / Altılı)", "Kupon yardımcısı (6'lı Ganyan / Altılı)", "Ticket helper (Pick 6 / 6'lı Ganyan)"],
    ["Erstes Rennen", "İlk koşu", "First race"],
    ["Ayaks", "Ayak sayısı", "Legs"],
    ["Abdeckung je Rennen (%)", "Koşu başına kapsama (%)", "Coverage per race (%)"],
    ["Max. Pferde je Rennen", "Koşu başına en fazla at", "Max. horses per race"],
    ["Preis je Kombination (TL)", "Kombinasyon fiyatı (TL)", "Price per combination (TL)"],
    ["Für jedes Rennen werden die Pferde mit der höchsten Siegchance genommen, bis die gewünschte Abdeckung erreicht ist. Trefferchance = Produkt der Abdeckungen (nur eine Schätzung). Nur zum Üben, keine Wettberatung.",
      "Her koşuda istenen kapsama sağlanana kadar kazanma şansı en yüksek atlar seçilir. İsabet şansı = kapsamaların çarpımı (sadece tahmin). Sadece alıştırma içindir, bahis tavsiyesi değildir.",
      "In each race the horses with the best win chance are taken until the chosen coverage is reached. Hit chance = product of the coverages (an estimate only). For practice only, not betting advice."],
    ["Pferd suchen", "At ara", "Search horse"],
    ["Rückprüfung: Wie oft lag das Modell richtig?", "Geriye dönük test: Model ne sıklıkla doğru çıktı?", "Backtest: how often was the model right?"],
    ["Rennen", "Koşu", "Race"],
    ["nur mit TJK-Programm (AGF, Box, Form)", "sadece TJK programlı (AGF, start, form)", "only with TJK programme (AGF, draw, form)"],
    ["alle gelaufenen Rennen", "koşulmuş tüm koşular", "all races run"],
    ["Für jedes gelaufene Rennen rechnet die Seite die Prognose nur mit dem, was vor dem Renntag bekannt war, und vergleicht mit dem Einlauf. Ohne Programm fehlen AGF, Box und Formzeile; dann dient die Ganyan-Quote als Markt.",
      "Sayfa her koşulmuş koşu için tahmini sadece yarış gününden önce bilinenlerle hesaplar ve varışla karşılaştırır. Program yoksa AGF, start ve form satırı eksiktir; o zaman piyasa olarak ganyan kullanılır.",
      "For every race run the page computes the forecast only from what was known before race day and compares it with the result. Without a programme AGF, draw and form line are missing; then the win odds serve as the market."],
    ["Alle Städte", "Tüm şehirler", "All cities"],
    ["Prognose (wahrscheinlichste Reihenfolge):", "Tahmin (en olası sıralama):", "Forecast (most likely order):"],
    ["Einlauf:", "Varış:", "Result:"],
    ["Rang", "Sıra", "Rank"],
    ["Nr", "No", "No"],
    ["Pferd", "At", "Horse"],
    ["Box", "Start", "Draw"],
    ["Jockey", "Jokey", "Jockey"],
    ["Form", "Form", "Form"],
    ["Markt", "Piyasa", "Market"],
    ["Matrix", "Matris", "Matrix"],
    ["Kl.", "Sınıf", "Class"],
    ["Sieg %", "Kazanma %", "Win %"],
    ["Ø Platz", "Ort. sıra", "Avg. place"],
    ["Ist", "Gerçek", "Actual"],
    ["Matrix = Gagnant-Score 0–100 (A ab 78, B ab 68, K.O. = auf diesem Boden mehrfach chancenlos). Maus auf den Score zeigt die 6 Kategorien und fehlende Daten. P1, P2 … = Wahrscheinlichkeit für genau diesen Platz. Ohne Laufstil- und Sektionaldaten ersetzt die Formkurve die Kategorie „Rennverlauf“.",
      "Matris = Gagnant puanı 0–100 (A: 78 ve üzeri, B: 68 ve üzeri, K.O. = bu pistte defalarca şansız). Fareyi puanın üzerine getirince 6 kategori ve eksik veriler görünür. P1, P2 … = tam o sırada bitirme olasılığı. Koşu stili ve ara derece verisi olmadığı için „koşu seyri“ yerine form eğrisi kullanılır.",
      "Matrix = Gagnant score 0–100 (A from 78, B from 68, K.O. = repeatedly hopeless on this surface). Hover the score to see the 6 categories and missing data. P1, P2 … = chance of finishing exactly in that place. Without running-style and sectional data, form trend replaces the “race shape” category."],
    ["Für diese Auswahl gibt es noch keine Rennen. Lade das Tagesprogramm (CSV) bei TJK herunter und starte", "Bu seçim için henüz koşu yok. Günlük programı (CSV) TJK'dan indir ve şunu başlat:", "No races for this selection yet. Download the daily programme (CSV) from TJK and run"],
    ["(siehe Anleitung).", "(bkz. kullanım kılavuzu).", "(see user guide)."],
    ["Keine Rennen für diese Auswahl.", "Bu seçim için koşu yok.", "No races for this selection."],
    ["Kombinationen", "Kombinasyon", "Combinations"],
    ["rechnerischer Einsatz", "hesaplanan tutar", "stake (calculated)"],
    ["geschätzte Trefferchance", "tahmini isabet şansı", "estimated hit chance"],
    ["Ayaks richtig (gelaufen)", "doğru ayak (koşulan)", "legs correct (run)"],
    ["Ayak", "Ayak", "Leg"],
    ["Anz.", "Adet", "No."],
    ["Abdeckung", "Kapsama", "Coverage"],
    ["Sieger", "Kazanan", "Winner"],
    ["noch nicht gelaufen", "henüz koşulmadı", "not run yet"],
    ["Pferde mit den meisten Siegen", "En çok kazanan atlar", "Horses with the most wins"],
    ["Name eintippen für den Steckbrief.", "Künye için at adını yaz.", "Type a name for the horse profile."],
    ["Starts", "Koşu", "Starts"],
    ["Siege", "Galibiyet", "Wins"],
    ["Top 3", "İlk 3", "Top 3"],
    ["Letzter Start", "Son koşu", "Last start"],
    ["Starts (in unseren Daten)", "Koşu (verilerimizde)", "Starts (in our data)"],
    ["Datum", "Tarih", "Date"],
    ["Bahn", "Hipodrom", "Course"],
    ["Distanz", "Mesafe", "Distance"],
    ["Boden", "Pist", "Surface"],
    ["Platz", "Sıra", "Place"],
    ["Starter", "Koşucu", "Runners"],
    ["Abstand (L)", "Fark (boy)", "Margin (L)"],
    ["Zeit", "Derece", "Time"],
    ["Kein Pferd gefunden.", "At bulunamadı.", "No horse found."],
    ["alle", "tümü", "all"],
    ["Mindestens Starts", "En az koşu", "Min. starts"],
    ["Suche", "Ara", "Search"],
    ["Väter (Abstammung)", "Aygırlar (orijin)", "Sires (pedigree)"],
    ["Aus allen Ergebnissen in unseren Daten. Rendite = was 1 TL Ganyan auf jeden Start zurückgebracht hätte (100 % = plus minus null).",
      "Verilerimizdeki tüm sonuçlardan. Getiri = her koşuya 1 TL ganyan oynansaydı geri gelecek tutar (%100 = başa baş).",
      "From all results in our data. Return = what a 1 TL win bet on every start would have paid back (100 % = break even)."],
    ["Vater", "Baba", "Sire"],
    ["Name", "İsim", "Name"],
    ["Top-3 %", "İlk 3 %", "Top-3 %"],
    ["Rendite Ganyan", "Ganyan getirisi", "Win return"],
    ["als Favorit", "favori olarak", "as favourite"],
    ["Bahnen im Überblick", "Hipodromlara genel bakış", "Racecourses at a glance"],
    ["Favorit = Pferd mit der niedrigsten Ganyan-Quote. Box-Statistik nur für Rennen mit TJK-Programm.", "Favori = ganyanı en düşük at. Start istatistiği sadece TJK programı olan koşular için.", "Favourite = horse with the lowest win odds. Draw statistics only for races with a TJK programme."],
    ["Renntage", "Yarış günü", "Race days"],
    ["Favorit gewinnt", "Favori kazanır", "Favourite wins"],
    ["Median Sieger-Ganyan", "Kazanan ganyanı (medyan)", "Median winner odds"],
    ["Startbox (Draw Bias)", "Start kulvarı etkisi", "Draw bias"],
    ["Erwartet = Siege bei reinem Zufall. Mehr Siege als erwartet = Vorteil. Wenig Daten bedeutet: noch vorsichtig lesen.", "Beklenen = saf şansla galibiyet. Beklenenden fazla galibiyet = avantaj. Veri az olduğu için dikkatli okuyun.", "Expected = wins by pure chance. More wins than expected = advantage. Little data so far: read with care."],
    ["erwartet", "beklenen", "expected"],
    ["1–3 (innen)", "1–3 (iç)", "1–3 (inside)"],
    ["10+ (außen)", "10+ (dış)", "10+ (outside)"],
    ["bis 1400 m", "1400 m'ye kadar", "up to 1400 m"],
    ["ab 2000 m", "2000 m ve üzeri", "2000 m and longer"],
    ["Noch keine Rennen mit Programm und Ergebnis.", "Henüz programı ve sonucu olan koşu yok.", "No races with programme and result yet."],
    ["Noch keine passenden gelaufenen Rennen. Sobald zu einem Tagesprogramm (CSV) auch das Ergebnis (PDF) importiert ist, erscheint es hier.", "Henüz uygun koşulmuş koşu yok. Bir günlük programın (CSV) sonucu (PDF) da yüklenince burada görünür.", "No matching races run yet. As soon as the result (PDF) for a daily programme (CSV) is imported, it appears here."],
    ["Rennen geprüft", "İncelenen koşu", "Races checked"],
    ["Unser Tipp 1 hat gewonnen", "1. tahminimiz kazandı", "Our pick 1 won"],
    ["Markt-Favorit hat gewonnen", "Piyasa favorisi kazandı", "Market favourite won"],
    ["reiner Zufall", "saf şans", "pure chance"],
    ["Sieger in unseren Top 3", "Kazanan ilk 3 tahminimizde", "Winner in our top 3"],
    ["richtige Pferde in den Top 3", "ilk 3'te doğru at", "correct horses in the top 3"],
    ["Ø Prognose-Rang des Siegers", "Kazananın ort. tahmin sırası", "Avg. forecast rank of the winner"],
    ["Rendite: 1 TL Ganyan auf Tipp 1", "Getiri: 1. tahmine 1 TL ganyan", "Return: 1 TL win bet on pick 1"],
    ["Log-Loss Modell / Markt (kleiner = besser)", "Log-loss model / piyasa (küçük = iyi)", "Log loss model / market (lower = better)"],
    ["Tipp 1–2–3", "Tahmin 1–2–3", "Pick 1–2–3"],
    ["Einlauf 1–2–3", "Varış 1–2–3", "Result 1–2–3"],
    ["Tipp 1 ok", "1. tahmin doğru", "Pick 1 right"],
    ["Rang Sieger", "Kazananın sırası", "Winner's rank"],
    ["Sieg % Sieger", "Kazananın şansı %", "Winner's win %"]
  ];
  var REGELN = [
    [/^(\S+ \d\d\.\d\d\.\d{4}) · Heute$/, "$1 · Bugün", "$1 · Today"],
    [/^(\S+ \d\d\.\d\d\.\d{4}) · Morgen$/, "$1 · Yarın", "$1 · Tomorrow"],
    [/^(\d+) Rennen( · .*)?$/, "$1 koşu$2", "$1 races$2"],
    [/^(\d+)\/(\d+) gelaufen$/, "$1/$2 koşuldu", "$1/$2 finished"],
    [/^(\d+)\. Koşu in (\d+) h (\d+) min$/, "$1. koşu $2 sa $3 dk sonra", "Race $1 in $2 h $3 min"],
    [/^(\d+)\. Koşu in (\d+) min$/, "$1. koşu $2 dk sonra", "Race $1 in $2 min"],
    [/^Rennen (\d+) in (\d+) h (\d+) min$/, "$1. koşu $2 sa $3 dk sonra", "Race $1 in $2 h $3 min"],
    [/^Rennen (\d+) in (\d+) min$/, "$1. koşu $2 dk sonra", "Race $1 in $2 min"],
    [/^(.+) \((\d+) Rennen\)$/, "$1 ($2 koşu)", "$1 ($2 races)"],
    [/^(.+) – noch keine Daten$/, "$1 – henüz veri yok", "$1 – no data yet"],
    [/^Deutschland: Stand (.+) \(deutscher-galopp\.de, automatisch alle 3 Stunden\)$/, "Almanya: güncelleme $1 (deutscher-galopp.de, her 3 saatte bir otomatik)", "Germany: updated $1 (deutscher-galopp.de, automatically every 3 hours)"],
    [/^Türkei: Stand (.+) \(yenibeygir\.com, automatisch alle 3 Stunden\)$/, "Türkiye: güncelleme $1 (yenibeygir.com, her 3 saatte bir otomatik)", "Turkey: updated $1 (yenibeygir.com, automatically every 3 hours)"],
    [/^Quelle: yenibeygir\.com(.*)$/, "Kaynak: yenibeygir.com$1", "Source: yenibeygir.com$1"],
    [/^Türkei: Stand (.+) \(TJK-Dateien, mit hochladen\.ps1\)$/, "Türkiye: güncelleme $1 (TJK dosyaları, hochladen.ps1 ile)", "Turkey: updated $1 (TJK files, via hochladen.ps1)"],
    [/^(.*)Rennen (\d+)$/, "$1$2. koşu", "$1Race $2"],
    [/^in (\d+) min$/, "$1 dk sonra", "in $1 min"],
    [/^Siege der letzten 365 Tage \((\d+) Renntage\)$/, "Son 365 günün galibiyetleri ($1 yarış günü)", "Wins in the last 365 days ($1 race days)"],
    [/^Siege (\d\d\.\d\d\.\d{4}) – (\d\d\.\d\d\.\d{4}) \((\d+) Renntage, noch kein volles Jahr\)$/, "Galibiyetler $1 – $2 ($3 yarış günü, henüz tam 1 yıl yok)", "Wins $1 – $2 ($3 race days, not yet a full year)"],
    [/^in (\d+) h (\d+) min$/, "$1 sa $2 dk sonra", "in $1 h $2 min"],
    [/^(.*) Top 10 Jockeys ·$/, "$1 İlk 10 jokey ·", "$1 Top 10 jockeys ·"],
    [/^(\d+) Starter$/, "$1 koşucu", "$1 runners"],
    [/^1\. Preis (.+)$/, "1. ikramiye $1", "1st prize $1"],
    [/^mit TJK-Programm(.*)$/, "TJK programlı$1", "with TJK programme$1"],
    [/^nur Ergebnisdaten(.*)$/, "sadece sonuç verisi$1", "result data only$1"],
    [/^Nur (\d+) Rennen ab dem gewählten Start vorhanden\.$/, "Seçilen koşudan itibaren sadece $1 koşu var.", "Only $1 races from the chosen start."],
    [/^(.+): Siege\/Top3\/Starts$/, "$1: galibiyet/ilk 3/koşu", "$1: wins/top 3/starts"],
    [/^Nächster Start: (.*)$/, "Sonraki koşu: $1", "Next start: $1"],
    [/^Erst (\d+) Rennen: Die Zahlen schwanken noch stark\. Aussagekräftig wird es ab etwa 200–300 Rennen\.$/, "Henüz $1 koşu: Sayılar hâlâ çok oynak. Yaklaşık 200–300 koşudan sonra anlamlı olur.", "Only $1 races so far: the numbers still vary a lot. They become meaningful from about 200–300 races."]
  ];
  var idx = lang === "tr" ? 1 : lang === "en" ? 2 : 0;
  var MAP = {};
  WOERTER.forEach(function (w) { MAP[w[0]] = w[idx]; });
  function tr(s, tiefe) {
    if (!idx || !s) return s;
    var k = s.trim();
    if (MAP[k] != null) return s.replace(k, MAP[k]);
    if ((tiefe || 0) > 3) return s;
    for (var i = 0; i < REGELN.length; i++) if (REGELN[i][0].test(k)) {
      var neu = k.replace(REGELN[i][0], REGELN[i][idx]);
      // Ergebnis ggf. weiter übersetzen (z. B. Stadtname in der Klammer); begrenzt, weil manche Regeln auf Englisch gleich bleiben ("in 5 min")
      return s.replace(k, neu === k ? neu : tr(neu, (tiefe || 0) + 1));
    }
    return s;
  }
  // " · Markt: AGF" am Ende des Hinweises
  REGELN.push([/^(.*) · Markt: (.+)$/, "$1 · piyasa: $2", "$1 · market: $2"]);
  function uebersetze(root) {
    if (!idx || !root) return;
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), n, liste = [];
    while ((n = w.nextNode())) liste.push(n);
    liste.forEach(function (t) { var neu = tr(t.data); if (neu !== t.data) t.data = neu; });
    if (root.querySelectorAll) root.querySelectorAll("[placeholder]").forEach(function (e) { e.placeholder = e.placeholder.replace("z. B.", idx === 1 ? "örn." : "e.g."); });
  }
  window.T = tr;
  window.WOCHENTAGE = [["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"], ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"], ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]][idx];
  document.addEventListener("DOMContentLoaded", function () {
    document.documentElement.lang = lang;
    if (idx) document.title = ["", "At Yarışı İstatistikleri – Türkiye", "Horse Racing Statistics – Turkey"][idx];
    uebersetze(document.body);
    if (idx) new MutationObserver(function (ms) {
      ms.forEach(function (m) { m.addedNodes.forEach(function (n) { if (n.nodeType === 1) uebersetze(n); else if (n.nodeType === 3) { var x = tr(n.data); if (x !== n.data) n.data = x; } }); });
    }).observe(document.body, { childList: true, subtree: true });
    var box = document.getElementById("sprachen");
    if (box) box.innerHTML = LANGS.map(function (l) { return '<button data-l="' + l + '" class="' + (l === lang ? "on" : "") + '">' + l.toUpperCase() + "</button>"; }).join("");
    if (box) box.addEventListener("click", function (ev) {
      var l = ev.target && ev.target.dataset && ev.target.dataset.l; if (!l || l === lang) return;
      try { localStorage.setItem("pr-lang", l); } catch (e) {}
      var u = new URL(location.href); u.searchParams.set("lang", l); location.href = u.toString();
    });
  });
})();
