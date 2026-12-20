"""IOBOR AI belge motoru: markdown benzeri metinden profesyonel Word / PDF / PowerPoint / Excel / HTML / MD / TXT / CSV üretir.
Ay temalı kurumsal tasarım (gece siyahı, mavi, beyaz). Kütüphaneler ilk kullanımda otomatik kurulur.

Desteklenen yazım (hepsi isteğe bağlı):
  ---                                  <- en başta: KAPAK SAYFASI bilgileri
  baslik: Yıllık Faaliyet Raporu
  altbaslik: 2026 değerlendirmesi
  yazar: Ahmet Yılmaz
  kurum: Acme Inc.
  tarih: 17.12.2026
  icindekiler: evet                    <- içindekiler tablosu (4+ ana başlıkta kendiliğinden)
  ---
  # Başlık / ## Alt başlık, paragraflar, **kalın**, *italik*, `kod`, listeler, > alıntı, tablolar, ```kod blokları```
  ![Açıklama](resim.png)               <- resim
  ```grafik                            <- GRAFİK (Excel/PowerPoint'te yerel grafik, diğerlerinde görsel)
  tur: bar | cizgi | pasta | alan
  baslik: Aylık satış
  | Ay | 2025 | 2026 |
  | Ocak | 120 | 150 |
  ```
  Not: ...                             <- PowerPoint'te konuşmacı notu
  ---                                  <- PowerPoint'te yeni slayt
"""
import os
import re
import sys
import csv
import io
import base64
import random
import tempfile
import html as _html
import datetime
import subprocess
import importlib

PAKET = {
    "docx": "python-docx",
    "fpdf": "fpdf2>=2.7.6",
    "pptx": "python-pptx",
    "openpyxl": "openpyxl",
    "pypdf": "pypdf",
    "uharfbuzz": "uharfbuzz",
    "matplotlib": "matplotlib",
}

DIL = "tr"   # ajan, belge yazmadan önce kullanıcının dilini buraya koyar
TABAN = "."  # göreli resim yolları için belge klasörü
RTL = {"ar", "fa", "ur", "he"}

# ------------------------------------------------------------------ IOBOR ay teması
TEMA = dict(
    gece="0B1220",      # gece siyahı
    lacivert="0F1E3A",  # başlık ve tablo başlığı
    mavi="2F7AF0",      # vurgu
    acik="78B2FF",      # ay ışığı mavisi
    zemin="F4F8FF",     # açık zemin
    satir="EAF2FF",     # tablo zebra satırı
    metin="1E293B",
    gri="64748B",
    kenar="D6E2F5",
    kod="0F172A",
    ay="F0F5FF",
)
SERI_RENK = ["2F7AF0", "0F1E3A", "78B2FF", "94A3B8", "1D4ED8", "BFD7FF", "334155", "60A5FA"]
ETIKET = {
    "tr": ("İçindekiler", "Şekil"), "en": ("Contents", "Figure"), "de": ("Inhalt", "Abbildung"), "fr": ("Sommaire", "Figure"),
    "es": ("Índice", "Figura"), "it": ("Indice", "Figura"), "pt": ("Sumário", "Figura"), "nl": ("Inhoud", "Figuur"),
    "ru": ("Содержание", "Рисунок"), "uk": ("Зміст", "Рисунок"), "ar": ("المحتويات", "شكل"), "az": ("Mündəricat", "Şəkil"),
    "ja": ("目次", "図"), "zh": ("目录", "图"), "ko": ("목차", "그림"), "pl": ("Spis treści", "Rysunek"),
}


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _etiket(i):
    return ETIKET.get(DIL, ETIKET["en"] if DIL != "tr" else ETIKET["tr"])[i]


_DENENDI = set()


def gerek(modul):
    try:
        return importlib.import_module(modul)
    except ImportError:
        if modul in _DENENDI:
            raise RuntimeError(f"{PAKET[modul]} kurulamadı (daha önce denendi; interneti kontrol edip yeniden başlat)")
        _DENENDI.add(modul)
        r = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", PAKET[modul]],
            capture_output=True,
            text=True,
            errors="ignore",
        )
        importlib.invalidate_caches()
        try:
            return importlib.import_module(modul)
        except ImportError:
            raise RuntimeError(f"{PAKET[modul]} kurulamadı: {(r.stderr or '')[-200:]}")


def _temiz(s):
    s = re.sub(r"\*\*(.*?)\*\*", r"\1", s)
    s = re.sub(r"__(.*?)__", r"\1", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", s)
    return s.replace("`", "").strip()


# ------------------------------------------------------------------ ayrıştırma
_ANAHTAR = {"baslik": "baslik", "title": "baslik", "altbaslik": "altbaslik", "alt_baslik": "altbaslik", "subtitle": "altbaslik",
            "yazar": "yazar", "author": "yazar", "hazirlayan": "yazar", "kurum": "kurum", "sirket": "kurum", "company": "kurum",
            "organization": "kurum", "tarih": "tarih", "date": "tarih", "icindekiler": "icindekiler", "toc": "icindekiler",
            "kapak": "kapak", "cover": "kapak"}


def _norm(k):
    return (k.strip().lower().replace("ı", "i").replace("ç", "c").replace("ğ", "g").replace("ö", "o").replace("ş", "s")
            .replace("ü", "u").replace("İ", "i").replace(" ", "_").replace("-", "_"))


def on_bilgi(md):
    """En baştaki '--- anahtar: değer ---' bloğunu (kapak bilgileri) ayırır. -> (meta, kalan_md)"""
    m = re.match(r"^\s*---[ \t]*\r?\n((?:[ \t]*[^\n:]{2,24}:[^\n]*\r?\n)+)[ \t]*---[ \t]*(?:\r?\n|$)", md)
    if not m:
        return {}, md
    meta = {}
    for satir in m.group(1).splitlines():
        k, _, v = satir.partition(":")
        k = _ANAHTAR.get(_norm(k))
        if k:
            meta[k] = v.strip().strip("\"'")
    if not meta:
        return {}, md
    return meta, md[m.end():]


def _evet(v):
    return str(v or "").strip().lower() in ("evet", "true", "1", "yes", "var", "acik", "açık", "on")


def _grafik_coz(satirlar):
    tur, baslik, rows = "bar", "", []
    for ham in satirlar:
        s = ham.strip()
        if not s:
            continue
        m = re.match(r"^(t[uü]r|type|tip|ba[sş]l[iı]k|title)\s*:\s*(.*)$", s, re.I)
        if m:
            if _norm(m.group(1)) in ("tur", "type", "tip"):
                tur = m.group(2).strip().lower()
            else:
                baslik = m.group(2).strip()
            continue
        if s.startswith("|"):
            c = [x.strip() for x in s.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
                continue
            rows.append(c)
        else:
            ayrac = "\t" if "\t" in s else ";" if ";" in s else ","
            rows.append([x.strip() for x in s.split(ayrac)])
    t = _norm(tur)
    tur = ("pie" if any(x in t for x in ("pasta", "pie", "daire", "halka", "donut")) else
           "line" if any(x in t for x in ("cizgi", "line", "trend")) else
           "area" if any(x in t for x in ("alan", "area")) else
           "barh" if any(x in t for x in ("yatay", "barh", "horizontal")) else "bar")
    return tur, baslik, rows


def bloklar(md):
    """('h',seviye,metin) ('p',metin) ('li',girinti,metin,numarali) ('tablo',satirlar) ('code',dil,kod) ('quote',metin) ('hr',)
    ('img',aciklama,yol) ('grafik',tur,baslik,satirlar)"""
    out, lines, i = [], md.strip("\n").splitlines(), 0
    ozel = r"^(#{1,6}\s|\s*```|\s*>\s?|\s*([-*•]|\d+[.)])\s|\s*\||\s*(-{3,}|\*{3,})\s*$|\s*!\[)"
    while i < len(lines):
        s = lines[i].rstrip()
        if not s.strip():
            i += 1
            continue
        if s.lstrip().startswith("```"):
            dil = s.lstrip()[3:].strip()
            i += 1
            kod = []
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                kod.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            if _norm(dil) in ("grafik", "chart", "graph", "grafik_bar", "diagram"):
                g = _grafik_coz(kod)
                if len(g[2]) >= 2:
                    out.append(("grafik",) + g)
                    continue
            out.append(("code", dil, "\n".join(kod)))
            continue
        m = re.match(r"^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$", s)
        if m:
            out.append(("img", m.group(1).strip(), m.group(2).strip().strip("<>\"'")))
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", s)
        if m:
            out.append(("h", len(m[1]), m[2].strip().rstrip("#").strip()))
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,})\s*$", s):
            out.append(("hr",))
            i += 1
            continue
        if s.lstrip().startswith(">"):
            q = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                q.append(lines[i].lstrip()[1:].strip())
                i += 1
            out.append(("quote", " ".join(q)))
            continue
        if s.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                c = [x.strip() for x in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", x) for x in c if x) or not any(c):
                    rows.append(c)
                i += 1
            out.append(("tablo", rows))
            continue
        m = re.match(r"^(\s*)([-*•]|\d+[.)])\s+(.*)", s)
        if m:
            out.append(("li", len(m[1]) // 2, m[3].strip(), m[2][0].isdigit()))
            i += 1
            continue
        par, i = [s.strip()], i + 1
        while i < len(lines) and lines[i].strip() and not re.match(ozel, lines[i]):
            par.append(lines[i].strip())
            i += 1
        out.append(("p", " ".join(par)))
    return out


def _resim_yolu(yol):
    if re.match(r"^https?://", yol):
        return None
    adaylar = [yol] if os.path.isabs(yol) else [os.path.join(TABAN, yol), os.path.join(os.getcwd(), yol)]
    for a in adaylar:
        if os.path.isfile(a):
            return a
    return None


def _sayi(s):
    if s is None:
        return None
    v, _ = _deger(str(s))
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"[^\d,.\-]", "", str(s))
    if re.search(r"\d,\d{1,2}$", t):
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def _grafik_veri(rows):
    """-> (kategoriler, [(seri_adı, değerler)])"""
    bas = rows[0]  # markdown tablolarında ilk satır her zaman başlıktır (ör. | Çeyrek | 2025 | 2026 |)
    n = max(len(r) for r in rows)
    veri = rows[1:]
    kat = [_temiz(r[0]) if r else "" for r in veri]
    seriler = []
    for j in range(1, n):
        ad = _temiz(bas[j]) if j < len(bas) and bas[j] else f"Seri {j}"
        seriler.append((ad, [(_sayi(r[j]) if j < len(r) else None) or 0.0 for r in veri]))
    return kat, seriler


def _grafik_png(tur, baslik, rows, en=8.0, boy=4.3):
    """matplotlib ile ay temalı grafik görseli. -> png yolu ya da None (kütüphane yoksa)."""
    try:
        gerek("matplotlib")
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return None
    kat, seriler = _grafik_veri(rows)
    if not seriler:
        return None
    renk = ["#" + c for c in SERI_RENK]
    fig, ax = plt.subplots(figsize=(en, boy), dpi=200)
    fig.patch.set_facecolor("white")
    if tur == "pie":
        degerler = [max(v, 0) for v in seriler[0][1]]
        ax.pie(degerler, labels=kat, colors=[renk[i % len(renk)] for i in range(len(kat))], autopct="%1.0f%%", startangle=90,
               pctdistance=0.78, wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2), textprops=dict(color="#1E293B"))
        ax.axis("equal")
    else:
        x = list(range(len(kat)))
        if tur in ("bar", "barh"):
            gen = 0.8 / len(seriler)
            for k, (ad, v) in enumerate(seriler):
                konum = [p - 0.4 + gen * (k + 0.5) for p in x]
                (ax.barh if tur == "barh" else ax.bar)(konum, v, gen * 0.92, label=ad, color=renk[k % len(renk)])
            (ax.set_yticks if tur == "barh" else ax.set_xticks)(x)
            (ax.set_yticklabels if tur == "barh" else ax.set_xticklabels)(kat)
        else:
            for k, (ad, v) in enumerate(seriler):
                ax.plot(x, v, marker="o", linewidth=2.6, markersize=6, label=ad, color=renk[k % len(renk)])
                if tur == "area":
                    ax.fill_between(x, v, alpha=0.18, color=renk[k % len(renk)])
            ax.set_xticks(x)
            ax.set_xticklabels(kat)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#CBD5E1")
        ax.tick_params(colors="#475569")
        ax.grid(axis="x" if tur == "barh" else "y", color="#E2E8F0", linewidth=0.9)
        ax.set_axisbelow(True)
        if len(kat) > 6 and tur != "barh":
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        if len(seriler) > 1:
            ax.legend(frameon=False)
    if baslik:
        ax.set_title(baslik, color="#0F1E3A", fontsize=13, fontweight="bold", loc="left", pad=12)
    fig.tight_layout()
    yol = tempfile.mktemp(suffix=".png", prefix="iobor_grafik_")
    fig.savefig(yol, facecolor="white")
    plt.close(fig)
    return yol


# ------------------------------------------------------------------ DOCX
def _runs(par, text):
    from docx.shared import Pt, RGBColor
    parca_re = re.compile(r"(\*\*.*?\*\*|`[^`]+`|\*[^*]+\*)")
    pos = 0
    for m in parca_re.finditer(text):
        if m.start() > pos:
            par.add_run(text[pos:m.start()])
        tok = m.group(0)
        if tok.startswith("**"):
            r = par.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("`"):
            r = par.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        else:
            r = par.add_run(tok[1:-1])
            r.italic = True
        pos = m.end()
    if pos < len(text):
        par.add_run(text[pos:])


def _docx_shading(cell, hex_color):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shd)


def _docx_cell_pad(cell, top=90, bottom=90, left=130, right=130):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for k, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{k}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _docx_alan(par, kod, yer_tutucu=""):
    """Word alanı (PAGE, NUMPAGES, TOC...) ekler."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    r = par.add_run()
    for tip, metin in (("begin", None), (None, kod), ("separate", None), ("t", yer_tutucu), ("end", None)):
        if tip in ("begin", "separate", "end"):
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tip)
        elif tip == "t":
            e = OxmlElement("w:t")
            e.text = metin
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = metin
        r._r.append(e)
    return r


def _docx_kenarsiz(tablo):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tblPr = tablo._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.append(b)


def _docx_kapak(d, meta):
    from docx.shared import Pt, RGBColor
    for _ in range(4):
        d.add_paragraph()
    p = d.add_paragraph()
    r = p.add_run("☾")
    r.font.size = Pt(60)
    r.font.color.rgb = RGBColor(*_rgb(TEMA["mavi"]))
    t = d.add_table(rows=1, cols=1)
    _docx_kenarsiz(t)
    c = t.cell(0, 0)
    _docx_shading(c, TEMA["gece"])
    _docx_cell_pad(c, 520, 520, 420, 420)
    p = c.paragraphs[0]
    r = p.add_run(meta.get("baslik", ""))
    r.bold = True
    r.font.size = Pt(30)
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    if meta.get("altbaslik"):
        p2 = c.add_paragraph()
        r = p2.add_run(meta["altbaslik"])
        r.font.size = Pt(15)
        r.font.color.rgb = RGBColor(*_rgb(TEMA["acik"]))
    for _ in range(9):
        d.add_paragraph()
    for anahtar in ("yazar", "kurum", "tarih"):
        if meta.get(anahtar):
            p = d.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(meta[anahtar])
            r.font.size = Pt(12 if anahtar == "yazar" else 11)
            r.bold = anahtar == "yazar"
            r.font.color.rgb = RGBColor(*_rgb(TEMA["lacivert"] if anahtar == "yazar" else TEMA["gri"]))
    d.add_page_break()


def docx_yaz(md, yol):
    docx_mod = gerek("docx")
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    meta, md = on_bilgi(md)
    bl = bloklar(md)
    kapak = bool(meta.get("baslik")) and not (meta.get("kapak") and not _evet(meta["kapak"]))
    ana_baslik = [b for b in bl if b[0] == "h" and b[1] <= 2]
    toc = _evet(meta.get("icindekiler")) or (len(ana_baslik) >= 6 and meta.get("icindekiler") is None)

    d = docx_mod.Document()
    for sec in d.sections:
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = kapak
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr = fp.add_run(f"☾ IOBOR AI  ·  {meta.get('tarih') or datetime.date.today().strftime('%d.%m.%Y')}  ·  ")
        fr.font.size = Pt(8.5)
        fr.font.color.rgb = RGBColor(*_rgb(TEMA["gri"]))
        for kod, ek in (("PAGE", " / "), ("NUMPAGES", "")):
            r = _docx_alan(fp, kod, "1")
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGBColor(*_rgb(TEMA["gri"]))
            if ek:
                x = fp.add_run(ek)
                x.font.size = Pt(8.5)
                x.font.color.rgb = RGBColor(*_rgb(TEMA["gri"]))
        if meta.get("kurum") or meta.get("baslik"):
            hp = sec.header.paragraphs[0]
            hr_ = hp.add_run(meta.get("kurum") or meta.get("baslik"))
            hr_.font.size = Pt(8.5)
            hr_.font.color.rgb = RGBColor(*_rgb(TEMA["acik"]))

    normal = d.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(*_rgb(TEMA["metin"]))
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    if DIL in RTL:
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    if kapak:
        _docx_kapak(d, meta)
    if toc:
        h = d.add_heading("", level=1)
        r = h.add_run(_etiket(0))
        r.font.color.rgb = RGBColor(*_rgb(TEMA["lacivert"]))
        _docx_alan(d.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "…")
        ayar = OxmlElement("w:updateFields")
        ayar.set(qn("w:val"), "true")
        d.settings.element.append(ayar)  # Word açılışta içindekileri günceller
        d.add_page_break()

    ilk_h = not kapak
    sekil = 0
    for b in bl:
        if b[0] == "h":
            lvl = 0 if (b[1] == 1 and ilk_h) else min(b[1], 4)
            ilk_h = False
            h = d.add_heading("", level=lvl)
            r = h.add_run(_temiz(b[2]))
            r.font.name = "Calibri"
            r.bold = True
            r.font.color.rgb = RGBColor(*_rgb(TEMA["lacivert"] if b[1] <= 2 else TEMA["mavi"]))
        elif b[0] == "p":
            _runs(d.add_paragraph(), b[1])
        elif b[0] == "li":
            p = d.add_paragraph(style="List Number" if b[3] else "List Bullet")
            p.paragraph_format.left_indent = Inches(0.25 + 0.22 * min(b[1], 3))
            _runs(p, b[2])
        elif b[0] == "quote":
            t = d.add_table(rows=1, cols=1)
            c = t.cell(0, 0)
            _docx_shading(c, TEMA["zemin"])
            _docx_cell_pad(c, 110, 110, 180, 140)
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run("❝ " + _temiz(b[1]))
            r.italic = True
            r.font.color.rgb = RGBColor(*_rgb(TEMA["lacivert"]))
            d.add_paragraph()
        elif b[0] == "code":
            t = d.add_table(rows=1, cols=1)
            c = t.cell(0, 0)
            _docx_shading(c, TEMA["kod"])
            _docx_cell_pad(c, 120, 120, 160, 160)
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(b[2])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
            d.add_paragraph()
        elif b[0] == "tablo" and b[1]:
            _docx_tablo(d, b[1])
        elif b[0] in ("img", "grafik"):
            yol_ = _resim_yolu(b[2]) if b[0] == "img" else _grafik_png(b[1], b[2], b[3])
            if not yol_:
                if b[0] == "grafik":
                    _docx_tablo(d, b[3])
                else:
                    _runs(d.add_paragraph(), f"[{b[1] or b[2]}]")
                continue
            try:
                d.add_picture(yol_, width=Inches(6.3))
                d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            except Exception:
                _runs(d.add_paragraph(), f"[{b[1]}]")
                continue
            aciklama = b[1] if b[0] == "img" else b[2]
            if aciklama:
                sekil += 1
                p = d.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = p.add_run(f"{_etiket(1)} {sekil}. {aciklama}")
                r.italic = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(*_rgb(TEMA["gri"]))
        elif b[0] == "hr":
            p = d.add_paragraph()
            r = p.add_run("─" * 56)
            r.font.color.rgb = RGBColor(*_rgb(TEMA["kenar"]))
    d.save(yol)


def _docx_tablo(d, rows):
    from docx.shared import Pt, RGBColor
    n = max(len(r) for r in rows)
    t = d.add_table(rows=len(rows), cols=n)
    t.style = "Table Grid"
    for i, r in enumerate(rows):
        for j in range(n):
            c = t.cell(i, j)
            c.text = ""
            _docx_cell_pad(c, 80, 80, 110, 110)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            _runs(p, r[j] if j < len(r) else "")
            if i == 0:
                _docx_shading(c, TEMA["lacivert"])
                for run in p.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif i % 2 == 0:
                _docx_shading(c, TEMA["satir"])
    d.add_paragraph()


# ------------------------------------------------------------------ PDF
FONTLAR = [
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/consola.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/consola.ttf"),
    ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf", "C:/Windows/Fonts/consola.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Menlo.ttc"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf", ""),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
    ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSansMono.ttf"),
]
TR = str.maketrans("ğĞşŞıİçÇöÖüÜ•–—“”‘’…☾", "gGsSiIcCoOuU•--\"\"''.*")

YEDEK_FONTLAR = [  # Latin dışı yazılar (Çince, Japonca, Korece, Hint, Arap...) PDF'te kutucuk olmasın
    "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/Nirmala.ttf",
    "C:/Windows/Fonts/seguisym.ttf", "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
]


_SEKIL = re.compile(r"[\u0590-\u08FF\u0900-\u0DFF\u0E00-\u0EFF]")  # sağdan sola / bitişik yazılar: şekillendirme gerekir


def _yedek_fontlar(pdf, md):
    adlar = []
    for i, y in enumerate(YEDEK_FONTLAR):
        if os.path.exists(y):
            try:
                pdf.add_font(f"Y{i}", "", y)
                adlar.append(f"Y{i}")
            except Exception:
                pass
    if adlar:
        try:
            pdf.set_fallback_fonts(adlar, exact_match=False)
        except Exception:
            pass
    if _SEKIL.search(md) and getattr(sys.modules.get("fpdf.fonts"), "HarfBuzzFont", None):
        try:
            pdf.set_text_shaping(True)
        except Exception:
            pass


def _pdf_ay(pdf, cx, cy, cap, zemin):
    """Hilal ay: açık daire + kaydırılmış zemin rengi daire."""
    pdf.set_fill_color(*_rgb(TEMA["ay"]))
    pdf.ellipse(cx, cy, cap, cap, "F")
    pdf.set_fill_color(*zemin)
    pdf.ellipse(cx + cap * 0.28, cy - cap * 0.1, cap * 0.96, cap * 0.96, "F")


def pdf_yaz(md, yol):
    if _SEKIL.search(md) and "fpdf" not in sys.modules:
        try:
            gerek("uharfbuzz")  # fpdf'ten önce yüklenmeli
        except Exception:
            pass
    fpdf = gerek("fpdf")
    meta, md = on_bilgi(md)
    bl = bloklar(md)
    kapak = bool(meta.get("baslik")) and not (meta.get("kapak") and not _evet(meta["kapak"]))
    basliklar = [b for b in bl if b[0] == "h" and b[1] <= 3]
    toc = _evet(meta.get("icindekiler")) or (len([b for b in basliklar if b[1] <= 2]) >= 6 and meta.get("icindekiler") is None)

    class PDFBelge(fpdf.FPDF):
        def footer(self):
            if kapak and self.page_no() == 1:
                return
            self.set_y(-13)
            self.set_font(ad, "", 8.5)
            self.set_text_color(*_rgb(TEMA["gri"]))
            self.cell(0, 8, dz(f"☾ IOBOR AI  ·  {self.page_no()} / {{nb}}"), align="R")

        def header(self):
            if kapak and self.page_no() == 1:
                return
            self.set_fill_color(*_rgb(TEMA["mavi"]))
            self.rect(0, 0, self.w, 1.6, "F")

    ad, mono, dz = "Helvetica", "Courier", lambda s: s.translate(TR).encode("latin-1", "replace").decode("latin-1")
    for r, b, m in FONTLAR:
        if os.path.exists(r):
            ad = "T"
            dz = lambda s: s
            break

    pdf = PDFBelge()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(True, 18)
    pdf.set_margins(17, 17, 17)
    if ad == "T":
        for r, b, m in FONTLAR:
            if os.path.exists(r):
                pdf.add_font("T", "", r)
                pdf.add_font("T", "B", b if os.path.exists(b) else r)
                if m and os.path.exists(m):
                    try:
                        pdf.add_font("M", "", m)
                        mono = "M"
                    except Exception:
                        mono = "T"
                else:
                    mono = "T"
                break
    if ad == "T":
        _yedek_fontlar(pdf, md + " ".join(str(v) for v in meta.values()))
    w = pdf.w - pdf.l_margin - pdf.r_margin

    def guvenli_multi(mw, mh, metin, **kw):
        try:
            pdf.multi_cell(mw, mh, metin, **kw)
        except Exception:
            pdf.multi_cell(mw, mh, metin, wrapmode="CHAR", **kw)

    if kapak:
        pdf.set_auto_page_break(False)
        pdf.add_page()
        gece = _rgb(TEMA["gece"])
        pdf.set_fill_color(*gece)
        pdf.rect(0, 0, pdf.w, pdf.h, "F")
        rnd = random.Random(7)
        for _ in range(70):
            r_ = rnd.choice((0.5, 0.7, 0.9, 1.2))
            pdf.set_fill_color(*rnd.choice(((200, 215, 255), (150, 180, 240), (255, 255, 255))))
            pdf.ellipse(rnd.uniform(5, pdf.w - 5), rnd.uniform(5, pdf.h * 0.62), r_, r_, "F")
        _pdf_ay(pdf, pdf.w - 88, 32, 56, gece)
        pdf.set_xy(pdf.l_margin + 4, 112)
        pdf.set_font(ad, "B", 30)
        pdf.set_text_color(255, 255, 255)
        guvenli_multi(w - 8, 13, dz(meta["baslik"]), new_x="LMARGIN", new_y="NEXT")
        pdf.set_fill_color(*_rgb(TEMA["mavi"]))
        pdf.rect(pdf.l_margin + 4, pdf.get_y() + 4, 34, 1.4, "F")
        pdf.ln(10)
        if meta.get("altbaslik"):
            pdf.set_x(pdf.l_margin + 4)
            pdf.set_font(ad, "", 15)
            pdf.set_text_color(*_rgb(TEMA["acik"]))
            guvenli_multi(w - 8, 8, dz(meta["altbaslik"]), new_x="LMARGIN", new_y="NEXT")
        y = pdf.h - 52
        for anahtar in ("yazar", "kurum", "tarih"):
            if meta.get(anahtar):
                pdf.set_xy(pdf.l_margin + 4, y)
                pdf.set_font(ad, "B" if anahtar == "yazar" else "", 12 if anahtar == "yazar" else 10.5)
                pdf.set_text_color(*((255, 255, 255) if anahtar == "yazar" else (148, 168, 205)))
                pdf.cell(w - 8, 7, dz(meta[anahtar]))
                y += 8
        pdf.set_xy(pdf.l_margin + 4, pdf.h - 18)
        pdf.set_font(ad, "", 8.5)
        pdf.set_text_color(100, 125, 170)
        pdf.cell(w - 8, 6, dz("☾ IOBOR AI"))
        pdf.set_auto_page_break(True, 18)

    pdf.add_page()
    bolum_ok = False
    if toc and basliklar:
        def _toc_ciz(p, outline):
            p.set_xy(p.l_margin, p.t_margin + 4)
            p.set_font(ad, "B", 19)
            p.set_text_color(*_rgb(TEMA["lacivert"]))
            p.cell(0, 12, dz(_etiket(0)), new_x="LMARGIN", new_y="NEXT")
            p.set_fill_color(*_rgb(TEMA["mavi"]))
            p.rect(p.l_margin, p.get_y() + 1, 30, 1.2, "F")
            p.ln(6)
            for s in outline:
                girinti = 7 * s.level
                p.set_x(p.l_margin + girinti)
                p.set_font(ad, "B" if s.level == 0 else "", 11 if s.level == 0 else 10)
                p.set_text_color(*_rgb(TEMA["metin"] if s.level == 0 else TEMA["gri"]))
                p.cell(w - girinti - 14, 7, dz(s.name)[:110], new_x="RIGHT")
                p.cell(14, 7, str(s.page_number), align="R", new_x="LMARGIN", new_y="NEXT")
        try:
            try:
                pdf.insert_toc_placeholder(_toc_ciz, pages=1 + len(basliklar) // 32, allow_extra_pages=True)
            except TypeError:  # eski fpdf2
                pdf.insert_toc_placeholder(_toc_ciz, pages=1 + len(basliklar) // 32)
            bolum_ok = True
        except Exception:
            bolum_ok = False

    boy = {1: 20, 2: 14.5, 3: 12}
    seviye_son = -1
    sayac = {}
    sekil = 0
    for bi, b in enumerate(bl):
        if b[0] != "li":
            sayac = {}
        if b[0] == "h":
            sonraki = bl[bi + 1][0] if bi + 1 < len(bl) else ""
            gereken = 105 if sonraki in ("img", "grafik") else 40  # başlık sayfa sonunda yalnız kalmasın
            if pdf.get_y() > pdf.h - pdf.b_margin - gereken:
                pdf.add_page()
            pdf.ln(3 if b[1] > 1 else 1)
            if bolum_ok and b[1] <= 3:
                lv = min(b[1] - 1, seviye_son + 1)
                lv = max(lv, 0)
                try:
                    pdf.start_section(_temiz(b[2]), level=lv)
                    seviye_son = lv
                except Exception:
                    pass
            pdf.set_font(ad, "B", boy.get(b[1], 11))
            pdf.set_text_color(*_rgb(TEMA["lacivert"] if b[1] <= 2 else TEMA["mavi"]))
            guvenli_multi(w, 9 if b[1] == 1 else 6.8, dz(_temiz(b[2])), new_x="LMARGIN", new_y="NEXT")
            if b[1] == 1:
                y = pdf.get_y() + 1
                pdf.set_fill_color(*_rgb(TEMA["mavi"]))
                pdf.rect(pdf.l_margin, y, 34, 1.3, "F")
                pdf.ln(5)
            else:
                pdf.ln(1)
        elif b[0] == "p":
            pdf.set_font(ad, "", 10.5)
            pdf.set_text_color(*_rgb(TEMA["metin"]))
            guvenli_multi(w, 5.8, dz(_temiz(b[1])), new_x="LMARGIN", new_y="NEXT", align="R" if DIL in RTL else "L")
            pdf.ln(2)
        elif b[0] == "li":
            pdf.set_font(ad, "", 10.5)
            pdf.set_text_color(*_rgb(TEMA["metin"]))
            gir = 5 + 5 * min(b[1], 3)
            if b[3]:
                sayac[b[1]] = sayac.get(b[1], 0) + 1
                for k in list(sayac):
                    if k > b[1]:
                        del sayac[k]
                isaret = f"{sayac[b[1]]}. "
            else:
                isaret = "• " if b[1] == 0 else "◦ "
            pdf.set_x(pdf.l_margin + gir)
            guvenli_multi(w - gir, 5.8, dz(isaret + _temiz(b[2])), new_x="LMARGIN", new_y="NEXT")
        elif b[0] == "quote":
            pdf.set_fill_color(*_rgb(TEMA["zemin"]))
            pdf.set_font(ad, "", 10.5)
            pdf.set_text_color(*_rgb(TEMA["lacivert"]))
            y0 = pdf.get_y()
            pdf.set_x(pdf.l_margin + 4)
            guvenli_multi(w - 4, 6, dz(_temiz(b[1])), fill=True, new_x="LMARGIN", new_y="NEXT")
            pdf.set_fill_color(*_rgb(TEMA["mavi"]))
            pdf.rect(pdf.l_margin, y0, 1.4, pdf.get_y() - y0, "F")
            pdf.ln(3)
        elif b[0] == "code":
            pdf.set_fill_color(*_rgb(TEMA["kod"]))
            pdf.set_font(mono, "", 9)
            pdf.set_text_color(226, 232, 240)
            guvenli_multi(w, 4.8, dz(b[2]), fill=True, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        elif b[0] == "tablo" and b[1]:
            _pdf_tablo(pdf, b[1], ad, dz)
        elif b[0] in ("img", "grafik"):
            yol_ = _resim_yolu(b[2]) if b[0] == "img" else _grafik_png(b[1], b[2], b[3])
            if not yol_:
                if b[0] == "grafik":
                    _pdf_tablo(pdf, b[3], ad, dz)
                continue
            try:
                info = pdf.image(yol_, w=min(w, 170), x=pdf.l_margin + (w - min(w, 170)) / 2)
                if info is not None and hasattr(info, "rendered_height"):
                    pass
            except Exception:
                continue
            aciklama = b[1] if b[0] == "img" else b[2]
            if aciklama:
                sekil += 1
                pdf.set_font(ad, "", 9)
                pdf.set_text_color(*_rgb(TEMA["gri"]))
                pdf.cell(w, 6, dz(f"{_etiket(1)} {sekil}. {aciklama}"), align="C", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        elif b[0] == "hr":
            y = pdf.get_y() + 2
            pdf.set_draw_color(*_rgb(TEMA["kenar"]))
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.ln(5)
    pdf.output(yol)


def _pdf_tablo(pdf, rows, ad, dz):
    n = max(len(r) for r in rows)
    pdf.set_font(ad, "", 9.5)
    pdf.set_text_color(*_rgb(TEMA["metin"]))
    pdf.set_draw_color(*_rgb(TEMA["kenar"]))
    pdf.set_fill_color(255, 255, 255)  # fpdf2, ROWS kipinde çift satırları o anki dolgu rengiyle boyar
    kw_tbl = {"text_align": "LEFT", "cell_fill_mode": "ROWS", "cell_fill_color": _rgb(TEMA["satir"])}
    try:
        from fpdf.fonts import FontFace
        kw_tbl["headings_style"] = FontFace(emphasis="BOLD", color=255, fill_color=_rgb(TEMA["lacivert"]))
    except Exception:
        pass
    with pdf.table(**kw_tbl) as t:
        for r in rows:
            row = t.row()
            for j in range(n):
                row.cell(dz(_temiz(r[j])) if j < len(r) else "")
    pdf.ln(4)


# ------------------------------------------------------------------ PPTX
def _pptx_ay(s, x, y, cap, zemin_rgb, Inches, RGBColor, renk=None):
    a = s.shapes.add_shape(9, Inches(x), Inches(y), Inches(cap), Inches(cap))
    a.fill.solid()
    a.fill.fore_color.rgb = RGBColor(*_rgb(renk or TEMA["ay"]))
    a.line.fill.background()
    b = s.shapes.add_shape(9, Inches(x + cap * 0.28), Inches(y - cap * 0.1), Inches(cap * 0.96), Inches(cap * 0.96))
    b.fill.solid()
    b.fill.fore_color.rgb = zemin_rgb
    b.line.fill.background()


def _pptx_yildiz(s, Inches, RGBColor, adet=40, tohum=3):
    rnd = random.Random(tohum)
    for _ in range(adet):
        r_ = rnd.choice((0.03, 0.04, 0.05, 0.07))
        y = s.shapes.add_shape(9, Inches(rnd.uniform(0.2, 13.1)), Inches(rnd.uniform(0.2, 7.2)), Inches(r_), Inches(r_))
        y.fill.solid()
        y.fill.fore_color.rgb = RGBColor(*rnd.choice(((200, 215, 255), (150, 180, 240), (255, 255, 255))))
        y.line.fill.background()


def _pptx_grafik(s, tur, baslik, rows, x, y, en, boy):
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    kat, seriler = _grafik_veri(rows)
    cd = CategoryChartData()
    cd.categories = kat
    for ad, v in (seriler[:1] if tur == "pie" else seriler):
        cd.add_series(ad, v)
    tip = {"pie": XL_CHART_TYPE.DOUGHNUT, "line": XL_CHART_TYPE.LINE_MARKERS, "area": XL_CHART_TYPE.AREA,
           "barh": XL_CHART_TYPE.BAR_CLUSTERED}.get(tur, XL_CHART_TYPE.COLUMN_CLUSTERED)
    ch = s.shapes.add_chart(tip, Inches(x), Inches(y), Inches(en), Inches(boy), cd).chart
    ch.font.size = Pt(12)
    ch.font.color.rgb = RGBColor(*_rgb(TEMA["metin"]))
    ch.has_title = bool(baslik)
    if baslik:
        ch.chart_title.text_frame.text = baslik
        ch.chart_title.text_frame.paragraphs[0].font.size = Pt(16)
        ch.chart_title.text_frame.paragraphs[0].font.bold = True
    ch.has_legend = tur == "pie" or len(seriler) > 1
    if ch.has_legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
    if tur == "pie":
        for i, pt in enumerate(ch.plots[0].series[0].points):
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = RGBColor(*_rgb(SERI_RENK[i % len(SERI_RENK)]))
    else:
        for i, ser in enumerate(ch.plots[0].series):
            renk = RGBColor(*_rgb(SERI_RENK[i % len(SERI_RENK)]))
            if tur == "line":
                ser.format.line.color.rgb = renk
                ser.format.line.width = Pt(2.75)
                ser.smooth = False
            else:
                ser.format.fill.solid()
                ser.format.fill.fore_color.rgb = renk


def pptx_yaz(md, yol):
    pptx = gerek("pptx")
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN

    meta, md = on_bilgi(md)
    prs = pptx.Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    gece = RGBColor(*_rgb(TEMA["gece"]))
    koyu = RGBColor(*_rgb(TEMA["lacivert"]))
    vurgu = RGBColor(*_rgb(TEMA["mavi"]))
    acik_bg = RGBColor(*_rgb(TEMA["zemin"]))
    kod_bg = RGBColor(*_rgb(TEMA["kod"]))
    beyaz = RGBColor(0xFF, 0xFF, 0xFF)
    metin_renk = RGBColor(*_rgb(TEMA["metin"]))

    slaytlar = [s for s in re.split(r"^\s*---+\s*$", md, flags=re.M) if s.strip()]
    if meta.get("baslik"):
        kapak_md = f"# {meta['baslik']}\n\n" + "\n\n".join(meta[k] for k in ("altbaslik", "yazar", "kurum", "tarih") if meta.get(k))
        slaytlar.insert(0, kapak_md)
    toplam = len(slaytlar)

    def kapak_ciz(s, baslik, satirlar):
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = gece
        _pptx_yildiz(s, Inches, RGBColor)
        _pptx_ay(s, 9.6, 0.9, 2.6, gece, Inches, RGBColor)
        bar = s.shapes.add_shape(1, Inches(1), Inches(3.05), Inches(1.6), Inches(0.08))
        bar.fill.solid()
        bar.fill.fore_color.rgb = vurgu
        bar.line.fill.background()
        tb = s.shapes.add_textbox(Inches(1), Inches(3.3), Inches(10.5), Inches(1.6))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = baslik or ""
        p.font.size, p.font.bold, p.font.color.rgb = Pt(46 if len(baslik or "") < 40 else 36), True, beyaz
        for k, satir in enumerate(satirlar[:4]):
            q = tf.add_paragraph()
            q.text = satir
            q.space_before = Pt(10 if k == 0 else 2)
            q.font.size = Pt(22 if k == 0 else 15)
            q.font.color.rgb = RGBColor(*_rgb(TEMA["acik"])) if k == 0 else RGBColor(0x94, 0xA8, 0xCD)
        im = s.shapes.add_textbox(Inches(1), Inches(6.75), Inches(5), Inches(0.4)).text_frame.paragraphs[0]
        im.text = "☾ IOBOR AI"
        im.font.size, im.font.color.rgb = Pt(11), RGBColor(0x64, 0x7D, 0xAA)

    bos = prs.slide_layouts[6]
    for idx, sl in enumerate(slaytlar):
        baslik, govde, tablo, kodlar, gorseller, notlar = None, [], None, [], [], []
        for b in bloklar(sl):
            if b[0] == "h" and baslik is None:
                baslik = _temiz(b[2])
            elif b[0] == "h":
                govde.append((0, _temiz(b[2]), True))
            elif b[0] == "li":
                govde.append((b[1], _temiz(b[2]), False))
            elif b[0] == "p":
                m = re.match(r"^(not|notlar|notes?|konuşmacı notu)\s*:\s*(.*)$", b[1], re.I)
                if m:
                    notlar.append(m.group(2))
                else:
                    govde.append((0, _temiz(b[1]), False))
            elif b[0] == "quote":
                govde.append((0, "❝ " + _temiz(b[1]), False))
            elif b[0] == "code":
                kodlar.append(b[2])
            elif b[0] == "tablo":
                tablo = b[1]
            elif b[0] in ("img", "grafik"):
                gorseller.append(b)

        s = prs.slides.add_slide(bos)
        if notlar:
            s.notes_slide.notes_text_frame.text = "\n".join(notlar)
        kapak = idx == 0 and len(govde) <= 4 and not tablo and not kodlar and not gorseller
        if kapak:
            kapak_ciz(s, baslik or "", [g[1] for g in govde])
            continue

        s.background.fill.solid()
        s.background.fill.fore_color.rgb = acik_bg
        serit = s.shapes.add_shape(1, 0, 0, Inches(0.16), prs.slide_height)
        serit.fill.solid()
        serit.fill.fore_color.rgb = gece
        serit.line.fill.background()
        _pptx_ay(s, 12.3, 0.4, 0.46, acik_bg, Inches, RGBColor, TEMA["mavi"])

        tb = s.shapes.add_textbox(Inches(0.7), Inches(0.35), Inches(11.4), Inches(1.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = baslik or ""
        p.font.size, p.font.bold, p.font.color.rgb = Pt(32 if len(baslik or "") < 50 else 26), True, koyu
        bar = s.shapes.add_shape(1, Inches(0.7), Inches(1.42), Inches(1.4), Inches(0.07))
        bar.fill.solid()
        bar.fill.fore_color.rgb = vurgu
        bar.line.fill.background()

        y_imlec = 1.75
        alan_en = 11.9
        sag_gorsel = gorseller and govde and not tablo and not kodlar and len(govde) <= 7
        if govde and (not tablo and not kodlar and not gorseller or sag_gorsel):
            en = 6.2 if sag_gorsel else alan_en
            tb = s.shapes.add_textbox(Inches(0.7), Inches(y_imlec), Inches(en), Inches(5.1))
            tf = tb.text_frame
            tf.word_wrap = True
            boy = 24 if len(govde) <= 5 else 20 if len(govde) <= 8 else 16
            if sag_gorsel:
                boy = min(boy, 20)
            for k, (g, metin, baslikmi) in enumerate(govde):
                q = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                q.text = ("" if baslikmi else ("•  " if g == 0 else "–  ")) + metin
                q.level = min(g, 3)
                q.space_after = Pt(9)
                q.font.size = Pt(boy - 2 * min(g, 3))
                q.font.bold = baslikmi
                q.font.color.rgb = koyu if baslikmi else metin_renk
                if DIL in RTL:
                    q.alignment = PP_ALIGN.RIGHT
            if sag_gorsel:
                _pptx_gorsel(s, gorseller[0], 7.2, 1.8, 5.4, 4.9)
        else:
            if govde:
                tb = s.shapes.add_textbox(Inches(0.7), Inches(y_imlec), Inches(alan_en), Inches(1.3))
                tf = tb.text_frame
                tf.word_wrap = True
                for k, (g, metin, baslikmi) in enumerate(govde[:3]):
                    q = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                    q.text = metin
                    q.font.size = Pt(18)
                    q.font.bold = baslikmi
                    q.font.color.rgb = metin_renk
                y_imlec += 1.3
            kalan = 7.0 - y_imlec
            if gorseller:
                _pptx_gorsel(s, gorseller[0], 0.7, y_imlec, alan_en, kalan)
            elif tablo:
                n = max(len(r) for r in tablo)
                satir_h = min(0.55, kalan / max(len(tablo), 1))
                gt = s.shapes.add_table(len(tablo), n, Inches(0.7), Inches(y_imlec), Inches(alan_en), Inches(satir_h) * len(tablo)).table
                for i, r in enumerate(tablo):
                    for j in range(n):
                        cell = gt.cell(i, j)
                        cell.text = _temiz(r[j]) if j < len(r) else ""
                        cp = cell.text_frame.paragraphs[0]
                        cp.font.size = Pt(14 if len(tablo) > 6 else 16)
                        cell.fill.solid()
                        if i == 0:
                            cell.fill.fore_color.rgb = koyu
                            cp.font.bold = True
                            cp.font.color.rgb = beyaz
                        else:
                            cell.fill.fore_color.rgb = RGBColor(*_rgb(TEMA["satir"])) if i % 2 == 0 else beyaz
                            cp.font.color.rgb = metin_renk
            elif kodlar:
                kbox = s.shapes.add_shape(1, Inches(0.7), Inches(y_imlec), Inches(alan_en), Inches(kalan - 0.2))
                kbox.fill.solid()
                kbox.fill.fore_color.rgb = kod_bg
                kbox.line.fill.background()
                ktf = kbox.text_frame
                ktf.word_wrap = True
                from pptx.enum.text import MSO_ANCHOR
                ktf.vertical_anchor = MSO_ANCHOR.TOP
                ktf.margin_left = ktf.margin_right = Inches(0.35)
                ktf.margin_top = Inches(0.3)
                kp = ktf.paragraphs[0]
                kp.text = kodlar[0]
                kp.alignment = PP_ALIGN.LEFT
                kp.font.name = "Consolas"
                kp.font.size = Pt(13 if kodlar[0].count("\n") < 16 else 11)
                kp.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

        num = s.shapes.add_textbox(Inches(10.2), Inches(6.95), Inches(2.5), Inches(0.35))
        np_ = num.text_frame.paragraphs[0]
        np_.text = f"☾ IOBOR AI   {idx + 1} / {toplam}"
        np_.alignment = PP_ALIGN.RIGHT
        np_.font.size = Pt(10.5)
        np_.font.color.rgb = RGBColor(*_rgb(TEMA["gri"]))

    prs.save(yol)


def _pptx_gorsel(s, b, x, y, en, boy):
    from pptx.util import Inches
    if b[0] == "grafik":
        try:
            _pptx_grafik(s, b[1], b[2], b[3], x, y, en, boy)
            return
        except Exception:
            pass
        yol_ = _grafik_png(b[1], b[2], b[3])
    else:
        yol_ = _resim_yolu(b[2])
    if not yol_:
        return
    try:
        pic = s.shapes.add_picture(yol_, Inches(x), Inches(y))
        oran = min(Inches(en) / pic.width, Inches(boy) / pic.height)
        pic.width, pic.height = int(pic.width * oran), int(pic.height * oran)
        pic.left = int(Inches(x) + (Inches(en) - pic.width) / 2)
    except Exception:
        pass


# ------------------------------------------------------------------ XLSX
def _deger(s):
    s = s.strip()
    if s == "":
        return None, None
    if s.startswith("="):
        return s, None
    if re.fullmatch(r"-?\d+", s):
        return int(s), None
    if re.fullmatch(r"-?\d+[.,]\d+", s):
        return float(s.replace(",", ".")), None
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?", s):
        return float(s.replace(".", "").replace(",", ".")), "#,##0.##"
    m_pct = re.fullmatch(r"(?:%\s*(-?\d+(?:[.,]\d+)?)|(-?\d+(?:[.,]\d+)?)\s*%)", s)
    if m_pct:
        v = float((m_pct.group(1) or m_pct.group(2)).replace(",", ".")) / 100.0
        return v, "0.0%"
    m_cur = re.fullmatch(r"(?:(TL|₺|\$|€|£)\s*)?(-?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|-?\d+(?:[.,]\d+)?)\s*(TL|₺|\$|€|£)?", s, re.I)
    if m_cur and (m_cur.group(1) or m_cur.group(3)):
        ham = m_cur.group(2)
        if re.search(r"[.,]\d{1,2}$", ham):
            tam, ond = ham[:-3] if ham[-3] in ".," else ham[:-2], ham[-2:] if ham[-3] in ".," else ham[-1:]
            ham = re.sub(r"[.,]", "", tam) + "." + ond
        else:
            ham = re.sub(r"[.,]", "", ham)
        v = float(ham)
        simge = (m_cur.group(1) or m_cur.group(3)).upper()
        simge = "₺" if simge in ("TL", "₺") else simge
        return v, f'#,##0.00 "{simge}"'
    return _temiz(s), None


def xlsx_yaz(md, yol):
    opx = gerek("openpyxl")
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart, LineChart, AreaChart, DoughnutChart, Reference

    meta, md = on_bilgi(md)
    wb = opx.Workbook()
    wb.remove(wb.active)
    ws, satir = None, 1
    kenar = Border(left=Side(style="thin", color="D6E2F5"), right=Side(style="thin", color="D6E2F5"),
                   top=Side(style="thin", color="D6E2F5"), bottom=Side(style="thin", color="D6E2F5"))

    def sayfa(ad):
        nonlocal ws, satir
        ad = re.sub(r"[\[\]:*?/\\]", "", ad)[:31] or "Sayfa"
        taban, k = ad, 2
        while ad in wb.sheetnames:
            ad = f"{taban[:28]} {k}"
            k += 1
        ws, satir = wb.create_sheet(ad), 1
        ws.sheet_properties.tabColor = TEMA["mavi"]
        ws.sheet_view.showGridLines = False
        if meta.get("baslik") and len(wb.sheetnames) == 1:
            c = ws.cell(row=1, column=1, value=meta["baslik"])
            c.font = Font(bold=True, size=15, color=TEMA["lacivert"])
            satir = 3

    if "|" in md or "```" in md:
        bl = bloklar(md)
    else:
        try:
            ayrac = csv.Sniffer().sniff(md[:2000], delimiters=",;\t").delimiter
        except csv.Error:
            ayrac = ";"
        bl = [("tablo", [r for r in csv.reader(io.StringIO(md.strip()), delimiter=ayrac)])]

    def tablo_yaz(rows):
        nonlocal satir
        ilk = satir
        n_col = max(len(r) for r in rows)
        for i, r in enumerate(rows):
            for j in range(n_col):
                ham = r[j] if j < len(r) else ""
                val, fmt = (ham, None) if i == 0 else _deger(ham)
                c = ws.cell(row=satir, column=j + 1, value=val)
                c.border = kenar
                if i == 0:
                    c.value = _temiz(ham)
                    c.font = Font(bold=True, color="FFFFFF", size=11)
                    c.fill = PatternFill("solid", fgColor=TEMA["lacivert"])
                    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                else:
                    if fmt:
                        c.number_format = fmt
                    if i % 2 == 0:
                        c.fill = PatternFill("solid", fgColor=TEMA["satir"])
                    c.alignment = Alignment(vertical="center")
            if i == 0:
                ws.row_dimensions[satir].height = 26
            satir += 1
        son = satir - 1
        if ilk <= 3 and not ws.freeze_panes:
            ws.freeze_panes = f"A{ilk + 1}"
            ws.auto_filter.ref = f"A{ilk}:{get_column_letter(n_col)}{son}"
        satir += 1
        return ilk, son, n_col

    def grafik_ekle(tur, baslik, ilk, son, n_col, konum):
        sinif = {"line": LineChart, "pie": DoughnutChart, "area": AreaChart}.get(tur, BarChart)
        ch = sinif()
        if tur == "barh":
            ch.type = "bar"
        ch.title = baslik or ws.title
        ch.style = 2
        ch.height, ch.width = 8.5, 17
        data = Reference(ws, min_col=2, max_col=2 if tur == "pie" else n_col, min_row=ilk, max_row=son)
        cats = Reference(ws, min_col=1, min_row=ilk + 1, max_row=son)
        ch.add_data(data, titles_from_data=True)
        ch.set_categories(cats)
        if tur != "pie":
            for i, s in enumerate(ch.series):
                renk = SERI_RENK[i % len(SERI_RENK)]
                s.graphicalProperties.line.solidFill = renk
                if tur != "line":
                    s.graphicalProperties.solidFill = renk
        ws.add_chart(ch, konum)

    eski_grafikler = []
    for b in bl:
        if b[0] == "h":
            sayfa(_temiz(b[2]))
        elif b[0] == "tablo" and b[1]:
            if ws is None:
                sayfa("Sayfa1")
            ilk, son, n_col = tablo_yaz(b[1])
            if ("grafik" in ws.title.lower() or "chart" in ws.title.lower()) and n_col >= 2 and son > ilk:
                eski_grafikler.append((ws, ilk, son, n_col))
        elif b[0] == "grafik":
            if ws is None or ws.max_row > 1:
                sayfa(b[2] or "Grafik")
            ilk, son, n_col = tablo_yaz(b[3])
            if n_col >= 2 and son > ilk:
                grafik_ekle(b[1], b[2], ilk, son, n_col, f"{get_column_letter(n_col + 2)}{ilk}")
        elif b[0] in ("p", "li", "quote"):
            if ws is None:
                sayfa("Sayfa1")
            ws.cell(row=satir, column=1, value=_temiz(b[1] if b[0] != "li" else b[2]))
            satir += 1

    for gws, ilk, son, n_col in eski_grafikler:
        ws = gws
        grafik_ekle("bar", gws.title, ilk, son, n_col, f"A{son + 3}")

    if not wb.sheetnames:
        sayfa("Sayfa1")
    for w in wb.worksheets:
        for sutun in w.columns:
            uz = max((len(str(c.value)) for c in sutun if c.value is not None and c.row > 1), default=8)
            w.column_dimensions[get_column_letter(sutun[0].column)].width = min(max(uz + 4, 12), 55)
    wb.save(yol)


# ------------------------------------------------------------------ HTML
def _satir_ici(s):
    e = _html.escape(s)
    e = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e)
    e = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", e)
    e = re.sub(r"`([^`]+)`", r"<code>\1</code>", e)
    e = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', e)
    return e


def _gomulu_resim(yol_):
    uz = os.path.splitext(yol_)[1].lower().lstrip(".") or "png"
    tip = {"jpg": "jpeg", "svg": "svg+xml"}.get(uz, uz)
    with open(yol_, "rb") as f:
        return f"data:image/{tip};base64," + base64.b64encode(f.read()).decode()


def html_yaz(md, yol):
    meta, md = on_bilgi(md)
    bl = bloklar(md)
    parcalar, liste, kimlik, icerik = [], [], 0, []   # liste: açık liste yığını [(seviye, numarali)]
    sekil = 0

    def liste_kapat(seviye=-1):
        while liste and liste[-1][0] > seviye:
            parcalar.append("</li></ol>" if liste[-1][1] else "</li></ul>")
            liste.pop()

    for b in bl:
        if b[0] != "li":
            liste_kapat()
        if b[0] == "h":
            lvl = min(b[1], 4)
            kimlik += 1
            if b[1] <= 2:
                icerik.append((b[1], _temiz(b[2]), f"b{kimlik}"))
            parcalar.append(f'<h{lvl} id="b{kimlik}">{_satir_ici(_temiz(b[2]))}</h{lvl}>')
        elif b[0] == "p":
            parcalar.append(f"<p>{_satir_ici(b[1])}</p>")
        elif b[0] == "li":
            lv = min(b[1], (liste[-1][0] + 1) if liste else 0)
            liste_kapat(lv)
            if liste and liste[-1][0] == lv and liste[-1][1] != b[3]:
                liste_kapat(lv - 1)
            if liste and liste[-1][0] == lv:
                parcalar.append(f"</li><li>{_satir_ici(b[2])}")
            else:
                parcalar.append(("<ol>" if b[3] else "<ul>") + f"<li>{_satir_ici(b[2])}")
                liste.append((lv, b[3]))
        elif b[0] == "quote":
            parcalar.append(f"<blockquote>{_satir_ici(b[1])}</blockquote>")
        elif b[0] == "code":
            parcalar.append(f'<pre><code class="dil-{_html.escape(b[1])}">{_html.escape(b[2])}</code></pre>')
        elif b[0] == "hr":
            parcalar.append("<hr>")
        elif b[0] == "tablo" and b[1]:
            parcalar.append(_html_tablo(b[1]))
        elif b[0] in ("img", "grafik"):
            if b[0] == "img":
                src = b[2] if re.match(r"^https?://", b[2]) else (_gomulu_resim(_resim_yolu(b[2])) if _resim_yolu(b[2]) else None)
                aciklama = b[1]
            else:
                png = _grafik_png(b[1], b[2], b[3])
                src = _gomulu_resim(png) if png else None
                aciklama = b[2]
                if not src:
                    parcalar.append(_html_tablo(b[3]))
                    continue
            if not src:
                continue
            sekil += 1 if aciklama else 0
            alt = f"<figcaption>{_etiket(1)} {sekil}. {_html.escape(aciklama)}</figcaption>" if aciklama else ""
            parcalar.append(f'<figure><img src="{src}" alt="{_html.escape(aciklama)}" loading="lazy">{alt}</figure>')
    liste_kapat()

    baslik = meta.get("baslik") or next((_temiz(b[2]) for b in bl if b[0] == "h"), "IOBOR AI")
    ust = ""
    if meta.get("baslik"):
        alt = "".join(f"<span>{_html.escape(meta[k])}</span>" for k in ("yazar", "kurum", "tarih") if meta.get(k))
        ust = (f'<header class="kapak"><div class="ay"></div><div class="ic"><h1>{_html.escape(meta["baslik"])}</h1>'
               + (f'<p class="alt">{_html.escape(meta["altbaslik"])}</p>' if meta.get("altbaslik") else "")
               + f'<div class="kunye">{alt}</div></div></header>')
    toc = ""
    if _evet(meta.get("icindekiler")) or (len([x for x in icerik if x[0] <= 2]) >= 5 and meta.get("icindekiler") is None):
        toc = (f'<nav class="toc"><b>{_etiket(0)}</b><ol>' +
               "".join(f'<li class="s{s}"><a href="#{k}">{_html.escape(t)}</a></li>' for s, t, k in icerik) + "</ol></nav>")
    govde = "\n".join(parcalar)
    yon = ' dir="rtl"' if DIL in RTL else ""
    sayfa = f"""<!doctype html>
<html lang="{DIL}"{yon}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_html.escape(baslik)}</title>
<meta name="generator" content="IOBOR AI">
<style>
:root{{--gece:#0B1220;--lac:#0F1E3A;--mavi:#2F7AF0;--acik:#78B2FF;--zemin:#F4F8FF;--satir:#EAF2FF;--metin:#1E293B;--gri:#64748B;--kenar:#D6E2F5}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;background:var(--zemin);color:var(--metin);line-height:1.7}}
.kapak{{position:relative;overflow:hidden;background:radial-gradient(900px 420px at 85% -10%,rgba(120,178,255,.25),transparent 60%),linear-gradient(160deg,var(--gece),var(--lac));color:#fff;padding:90px 24px 70px}}
.kapak:before{{content:"";position:absolute;inset:0;background-image:radial-gradient(1.4px 1.4px at 20px 30px,#fff,transparent),radial-gradient(1px 1px at 120px 80px,#cfe0ff,transparent),radial-gradient(1.2px 1.2px at 220px 40px,#fff,transparent);background-size:260px 140px;opacity:.55}}
.kapak .ay{{position:absolute;top:40px;inset-inline-end:8%;width:130px;height:130px;border-radius:50%;box-shadow:-26px 14px 0 0 #F0F5FF;filter:drop-shadow(0 0 22px rgba(160,200,255,.55))}}
.kapak .ic{{position:relative;max-width:920px;margin:auto}}
.kapak h1{{font-size:clamp(2rem,5vw,3.2rem);margin:0 0 10px;line-height:1.15;color:#fff}}
.kapak .alt{{color:var(--acik);font-size:1.2rem;margin:0 0 28px}}
.kunye span{{display:inline-block;margin-inline-end:18px;color:#a9bde0;font-size:.95rem}}
main{{max-width:920px;margin:-30px auto 60px;background:#fff;padding:44px;border-radius:16px;box-shadow:0 10px 40px rgba(15,30,58,.10);position:relative}}
h1,h2,h3,h4{{color:var(--lac);line-height:1.25}} h1{{font-size:2rem}} h1:after{{content:"";display:block;width:56px;height:4px;border-radius:4px;background:var(--mavi);margin-top:12px}}
h3{{color:var(--mavi)}} a{{color:var(--mavi)}}
table{{width:100%;border-collapse:collapse;margin:18px 0;font-size:.95rem}}
th{{background:var(--lac);color:#fff;text-align:start;padding:10px 12px}}
td{{border-bottom:1px solid var(--kenar);padding:9px 12px}} tr:nth-child(even) td{{background:var(--satir)}}
pre{{background:#0F172A;color:#E2E8F0;padding:16px;border-radius:10px;overflow:auto}} code{{font-family:Consolas,"JetBrains Mono",monospace;font-size:.92em}}
p code,li code{{background:var(--satir);color:#1D4ED8;padding:1px 6px;border-radius:5px}}
blockquote{{border-inline-start:4px solid var(--mavi);background:var(--zemin);margin:16px 0;padding:12px 18px;color:var(--lac);font-style:italic;border-radius:6px}}
figure{{margin:22px 0;text-align:center}} figure img{{max-width:100%;border-radius:10px;box-shadow:0 4px 18px rgba(15,30,58,.10)}} figcaption{{color:var(--gri);font-size:.9rem;margin-top:8px}}
hr{{border:0;border-top:1px solid var(--kenar);margin:28px 0}}
.toc{{background:var(--zemin);border:1px solid var(--kenar);border-radius:12px;padding:18px 22px;margin-bottom:28px}} .toc ol{{margin:8px 0 0;padding:0;list-style:none}} .toc li{{margin:3px 0}} .toc .s2{{margin-inline-start:16px;font-size:.95em}}
footer{{text-align:center;color:var(--gri);font-size:.85rem;padding:0 0 40px}}
@media print{{body{{background:#fff}} main{{box-shadow:none;margin:0;padding:0}} .kapak{{-webkit-print-color-adjust:exact;print-color-adjust:exact;page-break-after:always}}}}
@media(max-width:700px){{main{{padding:24px;margin:0;border-radius:0}}}}
</style></head><body>{ust}<main>{toc}{govde}</main><footer>☾ IOBOR AI · {datetime.date.today().strftime('%d.%m.%Y')}</footer></body></html>"""
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(sayfa)


def _html_tablo(rows):
    sat = []
    for i, r in enumerate(rows):
        tag = "th" if i == 0 else "td"
        sat.append("<tr>" + "".join(f"<{tag}>{_satir_ici(c)}</{tag}>" for c in r) + "</tr>")
    return "<table>" + "".join(sat) + "</table>"


# ------------------------------------------------------------------ MD / TXT / CSV
def md_yaz(md, yol):
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(md.strip() + "\n")


def txt_yaz(md, yol):
    meta, md = on_bilgi(md)
    out = [meta[k] for k in ("baslik", "altbaslik", "yazar", "kurum", "tarih") if meta.get(k)]
    if out:
        out.append("=" * max(len(x) for x in out))
    no = 0
    for b in bloklar(md):
        no = no + 1 if b[0] == "li" and b[3] and b[1] == 0 else (no if b[0] == "li" else 0)
        if b[0] == "h":
            t = _temiz(b[2])
            if b[1] == 1:
                t = (t.replace("i", "İ").replace("ı", "I") if DIL in ("tr", "az") else t).upper()
            out += ["", t, ("=" if b[1] == 1 else "-") * len(t)]
        elif b[0] == "p":
            out.append(_temiz(b[1]))
        elif b[0] == "li":
            out.append("  " * b[1] + (f"{no}. " if b[3] and b[1] == 0 else "- ") + _temiz(b[2]))
        elif b[0] == "quote":
            out.append("  “" + _temiz(b[1]) + "”")
        elif b[0] == "code":
            out += ["", b[2], ""]
        elif b[0] in ("tablo", "grafik"):
            rows = b[1] if b[0] == "tablo" else b[3]
            n = max(len(r) for r in rows)
            gen = [max(len(_temiz(r[j])) if j < len(r) else 0 for r in rows) for j in range(n)]
            for i, r in enumerate(rows):
                out.append(" | ".join((_temiz(r[j]) if j < len(r) else "").ljust(gen[j]) for j in range(n)))
                if i == 0:
                    out.append("-+-".join("-" * g for g in gen))
        elif b[0] == "img":
            out.append(f"[{b[1] or b[2]}]")
        elif b[0] == "hr":
            out.append("-" * 40)
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out).strip() + "\n")


def csv_yaz(md, yol):
    _, md = on_bilgi(md)
    tablolar = [b[1] if b[0] == "tablo" else b[3] for b in bloklar(md) if b[0] in ("tablo", "grafik")]
    if tablolar:
        rows = tablolar[0]
    else:
        rows = [r for r in csv.reader(io.StringIO(md.strip()))]
    with open(yol, "w", encoding="utf-8-sig", newline="") as f:  # BOM: Excel Türkçe karakterleri doğru açsın
        w = csv.writer(f, delimiter=";" if DIL in ("tr", "de", "fr", "es", "it", "pt", "nl", "ru", "az", "pl") else ",")
        for r in rows:
            w.writerow([_temiz(c) for c in r])


YAZICILAR = {
    ".docx": docx_yaz,
    ".pdf": pdf_yaz,
    ".pptx": pptx_yaz,
    ".xlsx": xlsx_yaz,
    ".html": html_yaz,
    ".md": md_yaz,
    ".txt": txt_yaz,
    ".csv": csv_yaz,
}


def belge_yaz(tur, yol, icerik):
    global TABAN
    uz = os.path.splitext(yol)[1].lower()
    if uz == ".htm":
        uz, yol = ".html", yol[:-4] + ".html"
    if uz not in YAZICILAR:
        uz = "." + (tur or "docx").lower().lstrip(".").replace("word", "docx").replace("excel", "xlsx").replace("powerpoint", "pptx")
        yol += uz
    if uz not in YAZICILAR:
        raise ValueError(f"desteklenmeyen tür: {tur} ({', '.join(x[1:] for x in YAZICILAR)})")
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    TABAN = os.path.dirname(os.path.abspath(yol))
    YAZICILAR[uz](icerik, yol)
    return yol


# ------------------------------------------------------------------ OKUMA
def oku(yol, limit=3000, sayfa=15):
    uz = os.path.splitext(yol)[1].lower()
    if uz == ".docx":
        d = gerek("docx").Document(yol)
        t = "\n".join(p.text for p in d.paragraphs)
        for tb in d.tables:
            t += "\n" + "\n".join(" | ".join(c.text for c in r.cells) for r in tb.rows)
    elif uz == ".xlsx":
        wb = gerek("openpyxl").load_workbook(yol, data_only=True)
        t = ""
        for w in wb.worksheets:
            t += f"# {w.title}\n"
            for r in list(w.iter_rows(values_only=True))[:max(60, sayfa * 4)]:
                t += " | ".join("" if v is None else str(v) for v in r) + "\n"
    elif uz == ".pdf":
        t = "\n".join((p.extract_text() or "") for p in gerek("pypdf").PdfReader(yol).pages[:sayfa])
    elif uz == ".pptx":
        t = ""
        for i, s in enumerate(gerek("pptx").Presentation(yol).slides, 1):
            t += f"--- slayt {i}\n" + "\n".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame) + "\n"
    else:
        with open(yol, "rb") as f:
            ham = f.read(limit * 4 + 1)
        if b"\0" in ham[:2000]:
            return "(ikili dosya, okunamıyor)"
        t = ham.decode("utf-8", errors="ignore")
    return t if len(t) <= limit else t[:limit] + f"\n...(kesildi, toplam {len(t)} karakter)"
