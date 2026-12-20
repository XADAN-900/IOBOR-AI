"""Sesli kullanım: cevapları sesli okuma (/ses) ve mikrofonla konuşma (/dinle).
- Okuma: pyttsx3 (çevrimdışı; Windows'ta SAPI sesleri). Cevabın diline uygun ses otomatik seçilir.
- Dinleme: faster-whisper (çevrimdışı, 99 dil, dili kendisi tanır) + sounddevice. İlk kullanımda kurulur/indirilir.
Paketler ilk kullanımda otomatik kurulur; kurulamazsa IOBOR AI normal çalışmaya devam eder."""
import os
import re
import sys
import json
import subprocess
_NW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

import araclar
import dil as _dil

_OKUYAN = {"p": None}
_WHISPER = {}

_KONUS_KOD = r"""
import sys, json, pyttsx3
a = json.loads(sys.stdin.read())
e = pyttsx3.init()
if a.get("ses"):
    try: e.setProperty("voice", a["ses"])
    except Exception: pass
e.setProperty("rate", a.get("hiz", 185))
e.say(a["metin"]); e.runAndWait()
"""

_SESLER_KOD = r"""
import json, pyttsx3
e = pyttsx3.init()
out = []
for v in e.getProperty("voices"):
    out.append([v.id, v.name or "", " ".join(str(l) for l in (v.languages or []))])
print(json.dumps(out))
"""
_SES_LISTESI = {}


def _konusulabilir(metin):
    """Markdown, kod ve sembolleri ayıklar; sesli okumaya uygun düz metin."""
    t = re.sub(r"```.*?```", " ", metin, flags=re.S)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"^\s*#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*[-*•]\s+", "", t, flags=re.M)
    t = re.sub(r"[*_>|#~]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:4000]


def _sesler():
    if "liste" not in _SES_LISTESI:
        araclar.gerek("pyttsx3")
        r = subprocess.run([sys.executable, "-c", _SESLER_KOD], capture_output=True, text=True, encoding="utf-8",
                           errors="ignore", timeout=30, creationflags=_NW)
        try:
            _SES_LISTESI["liste"] = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            _SES_LISTESI["liste"] = []
    return _SES_LISTESI["liste"]


def ses_sec(kod):
    """Dile uygun sistem sesi (ör. Windows'ta 'Microsoft Tolga - Turkish'). Yoksa None (varsayılan ses)."""
    ing = _dil.en_ad(kod).split()[0].lower()  # "turkish", "german", "simplified" -> aşağıda düzeltilir
    if kod in ("zh", "zh-TW"):
        ing = "chinese"
    k = kod.split("-")[0].lower()
    dil_deseni = re.compile(rf"(?<![a-z]){k}(?:[-_][a-z]{{2}})?(?![a-z])")   # 'tr_TR', 'tr-TR', '\x05tr'
    kimlik_deseni = re.compile(rf"[_.\\]{k}[-_][a-z]{{2}}[_.]")              # 'TTS_MS_TR-TR_TOLGA', 'voice.tr-TR.Yelda'
    for vid, ad, diller in _sesler():
        a = f"{vid} {ad}".lower()
        if ing in a or ing in diller.lower() or dil_deseni.search(diller.lower().replace("\\x05", " ")) or kimlik_deseni.search(a):
            return vid
    return None


def durdur():
    p = _OKUYAN["p"]
    if p and p.poll() is None:
        try:
            p.kill()
        except Exception:
            pass
    _OKUYAN["p"] = None


def konus(metin, kod="tr"):
    """Arka planda sesli okur (IOBOR AI'yı bekletmez). Yeni cevap gelince eskisi susturulur. -> hata metni ya da ''."""
    t = _konusulabilir(metin)
    if not t:
        return ""
    durdur()
    try:
        araclar.gerek("pyttsx3")
        ses = ses_sec(kod)
        p = subprocess.Popen([sys.executable, "-c", _KONUS_KOD], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, text=True, encoding="utf-8", creationflags=_NW)
        p.stdin.write(json.dumps({"metin": t, "ses": ses}, ensure_ascii=False))
        p.stdin.close()
        _OKUYAN["p"] = p
        return "" if ses or kod in ("en",) else f"{_dil.en_ad(kod)} has no system voice; using the default voice."
    except Exception as e:  # noqa
        return f"could not start read-aloud: {e}"


def dinle(console, model_boyut="base", kok="."):
    """Mikrofondan konuşmayı kaydeder, yazıya döker. -> (metin, dil_kodu) ya da (None, hata)."""
    try:
        with console.status("preparing voice components (may take a few minutes the first time)...", spinner="dots",
                            spinner_style="dodger_blue1"):
            np = araclar.gerek("numpy")
            sd = araclar.gerek("sounddevice")
            fw = araclar.gerek("faster_whisper", "faster-whisper")
            if model_boyut not in _WHISPER:
                _WHISPER[model_boyut] = fw.WhisperModel(model_boyut, device="cpu", compute_type="int8",
                                                        download_root=os.path.join(kok, ".iobor", "whisper"))
    except Exception as e:  # noqa
        return None, f"speech recognition could not be installed: {e}"
    parcalar = []

    def cb(indata, frames, zaman, durum):
        parcalar.append(indata.copy())

    try:
        with sd.InputStream(samplerate=16000, channels=1, dtype="float32", callback=cb):
            console.input("[bold red]● recording[/bold red] [grey62]speak, press Enter when done[/grey62] ")
    except KeyboardInterrupt:
        return None, "iptal edildi"
    except Exception as e:  # noqa
        return None, f"could not open the microphone: {e}"
    if not parcalar:
        return None, "no audio captured"
    ses = np.concatenate(parcalar)[:, 0]
    if len(ses) < 16000 * 0.4:
        return None, "recording too short"
    with console.status("transcribing...", spinner="dots", spinner_style="dodger_blue1"):
        parca, bilgi = _WHISPER[model_boyut].transcribe(ses, beam_size=1, vad_filter=True)
        metin = " ".join(p.text.strip() for p in parca).strip()
    if not metin:
        return None, "could not understand the speech"
    kod = getattr(bilgi, "language", None)
    if kod == "zh":
        kod = _dil.tespit(metin)[0] or "zh"
    return metin, (kod if kod in _dil.DILLER else None)
