---
name: belge-hazirlama
description: Rapor, sunum, dilekçe, CV, teklif, bütçe gibi profesyonel belgeler (Word, PDF, PowerPoint, Excel, HTML)
anahtar: rapor, sunum, dilekçe, cv, özgeçmiş, docx, pptx, powerpoint, word belgesi, excel, pdf, teklif, bütçe, grafik, slayt
---
1. <belge tur="docx|pdf|pptx|xlsx|html|md|txt|csv" yol="ad.uzanti"> kullan. Rapor/dilekçe: docx veya pdf; sunum: pptx (slaytları --- ile ayır); tablo/bütçe: xlsx.
2. KAPAK: resmî rapor ve sunumlarda en başa kapak bilgisi koy (IOBOR ay temalı kapak sayfası kendiliğinden çizilir):
   ---
   baslik: Belge başlığı
   altbaslik: kısa alt başlık
   yazar: [Ad Soyad]
   kurum: [Kurum]
   tarih: GG.AA.YYYY
   icindekiler: evet      (uzun raporlarda)
   ---
3. GRAFİK: sayısal veri varsa tablo yerine/yanında grafik ver. Excel ve PowerPoint'te düzenlenebilir gerçek grafik olur:
   ```grafik
   tur: bar | cizgi | pasta | alan | yatay
   baslik: Grafik başlığı
   | Kategori | Seri 1 | Seri 2 |
   | Ocak | 120 | 150 |
   ```
4. Resim: ![açıklama](resim.png) (dosya belge klasöründe olmalı). PowerPoint'te "Not: ..." satırı konuşmacı notu olur.
5. Rapor yapısı: yönetici özeti, bölümler (## başlıklar), tablolar/grafikler, sonuç ve öneriler. Sunum: slayt başına tek fikir, en fazla 5 kısa madde.
6. Dilekçe: makam, konu, metin, "Gereğini arz ederim.", tarih, ad, imza. Bilmediğin kişisel bilgiyi uydurma, [Ad Soyad] gibi boşluk bırak.
7. Belgeyi kullanıcının dilinde, o dilin resmî ve kusursuz yazımıyla yaz. Sayıları ve hesapları <hesapla> ile doğrula.
