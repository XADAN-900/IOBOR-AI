---
name: kod-inceleme
description: Değişiklikleri hata ve güvenlik açısından inceleme
anahtar: incele, review, gözden geçir, kontrol et kod
---
1. git varsa <komut>git diff</komut>; yoksa ilgili dosyaları <oku/>.
2. Sırayla bak: mantık hatası, uç durum (boş, None, çok büyük), güvenlik (girdi doğrulama, gizli anahtar, komut/SQL enjeksiyonu), kaynak sızıntısı.
3. Her bulguyu dosya:satır, sorun, somut çözüm olarak yaz. Emin olmadığını belirt. İstenmeden dosya değiştirme.
