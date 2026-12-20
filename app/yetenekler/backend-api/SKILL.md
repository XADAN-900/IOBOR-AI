---
name: backend-api
description: Node.js/Express ve Firebase ile güvenli, düzenli API ve sunucu yazma
anahtar: backend, api, sunucu, express, node, nodejs, firebase, firestore, veritabanı, rest, endpoint, giriş sistemi, kimlik doğrulama, jwt, render, netlify
---
1. Yapı: server.js (ayar+başlatma), routes/, controllers/, middleware/, services/. Ortam değişkenleri .env'de; .env.example ver, gizli anahtarı koda yazma, .gitignore'a ekle.
2. Express: express.json({limit:"1mb"}), helmet, cors (yalnızca izinli origin), express-rate-limit. Tüm girdiyi doğrula (zod/joi veya elle); asla güvenme.
3. Hata yönetimi: async hataları tek merkezi middleware'de yakala; istemciye genel mesaj, ayrıntıyı sunucu günlüğüne yaz. Doğru HTTP kodları (400/401/403/404/409/500).
4. Kimlik: şifreyi bcrypt ile hashle; oturum için kısa ömürlü JWT + yenileme; yetkiyi (rol/sahiplik) her uçta kontrol et.
5. Firebase: istemciden doğrudan yazmayı Firestore/Storage güvenlik kurallarıyla kısıtla (request.auth.uid kontrolü); Admin SDK anahtarı yalnızca sunucuda. Toplu yazmada batch, sorguda indeks ve limit kullan.
6. Veritabanı: SQL'de parametreli sorgu (SQL enjeksiyonu yok); sayfalama (limit/offset veya imleç); sık sorguya indeks.
7. Dağıtım: PORT'u process.env.PORT'tan oku; /health ucu ekle; Render'da boşta uyuma için ilk istek gecikmesini UI'da yönet; log'a gizli veri yazma.
8. Çalıştır: npm install, node server.js ile aç, curl ile uçları dene, hata durumlarını da dene. README'ye kurulum ve uç listesi yaz.
