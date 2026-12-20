---
name: flutter-mobil
description: Flutter ile temiz, hızlı, çevrimdışı çalışabilen mobil uygulama
anahtar: flutter, dart, mobil uygulama, android, apk, ios, widget, çevrimdışı uygulama, offline, github actions, apk derle
---
1. Yapı: lib/main.dart, lib/ekranlar/, lib/bilesenler/, lib/servisler/, lib/modeller/. Her ekran ayrı dosya; durum yönetimi için Provider veya Riverpod (basitse setState).
2. Tema: ThemeData(useMaterial3:true, colorSchemeSeed), açık+koyu tema, tutarlı boşluk (8'in katları). const kurucuları kullan; build() içinde ağır iş yapma.
3. Gezinme: Navigator 2/go_router; geri tuşu davranışını düşün. Klavye açılınca taşma olmasın (SingleChildScrollView, resizeToAvoidBottomInset).
4. Çevrimdışı: veriyi shared_preferences (küçük) veya sqflite/drift/hive (büyük) ile sakla; ağ olmadan da açılsın. Modeller büyükse ilk açılışta indir, ilerleme çubuğu göster.
5. Ayarlar ekranı: dil seçimi (flutter_localizations + intl, TR varsayılan), tema, veri silme. Metinleri kodun içine gömme, tek yerde topla.
6. Asenkron: FutureBuilder/StreamBuilder; hata ve boş durum göster; await sonrası mounted kontrolü yap. Uzun işleri isolate'a taşı (compute).
7. İzinler: AndroidManifest/Info.plist'e yalnızca gerekenleri yaz; çalışma anında iste ve reddedilirse yol göster.
8. APK: GitHub Actions'ta subosito/flutter-action ile `flutter build apk --release`, çıktıyı artifact olarak yükle; imza anahtarını secrets'ta tut.
9. flutter analyze temiz olsun; yayından önce gerçek cihazda dene.
