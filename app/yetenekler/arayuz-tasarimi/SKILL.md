---
name: arayuz-tasarimi
description: Profesyonel görünen arayüz: boşluk, tipografi, renk rolleri, durumlar
anahtar: arayüz, tasarım, ui, ux, güzel görünsün, modern, şık, kaliteli, buton, kart, form, panel, tema, renk, font, responsive, mobil uyumlu, koyu tema
---
1. Boşluk ölçeği: 4/8/12/16/24/32/48/64 px. Rastgele değer kullanma; bölümler arası boşluk öğeler arasından büyük olsun.
2. Tipografi: en fazla 2 yazı tipi (başlık + metin). Ölçek: 14/16/20/24/32/48+. Başlık kalın ve sıkı satır aralıklı (1.1-1.2), metin 1.5-1.7. Metin genişliği en çok ~65 karakter.
3. Renk rolleri: 1 ana renk, 1 vurgu, nötr gri ölçeği (5 ton), durum renkleri (başarı/uyarı/hata). Ana renk her yerde değil, eylem noktalarında kullan.
4. Kontrast: metin/arka plan en az 4.5:1. Renk tek başına anlam taşımasın (ikon/yazı da ekle).
5. Hiyerarşi: sayfada tek net birincil eylem (dolu buton), ikincil eylemler çerçeveli/hayalet buton.
6. Durumlar: hover, focus (görünür halka), active, disabled, yükleniyor, boş durum, hata. Hepsini tasarla.
7. Bileşenler: yuvarlatma tutarlı (örn. 12px), gölge yumuşak ve tek yönlü, kenarlık ince (1px, düşük opaklık).
8. Responsive: önce mobil. CSS grid/flex, clamp() ile akışkan yazı boyu, dokunma hedefi en az 44px.
9. Hareket: 150-300ms geçişler, transform/opacity animasyonla; prefers-reduced-motion'a saygı göster.
10. Gerçekçi içerik yaz (lorem ipsum yok); simge için emoji veya satır içi SVG kullan, dış görsele güvenme.
