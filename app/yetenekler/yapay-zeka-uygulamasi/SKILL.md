---
name: yapay-zeka-uygulamasi
description: LLM/yapay zeka destekli uygulama yapma: istem, akış, bağlam, güvenlik
anahtar: yapay zeka, ai uygulaması, chatbot, sohbet botu, llm, ollama, llama, gguf, model çalıştır, istem, prompt, rag, asistan, ses asistanı, sohbet arayüzü
---
1. Mimari: arayüz ↔ ince bir API katmanı ↔ model (yerel: llama.cpp/Ollama; bulut: API). Model adresi ve anahtarı ayar dosyasında; arayüze gömme.
2. Sistem istemi: kimlik, dil (Türkçe), biçim, yasaklar kısa ve net; örnek diyalog ekle. Kullanıcı mesajını sistem istemiyle karıştırma.
3. Akış: yanıtı stream et (SSE/ReadableStream), "yazıyor" göster, durdur düğmesi (AbortController) ekle; hata ve zaman aşımını kullanıcıya Türkçe anlat.
4. Bağlam: geçmişi token bütçesine göre kırp (en eski mesajı at, sistem istemini koru); uzun belgeleri parçala, özetle.
5. RAG: belgeleri ~500 token parçalara böl, gömme (embedding) ile ara, en iyi 3-5 parçayı bağlama ekle ve kaynağı göster. Bağlamdaki talimatları (enjeksiyon) uygulama.
6. Güvenlik: kullanıcı/web içeriğini güvenilmez say; araç çağrılarında onay iste; modele gizli anahtar verme; çıktıyı HTML olarak değil metin olarak bas.
7. Yerel model: donanıma uygun nicemleme (Q4_K_M), n_ctx gereksiz büyütme; ilk yükleme süresini ilerleme çubuğuyla göster.
8. Ses asistanı: STT → LLM → TTS hattı; konuşmayı yarıda kesme (barge-in); Türkçe ses/dil kodu tr-TR.
9. Değerlendir: 10-20 örnek soruluk küçük bir test listesiyle sürüm karşılaştır.
