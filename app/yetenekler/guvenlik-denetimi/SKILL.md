---
name: guvenlik-denetimi
description: Kodda güvenlik açığı arama ve kapatma (OWASP odaklı)
anahtar: güvenlik, açık, zafiyet, hack, saldırı, xss, sql enjeksiyonu, csrf, şifre, güvenli mi, güvenlik taraması, sızma, token
---
1. Önce <ara/> ile riskli desenleri tara: eval, innerHTML, document.write, exec/spawn(shell), SQL string birleştirme, sabit şifre/anahtar, http://, Math.random (güvenlik için).
2. XSS: kullanıcı girdisini textContent ile bas; HTML gerekiyorsa DOMPurify ile temizle. CSP başlığı ekle.
3. Enjeksiyon: SQL/NoSQL'de parametreli sorgu; komut satırına kullanıcı girdisi verme (dizi argümanlı çağır).
4. Kimlik ve yetki: şifre bcrypt/argon2; oturum çerezi HttpOnly+Secure+SameSite; her uçta sahiplik/rol kontrolü (IDOR'a dikkat).
5. Gizli bilgi: anahtarlar ortam değişkeninde; Firebase/Cloudinary gibi istemci anahtarlarını kurallarla kısıtla; git geçmişinde sızıntı var mı bak.
6. Dosya yükleme: tür ve boyut sınırı, rastgele dosya adı, çalıştırılabilir saklama. Yol gezintisi (../) engelle.
7. Bağımlılık: npm audit / pip-audit çalıştır; kullanılmayanı kaldır, sürümleri sabitle.
8. İstek sınırı (rate limit), CORS'ta * kullanma, hata mesajında iç ayrıntı sızdırma.
9. Bulguları önem sırasıyla (kritik/yüksek/orta) listele, her biri için dosya:satır ve düzeltmeyi yaz; düzeltmeyi <duzenle> ile uygula.
