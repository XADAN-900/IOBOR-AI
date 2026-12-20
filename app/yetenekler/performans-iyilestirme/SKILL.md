---
name: performans-iyilestirme
description: Yavaş/kasan uygulama ve sayfalarda ölçerek hızlandırma
anahtar: yavaş, kasıyor, donuyor, hızlandır, optimizasyon, performans, bellek, geç açılıyor, takılıyor, lag, fps düşük
---
1. Önce ölç, sonra düzelt: tarayıcıda Performance/Lighthouse, Python'da cProfile/time, Node'da --prof. Tahminle değil sayıyla ilerle.
2. En büyük darboğazı bul (ağ mı, CPU mu, bellek mi, çizim mi). Yalnız onu düzelt, tekrar ölç.
3. Web: görselleri küçült (webp), lazy-load; JS/CSS'i küçült ve böl; render engelleyen betiği defer et; yazı tipini önden yükle; gereksiz kütüphaneyi at.
4. DOM/çizim: döngüde tek tek DOM yazma (DocumentFragment/toplu); layout thrashing'den kaçın (oku sonra yaz); uzun listede sanallaştırma; scroll/resize için throttle/debounce.
5. Oyun/animasyon: requestAnimationFrame, nesne havuzu, çöp üretme (döngüde new/dizi kopyalama yok), canvas'ı kademeli çiz, görünmeyeni çizme.
6. Algoritma: iç içe döngüyü Map/Set ile O(n)'e indir; tekrarlı hesabı önbelleğe al; ağır işi Web Worker/thread'e taşı.
7. Sunucu: veritabanı indeksi, N+1 sorgusunu birleştir, sayfalama, sıkıştırma (gzip/br), önbellek başlıkları.
8. Yapay zeka modeli: daha küçük/nicemlenmiş model, bağlam (n_ctx) kısalt, GPU katmanı artır, gereksiz geçmişi kırp.
9. Sonuçta "önce X ms → şimdi Y ms" olarak raporla.
