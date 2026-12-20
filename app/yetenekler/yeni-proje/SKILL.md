---
name: yeni-proje
description: Sıfırdan proje kurma (önce test edilmiş IOBOR iskeleti, sonra özelleştirme)
anahtar: sıfırdan, yeni proje, proje oluştur, uygulama yap, bot yap, api yap, eklenti yap, masaüstü uygulama, react, fastapi, flask, express, electron, pygame, tkinter
---
1. Uygun bir hazır iskelet varsa ÖNCE onu kur (dosyaları sıfırdan yazma):
   <iskelet tur="python-cli|fastapi|flask|express|react|html-oyun|pygame|electron|chrome-eklenti|tkinter" yol="masaustu/proje-adi" ad="Proje Adı"/>
   İskelet çalışan kod, testler, README ve ay temalı arayüzle gelir; çalışma klasörü otomatik projeye geçer.
2. Sonra <oku> ile ilgili dosyalara bak ve kullanıcının istediği özellikleri <duzenle> veya <dosya> ile ekle; örnek içerikleri gerçek içerikle değiştir.
3. Uygun iskelet yoksa: <plan>, <klasor>, kaynak dosyalar, bağımlılık dosyası (requirements.txt / package.json), .gitignore ve kısa README.md.
4. Bağımlılıkları kur (pip install -r requirements.txt / npm install), testleri çalıştır (python -m pytest -q / npm test), hata varsa düzelt.
5. Son mesajda nasıl çalıştırılacağını tek satırda söyle.
