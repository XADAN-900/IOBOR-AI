"""IOBOR AI tek giriş noktası: kurulum (ilk sefer) -> temizlik -> sohbet.
Kullanım: IOBOR.bat  |  IOBOR.bat --model qwen3_4b  |  IOBOR.bat --yeniden  |  ./IOBOR.sh"""
import os
import re
import sys
import json
import shutil
import tempfile
import platform
import subprocess
_NW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
import threading
import time
import importlib.util

KOK = os.path.dirname(os.path.abspath(__file__))
os.chdir(KOK)
sys.path.insert(0, KOK)
STATE = os.path.join(KOK, ".iobor")
DURUM = os.path.join(STATE, "durum.json")
LOG = os.path.join(STATE, "kurulum.log")
HF = os.path.join(STATE, "hf")
MODEL_KLASOR = os.path.join(KOK, "gguf")
WHL = "https://abetlen.github.io/llama-cpp-python/whl/"
SURUM = 7
LLAMA_MIN = "0.3.26"  # Gemma 4 ve Vulkan paketleri için

os.makedirs(STATE, exist_ok=True)
os.environ.update(
    HF_HOME=HF,
    HF_HUB_DISABLE_SYMLINKS_WARNING="1",
    HF_HUB_DISABLE_PROGRESS_BARS="1",
    TQDM_DISABLE="1",
    HF_HUB_VERBOSITY="error",
    CUDA_CACHE_MAXSIZE="4294967296",  # yeni nesil kartlarda JIT ile derlenen GPU çekirdekleri 4 GB'a kadar saklansın (her açılışta yeniden derlenmesin)
    HF_HUB_DISABLE_TELEMETRY="1",
    PYTHONUTF8="1",
)
for s in (sys.stdout, sys.stderr):
    if hasattr(s, "reconfigure"):
        s.reconfigure(encoding="utf-8")


def pip(args):
    with open(LOG, "a", encoding="utf-8") as lf:
        return subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q"] + args,
            stdout=lf,
            stderr=subprocess.STDOUT, creationflags=_NW,
        ).returncode


def kurulu(modul):
    """Paket zaten kuruluysa True (içe aktarmadan, ms düzeyinde)."""
    try:
        return importlib.util.find_spec(modul) is not None
    except Exception:
        return False


def pip_gerek(*cift):
    """(import_adi, pip_adi) çiftlerinden yalnızca eksik olanları kurar. Hepsi varsa pip hiç çalışmaz. 0 = tamam."""
    eksik = [p for m, p in cift if not kurulu(m)]
    return pip(eksik) if eksik else 0


def yetenek_log(m):
    try:
        with open(LOG, "a", encoding="utf-8") as lf:
            lf.write(f"\n[yetenek] {m}\n")
    except OSError:
        pass


def yetenek_baslat():
    """Eksik yetenekleri arka planda indirir (kurulu olanlara dokunmaz, eksik yoksa ağa çıkmaz). Dönen: thread ya da None."""
    if not yetenek.eksikler():
        return None
    th = threading.Thread(target=yetenek.eksikleri_indir, args=(yetenek_log,), daemon=True)
    th.start()
    return th


def llama_surum():
    try:
        from importlib.metadata import version
        return version("llama_cpp_python")
    except Exception:
        return None


def py(kod):
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, errors="ignore", cwd=KOK, creationflags=_NW)
    return r.returncode == 0 and "OK" in r.stdout


if not (kurulu("rich") and kurulu("psutil")):
    print("Preparing IOBOR AI...")
    if pip_gerek(("rich", "rich"), ("psutil", "psutil")):
        print("Check your internet connection (pip could not install packages).")
        input("Press Enter to close...")
        sys.exit(1)

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    Progress, BarColumn, TextColumn, TimeRemainingColumn, SpinnerColumn,
    DownloadColumn, TaskProgressColumn, TransferSpeedColumn,
)
from banner import logo
import donanim
import yetenek

console = Console()


def durum_oku():
    try:
        with open(DURUM, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def durum_yaz(d):
    with open(DURUM, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def model_dizin(ad):
    return os.path.join(MODEL_KLASOR, ad)


def model_dosya(ad):
    """Hazırsa (veya klasörde geçerli .gguf varsa) .gguf yolunu döndürür."""
    dizin = model_dizin(ad)
    try:
        with open(os.path.join(dizin, ".hazir"), encoding="utf-8") as f:
            yol = os.path.join(dizin, f.read().strip())
        if os.path.isfile(yol) and os.path.getsize(yol) > 50 * 1024 * 1024:
            return yol
    except OSError:
        pass
    if os.path.isdir(dizin):
        for k, _, dosyalar in os.walk(dizin):
            for f in sorted(dosyalar):
                if f.lower().endswith(".gguf") and not f.lower().endswith((".incomplete", ".part")):
                    tam = os.path.join(k, f)
                    try:
                        if os.path.getsize(tam) > 50 * 1024 * 1024:
                            with open(os.path.join(dizin, ".hazir"), "w", encoding="utf-8") as hf:
                                hf.write(os.path.relpath(tam, dizin))
                            return tam
                    except OSError:
                        pass
    return None


_DOGRULA = {"motor_hatasi": False}


def gpu_katman_testi(h, yol):
    """Model VRAM'e sığıyorsa tüm katmanlar GPU'da (gerçek kullanım gibi), sığmıyorsa 1 katman test edilir."""
    try:
        gb = os.path.getsize(yol) / 1024 ** 3
    except OSError:
        gb = 0
    v = h.get("vram") or 0
    return -1 if (v == 0 or v >= gb + 1.2) else 1


def model_dogrula(yol, gpu=False, ngl=1):
    """GGUF dosyasının yüklü llama-cpp-python ile açılıp cevap üretebildiğini doğrular.
    gpu=True: tek katmanı GPU'ya vererek CUDA/Vulkan yolunu da dener (ör. RTX 50xx için uyumsuz derlemeyi yakalar).
    Başarısızlık nedeni motor çökmesiyse (0xc000001d vb.) _DOGRULA['motor_hatasi'] True olur; model bozuk sayılmaz."""
    kod = (
        "import sys, cuda_yol; cuda_yol.ekle(); from llama_cpp import Llama; "
        f"m=Llama(model_path=sys.argv[1], n_ctx={1024 if gpu else 512}, n_gpu_layers={ngl if gpu else 0}, flash_attn={bool(gpu)}, verbose={bool(gpu)}); "
        f"m.create_chat_completion(messages=[{{'role':'user','content':'merhaba'}}], max_tokens={16 if gpu else 4}); "
        "print('OK')"
    )
    try:
        r = subprocess.run([sys.executable, "-c", kod, yol], capture_output=True, text=True, errors="ignore", cwd=KOK, timeout=480 if gpu else 240, creationflags=_NW)
    except subprocess.TimeoutExpired:
        _DOGRULA["motor_hatasi"] = True
        return False
    if r.returncode == 0 and "OK" in r.stdout:
        if gpu:
            # Yeni nesil kartta (ör. RTX 50) uyumsuz derleme hata vermez, sessizce CPU'ya düşer ve çıkarım çok yavaşlar.
            gunluk = (r.stderr or "") + (r.stdout or "")
            m = re.search(r"offloaded (\d+)/(\d+) layers to GPU", gunluk)
            gpu_kullanildi = bool(m and int(m.group(1)) > 0) or bool(re.search(r"(?:CUDA|Vulkan)\d* model buffer size", gunluk, re.I))
            if not gpu_kullanildi:
                _DOGRULA["motor_hatasi"] = True
                with open(LOG, "a", encoding="utf-8") as lf:
                    lf.write(f"\n[model_dogrula gpu] motor çalıştı ama GPU kullanılmadı (sessiz CPU'ya düşüş). Günlük sonu: {gunluk[-500:]}\n")
                return False
        _DOGRULA["motor_hatasi"] = False
        return True
    hata = (r.stderr or "")[-600:]
    bozuk_model = "ailed to load model" in hata and "WinError" not in hata  # dosya bozuk/uyumsuz
    _DOGRULA["motor_hatasi"] = not bozuk_model
    with open(LOG, "a", encoding="utf-8") as lf:
        lf.write(f"\n[model_dogrula{' gpu' if gpu else ''}] {yol} başarısız (kod {r.returncode}): {hata}\n")
    return False


def dizin_boyut(yol):
    t = 0
    for k, _, dosyalar in os.walk(yol):
        for f in dosyalar:
            try:
                t += os.path.getsize(os.path.join(k, f))
            except OSError:
                pass
    return t


class AgIzleyici:
    """pip toplam boyut vermediği için ağdan inen veriyi ölçüp gerçek ilerleme gösterir."""
    def __init__(self, prog, gorev):
        self.prog, self.g, self.dur, self.th, self.toplam = prog, gorev, threading.Event(), None, 100

    def baslat(self, tahmin_mb):
        import psutil
        self.bitir()
        self.dur.clear()
        self.t0 = psutil.net_io_counters().bytes_recv
        self.toplam = tahmin_mb * 1024 ** 2
        self.prog.update(self.g, total=self.toplam, completed=0)

        def dongu():
            while not self.dur.is_set():
                d = psutil.net_io_counters().bytes_recv - self.t0
                self.prog.update(self.g, completed=min(d, self.toplam * 0.98))
                time.sleep(0.25)

        self.th = threading.Thread(target=dongu, daemon=True)
        self.th.start()

    def bitir(self):
        if self.th:
            self.dur.set()
            self.th.join(timeout=1)
            self.th = None
            self.prog.update(self.g, completed=self.toplam)


# ---------------------------------------------------------------- motor (llama.cpp)
_SURUM_KONTROL = "assert tuple(map(int, llama_cpp.__version__.split('.')[:3])) >= (0, 3, 26); "
CUDA_TEST = (
    "import cuda_yol; cuda_yol.ekle(); import llama_cpp; " + _SURUM_KONTROL +
    "llama_cpp.llama_backend_init(); "
    "print('OK' if llama_cpp.llama_supports_gpu_offload() else 'NO')"
)
CPU_TEST = (
    "import cuda_yol; cuda_yol.ekle(); import llama_cpp; " + _SURUM_KONTROL +
    "llama_cpp.llama_backend_init(); print('OK')"
)


def llama_kur(index, ekstra=(), binary_only=True, yeniden=False):
    """yeniden=True: paket zaten var ama yanlış derleme -> sadece onu değiştir (bağımlılıkları tekrar indirme)."""
    cmd = [f"llama-cpp-python>={LLAMA_MIN}", "--upgrade"]
    if yeniden:
        cmd += ["--force-reinstall", "--no-deps"]
    if binary_only:
        cmd.append("--only-binary=:all:")
    if index:
        cmd.extend(["--index-url", WHL + index, "--extra-index-url", "https://pypi.org/simple"])
    cmd.extend(ekstra)
    return pip(cmd) == 0


def _surucu_ana(s):
    try:
        return int(str(s).split(".")[0])
    except Exception:
        return 0


def motor_kur(h, prog, gorev):
    """Cihaza uygun llama.cpp motorunu kurar ve çalıştığını doğrular. Dönen: 'cuda'|'mps'|'cpu'|None"""
    var = kurulu("llama_cpp")
    arch_ok = platform.machine().lower() in ("amd64", "x86_64")
    durum_k = {"yeniden": var}  # paket zaten diskteyse sonraki kurulumlar sadece derlemeyi değiştirir

    def kur(idx, **kw):
        ok = llama_kur(idx, yeniden=durum_k["yeniden"], **kw)
        durum_k["yeniden"] = True
        return ok

    if h["tur"] == "cuda" and arch_ok:
        if var and py(CUDA_TEST):
            return "cuda"
        prog.update(gorev, description="GPU motoru kuruluyor")
        drv = _surucu_ana(h.get("surucu", ""))
        indeksler = ["cu121"] if (0 < drv < 550) else ["cu124", "cu121"] if drv < 555 else ["cu125", "cu124"]
        for idx in indeksler:
            rt = ["nvidia-cuda-runtime-cu12", "nvidia-cublas-cu12"] if os.name == "nt" else []
            if kur(idx) and (not rt or pip_gerek(("nvidia.cuda_runtime", "nvidia-cuda-runtime-cu12"), ("nvidia.cublas", "nvidia-cublas-cu12")) == 0) and py(CUDA_TEST):
                return "cuda"
        prog.update(gorev, description="CUDA unavailable, trying Vulkan")
        if kur("vulkan") and py(CUDA_TEST):
            return "cuda"
        var = False
    elif h["tur"] == "vulkan" and arch_ok:
        if var and py(CUDA_TEST):
            return "vulkan"
        prog.update(gorev, description="AMD/Intel GPU motoru (Vulkan) kuruluyor")
        if kur("vulkan") and py(CUDA_TEST):
            return "vulkan"
        var = False
    elif h["tur"] == "mps":
        if var and py(CPU_TEST):
            return "mps"
        prog.update(gorev, description="Apple GPU motoru kuruluyor")
        if kur("metal") and py(CPU_TEST):
            return "mps"
        var = False

    if var and py(CPU_TEST):
        return "cpu"
    prog.update(gorev, description="CPU motoru kuruluyor")
    if kur("cpu") and py(CPU_TEST):
        return "cpu"
    if kur(None, binary_only=False) and py(CPU_TEST):
        return "cpu"
    return None


def motor_alternatif(h, prog, gorev, yol, motor):
    """Model yüklenirken motor çöktüyse (ör. 0xc000001d = işlemcinin desteklemediği komut, ya da GPU çekirdeği yok)
    başka llama.cpp derlemelerini sırayla dener; modeli yeniden indirmez. Dönen: çalışan motor adı ya da None."""
    prog.update(gorev, description="Looking for a compatible engine", total=None)
    gpu_modu = motor in ("cuda", "vulkan")
    if motor == "cuda" and re.search(r"RTX\s*50\d\d", str(h.get("gpu", "")), re.I):
        # RTX 50 (Blackwell): hazır CUDA derlemelerinde bu kart için çekirdek yok; Vulkan ilk tercih
        adaylar = [("vulkan", "cuda"), ("cu125", "cuda"), ("cpu", "cpu")]
    elif motor == "cuda":
        adaylar = [("cu125", "cuda"), ("cu124", "cuda"), ("cu121", "cuda"), ("vulkan", "cuda"), ("cpu", "cpu")]
    elif motor == "vulkan":
        adaylar = [("vulkan", "vulkan"), ("cpu", "cpu")]
    else:
        adaylar = [("cpu", "cpu")]
    cpu_calisan = None
    for idx, tur in adaylar:
        prog.update(gorev, description=f"Trying engine: {idx}")
        if not llama_kur(idx, yeniden=True):
            continue
        if idx.startswith("cu") and os.name == "nt":
            pip_gerek(("nvidia.cuda_runtime", "nvidia-cuda-runtime-cu12"), ("nvidia.cublas", "nvidia-cublas-cu12"))
        if not model_dogrula(yol):
            continue
        if tur == "cpu" or not gpu_modu:
            return "cpu"
        prog.update(gorev, description=f"GPU test: {idx} (may take a few minutes the first time)")
        if model_dogrula(yol, gpu=True, ngl=gpu_katman_testi(h, yol)):
            return tur
        cpu_calisan = cpu_calisan or idx  # CPU'da çalışıyor ama GPU yolu bozuk: sıradakini dene
    if cpu_calisan:  # GPU yolu hiçbirinde çalışmadı; en azından CPU çalışsın
        if llama_kur(cpu_calisan, yeniden=True) and model_dogrula(yol):
            return "cpu"
    # son çare: bu işlemciye göre kaynaktan derle (C++ derleyicisi ve cmake varsa)
    if shutil.which("cmake") and (shutil.which("cl") or shutil.which("gcc") or shutil.which("clang")):
        prog.update(gorev, description="Building the engine for this CPU (may take a few minutes)")
        eski = os.environ.get("CMAKE_ARGS")
        os.environ["CMAKE_ARGS"] = "-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_AVX512=OFF -DGGML_CUDA=OFF"
        try:
            if llama_kur(None, binary_only=False, yeniden=True, ekstra=("--no-cache-dir",)) and model_dogrula(yol):
                return "cpu"
        finally:
            if eski is None:
                os.environ.pop("CMAKE_ARGS", None)
            else:
                os.environ["CMAKE_ARGS"] = eski
    with open(LOG, "a", encoding="utf-8") as lf:
        lf.write("\n[motor_alternatif] hiçbir derleme bu bilgisayarda çalışmadı. Visual Studio Build Tools + CMake kurup tekrar dene.\n")
    return None


# ---------------------------------------------------------------- model indirme
def indir(m, prog, gorev):
    import logging
    import warnings
    warnings.filterwarnings("ignore")
    logging.getLogger("huggingface_hub").setLevel(logging.ERROR)
    from huggingface_hub import HfApi, hf_hub_download
    try:  # "unauthenticated requests" gibi İngilizce uyarılar kullanıcıya gösterilmesin
        from huggingface_hub.utils import logging as hf_log
        hf_log.set_verbosity_error()
    except Exception:
        pass
    hedef = model_dizin(m["ad"])
    os.makedirs(hedef, exist_ok=True)
    sonuc = {}

    def hata_yaz(e):
        with open(LOG, "a", encoding="utf-8") as lf:
            lf.write(f"\n[{m['ad']}] indirme hatası: {e!r}\n")
        shutil.rmtree(hedef, ignore_errors=True)

    try:
        info = HfApi().model_info(m["repo"], files_metadata=True)
        dosyalar = {s.rfilename: (s.size or 0) for s in info.siblings}
        dosya = donanim.dosya_sec(list(dosyalar))
        if not dosya:
            raise RuntimeError("uygun .gguf dosyası bulunamadı")
        toplam = dosyalar.get(dosya) or m["disk"] * 1024 ** 3
    except Exception as e:
        hata_yaz(e)
        return False

    # İndirme ayrı süreçte: Ctrl+C'de gerçekten durdurulabilsin (yarım dosya kalır, sonra devam eder)
    kod = ("import sys; from huggingface_hub import hf_hub_download; "
           "print(hf_hub_download(repo_id=sys.argv[1], filename=sys.argv[2], local_dir=sys.argv[3]))")
    ek = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | _NW} if os.name == "nt" else {"start_new_session": True}
    prog.update(gorev, total=toplam, completed=0, description=f"{m['etiket']} downloading (cancel: Ctrl+C)")
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as cikti, \
            tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as hata:
        p = subprocess.Popen([sys.executable, "-c", kod, m["repo"], dosya, hedef], stdin=subprocess.DEVNULL,
                             stdout=cikti, stderr=hata,
                             env=dict(os.environ, HF_HUB_DISABLE_PROGRESS_BARS="1", PYTHONUTF8="1"), **ek)
        try:
            while p.poll() is None:
                prog.update(gorev, completed=min(dizin_boyut(hedef), toplam * 0.99))
                time.sleep(0.4)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
        cikti.seek(0)
        hata.seek(0)
        satirlar = cikti.read().strip().splitlines()
        if p.returncode != 0 or not satirlar:
            hata_yaz(RuntimeError(hata.read()[-2000:]))
            return False
        sonuc["yol"] = satirlar[-1]
    prog.update(gorev, completed=toplam)
    with open(os.path.join(hedef, ".hazir"), "w", encoding="utf-8") as f:
        f.write(os.path.relpath(sonuc["yol"], hedef))
    return True


# ---------------------------------------------------------------- temizlik
def temizle(aktif):
    subprocess.run([sys.executable, "-m", "pip", "cache", "purge"], capture_output=True)
    shutil.rmtree(HF, ignore_errors=True)
    shutil.rmtree(os.path.join(KOK, "modeller"), ignore_errors=True)
    if os.path.isdir(MODEL_KLASOR):
        for ad in os.listdir(MODEL_KLASOR):
            yol = os.path.join(MODEL_KLASOR, ad)
            if not os.path.isdir(yol):
                continue
            shutil.rmtree(os.path.join(yol, ".cache"), ignore_errors=True)
            # İndirilmiş diğer geçerli modelleri koru, sadece boş/bozuk klasörleri temizle
            if ad != aktif and not model_dosya(ad):
                shutil.rmtree(yol, ignore_errors=True)
    for k, dizinler, _ in os.walk(KOK):
        if ".venv" in k:
            continue
        for d in list(dizinler):
            if d == "__pycache__":
                shutil.rmtree(os.path.join(k, d), ignore_errors=True)
                dizinler.remove(d)
    try:
        os.remove(LOG)
    except OSError:
        pass


# ---------------------------------------------------------------- kurulum akışı
def kurulum(h, zorla=None):
    logo(console)
    gpu = f"{h['gpu']} · {h['vram']:.1f} GB" if h["gpu"] else "none (CPU mode)"
    mod_bilgi = "GPU+CPU Hibrit" if donanim.hibrit_mi(h) else h["tur"].upper()
    console.print(
        Panel(
            f"[bold]GPU:[/bold] {gpu}\n[bold]RAM:[/bold] {h['ram']:.1f} GB · "
            f"[bold]Cores:[/bold] {h['cekirdek']} · [bold]Free disk:[/bold] {h['bos_disk']:.0f} GB · "
            f"[bold]Mod:[/bold] {mod_bilgi}",
            title="[bold dodger_blue1]Scanning your device[/bold dodger_blue1]",
            border_style="grey42",
            box=box.ROUNDED,
        )
    )
    console.print("[grey62]First-time setup runs once; after that IOBOR AI starts instantly.[/grey62]\n")
    with Progress(
        SpinnerColumn(style="dodger_blue1"),
        TextColumn("[bold]{task.description}"),
        BarColumn(bar_width=26, complete_style="dodger_blue1"),
        TaskProgressColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=True,
    ) as prog:
        g = prog.add_task("Preparing the engine", total=100)
        ag = AgIzleyici(prog, g)
        tahmin = 1000 if (h["tur"] == "cuda" and os.name == "nt") else 150
        ag.baslat(tahmin)
        motor = motor_kur(h, prog, g)
        ag.bitir()
        if not motor:
            return None
        yt = yetenek_baslat()  # model indirilirken yetenekler de paralel iner
        aday_liste = donanim.adaylar(h, tur=motor, zorla=zorla)
        sirali = aday_liste  # en iyiden hafife; inemeyen olursa sıradaki denenir

        pip_ok = False
        kuyruk = list(sirali)
        while kuyruk:
            m = kuyruk.pop(0)
            var_mi = model_dosya(m["ad"])
            if not var_mi:
                if not pip_ok:
                    prog.update(g, description="Installing libraries")
                    if not kurulu("huggingface_hub"):
                        ag.baslat(40)
                    hata = pip_gerek(("huggingface_hub", "huggingface_hub"), ("rich", "rich"), ("psutil", "psutil"))
                    ag.bitir()
                    if hata:
                        return None
                    pip_ok = True
                if not indir(m, prog, g):
                    continue
            yol = model_dosya(m["ad"])
            gecerli = bool(yol) and model_dogrula(yol)
            if gecerli and motor in ("cuda", "vulkan") and not (
                    prog.update(g, description="GPU test (may take a few minutes the first time)") or
                    model_dogrula(yol, gpu=True, ngl=gpu_katman_testi(h, yol))):
                gecerli = False  # GPU yolu bozuk (ör. yeni nesil kartta uyumsuz derleme)
                _DOGRULA["motor_hatasi"] = True
            if not gecerli and yol and _DOGRULA["motor_hatasi"]:
                onceki = motor
                yeni = motor_alternatif(h, prog, g, yol, motor)  # model sağlam, motor uyumsuz: motoru değiştir
                if not yeni:
                    return None
                motor, gecerli = yeni, True
                if yeni != onceki:  # GPU'dan CPU'ya düşüldüyse model de CPU'ya sığanlardan seçilmeli
                    cpu_adaylar = donanim.adaylar(h, tur=motor, zorla=zorla)
                    if m["ad"] not in [x["ad"] for x in cpu_adaylar]:
                        shutil.rmtree(model_dizin(m["ad"]), ignore_errors=True)
                        kuyruk, gecerli = list(cpu_adaylar), False
                        continue
            if gecerli:
                if yt and yt.is_alive():
                    prog.update(g, description="Finishing extras")
                    yt.join(timeout=300)
                return dict(
                    motor=motor,
                    istek=h["tur"],
                    model=m["ad"],
                    etiket=m["etiket"],
                    surum=SURUM,
                    llama=llama_surum(),
                    manuel=bool(zorla and m["ad"] == zorla),
                )
            if not var_mi and not _DOGRULA["motor_hatasi"]:
                shutil.rmtree(model_dizin(m["ad"]), ignore_errors=True)
    return None


def hata_goster():
    console.print(
        Panel(
            "[red]Setup could not be completed.[/red]\nCheck your internet and free disk space, then run IOBOR.bat again.\n"
            f"[grey50]Details: {LOG}[/grey50]",
            border_style="red",
        )
    )
    try:
        with open(LOG, encoding="utf-8", errors="ignore") as f:
            console.print("[grey50]" + "".join(f.readlines()[-10:]) + "[/grey50]")
    except OSError:
        pass
    input("Press Enter to close...")
    sys.exit(1)


def main():
    args = sys.argv[1:]
    zorla = args[args.index("--model") + 1] if "--model" in args and args.index("--model") + 1 < len(args) else None
    yeniden = "--yeniden" in args
    h = donanim.tara()
    d = durum_oku()

    motor_kayit = d.get("motor")
    uygun = [m["ad"] for m in donanim.adaylar(h, tur=motor_kayit)] if motor_kayit else []
    motor_test = CUDA_TEST if motor_kayit in ("cuda", "vulkan") else CPU_TEST
    # Sürüm kayıtlıysa ve aynıysa motoru her açılışta yeniden test etme (her seferinde ~1-3 sn tasarruf)
    motor_hazir = (
        motor_kayit is not None
        and kurulu("llama_cpp")
        and ((d.get("llama") and d.get("llama") == llama_surum()) or py(motor_test))
    )
    if motor_hazir and not d.get("llama") and llama_surum():
        d["llama"] = llama_surum()
        durum_yaz(d)
    hazir = (
        not yeniden
        and d.get("istek") == h["tur"]
        and motor_hazir
        and (d.get("surum") == SURUM or d.get("manuel"))  # yeni sürümde model yeniden seçilir
        and model_dosya(d.get("model", ""))
        and (d.get("model") in uygun or d.get("manuel"))
        and (not zorla or zorla == d.get("model"))
    )
    if hazir:
        if yetenek_baslat():
            console.print("[grey50]Missing extras are downloading in the background...[/grey50]")
    else:
        d = kurulum(h, zorla)
        if not d:
            hata_goster()
        durum_yaz(d)
        temizle(d["model"])
        console.print("[green]✓ Ready![/green]")
        time.sleep(0.6)

    import chat
    cihaz = d["motor"]
    ad = {"cuda": h["gpu"] or "GPU", "vulkan": h["gpu"] or "GPU", "mps": "Apple Silicon", "cpu": "CPU"}[cihaz]
    chat.baslat(
        model_dosya(d["model"]),
        cihaz,
        donanim.bellek(h, cihaz),
        f"{d['etiket']} (4-bit) · {ad}",
        d["model"],
        KOK,
        vram_gb=h["vram"],
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
    except SystemExit:
        raise
    except BaseException:  # pencere hemen kapanıp hatayı gizlemesin
        import traceback
        traceback.print_exc()
        input("\nAn unexpected error occurred. Press Enter to close...")
        sys.exit(1)
