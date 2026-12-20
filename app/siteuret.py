"""<site> aracı (siteuret.py): modelden sadece kısa bir içerik özeti alır, profesyonel tasarımlı tek dosyalık web sitesini kod üretir.
Küçük modeller 300+ satır HTML/CSS yazarken hem yavaşlar hem çirkin sonuç verir; tasarım burada sabit ve kalitelidir.

Özet biçimi (anahtar: değer; liste öğeleri '- ' ile, alanlar '|' ile ayrılır):
  marka: Huzur Döner          slogan: Közün lezzeti, sofranın huzuru
  tema: sicak|koyu|doga|okyanus|gece   renk: #c2410c (isteğe bağlı)   ikon: 🥙
  aciklama: hero alt metni    hakkinda: hakkımızda paragrafı
  menu_baslik: Menümüz
  menu:       - Ad | Fiyat | Açıklama | emoji | kategori
  ozellik:    - Başlık | Açıklama | emoji
  istatistik: - 25+ | Yıllık Tecrübe
  yorum:      - İsim | Yorum metni
  adres / telefon / saat / eposta / whatsapp
"""
import re
import json
import urllib.parse
import html as _h

PALETLER = {
    "ay":      dict(p="#2f7af0", p2="#0f1e3a", a="#9cc9ff", lb="#f4f8ff", ls="#ffffff", lt="#0f1e3a", lm="#5b6b86", db="#070b14", ds="#0f1a2e", dt="#eaf2ff", dm="#9fb2d4", mod="dark", hd="#03060d"),
    "buz":     dict(p="#0ea5e9", p2="#0c4a6e", a="#bae6fd", lb="#f5fbff", ls="#ffffff", lt="#0b2233", lm="#55728a", db="#06131d", ds="#0d1f2d", dt="#e7f6ff", dm="#9cbcd2", mod="light", hd="#031019"),
    "minimal": dict(p="#111827", p2="#000000", a="#3b82f6", lb="#fafafa", ls="#ffffff", lt="#111111", lm="#6b7280", db="#0a0a0a", ds="#161616", dt="#f5f5f5", dm="#a3a3a3", mod="light", hd="#000000"),
    "kurumsal":dict(p="#1d4ed8", p2="#1e293b", a="#60a5fa", lb="#f8fafc", ls="#ffffff", lt="#0f172a", lm="#64748b", db="#0b1120", ds="#131c31", dt="#e2e8f0", dm="#94a3b8", mod="light", hd="#060a14"),
    "sicak":   dict(p="#c2410c", p2="#7c2d12", a="#f59e0b", lb="#fffaf4", ls="#ffffff", lt="#2a1a12", lm="#7a6657", db="#1a110c", ds="#26180f", dt="#fbefe3", dm="#b9a28f", mod="light", hd="#120a06"),
    "koyu":    dict(p="#c9a24b", p2="#8a6a1f", a="#f0d58a", lb="#faf8f3", ls="#ffffff", lt="#1b1a17", lm="#6f6a5d", db="#0e0e0f", ds="#18181a", dt="#f3efe6", dm="#a8a294", mod="dark", hd="#0b0b0c"),
    "doga":    dict(p="#15803d", p2="#14532d", a="#a3e635", lb="#f6fbf4", ls="#ffffff", lt="#12261a", lm="#587063", db="#0c1710", ds="#14241a", dt="#e9f6ec", dm="#9bb7a5", mod="light", hd="#06110a"),
    "okyanus": dict(p="#0369a1", p2="#0c4a6e", a="#22d3ee", lb="#f3f9fd", ls="#ffffff", lt="#0f2230", lm="#58708a", db="#08141d", ds="#10222f", dt="#e6f3fb", dm="#9db6c8", mod="light", hd="#04101a"),
    "gece":    dict(p="#7c3aed", p2="#4c1d95", a="#f472b6", lb="#faf7ff", ls="#ffffff", lt="#1d1530", lm="#6b6286", db="#0f0b1a", ds="#1a1428", dt="#efe9fb", dm="#b0a5cf", mod="dark", hd="#0b0716"),
}
ANAHTAR = {"dil", "sablon", "duyuru", "paket", "paket_baslik", "sss", "ekip", "harita", "cta", "instagram", "facebook", "x",
           "twitter", "youtube", "linkedin", "tiktok", "github", "web", "marka", "slogan", "tema", "renk", "ikon", "aciklama", "hakkinda", "menu_baslik", "menu", "ozellik",
           "istatistik", "yorum", "adres", "telefon", "saat", "eposta", "whatsapp"}
LISTELER = {"menu", "ozellik", "istatistik", "yorum", "paket", "sss", "ekip"}
SOSYAL = [("instagram", "Instagram"), ("facebook", "Facebook"), ("x", "X"), ("twitter", "X"), ("youtube", "YouTube"),
          ("linkedin", "LinkedIn"), ("tiktok", "TikTok"), ("github", "GitHub"), ("web", "Web")]

# Arayüz etiketleri (site, kullanıcının dilinde üretilir). Eksik dil -> İngilizce.
ETIKET = {
    "tr": dict(slogan="Kalite ve güvenin adresi", aciklama="{m} ile farkı ilk dakikadan hissedin.", menu="Menümüz",
               hakkimizda="Hakkımızda", neden_biz="Neden Biz", yorumlar="Yorumlar", iletisim="İletişim", hikaye="{m} Hikâyesi",
               ulas="Bize Ulaşın", tumu="Tümü", secki="Seçkin Lezzetler", one="Öne Çıkanlar", neden="Neden {m}?",
               fark="Farkımız", diyor="Müşterilerimiz Ne Diyor?", adres="Adres", telefon="Telefon", saat="Çalışma Saatleri",
               eposta="E-posta", wa="WhatsApp ile Yaz", yakinda="İletişim bilgileri yakında.", adiniz="Adınız",
               ad_ph="Adınız Soyadınız", mesajiniz="Mesajınız", mesaj_ph="Size nasıl yardımcı olabiliriz?", gonder="Mesajı Gönder",
               hemen="Hemen İletişime Geç", haklar="Tüm hakları saklıdır.", ana_menu="Ana menü", tema="Temayı değiştir",
               menu_ac="Menüyü aç", yukari="Yukarı çık", js_eksik="Lütfen adınızı ve mesajınızı yazın.", js_selam="Merhaba, ben ",
               js_konu="Web sitesi mesajı", js_tesekkur="Teşekkürler {ad}, mesajınız hazırlandı."),
    "en": dict(slogan="Quality you can trust", aciklama="Feel the {m} difference from the very first minute.", menu="Our Menu",
               hakkimizda="About Us", neden_biz="Why Us", yorumlar="Reviews", iletisim="Contact", hikaye="The {m} Story",
               ulas="Get in Touch", tumu="All", secki="Signature Flavours", one="Highlights", neden="Why {m}?",
               fark="What Sets Us Apart", diyor="What Our Customers Say", adres="Address", telefon="Phone", saat="Opening Hours",
               eposta="Email", wa="Message on WhatsApp", yakinda="Contact details coming soon.", adiniz="Your name",
               ad_ph="Full name", mesajiniz="Your message", mesaj_ph="How can we help you?", gonder="Send Message",
               hemen="Contact Us Now", haklar="All rights reserved.", ana_menu="Main menu", tema="Toggle theme",
               menu_ac="Open menu", yukari="Back to top", js_eksik="Please enter your name and message.", js_selam="Hello, I'm ",
               js_konu="Website message", js_tesekkur="Thank you {ad}, your message is ready."),
    "de": dict(slogan="Qualität, der Sie vertrauen können", aciklama="Erleben Sie den {m}-Unterschied ab der ersten Minute.",
               menu="Unsere Speisekarte", hakkimizda="Über uns", neden_biz="Warum wir", yorumlar="Bewertungen", iletisim="Kontakt",
               hikaye="Die Geschichte von {m}", ulas="Kontaktieren Sie uns", tumu="Alle", secki="Ausgewählte Spezialitäten",
               one="Highlights", neden="Warum {m}?", fark="Was uns auszeichnet", diyor="Was unsere Kunden sagen", adres="Adresse",
               telefon="Telefon", saat="Öffnungszeiten", eposta="E-Mail", wa="Per WhatsApp schreiben",
               yakinda="Kontaktdaten folgen in Kürze.", adiniz="Ihr Name", ad_ph="Vor- und Nachname", mesajiniz="Ihre Nachricht",
               mesaj_ph="Wie können wir Ihnen helfen?", gonder="Nachricht senden", hemen="Jetzt Kontakt aufnehmen",
               haklar="Alle Rechte vorbehalten.", ana_menu="Hauptmenü", tema="Design wechseln", menu_ac="Menü öffnen",
               yukari="Nach oben", js_eksik="Bitte geben Sie Ihren Namen und Ihre Nachricht ein.", js_selam="Hallo, ich bin ",
               js_konu="Nachricht über die Website", js_tesekkur="Danke, {ad}! Ihre Nachricht ist bereit."),
    "fr": dict(slogan="La qualité en toute confiance", aciklama="Ressentez la différence {m} dès la première minute.",
               menu="Notre carte", hakkimizda="À propos", neden_biz="Pourquoi nous", yorumlar="Avis", iletisim="Contact",
               hikaye="L'histoire de {m}", ulas="Contactez-nous", tumu="Tout", secki="Nos spécialités", one="À la une",
               neden="Pourquoi {m} ?", fark="Ce qui nous distingue", diyor="Ce que disent nos clients", adres="Adresse",
               telefon="Téléphone", saat="Horaires d'ouverture", eposta="E-mail", wa="Écrire sur WhatsApp",
               yakinda="Coordonnées bientôt disponibles.", adiniz="Votre nom", ad_ph="Prénom et nom", mesajiniz="Votre message",
               mesaj_ph="Comment pouvons-nous vous aider ?", gonder="Envoyer le message", hemen="Contactez-nous maintenant",
               haklar="Tous droits réservés.", ana_menu="Menu principal", tema="Changer de thème", menu_ac="Ouvrir le menu",
               yukari="Retour en haut", js_eksik="Veuillez saisir votre nom et votre message.", js_selam="Bonjour, je suis ",
               js_konu="Message du site web", js_tesekkur="Merci {ad}, votre message est prêt."),
    "es": dict(slogan="Calidad en la que puedes confiar", aciklama="Siente la diferencia de {m} desde el primer minuto.",
               menu="Nuestra carta", hakkimizda="Sobre nosotros", neden_biz="Por qué nosotros", yorumlar="Opiniones",
               iletisim="Contacto", hikaye="La historia de {m}", ulas="Contáctanos", tumu="Todo", secki="Especialidades de la casa",
               one="Destacados", neden="¿Por qué {m}?", fark="Lo que nos distingue", diyor="Lo que dicen nuestros clientes",
               adres="Dirección", telefon="Teléfono", saat="Horario", eposta="Correo", wa="Escríbenos por WhatsApp",
               yakinda="Datos de contacto próximamente.", adiniz="Tu nombre", ad_ph="Nombre y apellidos", mesajiniz="Tu mensaje",
               mesaj_ph="¿En qué podemos ayudarte?", gonder="Enviar mensaje", hemen="Contáctanos ahora",
               haklar="Todos los derechos reservados.", ana_menu="Menú principal", tema="Cambiar tema", menu_ac="Abrir menú",
               yukari="Volver arriba", js_eksik="Por favor, escribe tu nombre y tu mensaje.", js_selam="Hola, soy ",
               js_konu="Mensaje desde la web", js_tesekkur="¡Gracias {ad}! Tu mensaje está listo."),
    "it": dict(slogan="Qualità di cui fidarsi", aciklama="Scopri la differenza {m} fin dal primo minuto.", menu="Il nostro menù",
               hakkimizda="Chi siamo", neden_biz="Perché noi", yorumlar="Recensioni", iletisim="Contatti", hikaye="La storia di {m}",
               ulas="Contattaci", tumu="Tutto", secki="Le nostre specialità", one="In evidenza", neden="Perché {m}?",
               fark="Cosa ci distingue", diyor="Cosa dicono i nostri clienti", adres="Indirizzo", telefon="Telefono",
               saat="Orari di apertura", eposta="E-mail", wa="Scrivici su WhatsApp", yakinda="Contatti in arrivo.",
               adiniz="Il tuo nome", ad_ph="Nome e cognome", mesajiniz="Il tuo messaggio", mesaj_ph="Come possiamo aiutarti?",
               gonder="Invia messaggio", hemen="Contattaci ora", haklar="Tutti i diritti riservati.", ana_menu="Menu principale",
               tema="Cambia tema", menu_ac="Apri menu", yukari="Torna su", js_eksik="Inserisci il tuo nome e il messaggio.",
               js_selam="Ciao, sono ", js_konu="Messaggio dal sito", js_tesekkur="Grazie {ad}, il tuo messaggio è pronto."),
    "pt": dict(slogan="Qualidade em que você pode confiar", aciklama="Sinta a diferença {m} desde o primeiro minuto.",
               menu="Nosso cardápio", hakkimizda="Sobre nós", neden_biz="Por que nós", yorumlar="Avaliações", iletisim="Contato",
               hikaye="A história de {m}", ulas="Fale conosco", tumu="Tudo", secki="Especialidades da casa", one="Destaques",
               neden="Por que {m}?", fark="Nosso diferencial", diyor="O que dizem nossos clientes", adres="Endereço",
               telefon="Telefone", saat="Horário de funcionamento", eposta="E-mail", wa="Fale pelo WhatsApp",
               yakinda="Informações de contato em breve.", adiniz="Seu nome", ad_ph="Nome completo", mesajiniz="Sua mensagem",
               mesaj_ph="Como podemos ajudar?", gonder="Enviar mensagem", hemen="Fale conosco agora",
               haklar="Todos os direitos reservados.", ana_menu="Menu principal", tema="Mudar tema", menu_ac="Abrir menu",
               yukari="Voltar ao topo", js_eksik="Por favor, informe seu nome e sua mensagem.", js_selam="Olá, eu sou ",
               js_konu="Mensagem do site", js_tesekkur="Obrigado, {ad}! Sua mensagem está pronta."),
    "nl": dict(slogan="Kwaliteit waarop u kunt vertrouwen", aciklama="Ervaar het verschil van {m} vanaf de eerste minuut.",
               menu="Ons menu", hakkimizda="Over ons", neden_biz="Waarom wij", yorumlar="Reviews", iletisim="Contact",
               hikaye="Het verhaal van {m}", ulas="Neem contact op", tumu="Alles", secki="Onze specialiteiten", one="Uitgelicht",
               neden="Waarom {m}?", fark="Wat ons onderscheidt", diyor="Wat onze klanten zeggen", adres="Adres", telefon="Telefoon",
               saat="Openingstijden", eposta="E-mail", wa="Stuur een WhatsApp", yakinda="Contactgegevens volgen binnenkort.",
               adiniz="Uw naam", ad_ph="Voor- en achternaam", mesajiniz="Uw bericht", mesaj_ph="Hoe kunnen we u helpen?",
               gonder="Bericht versturen", hemen="Neem nu contact op", haklar="Alle rechten voorbehouden.", ana_menu="Hoofdmenu",
               tema="Thema wisselen", menu_ac="Menu openen", yukari="Naar boven", js_eksik="Vul uw naam en bericht in.",
               js_selam="Hallo, ik ben ", js_konu="Bericht via de website", js_tesekkur="Bedankt {ad}, uw bericht staat klaar."),
    "ru": dict(slogan="Качество, которому доверяют", aciklama="Почувствуйте разницу с {m} с первой минуты.", menu="Наше меню",
               hakkimizda="О нас", neden_biz="Почему мы", yorumlar="Отзывы", iletisim="Контакты", hikaye="История {m}",
               ulas="Свяжитесь с нами", tumu="Все", secki="Фирменные блюда", one="Популярное", neden="Почему {m}?",
               fark="Наши преимущества", diyor="Что говорят наши клиенты", adres="Адрес", telefon="Телефон", saat="Часы работы",
               eposta="Эл. почта", wa="Написать в WhatsApp", yakinda="Контактные данные скоро появятся.", adiniz="Ваше имя",
               ad_ph="Имя и фамилия", mesajiniz="Ваше сообщение", mesaj_ph="Чем мы можем помочь?", gonder="Отправить сообщение",
               hemen="Связаться сейчас", haklar="Все права защищены.", ana_menu="Главное меню", tema="Сменить тему",
               menu_ac="Открыть меню", yukari="Наверх", js_eksik="Пожалуйста, укажите имя и сообщение.", js_selam="Здравствуйте, меня зовут ",
               js_konu="Сообщение с сайта", js_tesekkur="Спасибо, {ad}! Ваше сообщение готово."),
    "ar": dict(slogan="جودة تستحق ثقتك", aciklama="اكتشف الفرق مع {m} منذ اللحظة الأولى.", menu="قائمتنا", hakkimizda="من نحن",
               neden_biz="لماذا نحن", yorumlar="آراء العملاء", iletisim="تواصل معنا", hikaye="قصة {m}", ulas="تواصل معنا",
               tumu="الكل", secki="أطباقنا المميزة", one="الأبرز", neden="لماذا {m}؟", fark="ما يميزنا", diyor="ماذا يقول عملاؤنا؟",
               adres="العنوان", telefon="الهاتف", saat="ساعات العمل", eposta="البريد الإلكتروني", wa="راسلنا عبر واتساب",
               yakinda="معلومات التواصل قريبًا.", adiniz="اسمك", ad_ph="الاسم الكامل", mesajiniz="رسالتك", mesaj_ph="كيف يمكننا مساعدتك؟",
               gonder="إرسال الرسالة", hemen="تواصل معنا الآن", haklar="جميع الحقوق محفوظة.", ana_menu="القائمة الرئيسية",
               tema="تغيير المظهر", menu_ac="فتح القائمة", yukari="العودة للأعلى", js_eksik="يرجى كتابة اسمك ورسالتك.",
               js_selam="مرحبًا، أنا ", js_konu="رسالة من الموقع", js_tesekkur="شكرًا {ad}، رسالتك جاهزة."),
    "az": dict(slogan="Keyfiyyət və etibarın ünvanı", aciklama="{m} ilə fərqi ilk dəqiqədən hiss edin.", menu="Menyumuz",
               hakkimizda="Haqqımızda", neden_biz="Niyə biz", yorumlar="Rəylər", iletisim="Əlaqə", hikaye="{m} hekayəsi",
               ulas="Bizimlə əlaqə", tumu="Hamısı", secki="Seçmə dadlar", one="Önə çıxanlar", neden="Niyə {m}?",
               fark="Fərqimiz", diyor="Müştərilərimiz nə deyir?", adres="Ünvan", telefon="Telefon", saat="İş saatları",
               eposta="E-poçt", wa="WhatsApp ilə yaz", yakinda="Əlaqə məlumatları tezliklə.", adiniz="Adınız",
               ad_ph="Ad və soyad", mesajiniz="Mesajınız", mesaj_ph="Sizə necə kömək edə bilərik?", gonder="Mesajı göndər",
               hemen="İndi əlaqə saxla", haklar="Bütün hüquqlar qorunur.", ana_menu="Əsas menyu", tema="Temanı dəyiş",
               menu_ac="Menyunu aç", yukari="Yuxarı qalx", js_eksik="Zəhmət olmasa adınızı və mesajınızı yazın.",
               js_selam="Salam, mən ", js_konu="Veb sayt mesajı", js_tesekkur="Təşəkkürlər {ad}, mesajınız hazırdır."),
    "ja": dict(slogan="信頼できる品質", aciklama="{m}の違いを、最初の一分から。", menu="メニュー", hakkimizda="私たちについて",
               neden_biz="選ばれる理由", yorumlar="お客様の声", iletisim="お問い合わせ", hikaye="{m}の物語", ulas="お問い合わせ",
               tumu="すべて", secki="こだわりの逸品", one="おすすめ", neden="{m}が選ばれる理由", fark="私たちの強み",
               diyor="お客様の声", adres="住所", telefon="電話", saat="営業時間", eposta="メール", wa="WhatsAppで連絡",
               yakinda="連絡先は近日公開予定です。", adiniz="お名前", ad_ph="山田 太郎", mesajiniz="メッセージ",
               mesaj_ph="ご用件をお書きください", gonder="送信する", hemen="今すぐお問い合わせ", haklar="All rights reserved.",
               ana_menu="メインメニュー", tema="テーマ切替", menu_ac="メニューを開く", yukari="ページの先頭へ",
               js_eksik="お名前とメッセージを入力してください。", js_selam="こんにちは、", js_konu="ウェブサイトからのお問い合わせ",
               js_tesekkur="{ad}様、ありがとうございます。メッセージの準備ができました。"),
    "zh": dict(slogan="值得信赖的品质", aciklama="从第一分钟起，感受{m}的不同。", menu="我们的菜单", hakkimizda="关于我们",
               neden_biz="为什么选择我们", yorumlar="顾客评价", iletisim="联系我们", hikaye="{m}的故事", ulas="联系我们", tumu="全部",
               secki="招牌美味", one="精选推荐", neden="为什么选择{m}？", fark="我们的优势", diyor="顾客怎么说", adres="地址",
               telefon="电话", saat="营业时间", eposta="电子邮件", wa="通过 WhatsApp 联系", yakinda="联系方式即将公布。",
               adiniz="您的姓名", ad_ph="姓名", mesajiniz="您的留言", mesaj_ph="我们能为您做些什么？", gonder="发送留言",
               hemen="立即联系", haklar="版权所有。", ana_menu="主菜单", tema="切换主题", menu_ac="打开菜单", yukari="返回顶部",
               js_eksik="请填写您的姓名和留言。", js_selam="您好，我是", js_konu="网站留言", js_tesekkur="谢谢{ad}，您的留言已准备好。"),
    "ko": dict(slogan="믿을 수 있는 품질", aciklama="{m}의 차이를 첫 순간부터 느껴 보세요.", menu="메뉴", hakkimizda="소개",
               neden_biz="선택하는 이유", yorumlar="고객 후기", iletisim="문의", hikaye="{m} 이야기", ulas="문의하기", tumu="전체",
               secki="대표 메뉴", one="추천", neden="왜 {m}인가요?", fark="우리의 강점", diyor="고객 후기", adres="주소", telefon="전화",
               saat="영업시간", eposta="이메일", wa="WhatsApp으로 문의", yakinda="연락처는 곧 공개됩니다.", adiniz="이름",
               ad_ph="홍길동", mesajiniz="메시지", mesaj_ph="무엇을 도와드릴까요?", gonder="메시지 보내기", hemen="지금 문의하기",
               haklar="All rights reserved.", ana_menu="주 메뉴", tema="테마 전환", menu_ac="메뉴 열기", yukari="맨 위로",
               js_eksik="이름과 메시지를 입력해 주세요.", js_selam="안녕하세요, 저는 ", js_konu="웹사이트 문의",
               js_tesekkur="{ad}님, 감사합니다. 메시지가 준비되었습니다."),
}
_YENI_ETIKET = ("sss_b", "sss_k", "paket_b", "paket_k", "populer", "sec", "ekip_b", "ekip_k", "konum", "takip", "projeler")
for _k, _v in {
    "tr": ("Sıkça Sorulan Sorular", "SSS", "Fiyatlandırma", "Paketler", "En Popüler", "Hemen Başla", "Ekibimiz", "Ekip", "Bizi Ziyaret Edin", "Bizi takip edin", "Projeler"),
    "en": ("Frequently Asked Questions", "FAQ", "Pricing", "Plans", "Most Popular", "Get Started", "Meet the Team", "Team", "Visit Us", "Follow us", "Projects"),
    "de": ("Häufig gestellte Fragen", "FAQ", "Preise", "Pakete", "Am beliebtesten", "Jetzt starten", "Unser Team", "Team", "Besuchen Sie uns", "Folgen Sie uns", "Projekte"),
    "fr": ("Questions fréquentes", "FAQ", "Tarifs", "Formules", "Le plus populaire", "Commencer", "Notre équipe", "Équipe", "Venez nous voir", "Suivez-nous", "Projets"),
    "es": ("Preguntas frecuentes", "FAQ", "Precios", "Planes", "Más popular", "Empezar", "Nuestro equipo", "Equipo", "Visítanos", "Síguenos", "Proyectos"),
    "it": ("Domande frequenti", "FAQ", "Prezzi", "Piani", "Più scelto", "Inizia ora", "Il nostro team", "Team", "Vieni a trovarci", "Seguici", "Progetti"),
    "pt": ("Perguntas frequentes", "FAQ", "Preços", "Planos", "Mais popular", "Começar", "Nossa equipe", "Equipe", "Visite-nos", "Siga-nos", "Projetos"),
    "nl": ("Veelgestelde vragen", "FAQ", "Prijzen", "Pakketten", "Meest gekozen", "Begin nu", "Ons team", "Team", "Kom langs", "Volg ons", "Projecten"),
    "ru": ("Частые вопросы", "FAQ", "Цены", "Тарифы", "Популярный", "Начать", "Наша команда", "Команда", "Ждём вас", "Мы в соцсетях", "Проекты"),
    "ar": ("الأسئلة الشائعة", "الأسئلة", "الأسعار", "الباقات", "الأكثر طلبًا", "ابدأ الآن", "فريقنا", "الفريق", "تفضل بزيارتنا", "تابعنا", "المشاريع"),
    "az": ("Tez-tez verilən suallar", "FAQ", "Qiymətlər", "Paketlər", "Ən populyar", "İndi başla", "Komandamız", "Komanda", "Bizi ziyarət edin", "Bizi izləyin", "Layihələr"),
    "ja": ("よくある質問", "FAQ", "料金", "プラン", "人気No.1", "今すぐ始める", "チーム紹介", "チーム", "アクセス", "フォローする", "プロジェクト"),
    "zh": ("常见问题", "FAQ", "价格", "套餐", "最受欢迎", "立即开始", "我们的团队", "团队", "欢迎光临", "关注我们", "项目"),
    "ko": ("자주 묻는 질문", "FAQ", "요금", "플랜", "가장 인기", "시작하기", "팀 소개", "팀", "오시는 길", "팔로우하기", "프로젝트"),
}.items():
    ETIKET[_k].update(dict(zip(_YENI_ETIKET, _v)))
RTL = {"ar", "fa", "ur", "he"}
_MENU_SOZ = ("menü", "menu", "меню", "carta", "karte", "cardápio", "قائم", "menyu", "メニュー", "菜单", "메뉴")


def _e(s):
    return _h.escape(str(s or "").strip(), quote=True)


def _norm(k):
    return (k.lower().replace("ı", "i").replace("ç", "c").replace("ğ", "g").replace("ö", "o")
            .replace("ş", "s").replace("ü", "u").replace("İ", "i").strip().replace(" ", "_"))


def coz(metin):
    """Özet metnini sözlüğe çevirir. Eksik/bozuk satırlara toleranslıdır (yarım kalan çıktıda da çalışır)."""
    d, son = {}, None
    for ham in metin.splitlines():
        s = ham.strip()
        if not s or s.startswith("```"):
            continue
        m = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşü_ ]{2,16})\s*:\s*(.*)$", s)
        if m and _norm(m.group(1)) in ANAHTAR:
            son = _norm(m.group(1))
            d[son] = [] if son in LISTELER else m.group(2).strip()
            if son in LISTELER and m.group(2).strip():
                d[son].append([x.strip() for x in m.group(2).split("|")])
            continue
        if son in LISTELER and re.match(r"^[-*•]\s*", s):
            d[son].append([x.strip() for x in re.sub(r"^[-*•]\s*", "", s).split("|")])
        elif son and son not in LISTELER:
            d[son] = (d[son] + " " + s).strip()
    return d


def _palet(d):
    t = _norm(d.get("tema", "") or "")
    anahtar = next((k for k in PALETLER if k in t), None)
    if not anahtar:
        anahtar = ("koyu" if any(x in t for x in ("siyah", "dark", "lux", "altin")) else "doga" if any(x in t for x in ("yesil", "organik"))
                   else "okyanus" if any(x in t for x in ("deniz", "ocean")) else "gece" if "mor" in t
                   else "sicak" if any(x in t for x in ("sicak", "turuncu", "kirmizi", "yemek", "warm")) else "buz" if "buz" in t
                   else "kurumsal" if any(x in t for x in ("kurum", "corporate", "business")) else "ay")
    p = dict(PALETLER[anahtar])
    r = (d.get("renk") or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", r):
        p["p"] = r
        p["p2"] = r
    return p


def _al(liste, i, varsayilan=""):
    return liste[i] if len(liste) > i and liste[i] else varsayilan


def _dil_kodu(d, varsayilan):
    k = (d.get("dil") or varsayilan or "tr").strip().lower()[:5]
    try:
        import dil as _dil
        k = _dil.kod_coz(k) or k
    except Exception:
        pass
    return k


def uret(metin, dil="tr"):
    d = coz(metin)
    kod = _dil_kodu(d, dil)
    L = dict(ETIKET["en"])
    L.update(ETIKET.get(kod, ETIKET.get(kod.split("-")[0], {})))
    if kod == "zh-TW":
        L.update(ETIKET["zh"])
    marka = d.get("marka") or ("Markam" if kod == "tr" else "Brand")
    slogan = d.get("slogan") or L["slogan"]
    aciklama = d.get("aciklama") or L["aciklama"].format(m=marka)
    ikon = d.get("ikon") or "✨"
    p = _palet(d)
    menu = [m for m in d.get("menu", []) if m and m[0]]
    ozellik = [m for m in d.get("ozellik", []) if m and m[0]]
    stat = [m for m in d.get("istatistik", []) if len(m) >= 2]
    yorum = [m for m in d.get("yorum", []) if len(m) >= 2]
    paket = [m for m in d.get("paket", []) if m and m[0]]
    sss = [m for m in d.get("sss", []) if len(m) >= 2]
    ekip = [m for m in d.get("ekip", []) if m and m[0]]
    sablon = _norm(d.get("sablon", "") or "")
    menu_baslik = d.get("menu_baslik") or (L["projeler"] if "portfol" in sablon else L["one"] if sablon.startswith(("uyg", "app", "saas", "urun"))
                                           else L["menu"])
    sosyal = []
    for anahtar_, ad_ in SOSYAL:
        u = (d.get(anahtar_) or "").strip()
        if u and not any(ad_ == x[1] for x in sosyal):
            if not re.match(r"^https?://", u):
                taban = {"instagram": "https://instagram.com/", "facebook": "https://facebook.com/", "x": "https://x.com/",
                         "twitter": "https://x.com/", "youtube": "https://youtube.com/@", "linkedin": "https://linkedin.com/in/",
                         "tiktok": "https://tiktok.com/@", "github": "https://github.com/", "web": "https://"}[anahtar_]
                u = taban + u.lstrip("@/")
            sosyal.append((u, ad_))

    baglar = [("hakkimizda", L["hakkimizda"])] if d.get("hakkinda") else []
    if menu:
        baglar.append(("menu", menu_baslik))
    if ozellik:
        baglar.append(("neden", L["neden_biz"]))
    if paket:
        baglar.append(("paketler", L["paket_b"]))
    if ekip and len(baglar) < 5:
        baglar.append(("ekip", L["ekip_k"]))
    if yorum and len(baglar) < 5:
        baglar.append(("yorumlar", L["yorumlar"]))
    if sss and len(baglar) < 6:
        baglar.append(("sss", L["sss_k"]))
    baglar.append(("iletisim", L["iletisim"]))
    nav = "".join(f'<a href="#{i}">{_e(a)}</a>' for i, a in baglar)

    def bolum(id_, baslik, alt, ic, sinif=""):
        return (f'<section id="{id_}" class="bolum {sinif}"><div class="kap"><header class="bas reveal">'
                f'<span class="etiket">{_e(alt)}</span><h2>{_e(baslik)}</h2></header>{ic}</div></section>')

    # istatistik şeridi
    s_html = ""
    if stat:
        s_html = '<div class="stat kap reveal">' + "".join(
            f'<div><b data-say="{_e(x[0])}">{_e(x[0])}</b><span>{_e(x[1])}</span></div>' for x in stat[:4]) + "</div>"

    # hakkımızda
    h_html = ""
    if d.get("hakkinda"):
        h_html = bolum("hakkimizda", L["hikaye"].format(m=marka), L["hakkimizda"],
                       f'<div class="iki"><div class="sanat reveal"><span>{_e(ikon)}</span></div>'
                       f'<div class="reveal"><p class="buyuk">{_e(d["hakkinda"])}</p>'
                       f'<a class="btn" href="#iletisim">{_e(L["ulas"])}</a></div></div>')

    # menü + kategori filtresi
    m_html = ""
    if menu:
        kat = []
        for m in menu:
            k = _al(m, 4, "")
            if k and k not in kat:
                kat.append(k)
        filtre = ""
        if len(kat) > 1:
            filtre = '<div class="filtre reveal"><button class="on" data-k="*">' + _e(L["tumu"]) + '</button>' + "".join(
                f'<button data-k="{_e(k)}">{_e(k)}</button>' for k in kat) + "</div>"
        kartlar = "".join(
            f'<article class="kart reveal" data-k="{_e(_al(m, 4))}"><div class="kart-ust"><span class="em">{_e(_al(m, 3, "🍽️"))}</span>'
            f'<span class="fiyat">{_e(_al(m, 1))}</span></div><h3>{_e(m[0])}</h3><p>{_e(_al(m, 2))}</p></article>' for m in menu)
        m_html = bolum("menu", menu_baslik, L["secki"] if any(x in menu_baslik.lower() for x in _MENU_SOZ) else L["one"], filtre + f'<div class="izgara">{kartlar}</div>', "alt")

    # özellikler
    o_html = ""
    if ozellik:
        o_html = bolum("neden", L["neden"].format(m=marka), L["fark"],
                       '<div class="izgara uc">' + "".join(
                           f'<div class="ozel reveal"><span class="em">{_e(_al(o, 2, "★"))}</span><h3>{_e(o[0])}</h3><p>{_e(_al(o, 1))}</p></div>'
                           for o in ozellik) + "</div>")

    # yorumlar
    y_html = ""
    if yorum:
        y_html = bolum("yorumlar", L["diyor"], L["yorumlar"],
                       '<div class="izgara uc">' + "".join(
                           f'<blockquote class="yorum reveal"><div class="yildiz">★★★★★</div><p>“{_e(y[1])}”</p><cite>— {_e(y[0])}</cite></blockquote>'
                           for y in yorum[:6]) + "</div>", "alt")

    # fiyat paketleri:  - Ad | Fiyat | özellik1; özellik2; özellik3 | populer | Buton metni
    p_html = ""
    if paket:
        kartlar = []
        for k in paket[:4]:
            ozel_ = [x.strip() for x in re.split(r"[;,]", _al(k, 2)) if x.strip()]
            one = _norm(_al(k, 3)) in ("evet", "populer", "yes", "true", "1", "x", "★", "one_cikan")
            fiyat = _al(k, 1)
            m_ = re.match(r"^(.*?)(\s*/\s*\S+)$", fiyat)
            fiyat_html = (f'{_e(m_.group(1))}<small>{_e(m_.group(2))}</small>' if m_ else _e(fiyat))
            kartlar.append(
                f'<article class="paket reveal{" one" if one else ""}">' + (f'<span class="serit">{_e(L["populer"])}</span>' if one else "")
                + f'<h3>{_e(k[0])}</h3><div class="tutar">{fiyat_html}</div><ul>'
                + "".join(f"<li>{_e(x)}</li>" for x in ozel_[:8])
                + f'</ul><a class="btn{"" if one else " ikinci"}" href="#iletisim">{_e(_al(k, 4, L["sec"]))}</a></article>')
        p_html = bolum("paketler", d.get("paket_baslik") or L["paket_b"], L["paket_k"],
                       f'<div class="izgara paketler n{len(kartlar)}">{"".join(kartlar)}</div>')

    # ekip:  - İsim | Rol | emoji
    e_html = ""
    if ekip:
        e_html = bolum("ekip", L["ekip_b"], L["ekip_k"], '<div class="izgara ekip">' + "".join(
            f'<div class="uye reveal"><span class="avatar">{_e(_al(u, 2, u[0][:1].upper()))}</span><h3>{_e(u[0])}</h3><p>{_e(_al(u, 1))}</p></div>'
            for u in ekip[:8]) + "</div>", "alt")

    # sıkça sorulan sorular:  - Soru | Cevap
    q_html = ""
    if sss:
        q_html = bolum("sss", L["sss_b"], L["sss_k"], '<div class="sssler">' + "".join(
            f'<details class="sss reveal"{" open" if i == 0 else ""}><summary>{_e(q[0])}</summary><p>{_e(" | ".join(q[1:]))}</p></details>'
            for i, q in enumerate(sss[:12])) + "</div>")

    # kapanış çağrısı:  cta: Başlık | Buton
    c_html = ""
    if d.get("cta"):
        c_b, _, c_btn = d["cta"].partition("|")
        c_html = (f'<section class="cta"><div class="kap reveal"><h2>{_e(c_b.strip())}</h2>'
                  f'<a class="btn" href="#iletisim">{_e(c_btn.strip() or L["hemen"])}</a></div></section>')

    # iletisim
    tel = d.get("telefon", "")
    tel_ham = re.sub(r"[^\d+]", "", tel)
    wa = re.sub(r"\D", "", d.get("whatsapp") or tel)
    satirlar = []
    if d.get("adres"):
        satirlar.append(f'<li><span class="em">📍</span><div><b>{_e(L["adres"])}</b><p>{_e(d["adres"])}</p></div></li>')
    if tel:
        satirlar.append(f'<li><span class="em">📞</span><div><b>{_e(L["telefon"])}</b><p><a href="tel:{_e(tel_ham)}">{_e(tel)}</a></p></div></li>')
    if d.get("saat"):
        satirlar.append(f'<li><span class="em">🕒</span><div><b>{_e(L["saat"])}</b><p>{_e(d["saat"])}</p></div></li>')
    if d.get("eposta"):
        satirlar.append(f'<li><span class="em">✉️</span><div><b>{_e(L["eposta"])}</b><p><a href="mailto:{_e(d["eposta"])}">{_e(d["eposta"])}</a></p></div></li>')
    wa_btn = f'<a class="btn ikinci" target="_blank" rel="noopener" href="https://wa.me/{wa}">{_e(L["wa"])}</a>' if wa else ""
    if sosyal:
        satirlar.append(f'<li><span class="em">✦</span><div><b>{_e(L["takip"])}</b><p class="sosyal">' + " ".join(
            f'<a href="{_e(u)}" target="_blank" rel="noopener">{_e(a)}</a>' for u, a in sosyal) + "</p></div></li>")
    harita_html = ""
    if d.get("adres") and _norm(d.get("harita", "")) not in ("hayir", "no", "yok", "false", "0"):
        q = urllib.parse.quote(d["adres"])
        harita_html = (f'<div class="harita reveal"><iframe title="{_e(L["konum"])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" '
                       f'src="https://maps.google.com/maps?q={q}&amp;z=15&amp;output=embed"></iframe></div>')
    i_html = bolum("iletisim", L["ulas"], L["iletisim"],
                   f'<div class="iki"><ul class="bilgi reveal">{"".join(satirlar) or "<li><p>" + _e(L["yakinda"]) + "</p></li>"}</ul>'
                   f'<form class="form reveal" id="form" data-mail="{_e(d.get("eposta"))}" data-wa="{wa}" novalidate>'
                   f'<label>{_e(L["adiniz"])}<input name="ad" required autocomplete="name" placeholder="{_e(L["ad_ph"])}"></label>'
                   f'<label>{_e(L["mesajiniz"])}<textarea name="mesaj" rows="4" required placeholder="{_e(L["mesaj_ph"])}"></textarea></label>'
                   f'<div class="btnlar"><button class="btn" type="submit">{_e(L["gonder"])}</button>{wa_btn}</div>'
                   '<p class="not" id="not" role="status"></p></form></div>'
                   + harita_html)

    # SEO: yapılandırılmış veri (Google zengin sonuçlar), Open Graph, favicon
    ld = {"@context": "https://schema.org", "@type": "LocalBusiness" if (d.get("adres") or tel) else "Organization",
          "name": marka, "description": aciklama, "slogan": slogan}
    if d.get("adres"):
        ld["address"] = {"@type": "PostalAddress", "streetAddress": d["adres"]}
    if tel:
        ld["telephone"] = tel
    if d.get("eposta"):
        ld["email"] = d["eposta"]
    if d.get("saat"):
        ld["openingHours"] = d["saat"]
    if sosyal:
        ld["sameAs"] = [u for u, _ in sosyal]
    ldler = [ld]
    if sss:
        ldler.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q[0], "acceptedAnswer": {"@type": "Answer", "text": " | ".join(q[1:])}} for q in sss[:12]]})
    seo = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/") + "</script>" for x in ldler)
    favicon = ("data:image/svg+xml," + urllib.parse.quote(
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='88'>{ikon}</text></svg>"))
    tema_ad = next((k for k, v in PALETLER.items() if v["p"] == p["p"] and v["lb"] == p["lb"]), "ozel")
    if tema_ad == "ay":
        sahne = ('<div class="halka"></div><div class="halka b"></div><div class="hilal"></div>'
                 f'<div class="ikon-rozet">{_e(ikon)}</div>')
    else:
        sahne = f'<div class="halka"></div><div class="halka b"></div><div class="orta">{_e(ikon)}</div>'
    duyuru = f'<div class="duyuru">✦ {_e(d["duyuru"])}</div>' if d.get("duyuru") else ""
    sosyal_alt = ('<div class="nav2 sosyal">' + "".join(f'<a href="{_e(u)}" target="_blank" rel="noopener">{_e(a)}</a>' for u, a in sosyal)
                  + "</div>") if sosyal else ""

    cta2 = '<a class="btn ikinci" href="#menu">' + _e(menu_baslik) + "</a>" if menu else '<a class="btn ikinci" href="#hakkimizda">' + _e(L["hakkimizda"]) + '</a>' if d.get("hakkinda") else ""
    sayfa = SABLON
    for k, v in {
        "%%MARKA%%": _e(marka), "%%SLOGAN%%": _e(slogan), "%%ACIKLAMA%%": _e(aciklama), "%%IKON%%": _e(ikon),
        "%%NAV%%": nav, "%%CTA2%%": cta2, "%%STAT%%": s_html, "%%HAKKINDA%%": h_html, "%%MENU%%": m_html,
        "%%NEDEN%%": o_html, "%%YORUM%%": y_html, "%%ILETISIM%%": i_html,
        "%%PAKET%%": p_html, "%%EKIP%%": e_html, "%%SSS%%": q_html, "%%CTA%%": c_html, "%%SEO%%": seo, "%%FAVICON%%": favicon,
        "%%SAHNE%%": sahne, "%%DUYURU%%": duyuru, "%%GOVDE_SINIF%%": f"tema-{tema_ad}" + (" duyurulu" if duyuru else ""),
        "%%SOSYAL%%": sosyal_alt, "%%HD%%": p.get("hd", "#05070c"),
        "%%MOD%%": p["mod"], "%%P%%": p["p"], "%%P2%%": p["p2"], "%%A%%": p["a"],
        "%%LB%%": p["lb"], "%%LS%%": p["ls"], "%%LT%%": p["lt"], "%%LM%%": p["lm"],
        "%%DB%%": p["db"], "%%DS%%": p["ds"], "%%DT%%": p["dt"], "%%DM%%": p["dm"],
        "%%ILKHARF%%": _e(marka[:1].upper()), "%%ACIKLAMA_META%%": _e(aciklama[:155]),
        "%%LANG%%": _e(kod), "%%DIR%%": ' dir="rtl"' if kod in RTL else "",
        "%%EKFONT%%": "&family=Noto+Sans+Arabic:wght@400;600;700" if kod in RTL else "",
        "%%EKAILE%%": '"Noto Sans Arabic",' if kod in RTL else "",
        "%%L_ANA_MENU%%": _e(L["ana_menu"]), "%%L_TEMA%%": _e(L["tema"]), "%%L_MENU_AC%%": _e(L["menu_ac"]),
        "%%L_HEMEN%%": _e(L["hemen"]), "%%L_HAKLAR%%": _e(L["haklar"]), "%%L_YUKARI%%": _e(L["yukari"]),
        "%%L_JS%%": json.dumps({"eksik": L["js_eksik"], "selam": L["js_selam"], "konu": L["js_konu"],
                                 "tesekkur": L["js_tesekkur"]}, ensure_ascii=False).replace("</", "<\\/"),
    }.items():
        sayfa = sayfa.replace(k, v)
    return sayfa


SABLON = r"""<!DOCTYPE html>
<html lang="%%LANG%%"%%DIR%% data-tema="%%MOD%%">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%%MARKA%% · %%SLOGAN%%</title>
<meta name="description" content="%%ACIKLAMA_META%%">
<meta name="theme-color" content="%%P%%">
<meta property="og:type" content="website"><meta property="og:title" content="%%MARKA%% · %%SLOGAN%%">
<meta property="og:description" content="%%ACIKLAMA_META%%"><meta name="twitter:card" content="summary">
<meta name="generator" content="IOBOR AI">
<link rel="icon" href="%%FAVICON%%">
%%SEO%%
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@600;700;800%%EKFONT%%&display=swap" rel="stylesheet">
<style>
:root{--p:%%P%%;--p2:%%P2%%;--a:%%A%%;--r:18px;--sh:0 10px 30px rgba(0,0,0,.10);
 --bg:%%LB%%;--sf:%%LS%%;--tx:%%LT%%;--mu:%%LM%%;--ln:rgba(0,0,0,.08);
 --serif:"Playfair Display",%%EKAILE%%Georgia,"Times New Roman",serif;--sans:Inter,%%EKAILE%%system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
[data-tema=dark]{--bg:%%DB%%;--sf:%%DS%%;--tx:%%DT%%;--mu:%%DM%%;--ln:rgba(255,255,255,.09);--sh:0 10px 30px rgba(0,0,0,.45)}
*{box-sizing:border-box;margin:0;padding:0}html{scroll-behavior:smooth;scroll-padding-top:78px}
body{font-family:var(--sans);background:var(--bg);color:var(--tx);line-height:1.65;-webkit-font-smoothing:antialiased;transition:background .3s,color .3s}
a{color:inherit;text-decoration:none}img{max-width:100%}
.kap{width:min(1160px,92%);margin-inline:auto}
header.ust{position:fixed;inset:0 0 auto 0;z-index:50;transition:.3s}
header.ust.k{background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(14px);box-shadow:0 1px 0 var(--ln)}
.ust .kap{display:flex;align-items:center;justify-content:space-between;height:72px}
.logo{display:flex;align-items:center;gap:10px;font-family:var(--serif);font-weight:700;font-size:1.35rem}
.logo i{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:linear-gradient(135deg,var(--p),var(--p2));color:#fff;font-style:normal;font-size:1.1rem}
nav.menu{display:flex;align-items:center;gap:6px}
nav.menu a{padding:8px 14px;border-radius:999px;font-weight:500;font-size:.95rem;color:var(--mu);transition:.2s}
nav.menu a:hover{color:var(--tx);background:var(--ln)}
.arac{display:flex;gap:8px;align-items:center}
.ib{width:40px;height:40px;border-radius:12px;border:1px solid var(--ln);background:var(--sf);color:var(--tx);cursor:pointer;font-size:1.05rem}
.ham{display:none}
header.ust:not(.k) .logo{color:#fff}
@media(min-width:861px){header.ust:not(.k) nav.menu a{color:rgba(255,255,255,.85)}header.ust:not(.k) nav.menu a:hover{color:#fff;background:rgba(255,255,255,.14)}}
.hero{position:relative;min-height:100vh;display:grid;align-items:center;overflow:hidden;padding:120px 0 80px;color:#fff;
 background:radial-gradient(900px 500px at 85% 10%,color-mix(in srgb,var(--a) 55%,transparent),transparent 60%),radial-gradient(800px 600px at 0% 100%,color-mix(in srgb,var(--p) 80%,#000),transparent 60%),linear-gradient(135deg,var(--p2),%%HD%% 120%)}
.hero:after{content:"";position:absolute;inset:0;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='60' height='60'%3E%3Ccircle cx='2' cy='2' r='1.2' fill='%23ffffff' fill-opacity='.08'/%3E%3C/svg%3E");pointer-events:none}
.hero .kap{position:relative;z-index:2;display:grid;grid-template-columns:1.15fr .85fr;gap:48px;align-items:center}
.rozet{display:inline-flex;gap:8px;align-items:center;padding:7px 16px;border-radius:999px;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);font-size:.85rem;font-weight:600;letter-spacing:.04em}
.hero h1{font-family:var(--serif);font-size:clamp(2.6rem,6.2vw,5rem);line-height:1.05;margin:20px 0 18px;font-weight:800}
.hero h1 em{font-style:normal;color:var(--a)}
.hero p{font-size:clamp(1.05rem,1.6vw,1.25rem);max-width:560px;opacity:.92}
.btnlar{display:flex;flex-wrap:wrap;gap:12px;margin-top:30px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:14px 28px;border-radius:999px;border:0;cursor:pointer;font:600 1rem var(--sans);color:#fff;background:linear-gradient(135deg,var(--p),var(--p2));box-shadow:0 8px 22px color-mix(in srgb,var(--p) 45%,transparent);transition:.25s}
.btn:hover{transform:translateY(-3px);box-shadow:0 14px 28px color-mix(in srgb,var(--p) 55%,transparent)}
.hero .btn{background:var(--a);color:#1b1208;box-shadow:0 10px 26px rgba(0,0,0,.3)}
.btn.ikinci{background:transparent;color:inherit;border:1.5px solid currentColor;box-shadow:none}
.hero .btn.ikinci{background:rgba(255,255,255,.1);color:#fff;border-color:rgba(255,255,255,.55)}
.sahne{position:relative;aspect-ratio:1;max-width:440px;margin-inline:auto;width:100%;display:grid;place-items:center}
.sahne .halka{position:absolute;inset:0;border-radius:50%;border:1.5px dashed rgba(255,255,255,.35);animation:don 40s linear infinite}
.sahne .halka.b{inset:12%;animation-direction:reverse;border-style:solid;border-color:rgba(255,255,255,.18)}
.sahne .orta{width:62%;aspect-ratio:1;border-radius:50%;display:grid;place-items:center;font-size:clamp(5rem,13vw,9rem);background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.35),rgba(255,255,255,.06));border:1px solid rgba(255,255,255,.3);box-shadow:0 30px 80px rgba(0,0,0,.4);animation:yuz 5s ease-in-out infinite}
@keyframes don{to{transform:rotate(360deg)}}@keyframes yuz{50%{transform:translateY(-14px)}}
.stat{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:-52px;position:relative;z-index:5;background:var(--sf);border:1px solid var(--ln);border-radius:var(--r);box-shadow:var(--sh);padding:26px}
.stat div{text-align:center}.stat b{display:block;font-family:var(--serif);font-size:2.1rem;color:var(--p)}.stat span{color:var(--mu);font-size:.92rem}
.bolum{padding:100px 0}.bolum.alt{background:color-mix(in srgb,var(--sf) 70%,var(--bg))}
.bas{text-align:center;max-width:640px;margin:0 auto 52px}
.etiket{display:inline-block;color:var(--p);font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:.78rem}
.bas h2{font-family:var(--serif);font-size:clamp(2rem,4vw,3rem);line-height:1.15;margin-top:10px}
.bas h2:after{content:"";display:block;width:64px;height:4px;border-radius:4px;margin:18px auto 0;background:linear-gradient(90deg,var(--p),var(--a))}
.iki{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center}
.sanat{aspect-ratio:1.05;border-radius:28px;display:grid;place-items:center;font-size:clamp(5rem,12vw,8rem);background:linear-gradient(135deg,var(--p),var(--p2));box-shadow:var(--sh);position:relative;overflow:hidden}
.sanat:before{content:"";position:absolute;width:70%;aspect-ratio:1;border-radius:50%;background:var(--a);opacity:.25;top:-20%;right:-15%}
.buyuk{font-size:1.15rem;color:var(--mu);margin-bottom:28px}
.filtre{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-bottom:34px}
.filtre button{padding:9px 20px;border-radius:999px;border:1px solid var(--ln);background:var(--sf);color:var(--tx);font:600 .92rem var(--sans);cursor:pointer;transition:.2s}
.filtre button.on,.filtre button:hover{background:var(--p);border-color:var(--p);color:#fff}
.izgara{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:22px}.izgara.uc{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.kart,.ozel,.yorum{background:var(--sf);border:1px solid var(--ln);border-radius:var(--r);padding:26px;box-shadow:0 2px 0 var(--ln);transition:.3s}
.kart:hover,.ozel:hover,.yorum:hover{transform:translateY(-6px);box-shadow:var(--sh);border-color:color-mix(in srgb,var(--p) 40%,var(--ln))}
.kart-ust{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
.em{display:grid;place-items:center;width:52px;height:52px;border-radius:16px;font-size:1.6rem;background:color-mix(in srgb,var(--p) 14%,transparent)}
.fiyat{font-family:var(--serif);font-weight:700;font-size:1.25rem;color:var(--p)}
.kart h3,.ozel h3{font-size:1.18rem;margin:6px 0 6px}.kart p,.ozel p{color:var(--mu);font-size:.96rem}.ozel .em{margin-bottom:12px}
.yildiz{color:var(--a);letter-spacing:3px;margin-bottom:10px}.yorum p{font-size:1.02rem;margin-bottom:14px}.yorum cite{color:var(--mu);font-style:normal;font-weight:600}
.bilgi{list-style:none;display:grid;gap:18px}.bilgi li{display:flex;gap:16px;align-items:flex-start}.bilgi b{display:block}.bilgi p{color:var(--mu)}.bilgi a:hover{color:var(--p)}
.form{background:var(--sf);border:1px solid var(--ln);border-radius:var(--r);padding:30px;box-shadow:var(--sh);display:grid;gap:16px}
.form label{display:grid;gap:6px;font-weight:600;font-size:.92rem}
.form input,.form textarea{width:100%;padding:13px 15px;border-radius:12px;border:1.5px solid var(--ln);background:var(--bg);color:var(--tx);font:1rem var(--sans);transition:.2s}
.form input:focus,.form textarea:focus{outline:0;border-color:var(--p);box-shadow:0 0 0 4px color-mix(in srgb,var(--p) 18%,transparent)}
.form .btnlar{margin-top:4px}.form .btn.ikinci{color:var(--tx)}.not{min-height:1.3em;font-size:.92rem;color:var(--p);font-weight:600}
footer{background:%%HD%%;color:#d9cfc6;padding:46px 0 30px;text-align:center}footer .logo{justify-content:center;color:#fff;margin-bottom:10px}
footer p{opacity:.7;font-size:.92rem}footer .nav2{display:flex;gap:18px;justify-content:center;flex-wrap:wrap;margin:18px 0}footer .nav2 a:hover{color:var(--a)}
.yukari{position:fixed;inset-inline-end:20px;bottom:22px;z-index:40;opacity:0;pointer-events:none;transform:translateY(10px);transition:.3s}.yukari.g{opacity:1;pointer-events:auto;transform:none}
.reveal{opacity:0;transform:translateY(26px);transition:opacity .7s ease,transform .7s ease}.reveal.g{opacity:1;transform:none}
@media(max-width:860px){.hero .kap,.iki{grid-template-columns:1fr}.sahne{max-width:300px;order:-1}.hero{padding-top:110px}.iki{gap:34px}.bolum{padding:72px 0}
 .ham{display:inline-block}nav.menu{position:fixed;inset:72px 0 auto 0;flex-direction:column;align-items:stretch;padding:14px 4%;background:var(--bg);border-bottom:1px solid var(--ln);box-shadow:var(--sh);transform:translateY(-130%);transition:.3s;gap:2px}
 nav.menu.ac{transform:none}nav.menu a{padding:14px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}.reveal{opacity:1;transform:none}}
/* fiyat paketleri */
.izgara.paketler{align-items:stretch;grid-template-columns:repeat(auto-fit,minmax(250px,1fr))}.izgara.paketler.n2{grid-template-columns:repeat(auto-fit,minmax(280px,380px));justify-content:center}
.paket{position:relative;background:var(--sf);border:1px solid var(--ln);border-radius:22px;padding:32px 28px;display:flex;flex-direction:column;gap:14px;transition:.3s}
.paket:hover{transform:translateY(-6px);box-shadow:var(--sh)}
.paket.one{border:2px solid var(--p);box-shadow:0 18px 50px color-mix(in srgb,var(--p) 28%,transparent);transform:scale(1.03)}
.paket .serit{position:absolute;top:-13px;inset-inline-start:50%;translate:-50% 0;background:var(--p);color:#fff;font-size:.78rem;font-weight:700;padding:5px 14px;border-radius:999px;white-space:nowrap}
.paket h3{font-size:1.2rem}.tutar{font-family:var(--serif);font-size:2.4rem;font-weight:700;color:var(--p)}.tutar small{font-size:1rem;color:var(--mu);font-family:var(--sans)}
.paket ul{list-style:none;display:grid;gap:9px;flex:1}.paket li{color:var(--mu);padding-inline-start:26px;position:relative}
.paket li:before{content:"✓";position:absolute;inset-inline-start:0;color:var(--p);font-weight:700}
/* ekip */
.ekip{grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}.uye{text-align:center;background:var(--sf);border:1px solid var(--ln);border-radius:var(--r);padding:28px 20px}
.avatar{display:grid;place-items:center;width:84px;height:84px;margin:0 auto 14px;border-radius:50%;font-size:2.2rem;color:#fff;background:linear-gradient(135deg,var(--p),var(--p2));box-shadow:0 10px 24px color-mix(in srgb,var(--p) 35%,transparent)}
.uye p{color:var(--mu)}
/* sss */
.sssler{max-width:820px;margin:auto;display:grid;gap:12px}
.sss{background:var(--sf);border:1px solid var(--ln);border-radius:16px;padding:4px 22px;transition:.2s}.sss[open]{border-color:color-mix(in srgb,var(--p) 45%,var(--ln));box-shadow:var(--sh)}
.sss summary{cursor:pointer;list-style:none;font-weight:600;padding:16px 0;display:flex;justify-content:space-between;gap:16px}
.sss summary::-webkit-details-marker{display:none}.sss summary:after{content:"+";color:var(--p);font-size:1.4rem;line-height:1;transition:.2s}
.sss[open] summary:after{transform:rotate(45deg)}.sss p{color:var(--mu);padding:0 0 18px}
/* kapanış çağrısı */
.cta{padding:84px 0;text-align:center;color:#fff;background:radial-gradient(700px 300px at 80% 0%,color-mix(in srgb,var(--a) 40%,transparent),transparent 60%),linear-gradient(135deg,var(--p),var(--p2))}
.cta h2{font-family:var(--serif);font-size:clamp(1.8rem,4vw,2.8rem);margin-bottom:26px}.cta .btn{background:#fff;color:var(--p2)}
/* harita ve sosyal */
.harita{margin-top:34px;border-radius:var(--r);overflow:hidden;border:1px solid var(--ln);box-shadow:var(--sh)}.harita iframe{display:block;width:100%;height:340px;border:0}
.sosyal a{display:inline-block;margin-inline-end:10px;color:var(--p);font-weight:600}footer .sosyal a{color:inherit;opacity:.85}
/* duyuru şeridi */
.duyuru{position:fixed;inset:0 0 auto 0;height:36px;z-index:60;display:grid;place-items:center;font-size:.88rem;font-weight:600;color:#fff;background:linear-gradient(90deg,var(--p2),var(--p))}
.duyurulu header.ust{top:36px}.duyurulu .hero{padding-top:150px}
/* ay teması: yıldızlı gece + hilal */
.tema-ay .hero{background:radial-gradient(1000px 520px at 80% 0%,rgba(80,140,255,.28),transparent 60%),radial-gradient(900px 600px at 0% 100%,rgba(47,122,240,.22),transparent 60%),linear-gradient(160deg,#03060d,#0b1630 70%,#10264d)}
.tema-ay .hero:after{background-image:radial-gradient(1.6px 1.6px at 30px 40px,#fff,transparent),radial-gradient(1.2px 1.2px at 140px 90px,#cfe0ff,transparent),radial-gradient(1px 1px at 230px 30px,#fff,transparent),radial-gradient(1.4px 1.4px at 300px 140px,#a9c8ff,transparent),radial-gradient(1px 1px at 80px 170px,#fff,transparent);background-size:340px 200px;opacity:.75;animation:parilti 6s ease-in-out infinite alternate}
@keyframes parilti{to{opacity:.35}}
.hilal{position:relative;width:58%;aspect-ratio:1;border-radius:50%;box-shadow:-38px 22px 0 0 #eef4ff;filter:drop-shadow(0 0 38px rgba(150,190,255,.65));translate:20px -12px;animation:yuz 6s ease-in-out infinite}
.ikon-rozet{position:absolute;bottom:12%;inset-inline-end:14%;width:74px;height:74px;border-radius:50%;display:grid;place-items:center;font-size:2rem;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.3);backdrop-filter:blur(8px)}
.tema-ay .hero .btn{background:#eaf2ff;color:#0b1630}
.tema-ay .etiket{color:var(--a)}[data-tema=light] .tema-ay .etiket{color:var(--p)}
@media(max-width:860px){.paket.one{transform:none}}
</style>
</head>
<body class="%%GOVDE_SINIF%%">
%%DUYURU%%
<header class="ust" id="ust"><div class="kap">
 <a class="logo" href="#top"><i>%%ILKHARF%%</i>%%MARKA%%</a>
 <nav class="menu" id="nav" aria-label="%%L_ANA_MENU%%">%%NAV%%</nav>
 <div class="arac"><button class="ib" id="tema" aria-label="%%L_TEMA%%">🌓</button><button class="ib ham" id="ham" aria-label="%%L_MENU_AC%%">☰</button></div>
</div></header>
<main id="top">
<section class="hero"><div class="kap">
 <div><span class="rozet">✦ %%SLOGAN%%</span><h1>%%MARKA%%</h1><p>%%ACIKLAMA%%</p>
  <div class="btnlar"><a class="btn" href="#iletisim">%%L_HEMEN%%</a>%%CTA2%%</div></div>
 <div class="sahne" aria-hidden="true">%%SAHNE%%</div>
</div></section>
%%STAT%%%%HAKKINDA%%%%MENU%%%%NEDEN%%%%PAKET%%%%EKIP%%%%YORUM%%%%SSS%%%%CTA%%%%ILETISIM%%
</main>
<footer><div class="kap"><div class="logo"><i>%%ILKHARF%%</i>%%MARKA%%</div><p>%%SLOGAN%%</p><div class="nav2">%%NAV%%</div>
%%SOSYAL%%<p>© <span id="yil"></span> %%MARKA%%. %%L_HAKLAR%%</p></div></footer>
<button class="btn ib yukari" id="yukari" aria-label="%%L_YUKARI%%" style="padding:0">↑</button>
<script>
(function(){
 var L=%%L_JS%%;
 var d=document,h=d.documentElement,$=function(s){return d.querySelector(s)},$$=function(s){return [].slice.call(d.querySelectorAll(s))};
 try{var t=localStorage.getItem("tema");if(t)h.dataset.tema=t}catch(e){}
 $("#tema").onclick=function(){var n=h.dataset.tema==="dark"?"light":"dark";h.dataset.tema=n;try{localStorage.setItem("tema",n)}catch(e){}};
 $("#yil").textContent=new Date().getFullYear();
 var ust=$("#ust"),yk=$("#yukari");
 function kay(){var y=scrollY;ust.classList.toggle("k",y>30);yk.classList.toggle("g",y>600)}kay();addEventListener("scroll",kay,{passive:true});
 yk.onclick=function(){scrollTo({top:0,behavior:"smooth"})};
 var nav=$("#nav");$("#ham").onclick=function(){nav.classList.toggle("ac")};$$("#nav a").forEach(function(a){a.onclick=function(){nav.classList.remove("ac")}});
 var io="IntersectionObserver"in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("g");io.unobserve(e.target)}})},{threshold:.12}):null;
 $$(".reveal").forEach(function(e){io?io.observe(e):e.classList.add("g")});
 $$(".filtre button").forEach(function(b){b.onclick=function(){$$(".filtre button").forEach(function(x){x.classList.remove("on")});b.classList.add("on");
  $$(".kart").forEach(function(k){k.style.display=(b.dataset.k==="*"||k.dataset.k===b.dataset.k)?"":"none"})}});
 $$("[data-say]").forEach(function(el){var m=el.dataset.say.match(/^(\D*)(\d+)(.*)$/);if(!m||!io)return;var n=+m[2],o=new IntersectionObserver(function(es){
  if(!es[0].isIntersecting)return;o.disconnect();var s=null;(function f(ts){s=s||ts;var k=Math.min((ts-s)/1200,1);el.textContent=m[1]+Math.round(n*k)+m[3];if(k<1)requestAnimationFrame(f)})(performance.now())},{threshold:.6});o.observe(el)});
 var f=$("#form");if(f)f.onsubmit=function(e){e.preventDefault();var ad=f.ad.value.trim(),ms=f.mesaj.value.trim(),nt=$("#not");
  if(!ad||!ms){nt.textContent=L.eksik;return}
  var g=L.selam+ad+". "+ms;
  if(f.dataset.wa){open("https://wa.me/"+f.dataset.wa+"?text="+encodeURIComponent(g),"_blank")}
  else if(f.dataset.mail){location.href="mailto:"+f.dataset.mail+"?subject="+encodeURIComponent(L.konu)+"&body="+encodeURIComponent(g)}
  nt.textContent=L.tesekkur.replace("{ad}",ad);f.reset()};
})();
</script>
</body>
</html>
"""
