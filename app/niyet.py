"""Intent analysis: decides what the user wants before the model is called.

analiz(text, ajan_devam=False) -> Niyet(tur, guven, neden)
  tur:  "hesap"   pure arithmetic        -> answered instantly by the calculator
        "ajan"    create / edit / run things on the computer (files, sites, documents, code, commands)
        "web"     needs fresh information from the internet (news, prices, weather, "latest")
        "sohbet"  everything else (questions, explanations, writing, translation, chat)
Multilingual keyword scoring with negative rules, so that "what is a PDF?" is a question and "make a PDF" is an action.
"""
import re
import difflib
from dataclasses import dataclass

import hesap

_FOLD = str.maketrans("İIĞÜŞÖÇığüşöç", "iigusocigusoc")


@dataclass
class Niyet:
    tur: str
    guven: float
    neden: str = ""


def _n(s):
    return (s or "").translate(_FOLD).lower()


# ------------------------------------------------------------------ pure arithmetic
_MATEMATIK = re.compile(r"^[\d\s+\-*/^%().,x×÷:=?]+$")
_HESAP_SOZ = re.compile(r"^(?:calc(?:ulate)?|hesapla|compute|berechne|calcule|calcula|вычисли)\s*[:\-]?\s*(.+)$", re.I)


def hesap_ifadesi(g):
    """Metin yalnızca bir aritmetik ifadeyse (ya da 'calculate ...' ise) ifadeyi döndürür, değilse None."""
    t = (g or "").strip().rstrip("?= ").strip()
    m = _HESAP_SOZ.match(t)
    if m:
        t = m.group(1).strip()
    if len(t) < 3 or len(t) > 200 or not _MATEMATIK.match(t):
        return None
    if not re.search(r"\d\s*[-+*/^%x×÷:]\s*\(?\s*\d|\d\s*%|\(.*\d.*\)\s*[*/^]", t):
        return None
    return t


_BULANIK = ("dosya", "klasor", "proje", "masaustu", "olustur", "hazirla", "duzenle", "calistir", "uygulama", "kutuphane")


# ------------------------------------------------------------------ action verbs and objects
_FIIL = (
    r"(?:create|make|build|write|generate|save|run|compile|install|delete|remove|rename|move|copy|open|edit|fix|refactor|deploy|"
    r"set up|setup|convert|export|scaffold|code|program|develop|design|draft|prepare|update|add|download|"
    r"olustur|yap|yaz|hazirla|kaydet|calistir|derle|kur|sil|tasi|kopyala|ac|duzenle|duzelt|degistir|ekle|guncelle|indir|"
    r"cevir|donustur|kodla|tasarla|"
    r"erstelle|erstell|schreibe|baue|programmiere|speichere|installiere|lösche|"
    r"cree|crée|creer|créer|ecris|écris|construis|installe|"
    r"crea|crear|escribe|construye|guarda|instala|"
    r"crie|escreva|salve|instale|"
    r"создай|напиши|сделай|построй|установи|сохрани|"
    r"أنشئ|انشئ|اكتب|ابن|"
    r"作成|作って|书写|创建|写|做|만들어|작성|yarat|yaz)"
)
_NESNE = (
    r"(?:files?|folders?|director(?:y|ies)|projects?|apps?|applications?|web\s*sites?|websites?|sites?|pages?|landing|scripts?|"
    r"programs?|games?|bots?|apis?|documents?|docs?|reports?|presentations?|slides|spreadsheets?|excel|word|pdf|pptx|docx|xlsx|"
    r"cv|resume|readme|dockerfile|server|backend|frontend|dashboard|tool|cli|extension|plugin|package|library|database|schema|"
    r"dosya|klasor|dizin|proje|uygulama|site|sayfa|oyun|bot|belge|rapor|sunum|tablo|dilekce|ozgecmis|sistem|arayuz|program|"
    r"datei|ordner|webseite|projekt|anwendung|bericht|"
    r"fichier|dossier|site web|projet|programme|rapport|"
    r"archivo|carpeta|sitio|proyecto|programa|informe|"
    r"arquivo|pasta|projeto|relatorio|"
    r"файл|папк|сайт|проект|скрипт|программ|документ|"
    r"ملف|مجلد|موقع|مشروع|文件|网站|项目|ファイル|サイト|파일|웹사이트|프로젝트)"
)
_ESLESME = re.compile(rf"\b{_FIIL}\w{{0,6}}\b.{{0,60}}?\b{_NESNE}\w{{0,8}}|\b{_NESNE}\w{{0,8}}\b.{{0,40}}?\b{_FIIL}\w{{0,6}}\b", re.I)

# strong, unambiguous action signals
_GUCLU = re.compile(
    r"\b(?:on|to|in) (?:my|the) (?:desktop|documents|downloads)\b|\b(?:masaustu|belgeler|indirilenler)\b|"
    r"\b(?:fastapi|flask|express|react|vite|electron|pygame|tkinter|django|next\.?js|vue|svelte|node\.?js|discord bot|telegram bot)\b|"
    r"\bgit\s+(?:init|clone|add|commit|push|pull|status|log|diff|branch|checkout|merge|reset|stash)\b|"
    r"\b(?:pip|npm|pnpm|yarn|uv|cargo|winget|apt|brew)\s+(?:install|add|run|build|test|init)\b|"
    r"\b(?:pytest|unittest|cmake|msbuild|gcc|g\+\+|clang|rustc|javac|dotnet)\b|"
    r"\.(?:py|js|ts|jsx|tsx|html|css|c|cpp|h|rs|go|java|cs|sh|bat|ps1|json|yaml|yml|toml|sql|md|docx|xlsx|pptx|pdf)\b|"
    r"\b(?:dosyayi|klasoru|projeyi|siteyi|belgeyi|dosyalari)\b|"
    r"\b(?:sistem bilgi|bilgisayarim|kurulu mu|yuklu mu|installed on my)\b|"
    r"\bkod(?:u|lari|larini)?\s+(?:calistir|derle|test et|duzelt|incele)|\b(?:run|compile|test|debug) (?:the|my|this) (?:code|program|script)\b",
    re.I,
)

# questions about a topic are NOT actions, unless a strong signal is present
_SORU = re.compile(
    r"^\s*(?:what(?:'s| is| are| does)?|who|why|how (?:does|do|is|are|can|come)|when|where|which|explain|define|describe|tell me|"
    r"nedir|nelerdir|nasil (?:calisir|olur|yapilir mi)|neden|niye|kimdir|ne demek|anlat|acikla|"
    r"was ist|wie funktioniert|warum|qu'est|pourquoi|comment fonctionne|que es|por que|como funciona|что такое|почему|"
    r"ما هو|لماذا|什么是|为什么|とは|なぜ|무엇|왜)\b",
    re.I,
)

# needs fresh information from the internet
_WEB = re.compile(
    r"\b(?:today|tonight|tomorrow|yesterday|this week|right now|currently|latest|newest|recent|breaking|news|weather|forecast|"
    r"price of|stock|exchange rate|score|who won|release date|current|up to date|"
    r"bugun|simdi|su an|dun|yarin|bu hafta|son dakika|haber|hava durumu|guncel|en son|fiyat|kur\b|dolar|euro|altin|borsa|mac sonucu|"
    r"kim kazandi|cikis tarihi|"
    r"heute|aktuell|nachrichten|wetter|aujourd'hui|actualit|meteo|météo|hoy|noticias|clima|сегодня|новости|погода|"
    r"今日|今天|新闻|天气|ニュース|天気|오늘|뉴스|날씨|اليوم|أخبار|طقس)\b|"
    r"(?:search|look up|google|find out|araştır|arastir|internette ara|webde ara)\b.{0,40}",
    re.I,
)
# a request that explicitly wants fresh facts, but not a coding / creative task
_WEB_ENGEL = re.compile(r"\b(?:write|yaz|code|kod|poem|siir|story|hikaye|essay|speech|letter|mektup|translate|cevir|app|site)\b", re.I)


def analiz(g, ajan_devam=False):
    ham = (g or "").strip()
    if not ham:
        return Niyet("sohbet", 1.0, "empty")
    ifade = hesap_ifadesi(ham)
    if ifade:
        try:
            hesap.hesapla(ifade)
            return Niyet("hesap", 0.98, ifade)
        except Exception:
            pass
    t = _n(ham)

    guclu = bool(_GUCLU.search(t))
    eylem = bool(_ESLESME.search(t))
    soru = bool(_SORU.match(t)) or (t.endswith("?") and not eylem)

    if guclu and not soru:
        return Niyet("ajan", 0.9, "strong signal")
    if guclu and soru and eylem:
        return Niyet("ajan", 0.7, "question with action")
    if eylem and not soru:
        return Niyet("ajan", 0.85 if len(t) > 12 else 0.6, "action verb + object")
    if eylem and soru:
        return Niyet("ajan", 0.55, "ambiguous: question + action")

    if _WEB.search(t) and not _WEB_ENGEL.search(t) and len(t) < 240:
        return Niyet("web", 0.75, "fresh information")

    if ajan_devam and re.search(
            r"\b(?:do it|go ahead|continue|fix|update|run|try|yap(?:sana)?|devam|dene|duzelt|ekle|sil|degistir|olsun|hadi|"
            r"mach|weiter|fais|haz|сделай|продолжай)\b", t):
        return Niyet("ajan", 0.7, "follow-up")
    # typos: "porje", "klaösr", "masausutnde" ...
    if not soru:
        for w in re.findall(r"[a-z]{5,}", t):
            for h in _BULANIK:
                if difflib.SequenceMatcher(None, w, h).ratio() >= 0.8 and w != h[:len(w)]:
                    return Niyet("ajan", 0.5, f"typo of {h}")
    return Niyet("sohbet", 0.8, "conversation")
