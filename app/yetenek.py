"""Yetenek (skill) sistemi: <klasör>/SKILL.md. Claude Skills biçimiyle uyumludur.
Yetenekler kurulum sırasında otomatik iner (Anthropic'in resmî yetenekleri + oyun/web motoru yetenekleri);
zaten kurulu olanlar yeniden indirilmez. Kullanıcı komutu yoktur: isteğe uyan yetenek kendiliğinden seçilir."""
import os
import re
import shutil
import zipfile
import tempfile
import urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
YETENEK_DIZIN = os.path.join(KOK, "yetenekler")
_TR = str.maketrans("İIĞÜŞÖÇ", "iığüşöç")
SINIR = 2800  # küçük modellerin bağlamı taşmasın; geri kalanı <oku> ile okunur

# ----------------------------------------------------------------------------- indirme kaynakları
# (zip adresi, zip içindeki ön ek, grup alt klasörleri (None = doğrudan), yetenek adları)
ANTHROPIC = ("https://codeload.github.com/anthropics/skills/zip/refs/heads/main", "skills", None, [
    "frontend-design", "web-artifacts-builder", "canvas-design", "algorithmic-art", "theme-factory", "brand-guidelines",
    "webapp-testing", "mcp-builder", "doc-coauthoring", "docx", "pdf", "pptx", "xlsx", "skill-creator", "internal-comms",
])
OYUN = ("https://codeload.github.com/gamedev-skills/awesome-gamedev-agent-skills/zip/refs/heads/main", "skills", {
    "disciplines": ["game-feel", "game-ui-ux", "audio-design", "camera-systems", "input-systems", "physics-tuning", "game-ai",
                    "ai-behavior-trees-utility-ai", "level-design", "procedural-gen", "performance-optimization", "save-systems",
                    "dialogue-systems", "shader-programming", "create-game-assets"],
    "genres": ["fps-shooter", "platformer", "puzzle", "roguelike", "rpg", "tower-defense", "card-game", "survival-crafting", "visual-novel"],
    "web-engines": ["threejs-scene-setup", "threejs-materials-lighting", "threejs-gltf-loading", "phaser-core", "phaser-arcade-physics", "pixijs-rendering"],
    "workflows": ["prototype-fast", "game-jam", "itch-publish", "game-docs"],
    "other-engines": ["pygame-core", "love2d-core"],
}, None)
KAYNAKLAR = [ANTHROPIC, OYUN]

# İngilizce yeteneklere Türkçe tetik kelimeler (küçük model aracı çağırmayı unutabildiği için otomatik seçim)
ANAHTAR_TR = {
    "frontend-design": "tasarım, arayüz, site yap, web sitesi, landing, sayfa, ui, ux, görsel, portfolyo, panel, dashboard",
    "web-artifacts-builder": "react, tailwind, shadcn, karmaşık arayüz, web uygulaması, bileşen",
    "canvas-design": "poster, afiş, görsel tasarım, logo, kapak, flyer, png, sanat",
    "algorithmic-art": "üretken sanat, p5, parçacık, akış alanı, generative, sanat kodu",
    "theme-factory": "tema, renk paleti, renk şeması, yazı tipi, font, stil",
    "brand-guidelines": "marka, kurumsal kimlik, marka renkleri, marka rehberi",
    "webapp-testing": "web testi, playwright, ekran görüntüsü, arayüz testi, tarayıcı testi",
    "mcp-builder": "mcp, mcp sunucusu, araç sunucusu",
    "doc-coauthoring": "dokümantasyon, teknik doküman, öneri belgesi, şartname, spec, rfc, readme",
    "docx": "word, docx, dilekçe, rapor yaz, mektup, özgeçmiş, cv",
    "pdf": "pdf, pdf oluştur, pdf birleştir, pdf oku",
    "pptx": "powerpoint, pptx, sunum, slayt",
    "xlsx": "excel, xlsx, tablo, hesap tablosu, csv, bütçe",
    "skill-creator": "yetenek oluştur, skill yaz",
    "internal-comms": "duyuru, durum raporu, bülten, olay raporu, iç iletişim",
    "game-feel": "oyun hissi, juice, ekran sarsıntısı, vuruş hissi, titreşim, çarpma efekti",
    "game-ui-ux": "oyun arayüzü, hud, menü, oyun menüsü, can barı, skor tablosu",
    "audio-design": "oyun sesi, ses efekti, müzik, webaudio, ses tasarımı",
    "camera-systems": "kamera, kamera takibi, birinci şahıs kamera, oyun kamerası",
    "input-systems": "klavye, fare, joystick, dokunmatik kontrol, oyun kontrolü, tuş atama, gamepad",
    "physics-tuning": "fizik, zıplama, yer çekimi, çarpışma, hareket hissi, sürtünme",
    "game-ai": "düşman yapay zekası, bot, npc, takip, devriye, düşman ai",
    "ai-behavior-trees-utility-ai": "davranış ağacı, durum makinesi, karar verme, npc davranışı",
    "level-design": "seviye tasarımı, bölüm tasarımı, harita tasarımı, level",
    "procedural-gen": "rastgele harita, prosedürel, rastgele üretim, dungeon üret, arazi üret",
    "performance-optimization": "fps düşük, yavaş, optimizasyon, donuyor, kasıyor, performans",
    "save-systems": "kayıt sistemi, oyun kaydet, kayıt dosyası, ilerleme kaydı, savegame",
    "dialogue-systems": "diyalog, konuşma sistemi, npc konuşma, görev metni, hikâye",
    "shader-programming": "shader, glsl, efekt, ışık efekti, post process",
    "create-game-assets": "oyun görseli, sprite, piksel sanat, oyun varlığı, doku, ikon",
    "fps-shooter": "fps, nişancı, silah, tüfek, nişan, düşman vur, birinci şahıs, shooter, çatışma",
    "platformer": "platform oyunu, zıplama oyunu, mario, platformer, koş zıpla",
    "puzzle": "bulmaca, puzzle, eşleştirme, zeka oyunu",
    "roguelike": "roguelike, rogue, zindan, dungeon, rastgele bölüm",
    "rpg": "rpg, rol yapma, envanter, görev sistemi, karakter geliştirme, seviye atlama",
    "tower-defense": "kule savunma, tower defense, dalga, savunma oyunu",
    "card-game": "kart oyunu, iskambil, deste, kart",
    "survival-crafting": "hayatta kalma, survival, üretim, crafting, inşa, açlık, envanter",
    "visual-novel": "görsel roman, hikâye oyunu, diyalog oyunu, visual novel",
    "threejs-scene-setup": "three.js, threejs, 3d, 3 boyutlu, sahne, kamera, webgl, 3d oyun, 3d site",
    "threejs-materials-lighting": "malzeme, ışıklandırma, gölge, ışık, three.js ışık, parlaklık",
    "threejs-gltf-loading": "gltf, glb, 3d model, model yükle, animasyonlu model",
    "phaser-core": "phaser, 2d oyun, html5 oyun, tarayıcı oyunu, canvas oyun, sprite",
    "phaser-arcade-physics": "phaser fizik, arcade physics, çarpışma, platform fiziği",
    "pixijs-rendering": "pixi, pixijs, 2d render, parçacık efekti, webgl 2d",
    "prototype-fast": "prototip, hızlı oyun, oyun yap, oyun fikri, mini oyun, oyun yaz, oyun geliştir",
    "game-jam": "game jam, oyun yarışması, 48 saat oyun",
    "itch-publish": "itch.io, oyun yayınla, oyunu yayınla, oyun sat",
    "game-docs": "oyun tasarım belgesi, gdd, oyun dokümanı",
    "pygame-core": "pygame, python oyun, python ile oyun",
    "love2d-core": "love2d, lua oyun, lua ile oyun",
}


# ----------------------------------------------------------------------------- okuma
def _oku(yol):
    with open(yol, encoding="utf-8", errors="ignore") as f:
        ham = f.read()
    meta, govde = {}, ham
    m = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n?(.*)$", ham, re.S)
    if m:
        govde = m.group(2)
        satirlar = m.group(1).splitlines()
        i = 0
        while i < len(satirlar):
            k, ayrac, v = satirlar[i].partition(":")
            i += 1
            if not ayrac or k.startswith((" ", "\t")):
                continue
            v = v.strip()
            if v in (">", "|", ">-", "|-", ">+", "|+"):  # YAML blok metni: girintili satırları birleştir
                parca = []
                while i < len(satirlar) and (not satirlar[i].strip() or satirlar[i].startswith((" ", "\t"))):
                    parca.append(satirlar[i].strip())
                    i += 1
                v = " ".join(p for p in parca if p)
            meta[k.strip()] = v.strip().strip("\"'")
    return meta, govde.strip()


def listele(durum_dizin=None):
    """-> {ad: {aciklama, anahtar[], govde, dizin}}; durum klasöründekiler (kullanıcınınkiler) yerleşikleri ezer."""
    out = {}
    koklar = [YETENEK_DIZIN] + ([os.path.join(durum_dizin, "yetenekler")] if durum_dizin else [])
    for kok in koklar:
        if not os.path.isdir(kok):
            continue
        for d in sorted(os.listdir(kok)):
            yol = os.path.join(kok, d, "SKILL.md")
            if d.startswith(".") or not os.path.isfile(yol):
                continue
            meta, govde = _oku(yol)
            ad = meta.get("name") or d
            ham = meta.get("anahtar") or ANAHTAR_TR.get(ad, "")
            anahtar = [a.strip() for a in ham.split(",") if a.strip()]
            out[ad] = {"aciklama": meta.get("description", ""), "anahtar": anahtar, "govde": govde, "dizin": os.path.join(kok, d)}
    return out


def metin(durum_dizin, ad):
    """Bir ya da virgülle ayrılmış birkaç yeteneğin talimatını (sınırlı uzunlukta) döndürür."""
    tum = listele(durum_dizin)
    adlar = [a.strip() for a in ad.split(",") if a.strip()]
    parcalar = []
    for a in adlar:
        y = tum.get(a)
        if not y:
            parcalar.append(f"[hata] yetenek yok: {a}")
            continue
        s = y["govde"][:SINIR // len(adlar)]
        if len(y["govde"]) > len(s):
            s += f"\n...(devamı: <oku yol=\"{os.path.join(y['dizin'], 'SKILL.md')}\"/>)"
        parcalar.append(f"YETENEK '{a}' (klasörü: {y['dizin']}):\n{s}")
    return "\n\n".join(parcalar)


def eslesen(durum_dizin, istek):
    """İsteğe en çok uyan (en fazla 2) yetenek adı, virgülle birleşik; yoksa None."""
    t = (istek or "").translate(_TR).lower()
    puanlar = []
    for ad, y in listele(durum_dizin).items():
        p = sum(1 for a in y["anahtar"]
                if re.search(r"(?<!\w)" + re.escape(a.translate(_TR).lower()) + (r"(?!\w)" if len(a) <= 4 else ""), t))
        if p:
            puanlar.append((p, ad))
    if not puanlar:
        return None
    puanlar.sort(key=lambda x: (-x[0], x[1]))
    secim = [puanlar[0][1]]
    if len(puanlar) > 1 and puanlar[1][0] >= max(1, puanlar[0][0] // 2):
        secim.append(puanlar[1][1])
    return ",".join(secim)


# ----------------------------------------------------------------------------- kurulum sırasında indirme
def kurulu_mu(ad):
    return os.path.isfile(os.path.join(YETENEK_DIZIN, ad, "SKILL.md"))


def eksikler():
    """İnmesi gereken (henüz kurulu olmayan) yetenekleri döndürür: [(kaynak, {ad: zip içi alt yol})]."""
    sonuc = []
    for url, on_ek, gruplar, adlar in KAYNAKLAR:
        hedef = {}
        if gruplar:
            for g, liste in gruplar.items():
                hedef.update({a: f"{on_ek}/{g}/{a}" for a in liste if not kurulu_mu(a)})
        else:
            hedef = {a: f"{on_ek}/{a}" for a in adlar if not kurulu_mu(a)}
        if hedef:
            sonuc.append((url, hedef))
    return sonuc


def _zip_indir(url, hedef_dosya, deneme=3):
    son = None
    for _ in range(deneme):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "IOBOR AI"}), timeout=60) as r, \
                    open(hedef_dosya, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            return
        except Exception as e:  # noqa
            son = e
    raise RuntimeError(f"indirilemedi: {son}")


def eksikleri_indir(log=lambda m: None):
    """Kurulu olmayan yetenekleri indirir; kurulu olanlara dokunmaz. Eksik yoksa ağa hiç çıkmaz. Dönen: yeni kurulan sayısı."""
    yeni = 0
    for url, hedef in eksikler():
        try:
            os.makedirs(YETENEK_DIZIN, exist_ok=True)
            with tempfile.TemporaryDirectory() as gecici:
                z = os.path.join(gecici, "kaynak.zip")
                _zip_indir(url, z)
                with zipfile.ZipFile(z) as zf:
                    isimler = zf.namelist()
                    kok = isimler[0].split("/")[0]
                    for ad, alt in hedef.items():
                        onek = f"{kok}/{alt}/"
                        uyan = [n for n in isimler if n.startswith(onek) and ".." not in n.split("/")]
                        if not any(n == onek + "SKILL.md" for n in uyan):
                            log(f"{ad}: kaynakta bulunamadı")
                            continue
                        gec = os.path.join(YETENEK_DIZIN, f".indiriliyor-{ad}")
                        shutil.rmtree(gec, ignore_errors=True)
                        for n in uyan:
                            rel = n[len(onek):]
                            if not rel:
                                continue
                            tam = os.path.join(gec, *rel.split("/"))
                            if n.endswith("/"):
                                os.makedirs(tam, exist_ok=True)
                            else:
                                os.makedirs(os.path.dirname(tam), exist_ok=True)
                                with zf.open(n) as src, open(tam, "wb") as dst:
                                    shutil.copyfileobj(src, dst)
                        son = os.path.join(YETENEK_DIZIN, ad)
                        shutil.rmtree(son, ignore_errors=True)
                        os.replace(gec, son)  # yarım indirilmiş yetenek asla listelenmez
                        yeni += 1
        except Exception as e:  # noqa
            log(f"yetenek indirme hatası ({url.split('/')[4]}): {e}")
    return yeni
