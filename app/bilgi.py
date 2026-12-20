"""Bilgi bankası (yerel RAG): PDF, Word, Excel, PowerPoint, metin ve kod dosyalarını parçalara böler, BM25 ile en ilgili
parçaları bulup soruya bağlam olarak ekler. Bağımlılıksız, çok dilli (Türkçe ekleri için kök kırpma, Çince/Japonca için
karakter ikilileri). Küçük bağlamlı yerel modeller yüzlerce sayfalık belgeye bu sayede "hâkim" olur."""
import os
import re
import json
import math
from collections import Counter

METIN_UZANTI = {
    ".txt", ".md", ".markdown", ".rst", ".csv", ".tsv", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log", ".xml",
    ".html", ".htm", ".css", ".js", ".ts", ".jsx", ".tsx", ".py", ".java", ".kt", ".c", ".h", ".cpp", ".hpp", ".cs", ".go",
    ".rs", ".rb", ".php", ".swift", ".dart", ".lua", ".sql", ".sh", ".bat", ".ps1", ".tex", ".srt", ".vue", ".svelte",
}
BELGE_UZANTI = {".pdf", ".docx", ".pptx", ".xlsx"}
YOKSAY = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "target", ".next", ".cache", ".iobor", "gguf"}
PARCA = 900       # karakter
ORTUSME = 150
MAKS_DOSYA = 400
MAKS_BOYUT = 8 * 1024 * 1024
_SOZ = re.compile(r"[^\W_]+", re.U)
_CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯฀-๿]")
_TRK = str.maketrans("İIı", "iii")
DURAK = set("ve veya ile bir bu şu o da de mi ne için gibi daha çok en ki the a an and or of to in is are was for on with as by at "
            "be it this that der die das und ist ein eine le la les et des un une el los las y es del que il di e".split())


def kokler(metin):
    """Arama sözcükleri: küçük harf, uzun sözcüklerde ilk 6 harf (çekim eklerini kırpar), CJK'da karakter ikilileri."""
    t = metin.lower().translate(_TRK)
    out = []
    for s in _SOZ.findall(t):
        if _CJK.search(s):
            harf = [c for c in s]
            out += harf if len(harf) == 1 else [harf[i] + harf[i + 1] for i in range(len(harf) - 1)]
        elif s not in DURAK and (len(s) > 1 or s.isdigit()):
            out.append(s[:6] if len(s) > 6 else s)
    return out


def parcala(metin, boy=PARCA, ortusme=ORTUSME):
    metin = re.sub(r"[ \t]+", " ", metin)
    paragraflar = [p.strip() for p in re.split(r"\n\s*\n", metin) if p.strip()]
    out, cur = [], ""
    for p in paragraflar:
        while len(p) > boy * 1.5:  # çok uzun paragrafı cümle/satır sınırından böl
            kes = max(p.rfind(". ", 0, boy), p.rfind("\n", 0, boy), p.rfind("。", 0, boy))
            kes = kes + 1 if kes > boy // 3 else boy
            if cur:
                out.append(cur)
                cur = ""
            out.append(p[:kes].strip())
            p = p[max(0, kes - ortusme):].strip()
        if len(cur) + len(p) + 2 > boy and cur:
            out.append(cur)
            cur = cur[-ortusme:] + "\n" + p if ortusme else p
        else:
            cur = (cur + "\n\n" + p) if cur else p
    if cur:
        out.append(cur)
    return [x for x in out if len(x.strip()) > 20]


def dosya_metni(yol):
    uz = os.path.splitext(yol)[1].lower()
    if uz in BELGE_UZANTI:
        import belge
        return belge.oku(yol, limit=3_000_000, sayfa=2000)
    with open(yol, "rb") as f:
        ham = f.read(MAKS_BOYUT)
    if b"\0" in ham[:2000]:
        return ""
    for kod in ("utf-8", "utf-16", "cp1254", "latin-1"):
        try:
            return ham.decode(kod)
        except UnicodeDecodeError:
            continue
    return ham.decode("utf-8", errors="ignore")


class Bilgi:
    """Kalıcı bilgi bankası: .iobor/bilgi.json. Parça: {k: kaynak, m: metin}."""

    def __init__(self, durum_dizin):
        self.yol = os.path.join(durum_dizin, "bilgi.json")
        self.parcalar = []
        self._indeks = None
        try:
            with open(self.yol, encoding="utf-8") as f:
                self.parcalar = json.load(f)
        except (OSError, ValueError):
            pass

    def __len__(self):
        return len(self.parcalar)

    def _kaydet(self):
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        with open(self.yol, "w", encoding="utf-8") as f:
            json.dump(self.parcalar, f, ensure_ascii=False)
        self._indeks = None

    def kaynaklar(self):
        return Counter(p["k"] for p in self.parcalar)

    def _dosyalar(self, yol):
        if os.path.isfile(yol):
            return [yol]
        out = []
        for k, dizinler, dosyalar in os.walk(yol):
            dizinler[:] = sorted(d for d in dizinler if d not in YOKSAY and not d.startswith("."))
            for f in sorted(dosyalar):
                uz = os.path.splitext(f)[1].lower()
                if uz in METIN_UZANTI or uz in BELGE_UZANTI:
                    tam = os.path.join(k, f)
                    try:
                        if os.path.getsize(tam) <= MAKS_BOYUT:
                            out.append(tam)
                    except OSError:
                        pass
                if len(out) >= MAKS_DOSYA:
                    return out
        return out

    def ekle(self, yol, ilerleme=None):
        """-> (eklenen_dosya, eklenen_parça, hatalar[])"""
        yol = os.path.abspath(os.path.expanduser(yol.strip().strip("\"'")))
        if not os.path.exists(yol):
            raise FileNotFoundError(yol)
        kok = yol if os.path.isdir(yol) else os.path.dirname(yol)
        dosya_n, parca_n, hatalar = 0, 0, []
        for tam in self._dosyalar(yol):
            ad = os.path.relpath(tam, kok) if os.path.isdir(yol) else os.path.basename(tam)
            if ilerleme:
                ilerleme(ad)
            try:
                metin = dosya_metni(tam)
            except Exception as e:  # noqa
                hatalar.append(f"{ad}: {e}")
                continue
            parcalar = parcala(metin)
            if not parcalar:
                continue
            self.parcalar = [p for p in self.parcalar if p["k"] != ad]  # aynı dosya yeniden eklenirse güncelle
            self.parcalar += [{"k": ad, "m": p} for p in parcalar]
            dosya_n += 1
            parca_n += len(parcalar)
        self._kaydet()
        return dosya_n, parca_n, hatalar

    def sil(self, kaynak=None):
        if kaynak:
            self.parcalar = [p for p in self.parcalar if p["k"] != kaynak]
        else:
            self.parcalar = []
        self._kaydet()

    def _hazirla(self):
        if self._indeks is not None:
            return self._indeks
        belgeler = [Counter(kokler(p["k"] + " " + p["m"])) for p in self.parcalar]
        df = Counter()
        for b in belgeler:
            df.update(b.keys())
        uzun = [sum(b.values()) for b in belgeler]
        ort = (sum(uzun) / len(uzun)) if uzun else 1
        self._indeks = (belgeler, df, uzun, ort)
        return self._indeks

    def ara(self, sorgu, k=4):
        """BM25 -> [(puan, kaynak, metin)]"""
        if not self.parcalar:
            return []
        belgeler, df, uzun, ort = self._hazirla()
        q = set(kokler(sorgu))
        if not q:
            return []
        n = len(belgeler)
        k1, b = 1.5, 0.75
        puanlar = []
        for i, tf in enumerate(belgeler):
            p = 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                    p += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * uzun[i] / ort))
            if p > 0:
                puanlar.append((p, i))
        puanlar.sort(reverse=True)
        return [(round(p, 2), self.parcalar[i]["k"], self.parcalar[i]["m"]) for p, i in puanlar[:k]]

    def baglam(self, sorgu, limit=3600, k=5):
        """Modele eklenecek bağlam metni ve kullanılan kaynak adları."""
        sonuc = self.ara(sorgu, k=k)
        if not sonuc:
            return "", []
        en = sonuc[0][0]
        parca, kaynaklar, toplam = [], [], 0
        for p, kaynak, metin in sonuc:
            if p < en * 0.25 or toplam + len(metin) > limit:
                continue
            parca.append(f"[{kaynak}]\n{metin}")
            toplam += len(metin)
            if kaynak not in kaynaklar:
                kaynaklar.append(kaynak)
        return "\n\n---\n\n".join(parca), kaynaklar
