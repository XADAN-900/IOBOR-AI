"""Donanım tarama + model seçimi. Sadece standart kütüphane kullanır (torch kurulmadan çalışır)."""
import os
import sys
import shutil
import subprocess
import platform
import ctypes
import json
import glob

# En iyiden en hafife. Hepsi 4-bit (Q4_K_M) GGUF.
# bellek: o modda gereken minimum kullanılabilir bellek (GB). disk: yaklaşık dosya boyutu (GB).
def _g4(ad, etiket, repo, disk, **bellek):
    return dict(ad=ad, etiket=etiket, repo=repo, disk=disk, bellek=bellek)


MODELLER = [
    _g4("gemma4_26b", "Gemma 4 26B", "unsloth/gemma-4-26B-A4B-it-GGUF", 17.0, cuda=22.0, mps=20.0),
    _g4("gemma4_12b", "Gemma 4 12B", "unsloth/gemma-4-12b-it-GGUF", 7.1, cuda=11.0, mps=14.0),
    _g4("gemma4_e4b", "Gemma 4 E4B", "unsloth/gemma-4-E4B-it-GGUF", 5.0, cuda=7.5, mps=8.0, cpu=9.0),
    _g4("gemma4_e2b", "Gemma 4 E2B", "unsloth/gemma-4-E2B-it-GGUF", 3.1, cuda=3.8, mps=5.0, cpu=4.0, hybrid=4.0),
    dict(
        ad="trendyol8b",
        etiket="Trendyol LLM 8B",
        repo="bartowski/Trendyol-LLM-8b-chat-v2.0-GGUF",
        disk=4.9,
        bellek={"cuda": 7.5, "mps": 11.0},
        otomatik=False,
    ),
    dict(
        ad="qwen7b",
        etiket="Qwen2.5 7B",
        repo="bartowski/Qwen2.5-7B-Instruct-GGUF",
        disk=4.7,
        bellek={"cuda": 7.5, "mps": 11.0},
        otomatik=False,
    ),
    dict(
        ad="cosmos9b",
        etiket="Turkish Gemma 9B",
        repo="DevQuasar/ytu-ce-cosmos.Turkish-Gemma-9b-v0.1-GGUF",
        disk=5.8,
        bellek={"cuda": 8.0, "mps": 12.0},
        otomatik=False,
    ),
    dict(
        ad="qwen3_4b",
        etiket="Qwen3 4B",
        repo="unsloth/Qwen3-4B-Instruct-2507-GGUF",
        disk=2.5,
        bellek={"cuda": 3.5, "mps": 5.0, "cpu": 5.0, "hybrid": 5.0},
    ),
    dict(
        ad="gemma",
        etiket="Gemma 3 4B",
        repo="bartowski/google_gemma-3-4b-it-GGUF",
        disk=2.5,
        bellek={"cuda": 3.5, "mps": 5.0, "cpu": 5.0, "hybrid": 5.0},
    ),
    dict(
        ad="qwen3b",
        etiket="Qwen2.5 3B",
        repo="Qwen/Qwen2.5-3B-Instruct-GGUF",
        disk=2.0,
        bellek={"cuda": 2.8, "mps": 4.0, "cpu": 3.8, "hybrid": 3.8},
    ),
    # Özel Türkçe / Kod modelleri (--model veya /model ile seçilebilir)
    dict(
        ad="tr_asistan3b",
        etiket="Türkçe Asistan 3B",
        repo="AlienTurk/Turkish-Asistant-gguf",
        disk=2.0,
        bellek={"cuda": 2.8, "mps": 4.0, "cpu": 3.8, "hybrid": 3.8},
        otomatik=False,
    ),
    dict(
        ad="coder7b",
        etiket="Qwen2.5 Coder 7B",
        repo="bartowski/Qwen2.5-Coder-7B-Instruct-GGUF",
        disk=4.7,
        bellek={"cuda": 7.5, "mps": 11.0, "cpu": 9.0, "hybrid": 9.0},
        otomatik=False,
    ),
    dict(
        ad="coder3b",
        etiket="Qwen2.5 Coder 3B",
        repo="Qwen/Qwen2.5-Coder-3B-Instruct-GGUF",
        disk=2.0,
        bellek={"cuda": 2.8, "mps": 4.0, "cpu": 3.8, "hybrid": 3.8},
        otomatik=False,
    ),
    # Çok düşük bellekli cihazlar (< 4 GB RAM) için son çare
    dict(
        ad="qwen1b",
        etiket="Qwen2.5 1.5B",
        repo="Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        disk=1.1,
        bellek={"cuda": 0.0, "mps": 2.5, "cpu": 2.2, "hybrid": 2.2},
    ),
    dict(
        ad="qwen05b",
        etiket="Qwen2.5 0.5B",
        repo="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        disk=0.4,
        bellek={"cuda": 0.0, "mps": 0.0, "cpu": 0.0, "hybrid": 0.0},
    ),
]


def dosya_sec(dosyalar):
    """Repo dosyaları içinden tek parça Q4 GGUF seç (bölünmüş parçaları ve mmproj'u atla)."""
    d = [f for f in dosyalar if f.lower().endswith(".gguf") and not any(x in f.lower() for x in ("-of-", "mmproj", "mtp", "assistant"))]
    for anahtar in ("q4_k_m", "q4_k_s", "q4_0", "q4"):
        for f in d:
            if anahtar in f.lower():
                return f
    return d[0] if d else None


def _calistir(cmd, timeout=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="ignore")
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def ram_gb():
    try:
        import psutil
        return psutil.virtual_memory().total / 1024 ** 3
    except Exception:
        pass
    try:
        if os.name == "nt":
            class MS(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 1024 ** 3
        if sys.platform == "darwin":
            return int(_calistir(["sysctl", "-n", "hw.memsize"]).strip()) / 1024 ** 3
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) / 1024 ** 2
    except Exception:
        return 8.0


def nvidia_detay():
    """(gpu_adı, vram_gb, surucu_surum) ya da None"""
    yollar = [
        shutil.which("nvidia-smi"),
        r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
        r"C:\Windows\System32\nvidia-smi.exe",
    ]
    for y in yollar:
        if y and os.path.exists(y):
            cikti = _calistir([y, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
            en_iyi = None
            for satir in cikti.strip().splitlines():
                parcalar = [p.strip() for p in satir.rsplit(",", 2)]
                if len(parcalar) == 3:
                    ad, mb_s, drv = parcalar
                    try:
                        v = float(mb_s) / 1024
                        if not en_iyi or v > en_iyi[1]:
                            en_iyi = (ad, v, drv)
                    except ValueError:
                        pass
            if en_iyi:
                return en_iyi
    return None


def nvidia():
    """(gpu_adı, vram_gb) ya da None"""
    d = nvidia_detay()
    return (d[0], d[1]) if d else None


def diger_gpu():
    """NVIDIA dışı (AMD/Intel) ayrı ekran kartı: (ad, vram_gb) ya da None. Dahili GPU'lar atlanır."""
    bulunan = []
    if os.name == "nt":
        try:
            import winreg
            kok = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            for i in range(8):
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{kok}\\{i:04d}") as k:
                        ad = winreg.QueryValueEx(k, "DriverDesc")[0]
                        bayt = winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")[0]
                        bulunan.append((ad, int(bayt) / 1024 ** 3))
                except OSError:
                    continue
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        for y in glob.glob("/sys/class/drm/card*/device/mem_info_vram_total"):
            try:
                with open(y) as f:
                    bulunan.append(("AMD GPU", int(f.read()) / 1024 ** 3))
            except (OSError, ValueError):
                pass
    bulunan = [b for b in bulunan if b[1] >= 3.0 and "nvidia" not in b[0].lower()]
    return max(bulunan, key=lambda b: b[1]) if bulunan else None


def cekirdek():
    try:
        import psutil
        return psutil.cpu_count(logical=False) or os.cpu_count() or 4
    except Exception:
        return max(1, (os.cpu_count() or 4) // 2)


def tara():
    ram = ram_gb()
    h = dict(
        ram=ram,
        cekirdek=cekirdek(),
        os=platform.system(),
        gpu=None,
        vram=0.0,
        surucu="",
        tur="cpu",
    )
    gpu = nvidia_detay()
    if gpu:
        h.update(tur="cuda", gpu=gpu[0], vram=gpu[1], surucu=gpu[2])
    elif sys.platform == "darwin" and platform.machine() == "arm64":
        h.update(tur="mps", gpu="Apple Silicon", vram=ram * 0.65)
    else:
        d = diger_gpu()
        if d:
            h.update(tur="vulkan", gpu=d[0], vram=d[1])
    try:
        h["bos_disk"] = shutil.disk_usage(os.getcwd()).free / 1024 ** 3
    except Exception:
        h["bos_disk"] = 20.0
    return h


def hibrit_mi(h, tur=None):
    """Düşük VRAM'li GPU + yeterli RAM durumunda GPU+CPU hibrit mod kullanılır mı?"""
    tur = tur or h["tur"]
    return tur in ("cuda", "vulkan") and h["vram"] < 3.5 and h["ram"] >= 6.0


def mod_anahtari(h, tur=None):
    tur = tur or h["tur"]
    return "hybrid" if hibrit_mi(h, tur) else "cuda" if tur == "vulkan" else tur


def bellek(h, tur=None):
    """Bağlam uzunluğu ve model seçimi için kullanılabilir efektif bellek (GB)."""
    tur = tur or h["tur"]
    if tur == "mps":
        return h["vram"]
    if tur in ("cuda", "vulkan"):
        if hibrit_mi(h, tur):
            return min(h["ram"] * 0.6, 8.0)
        return h["vram"]
    return h["ram"] * 0.6


def adaylar(h, tur=None, zorla=None):
    """Bu cihaza sığan modeller, en iyiden en hafife. Disk yetmeyenleri eler."""
    tur = tur or h["tur"]
    anahtar = mod_anahtari(h, tur)
    b = bellek(h, tur)
    liste = [
        m for m in MODELLER
        if m.get("otomatik", True) and anahtar in m["bellek"] and b >= m["bellek"][anahtar]
    ]
    if zorla:
        z = [m for m in MODELLER if m["ad"] == zorla]
        if z:
            return z + [m for m in liste if m["ad"] != zorla]
    ok = [m for m in liste if h["bos_disk"] >= m["disk"] * 1.15]
    return ok or liste[-1:] or MODELLER[-1:]


OZEL_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".iobor", "modeller.json")


def _ozel_yukle():
    try:
        with open(OZEL_DOSYA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


MODELLER += _ozel_yukle()


def ozel_ekle(repo, disk):
    """HuggingFace'ten elle seçilen modeli kalıcı listeye ekler."""
    ad = "hf_" + "".join(c if c.isalnum() or c in "-._" else "_" for c in repo.split("/")[-1]).lower()
    m = dict(ad=ad, etiket=repo.split("/")[-1], repo=repo, disk=round(disk, 1), otomatik=False,
             bellek={k: 0.0 for k in ("cuda", "mps", "cpu", "hybrid")})
    if not bul(ad):
        MODELLER.append(m)
        os.makedirs(os.path.dirname(OZEL_DOSYA), exist_ok=True)
        liste = _ozel_yukle() + [m]
        with open(OZEL_DOSYA, "w", encoding="utf-8") as f:
            json.dump(liste, f, ensure_ascii=False, indent=1)
    return bul(ad)


def bul(ad):
    return next((m for m in MODELLER if m["ad"] == ad), None)


if __name__ == "__main__":
    h = tara()
    print(h)
    print("mod:", mod_anahtari(h), "efektif bellek:", round(bellek(h), 2), "GB")
    print([m["ad"] for m in adaylar(h)])
