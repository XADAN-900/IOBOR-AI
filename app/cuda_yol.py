"""pip ile kurulan CUDA çalışma zamanı DLL'lerini bulunur yap (Windows). CUDA Toolkit kurmaya gerek kalmaz."""
import os, sys, glob


def ekle():
    if os.name != "nt":
        return
    for sp in {p for p in sys.path if p.endswith("site-packages")}:
        for b in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
            try:
                os.add_dll_directory(b)
            except OSError:
                pass
            os.environ["PATH"] = b + os.pathsep + os.environ.get("PATH", "")
