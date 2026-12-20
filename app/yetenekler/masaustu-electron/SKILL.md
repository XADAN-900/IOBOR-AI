---
name: masaustu-electron
description: Electron ile masaüstü uygulaması/tarayıcı: güvenli yapı ve paketleme
anahtar: electron, masaüstü uygulaması, tarayıcı yap, exe, desktop app, electron-builder, pencere, ipc, preload
---
1. Yapı: main.js (ana süreç), preload.js (köprü), renderer/ (arayüz). package.json'da "main" ve "scripts.start": "electron .".
2. Güvenlik: BrowserWindow'da contextIsolation:true, nodeIntegration:false, sandbox:true. Arayüzden Node'a erişimi yalnızca preload'da contextBridge.exposeInMainWorld ile dar bir API olarak aç; ipcMain.handle ile işle ve girdiyi doğrula.
3. Harici içerik: new-window/will-navigate olaylarını denetle, yabancı adresi shell.openExternal ile aç; CSP meta etiketi ekle; uzaktan kod yükleme.
4. Pencere: ready-to-show olunca göster (beyaz parlama olmasın), boyut/konumu sakla, tek örnek kilidi (requestSingleInstanceLock), macOS dışında tüm pencereler kapanınca çık.
5. Tarayıcı tipi uygulamada: <webview> yerine BrowserView/WebContentsView; sekme listesi, adres çubuğu, geri/ileri, indirme yöneticisi (session.on("will-download")), reklam/izleyici engeli için webRequest.onBeforeRequest.
6. Ayar/veri: app.getPath("userData") altında JSON; büyük işleri worker'a ver, ana süreci bloklama.
7. Paketleme: electron-builder (win: nsis, portable); simge .ico 256px; appId ve ürün adı ayarla; imzasız uygulamada SmartScreen uyarısı olabileceğini belirt.
8. npm start ile aç, konsol hatalarını kontrol et.
