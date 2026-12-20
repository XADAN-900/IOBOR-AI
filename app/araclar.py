"""Açık kaynak yardımcı araçlar: web arama (ddgs), sayfa okuma (trafilatura), MCP istemcisi, geri alma, proje hafızası."""
import os
import sys
import json
import shutil
import queue
import threading
import subprocess
_NW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
import importlib

HAFIZA_DOSYA = "IOBOR.md"


# ------------------------------------------------------------------ tembel kurulum
_DENENDI = set()


def gerek(modul, paket=None):
    try:
        return importlib.import_module(modul)
    except ImportError:
        if modul in _DENENDI:  # bir kez denendi, tekrar pip çalıştırıp zaman kaybetme
            raise
        _DENENDI.add(modul)
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", paket or modul],
            capture_output=True, creationflags=_NW,
        )
        importlib.invalidate_caches()
        return importlib.import_module(modul)


# ------------------------------------------------------------------ web
def web_sonuclari(sorgu, adet=6, bolge="tr-tr"):
    """-> [{title, href, body}]"""
    DDGS = gerek("ddgs").DDGS
    return list(DDGS(timeout=15).text(sorgu, region=bolge, max_results=adet))


def web_ara(sorgu, adet=6, bolge="tr-tr"):
    """-> (metin, bulunan_url_kumesi)"""
    sonuc = web_sonuclari(sorgu, adet, bolge)
    urller, satir = set(), []
    for i, r in enumerate(sonuc, 1):
        url = r.get("href", "")
        urller.add(url)
        satir.append(f"{i}. {r.get('title', '')[:100]}\n   {url}\n   {r.get('body', '')[:220]}")
    return "\n".join(satir) or "no results found", urller


def web_getir(url, limit=3500, baslangic=0):
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("sadece http/https adresleri okunur")
    t = gerek("trafilatura")
    ham = t.fetch_url(url)
    if not ham:
        raise RuntimeError("sayfa indirilemedi")
    metin = t.extract(ham, include_links=False, include_tables=True) or ""
    if not metin:
        raise RuntimeError("sayfada okunabilir metin yok")
    parca = metin[baslangic:baslangic + limit]
    if baslangic + limit < len(metin):
        parca += f"\n...(to continue use start=\"{baslangic + limit}\"; toplam {len(metin)} karakter)"
    return parca


# ------------------------------------------------------------------ geri alma
class Yedek:
    """Her görev bir grup; /geri son grubun dosya değişikliklerini geri alır. Kabuk komutlarını geri alamaz."""
    SINIR = 20 * 1024 * 1024

    def __init__(self):
        self.gruplar = []

    def yeni_grup(self):
        if not self.gruplar or self.gruplar[-1]:
            self.gruplar.append([])
        del self.gruplar[:-20]

    def al(self, yol):
        """Değişiklikten ÖNCE çağrılır."""
        if not self.gruplar:
            self.gruplar.append([])
        if os.path.isdir(yol):
            for k, _, dosyalar in os.walk(yol):
                for f in dosyalar:
                    self.al(os.path.join(k, f))
            return
        eski = None
        if os.path.isfile(yol):
            if os.path.getsize(yol) > self.SINIR:
                return
            with open(yol, "rb") as f:
                eski = f.read()
        self.gruplar[-1].append((yol, eski))

    def geri(self):
        while self.gruplar and not self.gruplar[-1]:
            self.gruplar.pop()
        if not self.gruplar:
            return []
        yapilan = []
        for yol, eski in reversed(self.gruplar.pop()):
            if eski is None:
                if os.path.isfile(yol):
                    os.remove(yol)
            else:
                os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
                with open(yol, "wb") as f:
                    f.write(eski)
            if yol not in yapilan:
                yapilan.append(yol)
        return yapilan


# ------------------------------------------------------------------ proje hafızası / özel komutlar / oturum
def hafiza_oku(kok, limit=2000):
    for ad in (HAFIZA_DOSYA,):
        try:
            with open(os.path.join(kok, ad), encoding="utf-8", errors="ignore") as f:
                return f.read(limit).strip()
        except OSError:
            continue
    return ""


def ozel_komutlar(durum_dizin):
    """.iobor/komutlar/<ad>.md -> /<ad>. İçindeki $ARG kullanıcının yazdığıyla değişir."""
    dizin = os.path.join(durum_dizin, "komutlar")
    out = {}
    if os.path.isdir(dizin):
        for f in sorted(os.listdir(dizin)):
            if f.endswith(".md"):
                with open(os.path.join(dizin, f), encoding="utf-8", errors="ignore") as fh:
                    out["/" + f[:-3].lower()] = fh.read().strip()
    return out


def oturum_kaydet(durum_dizin, gecmis):
    os.makedirs(durum_dizin, exist_ok=True)
    with open(os.path.join(durum_dizin, "oturum.json"), "w", encoding="utf-8") as f:
        json.dump(gecmis[-60:], f, ensure_ascii=False)


def oturum_yukle(durum_dizin):
    try:
        with open(os.path.join(durum_dizin, "oturum.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


# ------------------------------------------------------------------ MCP (Model Context Protocol) - stdio
HAZIR_MCP = {
    "dosya": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem@2.4.3", "{kok}"]},
    "hafiza": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-memory@2.2.3"]},
    "dusunce": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-sequential-thinking@2.2.1"]},
}


class McpSunucu:
    def __init__(self, ad, ayar):
        self.ad, self.no, self.kuyruk, self.araclar = ad, 0, queue.Queue(), []
        komut = shutil.which(ayar["command"])
        if not komut:
            raise RuntimeError(f"'{ayar['command']}' is not installed" + (" (install Node.js)" if ayar["command"] == "npx" else ""))
        self.p = subprocess.Popen(
            [komut] + list(ayar.get("args", [])),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            env=dict(os.environ, **ayar.get("env", {})), creationflags=_NW,
        )
        threading.Thread(target=self._oku, daemon=True).start()
        try:
            self._istek("initialize", {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "IOBOR AI", "version": "1.0"},
            }, sure=120)
            self._yaz({"jsonrpc": "2.0", "method": "notifications/initialized"})
            imlec = None
            while True:
                r = self._istek("tools/list", {"cursor": imlec} if imlec else {})
                self.araclar += r.get("tools", [])
                imlec = r.get("nextCursor")
                if not imlec:
                    break
        except Exception:
            self.kapat()
            raise

    def _oku(self):
        for satir in self.p.stdout:
            try:
                self.kuyruk.put(json.loads(satir))
            except ValueError:
                pass
        self.kuyruk.put(None)

    def _yaz(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.p.stdin.flush()

    def _istek(self, metot, params, sure=60):
        self.no += 1
        no = self.no
        self._yaz({"jsonrpc": "2.0", "id": no, "method": metot, "params": params})
        while True:
            try:
                m = self.kuyruk.get(timeout=sure)
            except queue.Empty:
                raise RuntimeError(f"MCP '{self.ad}' did not answer within {sure}s")
            if m is None:
                raise RuntimeError(f"MCP '{self.ad}' closed")
            if "method" in m:  # sunucudan gelen bildirim/istek
                if "id" in m:
                    cevap = {"jsonrpc": "2.0", "id": m["id"]}
                    if m["method"] == "ping":
                        cevap["result"] = {}
                    else:
                        cevap["error"] = {"code": -32601, "message": "desteklenmiyor"}
                    self._yaz(cevap)
                continue
            if m.get("id") != no:
                continue
            if "error" in m:
                raise RuntimeError(m["error"].get("message", "MCP error"))
            return m.get("result", {})

    def cagir(self, arac, arg):
        r = self._istek("tools/call", {"name": arac, "arguments": arg}, sure=180)
        metin = "\n".join(c.get("text", f"[{c.get('type')}]") for c in r.get("content", []))
        return ("[hata] " if r.get("isError") else "") + (metin[:4000] or "(boş)")

    def kapat(self):
        try:
            self.p.terminate()
        except Exception:
            pass


class Mcp:
    """Ayar: .iobor/mcp.json  {"mcpServers": {ad: {command, args, env}}}"""

    def __init__(self, durum_dizin):
        self.yol = os.path.join(durum_dizin, "mcp.json")
        self.sunucular, self.hatalar = {}, {}

    def ayar(self):
        try:
            with open(self.yol, encoding="utf-8") as f:
                return json.load(f).get("mcpServers", {})
        except (OSError, ValueError):
            return {}

    def _yaz(self, a):
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        with open(self.yol, "w", encoding="utf-8") as f:
            json.dump({"mcpServers": a}, f, ensure_ascii=False, indent=1)

    def ekle(self, ad, kok):
        if ad not in HAZIR_MCP:
            raise ValueError("built-in servers: " + ", ".join(HAZIR_MCP))
        s = dict(HAZIR_MCP[ad])
        s["args"] = [x.replace("{kok}", kok) for x in s["args"]]
        a = self.ayar()
        a[ad] = s
        os.makedirs(kok, exist_ok=True)
        self._yaz(a)

    def sil(self, ad):
        a = self.ayar()
        a.pop(ad, None)
        self._yaz(a)
        s = self.sunucular.pop(ad, None)
        if s:
            s.kapat()

    def baglan(self):
        self.hatalar = {}
        for ad, ay in self.ayar().items():
            if ad not in self.sunucular:
                try:
                    self.sunucular[ad] = McpSunucu(ad, ay)
                except Exception as e:
                    self.hatalar[ad] = str(e)

    def ozet(self, limit=1500):
        satir = []
        for ad, s in self.sunucular.items():
            for t in s.araclar:
                alanlar = ",".join((t.get("inputSchema") or {}).get("properties", {}))
                satir.append(f"- {ad}/{t['name']}({alanlar})")
        return "\n".join(satir)[:limit]

    def cagir(self, sunucu, arac, arg):
        if sunucu not in self.sunucular:
            return f"[hata] MCP sunucusu yok: {sunucu}"
        return self.sunucular[sunucu].cagir(arac, arg)

    def kapat(self):
        for s in self.sunucular.values():
            s.kapat()
        self.sunucular = {}

# ------------------------------------------------------------------ kişisel hafıza (oturumlar arası, kullanıcı hakkında)
KISISEL_SINIR = 40


def _kisisel_yol(durum_dizin):
    return os.path.join(durum_dizin, "hafiza.json")


def kisisel_oku(durum_dizin):
    try:
        with open(_kisisel_yol(durum_dizin), encoding="utf-8") as f:
            v = json.load(f)
        return [str(x) for x in v][:KISISEL_SINIR] if isinstance(v, list) else []
    except (OSError, ValueError):
        return []


def kisisel_ekle(durum_dizin, not_):
    not_ = " ".join((not_ or "").split())[:300]
    if not not_:
        return kisisel_oku(durum_dizin)
    liste = [x for x in kisisel_oku(durum_dizin) if x.lower() != not_.lower()]
    liste.append(not_)
    liste = liste[-KISISEL_SINIR:]
    os.makedirs(durum_dizin, exist_ok=True)
    with open(_kisisel_yol(durum_dizin), "w", encoding="utf-8") as f:
        json.dump(liste, f, ensure_ascii=False, indent=1)
    return liste


def kisisel_sil(durum_dizin, hangisi):
    """hangisi: 1'den başlayan sıra numarası ya da 'hepsi'. -> silinen not sayısı"""
    liste = kisisel_oku(durum_dizin)
    if str(hangisi).strip().lower() in ("hepsi", "tümü", "tumu", "all"):
        n, liste = len(liste), []
    else:
        try:
            i = int(hangisi) - 1
        except ValueError:
            return 0
        if not 0 <= i < len(liste):
            return 0
        del liste[i]
        n = 1
    os.makedirs(durum_dizin, exist_ok=True)
    with open(_kisisel_yol(durum_dizin), "w", encoding="utf-8") as f:
        json.dump(liste, f, ensure_ascii=False, indent=1)
    return n


# ------------------------------------------------------------------ pano (kopyala / yapıştır)
def pano_yaz(metin):
    gerek("pyperclip").copy(metin)


def pano_oku():
    return gerek("pyperclip").paste() or ""
