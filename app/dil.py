"""Çok dilli çekirdek: dil algılama (bağımlılıksız, çevrimdışı, ~1 ms), ana dilde cevap yönergesi ve dil bekçisi.

Kullanım:
    kod = dil.belirle(mesaj, onceki="tr")     # kullanıcının dili (kısa/belirsiz mesajda öncekini korur)
    dil.yonerge(kod)                           # son kullanıcı mesajına eklenen kısa, o dilde yazılmış yönerge
    dil.kayma_var_mi(cevap, kod, istek)        # model başka dile kaydıysa True

Algılama iki katmanlıdır: (1) yazı sistemi (Kiril, Arap, Han, Hangul, Devanagari...) ve o yazıya özgü harfler,
(2) Latin yazılı diller için ayırt edici sözcük + harf puanlaması. Türkçe ASCII yazılsa bile ("nasilsin naber") tanınır.
"""
import re
import unicodedata

import dunya

# kod: (yerel ad, Türkçe ad, İngilizce ad, yerel yönerge veya None, sağdan sola mı)
DILLER = {
    "tr": ("Türkçe", "Türkçe", "Turkish", "Yalnızca akıcı, doğal ve kusursuz Türkçeyle cevap ver.", False),
    "en": ("English", "İngilizce", "English", "Reply only in fluent, natural English.", False),
    "de": ("Deutsch", "Almanca", "German", "Antworte ausschließlich in flüssigem, natürlichem Deutsch.", False),
    "fr": ("Français", "Fransızca", "French", "Réponds uniquement dans un français fluide et naturel.", False),
    "es": ("Español", "İspanyolca", "Spanish", "Responde únicamente en un español fluido y natural.", False),
    "it": ("Italiano", "İtalyanca", "Italian", "Rispondi esclusivamente in un italiano fluente e naturale.", False),
    "pt": ("Português", "Portekizce", "Portuguese", "Responda apenas em português fluente e natural.", False),
    "nl": ("Nederlands", "Felemenkçe", "Dutch", "Antwoord uitsluitend in vloeiend, natuurlijk Nederlands.", False),
    "pl": ("Polski", "Lehçe", "Polish", "Odpowiadaj wyłącznie płynną, naturalną polszczyzną.", False),
    "cs": ("Čeština", "Çekçe", "Czech", "Odpovídej výhradně plynulou, přirozenou češtinou.", False),
    "sk": ("Slovenčina", "Slovakça", "Slovak", "Odpovedaj výlučne plynulou, prirodzenou slovenčinou.", False),
    "ro": ("Română", "Romence", "Romanian", "Răspunde exclusiv într-o română fluentă și naturală.", False),
    "hu": ("Magyar", "Macarca", "Hungarian", "Kizárólag folyékony, természetes magyar nyelven válaszolj.", False),
    "sv": ("Svenska", "İsveççe", "Swedish", "Svara endast på flytande, naturlig svenska.", False),
    "no": ("Norsk", "Norveççe", "Norwegian", "Svar kun på flytende, naturlig norsk.", False),
    "da": ("Dansk", "Danca", "Danish", "Svar kun på flydende, naturligt dansk.", False),
    "fi": ("Suomi", "Fince", "Finnish", "Vastaa ainoastaan sujuvalla, luontevalla suomella.", False),
    "el": ("Ελληνικά", "Yunanca", "Greek", "Απάντησε αποκλειστικά σε άπταιστα, φυσικά ελληνικά.", False),
    "ru": ("Русский", "Rusça", "Russian", "Отвечай только на беглом, естественном русском языке.", False),
    "uk": ("Українська", "Ukraynaca", "Ukrainian", "Відповідай лише вільною, природною українською мовою.", False),
    "bg": ("Български", "Bulgarca", "Bulgarian", "Отговаряй само на гладък, естествен български език.", False),
    "sr": ("Српски", "Sırpça", "Serbian", "Одговарај искључиво течним, природним српским језиком.", False),
    "hr": ("Hrvatski", "Hırvatça", "Croatian", "Odgovaraj isključivo tečnim, prirodnim hrvatskim jezikom.", False),
    "sl": ("Slovenščina", "Slovence", "Slovenian", "Odgovarjaj izključno v tekoči, naravni slovenščini.", False),
    "sq": ("Shqip", "Arnavutça", "Albanian", "Përgjigju vetëm në shqip të rrjedhshëm dhe të natyrshëm.", False),
    "lt": ("Lietuvių", "Litvanca", "Lithuanian", "Atsakyk tik sklandžia, natūralia lietuvių kalba.", False),
    "lv": ("Latviešu", "Letonca", "Latvian", "Atbildi tikai plūstošā, dabiskā latviešu valodā.", False),
    "et": ("Eesti", "Estonca", "Estonian", "Vasta ainult ladusas ja loomulikus eesti keeles.", False),
    "ca": ("Català", "Katalanca", "Catalan", "Respon només en un català fluid i natural.", False),
    "az": ("Azərbaycanca", "Azerbaycan Türkçesi", "Azerbaijani", "Yalnız axıcı, təbii Azərbaycan dilində cavab ver.", False),
    "kk": ("Қазақша", "Kazakça", "Kazakh", "Тек еркін, табиғи қазақ тілінде жауап бер.", False),
    "uz": ("Oʻzbekcha", "Özbekçe", "Uzbek", "Faqat ravon, tabiiy oʻzbek tilida javob ber.", False),
    "ky": ("Кыргызча", "Kırgızca", "Kyrgyz", "Жалаң гана эркин, табигый кыргыз тилинде жооп бер.", False),
    "tk": ("Türkmençe", "Türkmence", "Turkmen", "Diňe akgyn, tebigy türkmen dilinde jogap ber.", False),
    "ku": ("Kurdî", "Kürtçe", "Kurdish (Kurmanji)", "Tenê bi Kurdiya Kurmancî ya herikbar û xwezayî bersiv bide.", False),
    "ar": ("العربية", "Arapça", "Arabic", "أجب فقط بلغة عربية فصيحة وطبيعية.", True),
    "fa": ("فارسی", "Farsça", "Persian", "فقط به زبان فارسی روان و طبیعی پاسخ بده.", True),
    "ur": ("اردو", "Urduca", "Urdu", "صرف رواں اور فطری اردو میں جواب دو۔", True),
    "he": ("עברית", "İbranice", "Hebrew", "ענה אך ורק בעברית שוטפת וטבעית.", True),
    "hi": ("हिन्दी", "Hintçe", "Hindi", "केवल सहज और स्वाभाविक हिन्दी में उत्तर दो।", False),
    "bn": ("বাংলা", "Bengalce", "Bengali", "শুধুমাত্র সাবলীল, স্বাভাবিক বাংলায় উত্তর দাও।", False),
    "pa": ("ਪੰਜਾਬੀ", "Pencapça", "Punjabi", None, False),
    "gu": ("ગુજરાતી", "Guceratça", "Gujarati", None, False),
    "ta": ("தமிழ்", "Tamilce", "Tamil", None, False),
    "te": ("తెలుగు", "Telugu dili", "Telugu", None, False),
    "kn": ("ಕನ್ನಡ", "Kannada dili", "Kannada", None, False),
    "ml": ("മലയാളം", "Malayalam dili", "Malayalam", None, False),
    "si": ("සිංහල", "Seylanca", "Sinhala", None, False),
    "zh": ("简体中文", "Çince (basitleştirilmiş)", "Simplified Chinese", "只用流畅、自然的简体中文回答。", False),
    "zh-TW": ("繁體中文", "Çince (geleneksel)", "Traditional Chinese", "只用流暢、自然的繁體中文回答。", False),
    "ja": ("日本語", "Japonca", "Japanese", "自然で流暢な日本語だけで答えてください。", False),
    "ko": ("한국어", "Korece", "Korean", "자연스럽고 유창한 한국어로만 답하세요.", False),
    "vi": ("Tiếng Việt", "Vietnamca", "Vietnamese", "Chỉ trả lời bằng tiếng Việt trôi chảy, tự nhiên.", False),
    "th": ("ไทย", "Tayca", "Thai", "ตอบเป็นภาษาไทยที่เป็นธรรมชาติและคล่องแคล่วเท่านั้น", False),
    "id": ("Bahasa Indonesia", "Endonezce", "Indonesian", "Jawab hanya dalam bahasa Indonesia yang lancar dan alami.", False),
    "ms": ("Bahasa Melayu", "Malayca", "Malay", "Jawab hanya dalam bahasa Melayu yang lancar dan semula jadi.", False),
    "tl": ("Filipino", "Filipince", "Filipino (Tagalog)", "Sumagot lamang sa matatas at natural na Filipino.", False),
    "sw": ("Kiswahili", "Svahili", "Swahili", "Jibu kwa Kiswahili fasaha na cha kawaida pekee.", False),
    "af": ("Afrikaans", "Afrikaanca", "Afrikaans", "Antwoord slegs in vlot, natuurlike Afrikaans.", False),
    "ka": ("ქართული", "Gürcüce", "Georgian", "უპასუხე მხოლოდ გამართული, ბუნებრივი ქართულით.", False),
    "hy": ("Հայերեն", "Ermenice", "Armenian", "Պատասխանիր միայն սահուն, բնական հայերենով։", False),
    "am": ("አማርኛ", "Amharca", "Amharic", None, False),
    "km": ("ខ្មែរ", "Kmerce", "Khmer", None, False),
    "lo": ("ລາວ", "Laoca", "Lao", None, False),
    "my": ("မြန်မာ", "Birmanca", "Burmese", None, False),
    "mn": ("Монгол", "Moğolca", "Mongolian", None, False),
}

# Dile özgü yazım/üslup ipuçları (sistem istemine eklenir; İngilizce yazılır, model her dilde anlar)
USLUP = {
    "en": "Use natural, idiomatic English; contractions are fine in casual chat.",
    "de": "Duze den Nutzer, außer er siezt dich. Korrekte Groß-/Kleinschreibung, Umlaute und ß verwenden.",
    "fr": "Tutoie l'utilisateur sauf s'il te vouvoie. Respecte les accents et la typographie française (espace avant ? ! : ;).",
    "es": "Tutea al usuario salvo que use «usted». Usa ¿ ¡ y tildes correctamente.",
    "pt": "Siga a variante do usuário (Brasil ou Portugal).",
    "it": "Dai del tu all'utente salvo che usi il Lei.",
    "ja": "丁寧語（です・ます調）で、自然な日本語の語順と表現を使うこと。",
    "ko": "자연스러운 해요체를 사용하세요.",
    "zh": "使用简体中文和中文标点（，。？！）。",
    "zh-TW": "使用繁體中文和中文標點（，。？！）。",
    "ar": "استخدم العربية الفصحى المبسطة ما لم يكتب المستخدم بلهجة معينة، مع علامات الترقيم العربية (، ؟).",
    "fa": "از نیم‌فاصله و نشانه‌گذاری فارسی (، ؟) درست استفاده کن.",
    "ru": "Обращайся на «ты», если пользователь не пишет на «вы». Соблюдай нормы орфографии и пунктуации.",
    "uk": "Пиши сучасною літературною українською, без русизмів.",
    "az": "Azərbaycan əlifbasından (ə, ğ, ı, ö, ş, ü, ç) düzgün istifadə et; türk türkcəsi ilə qarışdırma.",
    "kk": "Қазақ әліпбиінің әріптерін (ә, ғ, қ, ң, ө, ұ, ү, һ, і) дұрыс қолдан; орысша сөз араластырма.",
    "uz": "Lotin yozuvidagi oʻzbek tilida (oʻ, gʻ, sh, ch) yoz.",
    "hi": "देवनागरी लिपि में स्वाभाविक, बोलचाल वाली हिन्दी लिखें।",
}

TURKI = {"tr", "az", "tk", "uz", "kk", "ky"}

# ------------------------------------------------------------------ Latin yazılı diller: ayırt edici sözcükler ve harfler
_S = lambda s: frozenset(s.split())
LATIN = {
    "tr": (_S("ve bir bu şu da de mi mı mu mü ne için icin ile çok cok ama gibi daha olarak nasıl nasil neden niye nerede bana beni "
              "sen ben biz siz onlar değil degil var yok evet hayır hayir tamam selam merhaba naber nbr slm abi usta kanka hocam lütfen lutfen "
              "teşekkürler tesekkurler sağol sagol saol yap yaz şey sey bunu şunu onu kadar hem ya veya ki en bi bişey birşey bisey "
              "yapar misin musun misin mısın nasılsın nasilsin iyiyim yardım yardim istiyorum lazım lazim olsun oldu şimdi simdi "
              "kaç kac hangi nedir midir neler olan olur ise sonra önce once göre gore artık artik hiç hic her tüm tum bütün "
              "sadece bile çünkü cunku eğer eger belki gerek bugün bugun yarın yarin dün dun güzel guzel iyi kötü kotu"),
           "ığş", 3.0, "çöü", 1.0),
    "az": (_S("və bir bu da də nə necə niyə harada mənə məni mən sən biz siz deyil var yox bəli xeyr salam çox amma kimi "
              "üçün ilə edir olan həm isə zəhmət sağ ol olar edə bilərsən istəyirəm lazımdır"), "ə", 3.0, "ğış", 0.8),
    "tk": (_S("we bu men sen biz siz däl bar ýok hawa salam sag bol üçin bilen näme nähili nirede ýöne örän hem edip ýaz"), "ňý", 3.0, "äž", 0.5),
    "uz": (_S("va bu men sen siz biz emas bor yoʻq yo'q ha salom rahmat uchun bilan nima qanday nega qayerda lekin juda ham "
              "iltimos qil yoz kerak mumkin"), "ʻ", 3.0, "q", 0.5),
    "en": (_S("the and is are was were you your what how why can could would should please with this that for it my me i do does "
              "have has of to in hello hi hey thanks thank write make create which where about will an be not just help need want "
              "tell show explain give"), "", 0),
    "de": (_S("der die das und ist nicht ich du sie wir ein eine einen mit für auf wie was warum bitte danke hallo kannst mir mich "
              "schreib schreibe mach mache auch noch oder aber ja nein wo ist sind bin hast habe dein deine ich's gibt mich bitte für "
              "über zum zur vom beim heute morgen gut"), "äß", 2.5, "öü", 0.5),
    "fr": (_S("le la les et est je tu vous nous une un des pour avec pas que qui quoi comment pourquoi bonjour salut merci mon ma mes "
              "ce cette dans sur oui non peux fais écris s'il très c'est j'ai est-ce au aux du"), "éèêœù", 1.5, "àçâîô", 0.5),
    "es": (_S("el la los las y es yo tú usted una un para con por que qué cómo como hola gracias mi mis este esta está pero sí "
              "puedes hazme escribe muy también dónde del al estoy eres quiero necesito"), "ñ¿¡áéíóú", 1.5),
    "pt": (_S("o a os as e é eu você voce um uma para com não nao que como olá ola obrigado obrigada meu minha isso está mas sim "
              "pode faça escreva muito também onde do da dos das em no na estou quero preciso"), "ãõ", 3.0, "çâêô", 0.5),
    "it": (_S("il lo la gli le e è io tu lei noi un una per con non che come perché ciao grazie mio mia questo questa ma sì "
              "puoi fammi scrivi molto anche dove sono del della di voglio"), "àèìòù", 1.0),
    "nl": (_S("de het een en is ik jij je u wij niet wat hoe waarom hallo dank bedankt mijn dit dat met voor op maar ja nee "
              "kun kunt maak schrijf ook waar alsjeblieft zijn heb wil"), "ĳ", 1.0),
    "pl": (_S("i w nie jest to ja ty się na z że co jak dlaczego cześć dziękuję mój moja ten ta ale tak czy możesz zrób napisz "
              "bardzo też gdzie proszę jestem chcę"), "ąęłńśźżć", 2.5),
    "cs": (_S("a je to já ty se na že co jak proč ahoj děkuji díky můj moje ten ale ano ne můžeš udělej napiš velmi také kde "
              "prosím není jsem chci"), "řěů", 3.0),
    "sk": (_S("a je to ja ty sa na že čo ako prečo ahoj ďakujem môj moja ten ale áno nie môžeš urob napíš veľmi tiež kde prosím "
              "som chcem"), "ľĺŕô", 3.0, "ä", 0.3),
    "ro": (_S("și si este eu tu nu un o pentru cu că ce cum salut bună buna mulțumesc multumesc meu mea acest această dar da "
              "poți poti fă scrie foarte unde sunt vreau"), "ăâîșț", 2.5, "şţ", 0.5),
    "hu": (_S("a az és is nem én te egy hogy mi mit hogyan miért szia köszönöm kérlek ez de igen tudsz csinálj írj nagyon hol "
              "vagyok van szeretnék"), "őű", 3.0),
    "sv": (_S("och är jag du inte en ett att det som vad hur varför hej tack min mitt den men ja nej kan gör skriv mycket också "
              "var snälla vill"), "åäö", 1.0),
    "no": (_S("og er jeg du ikke en et å det som hva hvordan hvorfor hei takk min mitt men ja nei kan gjør skriv veldig også "
              "hvor vil"), "æøå", 1.5),
    "da": (_S("og er jeg du ikke en et at det som hvad hvordan hvorfor hej tak min mit men ja nej kan gør skriv meget også hvor "
              "vil"), "æøå", 1.5),
    "fi": (_S("ja on minä sinä ei se että mitä miten miksi hei kiitos minun tämä mutta kyllä voitko tee kirjoita hyvin myös "
              "missä olen ole haluan"), "äö", 0.7),
    "id": (_S("dan adalah saya aku kamu anda tidak ini itu yang apa bagaimana mengapa kenapa halo terima kasih untuk dengan "
              "tapi ya bisa buat tulis sangat juga tolong nggak gak karena sudah"), "", 0),
    "ms": (_S("dan ialah saya awak anda tidak tak ini itu yang apa bagaimana mengapa kenapa helo terima kasih untuk dengan "
              "tetapi boleh buat tulis sangat juga tolong kerana sudah"), "", 0),
    "vi": (_S("và là tôi bạn không của có cho với này gì sao xin chào cảm ơn được những một các"), "đơư", 3.0),
    "hr": (_S("i je ja ti ne za s sa što kako zašto bok hvala moj moja ovo ali da možeš napravi napiši jako gdje molim sam "
              "šta zdravo gde"), "čćđšž", 1.5),
    "sl": (_S("in je jaz ti ne za z kaj kako zakaj živjo hvala moj to ampak da lahko naredi napiši zelo tudi kje prosim sem"),
           "čšž", 1.0),
    "sq": (_S("dhe është unë ti nuk një për me që çfarë si pse përshëndetje faleminderit im ime ky kjo por po jo mund bëj "
              "shkruaj shumë gjithashtu ku të"), "ë", 2.0),
    "ca": (_S("el la els les i és jo tu no un una per amb que què com hola gràcies meu meva aquest aquesta però sí pots fes "
              "escriu molt també on"), "·òàç", 1.0),
    "lt": (_S("ir yra aš tu ne kad kas kaip kodėl labas ačiū mano tai bet taip gali padaryk parašyk labai kur prašau"), "ąčęėįšųūž", 2.0),
    "lv": (_S("un ir es tu ne ka kas kā kāpēc sveiki paldies mans mana tas bet jā vari izveido uzraksti ļoti arī kur lūdzu"),
           "āēģīķļņū", 2.5),
    "et": (_S("ja on mina ma sina sa ei et mis kuidas miks tere aitäh minu see aga jah saad tee kirjuta väga ka kus palun"), "õ", 2.0),
    "sw": (_S("na ni mimi wewe si kwa ya wa za nini vipi habari jambo asante yangu hii lakini ndiyo hapana unaweza tengeneza "
              "andika sana pia wapi tafadhali"), "", 0),
    "tl": (_S("ang ng mga at ay ako ikaw ka hindi sa na ano paano bakit kumusta salamat ko ito pero oo puwede gumawa isulat rin "
              "saan po"), "", 0),
    "af": (_S("die en is ek jy nie 'n vir met wat hoe hoekom hallo dankie my hierdie maar ja nee kan maak skryf baie ook waar "
              "asseblief"), "", 0),
    "ku": (_S("û e ez tu ne ji bo bi çi çawa çima silav spas min ev lê erê na dikarî çêke binivîse gelek jî"), "êîû", 1.0, "ş", 0.3),
}

KIRIL = {
    "ru": (_S("и в не на я ты что как почему привет спасибо это но да нет можешь сделай напиши очень тоже где пожалуйста мне меня "
              "хочу нужно"), "ыэё", 2.0),
    "uk": (_S("і в не на я ти що як чому привіт дякую це але так ні можеш зроби напиши дуже теж де будь ласка мені хочу"),
           "іїєґ", 3.0),
    "bg": (_S("и в не на аз ти какво как защо здравей благодаря това но да можеш направи напиши много също къде моля е са искам"),
           "ъ", 1.5),
    "sr": (_S("и у не на ја ти шта како зашто здраво хвала ово али да можеш направи напиши веома где хоћу"), "ђјљњћџ", 3.0),
    "kk": (_S("және бұл мен сен емес не қалай неге сәлем рахмет үшін бар жоқ иә керек"), "әғқңөұүһі", 2.5),
    "ky": (_S("жана бул мен сен эмес эмне кантип эмнеге салам рахмат үчүн бар жок ооба керек"), "ңөү", 1.5),
    "mn": (_S("ба энэ би чи биш юу яаж яагаад сайн байна уу баярлалаа"), "өү", 1.0),
}

# Tek sözcüklük selamlar (en kısa mesajlarda bile doğru dile geçmek için)
SELAM = {
    "hello": "en", "hi": "en", "hey": "en", "thanks": "en", "hallo": "de", "servus": "de", "moin": "de", "danke": "de",
    "bonjour": "fr", "salut": "fr", "merci": "fr", "hola": "es", "gracias": "es", "ciao": "it", "grazie": "it",
    "olá": "pt", "ola": "pt", "obrigado": "pt", "obrigada": "pt", "hoi": "nl", "dag": "nl", "cześć": "pl", "czesc": "pl",
    "ahoj": "cs", "szia": "hu", "hej": "sv", "hei": "no", "moi": "fi", "terve": "fi", "salam": "az", "salom": "uz",
    "selam": "tr", "merhaba": "tr", "slm": "tr", "naber": "tr", "mrb": "tr", "sa": "tr", "as": "tr",
    "привет": "ru", "здравствуйте": "ru", "спасибо": "ru", "привіт": "uk", "дякую": "uk", "здравей": "bg", "здраво": "sr",
    "сәлем": "kk", "jambo": "sw", "habari": "sw", "kumusta": "tl", "halo": "id", "helo": "ms", "tere": "et", "labas": "lt",
    "sveiki": "lv", "bok": "hr", "živjo": "sl", "silav": "ku", "aloha": "en",
}

_TR_EK = re.compile(r"\w{2,}(?:yor|yorum|yorsun|iyor|ıyor|uyor|üyor|mısın|misin|musun|müsün|mıyım|miyim|ları|leri|lar|ler|"
                    r"dır|dir|dur|dür|tır|tir|acak|ecek|abilir|ebilir|sana|sene|sın|sin|ınız|iniz|ımız|imiz|ğım|ğim|mış|miş|"
                    r"nın|nin|nun|nün|ında|inde|unda|ünde|mak|mek|ması|mesi|ıyla|iyle)\b")
_TEMIZLE = re.compile(r"```.*?(?:```|$)|`[^`]*`|https?://\S+|\S+@\S+|(?<!\S)[@/!]\S+|[A-Za-z]:\\\S*|\S+\.(?:py|js|html|css|md|txt|json|docx|pdf)\b", re.S)
_SOZ = re.compile(r"[^\W\d_]+(?:['ʼʻ’][^\W\d_]+)?", re.U)


def _yazi_sistemi(c):
    o = ord(c)
    if 0x0400 <= o <= 0x052F:
        return "kiril"
    if 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
        return "arap"
    if 0x0590 <= o <= 0x05FF:
        return "he"
    if 0x0370 <= o <= 0x03FF or 0x1F00 <= o <= 0x1FFF:
        return "el"
    if 0x3040 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF:
        return "kana"
    if 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F:
        return "ko"
    if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0xF900 <= o <= 0xFAFF:
        return "han"
    for bas, son, ad in ((0x0900, 0x097F, "hi"), (0x0980, 0x09FF, "bn"), (0x0A00, 0x0A7F, "pa"), (0x0A80, 0x0AFF, "gu"),
                         (0x0B80, 0x0BFF, "ta"), (0x0C00, 0x0C7F, "te"), (0x0C80, 0x0CFF, "kn"), (0x0D00, 0x0D7F, "ml"),
                         (0x0D80, 0x0DFF, "si"), (0x0E00, 0x0E7F, "th"), (0x0E80, 0x0EFF, "lo"), (0x1000, 0x109F, "my"),
                         (0x10A0, 0x10FF, "ka"), (0x0530, 0x058F, "hy"), (0x1200, 0x139F, "am"), (0x1780, 0x17FF, "km")):
        if bas <= o <= son:
            return ad
    if c.isalpha() and o < 0x0250 or 0x1E00 <= o <= 0x1EFF or o in (0x0259, 0x018F, 0x02BB, 0x02BC):
        return "latin"
    return None


_GELENEKSEL = set("們這個說會為來時對國學後麼還開關問讓點們嗎謝們應該們裡號體當從現實經電話題東車書長門見風")
_BASIT = set("们这个说会为来时对国学后么还开关问让点吗谢应该里号体当从现实经电话题东车书长门见风")


def _arap(metin):
    if re.search("[ٹڈڑںےھۓ]", metin):
        return "ur"
    if re.search("[پچژگیک]", metin) and not re.search("[يك]", metin):
        return "fa"
    if re.search("[پچژگ]", metin):
        return "fa"
    return "ar"


def _puanla(sozler, tablo, metin):
    puan = {}
    for kod, (kelimeler, harfler, agirlik, *zayif) in tablo.items():
        p = sum(2.0 for s in sozler if s in kelimeler)
        if harfler and agirlik:
            p += min(6.0, sum(metin.count(h) for h in harfler) * agirlik)
        if zayif:
            p += min(3.0, sum(metin.count(h) for h in zayif[0]) * zayif[1])
        if kod == "tr":
            p += min(6.0, len(_TR_EK.findall(metin)) * 0.8)
        elif kod == "uz":
            p += min(6.0, len(re.findall(r"[og]['ʼ’]", metin)) * 1.5)
        if p:
            puan[kod] = p
    return puan


def _tespit_temel(metin):
    """-> (kod, güven 0..1). Belirsizse (None, 0)."""
    t = _TEMIZLE.sub(" ", metin or "")
    t = unicodedata.normalize("NFC", t).lower()
    sayac = {}
    for c in t:
        y = _yazi_sistemi(c)
        if y:
            sayac[y] = sayac.get(y, 0) + 1
    if not sayac:
        return None, 0.0
    toplam = sum(sayac.values())
    baskin = max(sayac, key=sayac.get)
    # Japonca metin kanji + kana karışıktır
    if sayac.get("kana", 0) >= max(2, toplam * 0.08):
        return "ja", 0.95
    if baskin == "han":
        geleneksel = sum(1 for c in t if c in _GELENEKSEL)
        basit = sum(1 for c in t if c in _BASIT)
        return ("zh-TW" if geleneksel > basit else "zh"), 0.95
    if baskin == "arap":
        return _arap(t), 0.9
    if baskin in ("he", "el", "ko") or (baskin not in ("latin", "kiril", "kana")):
        return baskin, 0.95
    sozler = _SOZ.findall(t)
    if not sozler:
        return None, 0.0
    if len(sozler) <= 2:
        for s in sozler:
            if s in SELAM:
                return SELAM[s], 0.8
    tablo = KIRIL if baskin == "kiril" else LATIN
    puan = _puanla(sozler, tablo, t)
    if baskin == "kiril" and not puan:
        return "ru", 0.5
    if not puan:
        return None, 0.0
    sirali = sorted(puan.items(), key=lambda x: -x[1])
    kod, en = sirali[0]
    ikinci = sirali[1][1] if len(sirali) > 1 else 0.0
    # Yakın akrabalar: harf kanıtı yoksa sözcük kanıtına güven
    if kod in ("da", "no") and "ø" not in t and "æ" not in t and "å" in t and puan.get("sv", 0) >= en - 2:
        kod = "sv"
    if en < 2.0:
        return None, 0.0
    guven = min(1.0, (en - ikinci) / max(en, 1) + min(en, 12) / 24)
    return kod, round(guven, 2)


def tespit(metin):
    """-> (kod, güven 0..1). Önce yerleşik dil tabloları (64 dil); listede olmayan dilleri py3langid (142 dil) tanır."""
    kod, guven = _tespit_temel(metin)
    sozler = len(_SOZ.findall(_TEMIZLE.sub(" ", metin or "")))
    if sozler >= 3:
        ek, p = dunya.tespit(_TEMIZLE.sub(" ", metin))
        # listede olmayan bir dil, yüksek olasılıkla ve yerleşik tablo emin değilse (ya da dil ailesi aynıysa) kabul edilir
        if ek and ek not in DILLER and dunya.var(ek) and p >= 0.9 and (guven < 0.9 or sozler >= 6):
            return ek, round(p, 2)
        if not kod and ek and ek in DILLER and p >= 0.9:
            return ek, round(p, 2)
    return kod, guven


def belirle(metin, onceki=None, esik=0.35):
    """Kullanıcının o anki dili. Kısa/belirsiz mesajlarda ('ok', '👍', kod parçası) önceki dil korunur."""
    kod, guven = tespit(metin)
    if not kod:
        return onceki or "tr"
    if onceki and kod != onceki:
        sozler = len(_SOZ.findall(_TEMIZLE.sub(" ", metin or "")))
        # 1-2 sözcükte geçiş için selam/yazı sistemi kanıtı yeterli; uzun mesajda güven eşiği aranır
        if guven < esik and sozler > 2:
            return onceki
        # tr <-> az gibi akraba dillerde kısa mesajlar yanıltabilir
        if {kod, onceki} <= TURKI and sozler < 5 and guven < 0.7:
            return onceki
    return kod


# ------------------------------------------------------------------ adlar, yönergeler
def ad(kod):
    return DILLER[kod][0] if kod in DILLER else (dunya.ad(kod) or kod)


def tr_ad(kod):
    return DILLER[kod][1] if kod in DILLER else (dunya.tr_ad(kod) or dunya.en_ad(kod) or kod)


def en_ad(kod):
    return DILLER[kod][2] if kod in DILLER else (dunya.en_ad(kod) or kod)


def rtl(kod):
    return bool(DILLER[kod][4]) if kod in DILLER else dunya.rtl(kod)


def yonerge(kod):
    """Son kullanıcı mesajına eklenir: hem modelin anlayacağı İngilizce, hem hedef dilde (en güçlü sinyal sonda olur)."""
    if kod in DILLER:
        yerel, _, ing, cumle, _ = DILLER[kod]
    elif dunya.var(kod):
        yerel, ing, cumle = ad(kod), en_ad(kod), None
    else:
        return ""
    ana = cumle or f"Reply only in fluent, natural {ing}."
    return (f"(Reply language: {ing} / {yerel}. {ana} Write like an educated native speaker; "
            f"switch language only if I explicitly ask. If I ask for a text in a named language (speech, letter, essay, email, poem, code comments), "
            f"write that text itself in the language I named, and write your own explanations and notes in the reply language. "
            f"Never cut the text short: give it in full, at the length I asked for.)")


def sistem_parcasi(kod):
    """Türkçe dışındaki dillerde sistem istemine eklenen dil bölümü."""
    if kod in DILLER:
        yerel, _, ing, cumle, _ = DILLER[kod]
    else:
        yerel, ing, cumle = ad(kod), en_ad(kod), None
    s = (f"LANGUAGE: The user writes in {ing} ({yerel}). Always answer in {ing}, as a fluent, educated native speaker would: "
         f"idiomatic phrasing, correct grammar, spelling, punctuation and script. Never answer in Turkish or English unless the "
         f"user writes in it or explicitly asks. Never translate word for word; think directly in {ing}. "
         f"If the user switches language, switch with them. Code, commands and file names stay as they are.")
    if kod in USLUP:
        s += "\nSTYLE: " + USLUP[kod]
    if kod not in DILLER:
        s += (f"\nIf you are less fluent in {ing}, still answer in {ing}: use simple, correct, common words and short sentences, "
              f"in {ing}'s own writing system, and do not drift into another language.")
    if cumle:
        s += "\n" + cumle
    return s


_ADLAR = None


def kod_coz(s):
    """'ingilizce', 'english', 'en', 'Deutsch', 'almanca', 'japonca'... -> dil kodu (yoksa None)."""
    global _ADLAR
    s = (s or "").strip().lower().translate(str.maketrans("İIı", "iii"))
    if not s:
        return None
    if _ADLAR is None:
        _ADLAR = {}
        for k, (yerel, tr, en, *_ ) in DILLER.items():
            for a in (k.lower(), yerel, tr, en):
                _ADLAR[a.lower().translate(str.maketrans("İIı", "iii"))] = k
        _ADLAR.update({"azerice": "az", "azeri": "az", "hollandaca": "nl", "çince": "zh", "cince": "zh", "chinese": "zh",
                       "tagalog": "tl", "tagalogca": "tl", "farsi": "fa", "kurmanci": "ku", "kurdish": "ku", "ingilizce": "en",
                       "turkce": "tr", "türkce": "tr", "almanca": "de", "fransizca": "fr", "ispanyolca": "es", "rusca": "ru",
                       "arapca": "ar", "japonca": "ja", "korece": "ko", "italyanca": "it", "portekizce": "pt", "yunanca": "el"})
    if s in _ADLAR:
        return _ADLAR[s]
    for a, k in _ADLAR.items():
        if len(s) >= 3 and a.startswith(s):
            return k
    return dunya.bul(s)  # all other living languages (Babel / Unicode CLDR)


def liste_metni():
    return ", ".join(f"{k}={v[1]}" for k, v in DILLER.items())


# ------------------------------------------------------------------ dil bekçisi
_CEVIRI = re.compile(r"çevir|cevir|tercüme|tercume|translat|übersetz|tradu|перев|翻译|翻訳|번역|ترجم|"
                     r"\b(?:in|into|auf|en|na|в|на)\s+\w+|(?:ingilizce|almanca|fransızca|ispanyolca|italyanca|portekizce|rusça|arapça|japonca|çince|korece|english|german|french|spanish|italian|portuguese|russian|arabic|japanese|chinese|korean|turkish)\b", re.I)


def kayma_var_mi(cevap, hedef, istek=""):
    """Model hedef dilden başka bir dile kaydıysa True. Çeviri isteklerinde ve kısa/kod ağırlıklı cevaplarda False."""
    if not cevap or not hedef or hedef not in DILLER or _CEVIRI.search(istek or ""):
        return False
    duz = _TEMIZLE.sub(" ", cevap)
    if len(_SOZ.findall(duz)) < 8:
        return False
    kod, guven = tespit(duz)
    if not kod or kod == hedef or guven < 0.45:
        return False
    if {kod, hedef} <= {"zh", "zh-TW"} or {kod, hedef} <= {"no", "da", "sv"} or {kod, hedef} <= {"hr", "sr", "sl"} \
            or {kod, hedef} <= {"id", "ms"} or {kod, hedef} <= {"cs", "sk"} or {kod, hedef} <= {"es", "ca", "pt", "it"}:
        return False
    return True


def ddg_bolge(kod):
    """DuckDuckGo arama bölgesi."""
    return {"tr": "tr-tr", "en": "wt-wt", "de": "de-de", "fr": "fr-fr", "es": "es-es", "it": "it-it", "pt": "br-pt",
            "nl": "nl-nl", "pl": "pl-pl", "ru": "ru-ru", "uk": "ua-uk", "ar": "xa-ar", "ja": "jp-jp", "ko": "kr-kr",
            "zh": "cn-zh", "zh-TW": "tw-tzh", "sv": "se-sv", "no": "no-no", "da": "dk-da", "fi": "fi-fi", "el": "gr-el",
            "cs": "cz-cs", "ro": "ro-ro", "hu": "hu-hu", "he": "il-he", "vi": "vn-vi", "th": "th-th", "id": "id-id",
            "hi": "in-en", "bg": "bg-bg", "hr": "hr-hr", "sk": "sk-sk", "sl": "sl-sl", "et": "ee-et", "lt": "lt-lt",
            "lv": "lv-lv", "ms": "my-en", "tl": "ph-tl", "ca": "ct-ca"}.get(kod, "wt-wt")
