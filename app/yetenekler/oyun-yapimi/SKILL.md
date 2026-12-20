---
name: oyun-yapimi
description: Tarayıcıda çalışan (HTML5 canvas / three.js) oyun yapma kuralları
anahtar: oyun yap, oyun yaz, oyun geliştir, oyunu, 2d oyun, 3d oyun, canvas, html oyun, tarayıcı oyunu, mini oyun, fps oyunu, yarış oyunu, arcade, oyun motoru
---
0. Hızlı ve sağlam başlangıç için önce <iskelet tur="html-oyun" yol="masaustu/oyun-adi" ad="Oyun Adı"/> kur (çalışan döngü, girdi, çarpışma, ses, rekor, dokunmatik hazır), sonra oyunu isteğe göre değiştir. Python isteniyorsa tur="pygame".
1. Tek dosya index.html (CSS+JS içinde). 3D için three.js'i CDN'den tek <script> ile yükle; 2D için düz canvas yeterli.
2. Oyun döngüsü: requestAnimationFrame + delta zaman (dt = min((now-onceki)/1000, 0.05)). Hareketi hep dt ile çarp; sabit karelere güvenme.
3. Durum makinesi: MENU → OYNANIYOR → DURAKLADI → BITTI. Boşluk/Enter ile başlat, P/Esc ile duraklat, R ile yeniden başlat. Sekme gizlenince otomatik duraklat.
4. Girdi: klavye durumunu bir tuş haritasında tut (keydown/keyup), döngüde oku. Mobil için ekranda dokunmatik joystick/butonlar ekle (touchstart/touchmove).
5. Çarpışma: 2D'de AABB/daire, 3D'de küre/kutu mesafesi. Pahalı kontrolleri ızgara (grid) ile azalt.
6. Zorluk eğrisi: ilk 30 saniye kolay ve öğretici; sonra düşman sayısı/hızı kademeli artsın. Rastgeleliği tohumla (seed) yönetilebilir tut.
7. Hissiyat (juice): vuruşta ekran sarsıntısı, parçacık, kısa renk parlaması, skor sıçraması; WebAudio ile basit bip/patlama sesi (osilatör + gain zarfı), ilk tıklamada AudioContext.resume().
8. En yüksek skoru localStorage'a kaydet (try/catch ile). HUD: skor, can, seviye, kısa kontrol ipucu.
9. Performans: nesne havuzu (pool) kullan, her karede yeni nesne üretme; ölü nesneleri diziden sil; 3D'de pixelRatio'yu en çok 2 yap.
10. Bitince tarayıcıda aç, konsol hatası var mı kontrol et; kontroller menüde yazsın. Yarım/çalışmayan oyun teslim etme.
